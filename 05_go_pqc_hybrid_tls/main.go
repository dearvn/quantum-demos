// Post-quantum cryptography in Go's standard library (Go 1.24+).
//
//  1. ML-KEM-768 (NIST FIPS 203) key encapsulation: round trip, sizes and speed
//     compared with X25519 and RSA-2048, the schemes Shor's algorithm breaks.
//  2. A local TLS 1.3 server, with one client negotiating the classical X25519
//     key exchange and one negotiating the hybrid X25519MLKEM768 exchange
//     that Chrome, Firefox and Cloudflare now use by default.
//
// Run:  go run .
package main

import (
	"bytes"
	"crypto/ecdh"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/mlkem"
	"crypto/rand"
	"crypto/rsa"
	"crypto/sha256"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"log"
	"math/big"
	"net"
	"os"
	"time"
)

// Machine-readable results (go run . -json).
type schemeRow struct {
	Name     string  `json:"name"`
	Safe     bool    `json:"quantum_safe"`
	PubBytes int     `json:"pub_bytes"`
	CTBytes  int     `json:"ct_bytes"`
	KeygenUS float64 `json:"keygen_us"`
	EncapUS  float64 `json:"encap_us"`
	DecapUS  float64 `json:"decap_us"`
}

type handshakeRow struct {
	Offered     string  `json:"offered"`
	Negotiated  string  `json:"negotiated"`
	HandshakeUS float64 `json:"handshake_us"`
	Sent        int     `json:"bytes_sent"`
	Recv        int     `json:"bytes_recv"`
}

var (
	jsonOut           = flag.Bool("json", false, "print results as JSON instead of text")
	out     io.Writer = os.Stdout
)

func us(d time.Duration) float64 { return float64(d.Nanoseconds()) / 1000 }

func timeIt(n int, f func()) time.Duration {
	start := time.Now()
	for range n {
		f()
	}
	return time.Since(start) / time.Duration(n)
}

func kemDemo() []schemeRow {
	fmt.Fprintln(out, "== 1. ML-KEM-768 key encapsulation (FIPS 203) ==")

	// Bob publishes an encapsulation key; Alice derives a shared secret and a ciphertext.
	bob, err := mlkem.GenerateKey768()
	if err != nil {
		log.Fatal(err)
	}
	pub := bob.EncapsulationKey().Bytes()
	ek, err := mlkem.NewEncapsulationKey768(pub)
	if err != nil {
		log.Fatal(err)
	}
	aliceSecret, ciphertext := ek.Encapsulate()
	bobSecret, err := bob.Decapsulate(ciphertext)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Fprintf(out, "shared secrets match: %v  (%x...)\n", bytes.Equal(aliceSecret, bobSecret), aliceSecret[:8])

	// Classical baselines.
	x, _ := ecdh.X25519().GenerateKey(rand.Reader)
	rsaKey, _ := rsa.GenerateKey(rand.Reader, 2048)
	rsaCT, _ := rsa.EncryptOAEP(sha256.New(), rand.Reader, &rsaKey.PublicKey, aliceSecret, nil)

	const n = 2000
	mlkemKeygen := timeIt(n, func() { _, _ = mlkem.GenerateKey768() })
	mlkemEnc := timeIt(n, func() { _, _ = ek.Encapsulate() })
	mlkemDec := timeIt(n, func() { _, _ = bob.Decapsulate(ciphertext) })
	xKeygen := timeIt(n, func() { _, _ = ecdh.X25519().GenerateKey(rand.Reader) })
	xShared := timeIt(n, func() { _, _ = x.ECDH(x.PublicKey()) })
	rsaKeygen := timeIt(5, func() { _, _ = rsa.GenerateKey(rand.Reader, 2048) })
	rsaEnc := timeIt(n, func() {
		_, _ = rsa.EncryptOAEP(sha256.New(), rand.Reader, &rsaKey.PublicKey, aliceSecret, nil)
	})
	rsaDec := timeIt(200, func() { _, _ = rsa.DecryptOAEP(sha256.New(), nil, rsaKey, rsaCT, nil) })

	rows := []schemeRow{
		{"ML-KEM-768", true, len(pub), len(ciphertext), us(mlkemKeygen), us(mlkemEnc), us(mlkemDec)},
		{"X25519", false, 32, 32, us(xKeygen), us(xShared), us(xShared)},
		{"RSA-2048", false, rsaKey.PublicKey.Size(), len(rsaCT), us(rsaKeygen), us(rsaEnc), us(rsaDec)},
	}
	fmt.Fprintf(out, "\n%-12s %-10s %8s %8s %12s %12s %12s\n",
		"scheme", "quantum?", "pub B", "ct B", "keygen", "encap", "decap")
	fmt.Fprintf(out, "%-12s %-10s %8d %8d %12v %12v %12v\n", "ML-KEM-768", "safe",
		len(pub), len(ciphertext), mlkemKeygen, mlkemEnc, mlkemDec)
	fmt.Fprintf(out, "%-12s %-10s %8d %8d %12v %12v %12v\n", "X25519", "broken*",
		len(x.PublicKey().Bytes()), len(x.PublicKey().Bytes()), xKeygen, xShared, xShared)
	fmt.Fprintf(out, "%-12s %-10s %8d %8d %12v %12v %12v\n", "RSA-2048", "broken*",
		rsaKey.PublicKey.Size(), len(rsaCT), rsaKeygen, rsaEnc, rsaDec)
	fmt.Fprintln(out, "* by Shor's algorithm on a large fault-tolerant quantum computer")
	fmt.Fprintln(out, "ML-KEM costs more bytes on the wire, but it is as fast as ECDH and far faster than RSA.")
	return rows
}

func selfSignedCert() tls.Certificate {
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		log.Fatal(err)
	}
	tmpl := &x509.Certificate{
		SerialNumber: big.NewInt(1),
		Subject:      pkix.Name{CommonName: "localhost"},
		DNSNames:     []string{"localhost"},
		NotBefore:    time.Now().Add(-time.Hour),
		NotAfter:     time.Now().Add(time.Hour),
		KeyUsage:     x509.KeyUsageDigitalSignature,
		ExtKeyUsage:  []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth},
	}
	der, err := x509.CreateCertificate(rand.Reader, tmpl, tmpl, &key.PublicKey, key)
	if err != nil {
		log.Fatal(err)
	}
	return tls.Certificate{Certificate: [][]byte{der}, PrivateKey: key}
}

// countingConn records how many bytes the client sends and receives in the handshake.
type countingConn struct {
	net.Conn
	sent, recv int
}

func (c *countingConn) Read(p []byte) (int, error) {
	n, err := c.Conn.Read(p)
	c.recv += n
	return n, err
}

func (c *countingConn) Write(p []byte) (int, error) {
	n, err := c.Conn.Write(p)
	c.sent += n
	return n, err
}

func tlsDemo() []handshakeRow {
	fmt.Fprintln(out, "\n== 2. TLS 1.3: classical vs hybrid post-quantum key exchange ==")

	cert := selfSignedCert()
	ln, err := tls.Listen("tcp", "127.0.0.1:0", &tls.Config{
		Certificates: []tls.Certificate{cert},
		MinVersion:   tls.VersionTLS13,
	})
	if err != nil {
		log.Fatal(err)
	}
	defer ln.Close()
	go func() {
		for {
			conn, err := ln.Accept()
			if err != nil {
				return
			}
			go func(c net.Conn) {
				defer c.Close()
				_, _ = io.WriteString(c, "hello over TLS\n")
			}(conn)
		}
	}()

	pool := x509.NewCertPool()
	leaf, _ := x509.ParseCertificate(cert.Certificate[0])
	pool.AddCert(leaf)

	var rows []handshakeRow
	for _, curve := range []tls.CurveID{tls.X25519, tls.X25519MLKEM768} {
		raw, err := net.Dial("tcp", ln.Addr().String())
		if err != nil {
			log.Fatal(err)
		}
		cc := &countingConn{Conn: raw}
		client := tls.Client(cc, &tls.Config{
			RootCAs:          pool,
			ServerName:       "localhost",
			CurvePreferences: []tls.CurveID{curve},
		})
		start := time.Now()
		if err := client.Handshake(); err != nil {
			log.Fatal(err)
		}
		elapsed := time.Since(start)
		state := client.ConnectionState()
		msg, _ := io.ReadAll(client)
		rows = append(rows, handshakeRow{curve.String(), state.CurveID.String(), us(elapsed), cc.sent, cc.recv})
		fmt.Fprintf(out, "%-16s negotiated=%-16v handshake=%-10v bytes sent=%5d recv=%5d  -> %q\n",
			curve, state.CurveID, elapsed.Round(time.Microsecond), cc.sent, cc.recv, bytes.TrimSpace(msg))
		client.Close()
	}
	fmt.Fprintln(out, "Hybrid = X25519 + ML-KEM: safe if EITHER holds, so it protects today's traffic")
	fmt.Fprintln(out, "against 'harvest now, decrypt later' with no downside if ML-KEM is ever broken.")
	return rows
}

func main() {
	flag.Parse()
	if *jsonOut {
		out = io.Discard
	}
	schemes := kemDemo()
	handshakes := tlsDemo()
	if *jsonOut {
		enc := json.NewEncoder(os.Stdout)
		enc.SetIndent("", "  ")
		if err := enc.Encode(map[string]any{"schemes": schemes, "handshakes": handshakes}); err != nil {
			log.Fatal(err)
		}
	}
}
