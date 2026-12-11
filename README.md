# Qubits & Bonds: quantum computing for finance

Runnable quantum and post-quantum programs for finance, each checked against a classical
baseline. This repo is the code behind the **Qubits & Bonds** channel
([@qubitsandbonds](https://x.com/qubitsandbonds)): every episode is a demo you can run on a laptop.

| # | Toolkit | Problem | What it shows |
|---|---------|---------|---------------|
| 1 | **Qiskit** (Python) | European call option pricing | Quantum Amplitude Estimation beats Monte Carlo at equal query budget |
| 2 | **Q#** (Microsoft QDK) | Grover key search + resource estimates | √N speed-up, and how many physical qubits a real machine needs |
| 3 | **Cirq** (Google) | BB84 quantum key distribution | An eavesdropper is detected by the error rate |
| 4 | **PennyLane** (Xanadu) | Constrained portfolio selection | QAOA with an XY mixer finds the brute-force optimum |
| 5 | **Go** standard library | ML-KEM (FIPS 203) + hybrid TLS 1.3 | The post-quantum migration that is shipping today |
| 6 | **Qiskit** (Python) | 99% VaR and 97.5% Expected Shortfall | Quantum risk analysis: amplitude estimation of tail probabilities |
| 7 | **D-Wave Ocean** (Python) | Cheapest SPY/SPX options hedge | Annealing on a constrained model, polished classically, matches the exact MILP optimum |
| 8 | **PennyLane** + scikit-learn | "Fake" hammer candles on 11 real markets | A quantum-kernel SVM does no better than always guessing; waiting for the next candle does |

![Option pricing with Quantum Amplitude Estimation](docs/screenshots/1.png)

| | |
|---|---|
| ![Grover](docs/screenshots/2.png) | ![BB84](docs/screenshots/3.png) |
| ![QAOA](docs/screenshots/4.png) | ![Post-quantum TLS](docs/screenshots/5.png) |

## Learn it: the Academy

[`lessons/`](lessons/) is a step-by-step course built on these demos: theory, an exercise with an
auto-grader, a quiz and a demo per lesson, from one qubit up to amplitude estimation and the classical–quantum hybrid stack.
`make check L=01` grades your first exercise.

## Quick start

```bash
make setup   # Python 3.12 venv with Qiskit, Cirq, PennyLane, Q# and D-Wave Ocean (needs uv)
make all     # runs all eight demos (Go 1.25+ for demo 5; demo 8 needs bars from fetch_bars.py)
```

Every demo runs on a laptop simulator in under 20 seconds; no quantum hardware or cloud account is needed.

## 1. Option pricing with Quantum Amplitude Estimation (Qiskit)

[`01_qiskit_option_pricing/option_pricing_qae.py`](01_qiskit_option_pricing/option_pricing_qae.py)

Loads a log-normal price distribution into 5 qubits, encodes the call payoff into the
amplitude of an extra qubit, then runs Maximum-Likelihood Amplitude Estimation
(Suzuki et al., 2019) with Grover powers `k = 0, 1, 2, 4, 8, 16`.

```
Black-Scholes (analytic)        :   8.0214
Exact on 32-point grid (target) :   7.6575
Quantum MLAE estimate           :   7.6855   |err| = 0.0281
Classical MC, same 13600 samples: mean |err| = 0.0846
```

At the same number of oracle calls, the quantum estimate is about 3× more accurate. The error
falls as ~1/N for amplitude estimation and ~1/√N for Monte Carlo. The gap to
Black-Scholes comes from the coarse 32-point grid, not from the algorithm.

## 2. Grover search and fault-tolerant resource estimation (Q#)

[`02_qsharp_grover/src/Grover.qs`](02_qsharp_grover/src/Grover.qs) ·
[`run_grover.py`](02_qsharp_grover/run_grover.py)

```
Grover search for secret=42 among 64 keys
Oracle calls per run : 6  (classical average: 32)
Success rate         : 100.0% over 200 shots

key bits | logical q |  physical q |      runtime
       8 |        42 |     159.40k |  5 millisecs
      12 |        61 |     243.77k | 36 millisecs
      16 |        79 |     387.66k | 230 millisecs
```

The Azure Quantum Resource Estimator shows how quickly surface-code overhead grows.
Grover's √N speed-up does not threaten AES-256. Shor's algorithm, which breaks
RSA and ECC, is the reason for demo 5.

## 3. BB84 quantum key distribution (Cirq)

[`03_cirq_bb84/bb84.py`](03_cirq_bb84/bb84.py)

```
No eavesdropper              sifted=1024  QBER=  0.0%  key bits= 789  -> OK: key accepted
WITH Eve (intercept-resend)  sifted=1011  QBER= 22.1%  key bits= 767  -> ABORT: channel compromised
```

Measuring a qubit in the wrong basis disturbs it, so an intercept-resend attacker
pushes the error rate to about 25%. That makes the attack detectable, and the guarantee comes from physics rather than a hardness assumption.

## 4. Portfolio selection with constrained QAOA (PennyLane)

[`04_pennylane_qaoa_portfolio/qaoa_portfolio.py`](04_pennylane_qaoa_portfolio/qaoa_portfolio.py)

The task is to choose exactly 3 of 6 ETFs to minimise `q·risk − return`. A penalty
term handles this constraint badly, so the circuit instead starts in a valid portfolio
and uses the **XY mixer** (Hadfield et al., 2019), which only swaps assets in and out.

```
QAOA top portfolios:
  p=46.5%  SPY+GLD+TLT    ret= 6.3% vol= 8.2% cost=+0.0516
  p=23.0%  QQQ+GLD+TLT    ret= 7.3% vol= 9.5% cost=+0.1020
Probability mass on valid 3-asset portfolios: 100.0%
Brute-force optimum: SPY+GLD+TLT
P(optimum) = 46.5% vs 5.0% for random guessing (9.3x)
```

What I learned: realistic portfolios are nearly degenerate (the best two differ by about 2% of
the energy range). Shallow QAOA (p=4) settled on the wrong answer; it took p=8 with a
linear-ramp initialisation to separate them reliably.

## 5. Post-quantum cryptography in production Go

[`05_go_pqc_hybrid_tls/main.go`](05_go_pqc_hybrid_tls/main.go)

```
scheme       quantum?      pub B     ct B       keygen        encap        decap
ML-KEM-768   safe           1184     1088      31.03µs     22.331µs      32.14µs
X25519       broken*          32       32     28.672µs     28.316µs     28.316µs
RSA-2048     broken*         256      256  31.087791ms     26.197µs    808.669µs

X25519           negotiated=X25519           bytes sent=  333 recv=  763
X25519MLKEM768   negotiated=X25519MLKEM768   bytes sent= 1517 recv= 1850
```

ML-KEM runs about as fast as elliptic-curve Diffie-Hellman, but each handshake sends roughly 1 KB more.
Hybrid key exchange stays secure as long as either X25519 or ML-KEM holds, which defends against
"harvest now, decrypt later" attacks today.

## 6. Value at Risk and Expected Shortfall with QAE (Qiskit)

[`06_qiskit_var_cvar/var_cvar_qae.py`](06_qiskit_var_cvar/var_cvar_qae.py)

The risk numbers regulators ask for: 99% VaR (Basel) and 97.5% Expected Shortfall (FRTB) for the
10-day loss of a $10M portfolio. The loss distribution mixes a calm and a stress regime to give
it a fat tail, and is loaded into 6 qubits (64 points). Following Woerner & Egger (2019), a CDF
oracle plus a bisection search finds VaR, and two more amplitude estimations give ES. The
amplitude-estimation code is shared with demo 1.

```
                            exact (grid)       quantum   q |err|  MC |err|
99% VaR                       $1,227,070    $1,227,070    17,168    29,529
97.5% Expected Shortfall      $1,189,866    $1,204,133    22,573    29,633
P(L >= 97.5% VaR)                0.02508       0.02526   0.00029   0.00107
```

Errors are averaged over 20 seeds (`--trials 20`); Monte Carlo gets as many samples as the
quantum run made oracle queries. One amplitude estimation measures a tail probability about
3.7× more precisely than Monte Carlo on the same budget. The end-to-end gain on VaR and ES is
smaller, 1.3–1.7×, for two reasons. Bisection spends most of its budget on easy steps, and
on this grid the 98.99% and 99.15% points straddle the 99% level, so any method sometimes
lands one $68,672 step off.

## 7. Cheapest options hedge with D-Wave annealing (Ocean SDK)

[`07_dwave_hedge/hedge_optimizer.py`](07_dwave_hedge/hedge_optimizer.py)

A short SPY strangle has run into the money: too much delta, too much negative gamma. Which
options should you buy, in whole lots and at most 3 different contracts, to bring delta within
±150 shares and gamma above −250 shares per 1% move for the lowest premium? There are 21 candidate
contracts within ±2.2% of spot with 0–7 lots each, which gives 9.2 × 10¹⁸ possible hedges.

This is a constrained quadratic model (CQM), the input D-Wave's hybrid solver takes. Locally the
CQM becomes a 168-variable QUBO (penalties plus slack bits) and is sampled by simulated annealing,
the classical stand-in for the annealer. A short classical local search then polishes the
annealing samples, which is the same split a hybrid quantum–classical solver makes. The answer is
checked against the exact optimum from a MILP solver (scipy/HiGHS).

On the real SPY chain expiring 2026-12-16, at the 2026-12-08 close (SPY 724.36):

```
Book to hedge: -20 722P, -8 740C
  delta +725.2 shares  ·  gamma -350.4 shares per 1% move
Classical MILP (exact)   +7 711P, +6 714P, +5 719P    cost $   9,536   delta +147.2   gamma  -154.8       17 ms
Annealing, raw sample    +4 711P, +4 716P, +7 724P    cost $  10,024   delta +143.3   gamma  -172.7     2680 ms
Annealing + polish       +7 711P, +6 714P, +5 719P    cost $   9,536   delta +147.2   gamma  -154.8       48 ms
    168 QUBO variables · 47/200 annealing samples feasible
```

The polished hedge matched the exact optimum on every seed tried (1, 3, 7, 11, 42), on the SPY chain
and on the model chain. The raw annealing samples did not. On SPY, 12–24% of them meet all the
constraints, and the best one costs 5–13% more. On the model chain the figures are 5–9% and 14–40%.
A good MILP solver gets the exact answer in milliseconds, so at this size annealing has no
advantage. The demo shows how a trading problem is written for an annealer, and gives a baseline
to judge real D-Wave hardware against.

- With no arguments, the demo uses a Black-Scholes model chain for SPX with a skew, not market
  data, so it runs offline.
- `--chain spy.json --spot 724.36` reads a real chain with bid/ask and Greeks. It accepts the
  shape `tradingview_ws.options.chain()` returns (`{"rows": [{"strike", "call": {...}, "put":
  {...}}]}`) or flat rows (`strike_price`, `ask_call`, `delta_call`, `gamma_call`, ...). Limits
  are in share-equivalents and % moves, so the same settings fit SPY and SPX.
- `--solver hybrid` sends the same CQM to D-Wave's `LeapHybridCQMSampler`. This needs
  `pip install dwave-system` and a Leap API token.

## 8. Can a quantum kernel spot a fake candle?

[`08_fake_candle_qml/fake_candle.py`](08_fake_candle_qml/fake_candle.py)

A popular trading tip says: in a downtrend, don't buy a hammer (long lower wick) when it prints.
Wait for the reaction. If price breaks the wick's low, the hammer was "fake" and the trend goes on.
The demo tests that tip on real daily bars for SPY, QQQ, IWM, GLD, TLT, AAPL, NVDA (2007–2026),
BTC and ETH (2018–2026), plus hourly SPY and BTC, then asks whether a quantum kernel can call
"fake" at the hammer's close. Each trade is held 5 bars. Returns are in ATR units so markets
can be pooled, and there are no fees.

On 573 downtrend hammers (as of 2026-12-10):

| Rule | Trades | Avg return | 95% CI | Win rate |
|---|---:|---:|---|---:|
| Buy the hammer at its close | 573 | −0.06 ATR | −0.21 to +0.09 | 51.5% |
| Buy any day in the same downtrend | 18,851 | +0.10 ATR | +0.07 to +0.12 | 54.4% |
| Wait for the reaction, go with the break | 519 | **+0.30 ATR** | +0.14 to +0.45 | 55.9% |

Only 22% of hammers were "fake" (the low broke first). The hammer's high is closer to its close
than its low, so a break of the high is the likelier first event by construction.

Can a model tell the fakes at the close? Eight features (wick and body shape, size against ATR,
distance from the 20-bar average, RSI, the last 5 bars' move, volume). The first 70% of each
market's hammers are used for training and the last 30% for testing:

| Model | Test accuracy | AUC |
|---|---:|---:|
| Always guess "real" | 74.2% | 0.50 |
| Logistic regression | 73.6% | 0.62 |
| Classical SVM (RBF) | 74.8% | 0.64 |
| Quantum-kernel SVM (8 qubits, IQP circuit) | 73.6% | 0.58 |

No model beats the dumb baseline by more than noise. The quantum kernel's mean off-diagonal
value is 0.04, which means it sees almost every pair of hammers as unrelated (kernel
concentration), so it has little to learn from. The useful information is in the next candle,
which no model has at the close. That is why waiting works.

- `fetch_bars.py` downloads the bars with [tradingview_ws](https://github.com/dearvn/tradingview_ws)
  into `data/`, which is gitignored. Use it for your own research only.
- The quantum kernel is simulated (PennyLane statevector, 519 circuits, about 1 s).

## Honest caveats

- All quantum demos run on simulators at toy sizes. Today, no quantum computer beats
  classical methods on these problems. The aim is to understand the algorithms,
  their scaling and their real costs.
- The portfolio figures are illustrative, not investment advice.

## License

MIT
