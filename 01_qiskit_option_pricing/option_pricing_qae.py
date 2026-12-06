"""European call option pricing with Quantum Amplitude Estimation (Qiskit).

Pipeline
  1. Discretise the log-normal terminal price S_T onto 2^n grid points.
  2. A-operator: load sqrt(p_i) into an n-qubit register, then rotate one
     "objective" qubit so that P(objective=1) = E[normalised payoff].
  3. Maximum-Likelihood Amplitude Estimation (Suzuki et al., 2019): run
     A Q^k for several k, measure, and fit theta by maximum likelihood.
  4. Compare with Black-Scholes, the exact grid value and classical Monte Carlo
     at the same query budget.

Run:  python option_pricing_qae.py
"""

from __future__ import annotations

import math

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import StatePreparation, UCRYGate
from qiskit.primitives import StatevectorSampler
from scipy.stats import norm

# ---- Market parameters --------------------------------------------------
S0, K, R, SIGMA, T = 100.0, 105.0, 0.05, 0.20, 1.0
N_QUBITS = 5  # 32 price grid points
SCHEDULE = [0, 1, 2, 4, 8, 16]  # Grover powers k
SHOTS = 200
SEED = 7


def black_scholes_call(s0: float, k: float, r: float, sigma: float, t: float) -> float:
    d1 = (math.log(s0 / k) + (r + 0.5 * sigma**2) * t) / (sigma * math.sqrt(t))
    d2 = d1 - sigma * math.sqrt(t)
    return s0 * norm.cdf(d1) - k * math.exp(-r * t) * norm.cdf(d2)


def price_grid(n: int):
    """Risk-neutral log-normal distribution of S_T on 2^n points (mean +/- 3 sd)."""
    mu = math.log(S0) + (R - 0.5 * SIGMA**2) * T
    sd = SIGMA * math.sqrt(T)
    mean = math.exp(mu + sd**2 / 2)
    std = math.sqrt((math.exp(sd**2) - 1) * math.exp(2 * mu + sd**2))
    low, high = max(1e-6, mean - 3 * std), mean + 3 * std
    x = np.linspace(low, high, 2**n)
    pdf = np.exp(-((np.log(x) - mu) ** 2) / (2 * sd**2)) / (x * sd * math.sqrt(2 * math.pi))
    p = pdf / pdf.sum()
    return x, p, high


def build_a_operator(p: np.ndarray, f: np.ndarray) -> QuantumCircuit:
    """A|0> = sum_i sqrt(p_i)|i>(sqrt(1-f_i)|0> + sqrt(f_i)|1>)."""
    n = int(math.log2(len(p)))
    qc = QuantumCircuit(n + 1, name="A")
    qc.append(StatePreparation(np.sqrt(p)), range(n))
    angles = list(2 * np.arcsin(np.sqrt(f)))
    qc.append(UCRYGate(angles), [n] + list(range(n)))  # target first, then controls
    return qc


def grover_operator(a: QuantumCircuit) -> QuantumCircuit:
    """Q = A S_0 A^dagger S_chi (up to global phase)."""
    m = a.num_qubits
    obj = m - 1
    q = QuantumCircuit(m, name="Q")
    q.z(obj)  # S_chi: flip the sign of "good" states (objective = 1)
    q.compose(a.inverse(), inplace=True)
    q.x(range(m))  # S_0: flip the sign of |0...0>
    q.h(obj)
    q.mcx(list(range(m - 1)), obj)
    q.h(obj)
    q.x(range(m))
    q.compose(a, inplace=True)
    return q


def mlae(a: QuantumCircuit, schedule: list[int], shots: int, seed: int):
    sampler = StatevectorSampler(seed=seed)
    q = grover_operator(a)
    m = a.num_qubits
    hits, queries = [], 0
    for k in schedule:
        qc = QuantumCircuit(m, 1)
        qc.compose(a, inplace=True)
        for _ in range(k):
            qc.compose(q, inplace=True)
        qc.measure(m - 1, 0)
        counts = sampler.run([qc], shots=shots).result()[0].data.c.get_counts()
        hits.append(counts.get("1", 0))
        queries += shots * (2 * k + 1)  # each Q contains two calls to A

    thetas = np.linspace(1e-6, math.pi / 2 - 1e-6, 200_000)
    loglik = np.zeros_like(thetas)
    for k, h in zip(schedule, hits):
        p1 = np.clip(np.sin((2 * k + 1) * thetas) ** 2, 1e-12, 1 - 1e-12)
        loglik += h * np.log(p1) + (shots - h) * np.log(1 - p1)
    theta = thetas[np.argmax(loglik)]
    return math.sin(theta) ** 2, queries, hits


def main() -> None:
    x, p, high = price_grid(N_QUBITS)
    scale = high - K
    f = np.maximum(x - K, 0.0) / scale  # normalised payoff in [0, 1]
    disc = math.exp(-R * T)

    exact_a = float(p @ f)
    a_op = build_a_operator(p, f)
    est_a, queries, _ = mlae(a_op, SCHEDULE, SHOTS, SEED)

    bs = black_scholes_call(S0, K, R, SIGMA, T)
    grid_price = disc * exact_a * scale
    qae_price = disc * est_a * scale

    # Classical Monte Carlo with the same number of samples as oracle queries.
    rng = np.random.default_rng(SEED)
    mc_errors = []
    for _ in range(200):
        idx = rng.choice(len(p), size=queries, p=p)
        mc_errors.append(abs(disc * f[idx].mean() * scale - grid_price))

    print(f"European call  S0={S0} K={K} r={R} sigma={SIGMA} T={T}")
    print(f"Grid: {2**N_QUBITS} points, {a_op.num_qubits} qubits, Grover powers {SCHEDULE}")
    print("-" * 58)
    print(f"Black-Scholes (analytic)        : {bs:8.4f}")
    print(f"Exact on {2**N_QUBITS}-point grid (target) : {grid_price:8.4f}")
    print(f"Quantum MLAE estimate           : {qae_price:8.4f}   |err| = {abs(qae_price - grid_price):.4f}")
    print(f"Classical MC, same {queries} samples: mean |err| = {np.mean(mc_errors):.4f}")
    print("-" * 58)
    print("QAE error shrinks ~1/N in oracle calls vs ~1/sqrt(N) for Monte Carlo.")


if __name__ == "__main__":
    main()
