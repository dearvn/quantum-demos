"""BB84 quantum key distribution with an optional eavesdropper (Cirq).

Alice sends random bits in random bases (Z or X). Bob measures in random bases.
They publicly compare bases, keep matching positions (the "sifted key") and
sacrifice a sample to estimate the quantum bit error rate (QBER).
An intercept-resend eavesdropper (Eve) unavoidably pushes the QBER to ~25%,
so the attack is detected; this is security guaranteed by physics, not maths.

Run:  python bb84.py
"""

from __future__ import annotations

import cirq
import numpy as np

N_BITS = 2000
CHUNK = 20  # qubits per circuit; they are unentangled, so the simulator splits them
QBER_ABORT = 0.11  # standard BB84 abort threshold


def transmit(alice_bits, alice_bases, bob_bases, eve_bases, rng):
    """Simulate the quantum channel; returns (Bob's bits, Eve's bits or None)."""
    sim = cirq.Simulator(seed=int(rng.integers(2**31)))
    bob_bits = np.zeros(len(alice_bits), dtype=int)
    eve_bits = np.zeros(len(alice_bits), dtype=int) if eve_bases is not None else None
    for start in range(0, len(alice_bits), CHUNK):
        sl = slice(start, start + CHUNK)
        qubits = cirq.LineQubit.range(len(alice_bits[sl]))
        ops = []
        for q, bit, a, b, e in zip(qubits, alice_bits[sl], alice_bases[sl], bob_bases[sl],
                                   eve_bases[sl] if eve_bases is not None else [None] * CHUNK):
            if bit:
                ops.append(cirq.X(q))
            if a:  # X basis
                ops.append(cirq.H(q))
            if e is not None:  # Eve: measure in her basis, then resend that state
                if e:
                    ops.append(cirq.H(q))
                ops.append(cirq.measure(q, key=f"eve{q.x}"))
                if e:
                    ops.append(cirq.H(q))
            if b:
                ops.append(cirq.H(q))
            ops.append(cirq.measure(q, key=f"bob{q.x}"))
        result = sim.run(cirq.Circuit(ops))
        for q in qubits:
            bob_bits[start + q.x] = int(result.measurements[f"bob{q.x}"][0][0])
            if eve_bits is not None:
                eve_bits[start + q.x] = int(result.measurements[f"eve{q.x}"][0][0])
    return bob_bits, eve_bits


def run(eavesdrop: bool, rng) -> None:
    alice_bits = rng.integers(0, 2, N_BITS)
    alice_bases = rng.integers(0, 2, N_BITS)
    bob_bases = rng.integers(0, 2, N_BITS)
    eve_bases = rng.integers(0, 2, N_BITS) if eavesdrop else None

    bob_bits, _ = transmit(alice_bits, alice_bases, bob_bases, eve_bases, rng)

    keep = alice_bases == bob_bases  # public basis reconciliation
    sifted_a, sifted_b = alice_bits[keep], bob_bits[keep]
    sample = rng.random(len(sifted_a)) < 0.25  # publicly compared, then discarded
    qber = float(np.mean(sifted_a[sample] != sifted_b[sample]))
    key_len = int((~sample).sum())

    label = "WITH Eve (intercept-resend)" if eavesdrop else "No eavesdropper"
    verdict = "ABORT: channel compromised" if qber > QBER_ABORT else "OK: key accepted"
    print(f"{label:<28} sifted={keep.sum():4d}  QBER={qber:6.1%}  key bits={key_len:4d}  -> {verdict}")


def main() -> None:
    rng = np.random.default_rng(2026)
    print(f"BB84 over {N_BITS} qubits (abort if QBER > {QBER_ABORT:.0%})")
    run(eavesdrop=False, rng=rng)
    run(eavesdrop=True, rng=rng)


if __name__ == "__main__":
    main()
