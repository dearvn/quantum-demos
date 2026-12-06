"""Portfolio selection with constrained QAOA (PennyLane).

Pick exactly BUDGET of N assets to minimise   q * risk - expected return
  cost(x) = q * x^T Sigma x  -  mu^T x,   x_i in {0, 1},  sum x = BUDGET
The QUBO is mapped to an Ising Hamiltonian (x_i = (1 - Z_i) / 2). Instead of a
penalty term, the circuit starts in a valid portfolio and uses the XY mixer,
which swaps assets in and out and so never leaves the "exactly BUDGET assets"
subspace (Hadfield et al., Quantum Alternating Operator Ansatz, 2019).
The result is checked against brute force.

The numbers below are illustrative annualised estimates, not investment advice.

Run:  python qaoa_portfolio.py
"""

from __future__ import annotations

import itertools

import networkx as nx

import pennylane as qml
from pennylane import numpy as pnp
import numpy as np

TICKERS = ["SPY", "QQQ", "GLD", "TLT", "XLE", "IWM"]
MU = np.array([0.09, 0.12, 0.06, 0.04, 0.08, 0.10])  # expected annual return
VOL = np.array([0.16, 0.22, 0.14, 0.12, 0.28, 0.24])
CORR = np.array([
    [1.00, 0.92, 0.05, -0.30, 0.60, 0.88],
    [0.92, 1.00, 0.02, -0.25, 0.45, 0.80],
    [0.05, 0.02, 1.00, 0.30, 0.20, 0.05],
    [-0.30, -0.25, 0.30, 1.00, -0.20, -0.25],
    [0.60, 0.45, 0.20, -0.20, 1.00, 0.62],
    [0.88, 0.80, 0.05, -0.25, 0.62, 1.00],
])
SIGMA = np.outer(VOL, VOL) * CORR
RISK_AVERSION = 4.0
BUDGET = 3
LAYERS = 8
STEPS = 200


def qubo() -> tuple[np.ndarray, np.ndarray]:
    """Return (Q, c) with cost(x) = x^T Q x + c^T x."""
    return RISK_AVERSION * SIGMA, -MU


def cost(x: np.ndarray) -> float:
    q, c = qubo()
    return float(x @ q @ x + c @ x)


def feasible() -> list[np.ndarray]:
    return [np.array(x) for x in itertools.product([0, 1], repeat=len(MU)) if sum(x) == BUDGET]


def ising_hamiltonian(scale: float = 1.0) -> qml.Hamiltonian:
    """Map x_i = (1 - Z_i)/2 into Pauli-Z terms (constant offset dropped)."""
    q, c = qubo()
    q, c = q * scale, c * scale
    n = len(c)
    h = np.zeros(n)
    coeffs, ops = [], []
    for i in range(n):
        # Diagonal: Q_ii x_i^2 = Q_ii x_i  ->  linear term
        h[i] += -(q[i, i] + c[i]) / 2
        for j in range(i + 1, n):
            w = q[i, j] + q[j, i]  # x_i x_j = (1 - Z_i - Z_j + Z_i Z_j)/4
            h[i] -= w / 4
            h[j] -= w / 4
            coeffs.append(w / 4)
            ops.append(qml.PauliZ(i) @ qml.PauliZ(j))
    for i in range(n):
        coeffs.append(h[i])
        ops.append(qml.PauliZ(i))
    return qml.Hamiltonian(coeffs, ops)


def bits(idx: int, n: int) -> np.ndarray:
    return np.array([int(b) for b in format(idx, f"0{n}b")])  # wire 0 = MSB


def index(x: np.ndarray) -> int:
    return int("".join(map(str, x)), 2)


def solve(record_every: int = 0, log=print) -> dict:
    """Train QAOA. Returns final probabilities and, if record_every > 0, snapshots."""
    n = len(TICKERS)
    costs = [cost(x) for x in feasible()]
    h_cost = ising_hamiltonian(scale=1.0 / (max(costs) - min(costs)))  # energy spread = 1
    h_mix = qml.qaoa.xy_mixer(nx.complete_graph(n))
    dev = qml.device("lightning.qubit", wires=n)

    def circuit(params):
        for w in range(BUDGET):  # start from a valid portfolio |11..100..0>
            qml.PauliX(w)
        for gamma, beta in params:
            qml.qaoa.cost_layer(gamma, h_cost)
            qml.qaoa.mixer_layer(beta, h_mix)

    @qml.qnode(dev, diff_method="adjoint")
    def energy(params):
        circuit(params)
        return qml.expval(h_cost)

    @qml.qnode(dev)
    def probabilities(params):
        circuit(params)
        return qml.probs(wires=range(n))

    # Linear-ramp start (gamma grows, beta shrinks), like a discretised adiabatic path.
    ramp = np.stack([np.linspace(0.5, 8.0, LAYERS), np.linspace(1.5, 0.1, LAYERS)], axis=1)
    params = pnp.array(ramp, requires_grad=True)
    opt = qml.AdamOptimizer(stepsize=0.1)
    history = []
    for step in range(STEPS + 1):
        if record_every and step % record_every == 0:
            history.append({"step": step, "energy": float(energy(params)),
                            "probs": np.array(probabilities(params)).tolist()})
        if step == STEPS:
            break
        params, e = opt.step_and_cost(energy, params)
        if step % 50 == 0:
            log(f"step {step:3d}  <H> = {e:+.4f}")
    return {"probs": np.array(probabilities(params)), "history": history}


def main() -> None:
    n = len(TICKERS)
    probs = solve()["probs"]
    ranked = np.argsort(probs)[::-1]

    def describe(x: np.ndarray) -> str:
        names = [t for t, b in zip(TICKERS, x) if b]
        ret, risk = MU @ x / max(x.sum(), 1), np.sqrt(x @ SIGMA @ x) / max(x.sum(), 1)
        return f"{'+'.join(names):<14} ret={ret:5.1%} vol={risk:5.1%} cost={cost(x):+.4f}"

    print("\nQAOA top portfolios:")
    for idx in ranked[:3]:
        print(f"  p={probs[idx]:5.1%}  {describe(bits(idx, n))}")

    valid = sum(probs[index(x)] for x in feasible())
    print(f"Probability mass on valid {BUDGET}-asset portfolios: {valid:.1%}")
    brute = min(feasible(), key=cost)
    print(f"\nBrute-force optimum: {describe(brute)}")
    match = np.array_equal(bits(ranked[0], n), brute)
    p_opt = probs[index(brute)]
    uniform = 1 / len(feasible())
    print(f"P(optimum) = {p_opt:.1%} vs {uniform:.1%} for random guessing ({p_opt / uniform:.1f}x)")
    print("QAOA found the optimum" if match else "QAOA top answer differs from optimum (raise LAYERS)")


if __name__ == "__main__":
    main()
