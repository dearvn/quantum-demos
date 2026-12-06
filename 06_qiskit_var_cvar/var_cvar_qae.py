"""Value at Risk and Expected Shortfall with Quantum Amplitude Estimation (Qiskit).

Follows Woerner & Egger, "Quantum risk analysis" (npj Quantum Information, 2019).

Pipeline
  1. Discretise a fat-tailed 10-day loss distribution of a $10M portfolio onto
     2^n grid points (a calm regime mixed with a stress regime).
  2. CDF oracle: P(objective=1) = P(L <= l_j). A bisection search over j, with one
     amplitude estimation per step, finds the 99% VaR (the Basel market-risk number).
  3. Expected Shortfall (CVaR) at 97.5% (the FRTB number):
     ES = VaR + E[(L - VaR)+] / P(L >= VaR), from two amplitude estimations.
  4. Compare with the exact grid values and with classical Monte Carlo given the
     same total number of samples as the quantum run used oracle queries.

Run:  python var_cvar_qae.py              (one run, ~15 s)
      python var_cvar_qae.py --trials 20  (average errors over 20 seeds)
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "01_qiskit_option_pricing"))
from option_pricing_qae import build_a_operator, mlae  # noqa: E402  (shared QAE code)

# ---- Portfolio and model ------------------------------------------------
VALUE = 10_000_000  # portfolio value, USD
# 10-day returns: 90% calm regime, 10% stress regime (gives the left tail its fat).
REGIMES = [(0.90, 0.004, 0.025), (0.10, -0.030, 0.070)]  # (weight, mean, sd)
N_QUBITS = 6  # 64 loss grid points
ALPHA_VAR, ALPHA_ES = 0.99, 0.975
SCHEDULE = [0, 1, 2, 4, 8, 16]
SHOTS = 200
SEED = 11


def loss_cdf(loss: float) -> float:
    """P(L <= loss) where L = -VALUE * return."""
    return 1.0 - sum(w * norm.cdf(-loss / VALUE, mu, sd) for w, mu, sd in REGIMES)


def loss_grid(n: int):
    """Loss grid from the 0.01% to the 99.99% quantile; p_i is the mass of each bin."""
    lo = brentq(lambda x: loss_cdf(x) - 1e-4, -VALUE, VALUE)
    hi = brentq(lambda x: loss_cdf(x) - (1 - 1e-4), -VALUE, VALUE)
    x = np.linspace(lo, hi, 2**n)
    step = x[1] - x[0]
    edges = np.concatenate([[-np.inf], x[:-1] + step / 2, [np.inf]])
    cdf = np.array([0.0] + [loss_cdf(e) for e in edges[1:-1]] + [1.0])
    return x, np.diff(cdf)


def exact_var(p: np.ndarray, alpha: float) -> int:
    """Index of the smallest grid loss with P(L <= l) >= alpha."""
    return int(np.searchsorted(np.cumsum(p), alpha - 1e-12))


def exact_es(x: np.ndarray, p: np.ndarray, j: int) -> float:
    return float(p[j:] @ x[j:] / p[j:].sum())


def estimate(p: np.ndarray, f: np.ndarray, seed: int) -> tuple[float, int]:
    a, queries, _ = mlae(build_a_operator(p, f), SCHEDULE, SHOTS, seed)
    return a, queries


def quantum_var(p: np.ndarray, alpha: float, seed: int):
    """Bisection on j; each step estimates the CDF P(L <= l_j) by amplitude estimation."""
    lo, hi, queries, steps = 0, len(p) - 1, 0, []
    while lo < hi:
        mid = (lo + hi) // 2
        f = (np.arange(len(p)) <= mid).astype(float)
        cdf, q = estimate(p, f, seed + len(steps))
        queries += q
        steps.append((mid, cdf))
        if cdf >= alpha:
            hi = mid
        else:
            lo = mid + 1
    return lo, queries, steps


def quantum_es(x: np.ndarray, p: np.ndarray, j: int, seed: int):
    """ES = l_j + E[(L - l_j)+] / P(L >= l_j). Writing it as VaR plus the mean excess
    keeps the ratio term small, so errors in the two estimates are not amplified."""
    tail = (np.arange(len(p)) >= j).astype(float)
    p_tail, q1 = estimate(p, tail, seed)
    span = x[-1] - x[j]
    f = np.maximum(x - x[j], 0.0) / span  # normalised excess loss, in [0, 1]
    a, q2 = estimate(p, f, seed + 1)
    return x[j] + span * a / p_tail, p_tail, q1 + q2


def mc_errors(x, p, budget: int, alpha: float, target: float, kind: str, trials=200):
    """Mean |error| of a Monte Carlo VaR or ES estimate from `budget` samples."""
    rng = np.random.default_rng(SEED)
    errs = []
    for _ in range(trials):
        s = np.sort(x[rng.choice(len(p), size=budget, p=p)])
        var = s[min(int(math.ceil(alpha * budget)) - 1, budget - 1)]
        val = var if kind == "var" else s[s >= var].mean()
        errs.append(abs(val - target))
    return float(np.mean(errs))


def run(x, p, seed: int) -> dict:
    jq, q_var, steps = quantum_var(p, ALPHA_VAR, seed)
    jq_es, q_es_var, _ = quantum_var(p, ALPHA_ES, seed + 100)
    es_q, p_tail, q_es = quantum_es(x, p, jq_es, seed + 200)
    return {"var": x[jq], "es": es_q, "p_tail": p_tail, "j_es": jq_es,
            "q_var": q_var, "q_es": q_es + q_es_var, "steps": steps}


def money(v: float) -> str:
    return f"${v:,.0f}"


def main() -> None:
    trials = int(sys.argv[sys.argv.index("--trials") + 1]) if "--trials" in sys.argv else 1
    x, p = loss_grid(N_QUBITS)
    step = x[1] - x[0]
    j_var, j_es = exact_var(p, ALPHA_VAR), exact_var(p, ALPHA_ES)
    var_exact, es_exact = x[j_var], exact_es(x, p, j_es)
    p_tail_exact = float(p[j_es:].sum())

    runs = [run(x, p, SEED + 1000 * t) for t in range(trials)]
    r0 = runs[0]

    print(f"Portfolio {money(VALUE)}, 10-day horizon, calm/stress regime mixture")
    print(f"Grid: {2**N_QUBITS} loss points ({money(step)} apart), {N_QUBITS + 1} qubits, "
          f"Grover powers {SCHEDULE}")
    print("-" * 74)
    print(f"99% VaR by bisection, {len(r0['steps'])} amplitude estimations:")
    for j, cdf in r0["steps"]:
        print(f"  P(L <= {money(x[j]):>11}) = {cdf:.4f}  {'>=' if cdf >= ALPHA_VAR else '< '} {ALPHA_VAR}")
    print("-" * 74)

    q_var, q_es = r0["q_var"], r0["q_es"]
    mc_var = mc_errors(x, p, q_var, ALPHA_VAR, var_exact, "var")
    mc_es = mc_errors(x, p, q_es, ALPHA_ES, es_exact, "es")
    # One amplitude estimation's budget, and E|MC error| of a tail probability from that
    # many samples (normal approximation): a like-for-like test of QAE itself.
    q_one = SHOTS * sum(2 * k + 1 for k in SCHEDULE)
    mc_tail = math.sqrt(2 / math.pi) * math.sqrt(p_tail_exact * (1 - p_tail_exact) / q_one)
    qv = np.mean([abs(r["var"] - var_exact) for r in runs])
    qe = np.mean([abs(r["es"] - es_exact) for r in runs])
    qt = np.mean([abs(r["p_tail"] - p_tail_exact) for r in runs if r["j_es"] == j_es] or [np.nan])

    label = "this run" if trials == 1 else f"mean of {trials} seeds"
    print(f"{'':26}{'exact (grid)':>14}{'quantum':>14}{'q |err|':>10}{'MC |err|':>10}")
    print(f"{'99% VaR':26}{money(var_exact):>14}{money(r0['var']):>14}{qv:>10,.0f}{mc_var:>10,.0f}")
    print(f"{'97.5% Expected Shortfall':26}{money(es_exact):>14}{money(r0['es']):>14}"
          f"{qe:>10,.0f}{mc_es:>10,.0f}")
    print(f"{'P(L >= 97.5% VaR)':26}{p_tail_exact:>14.5f}{r0['p_tail']:>14.5f}{qt:>10.5f}{mc_tail:>10.5f}")
    print("-" * 74)
    print(f"|err| columns: quantum = {label}; MC = mean over 200 runs with the same number")
    print(f"of samples as oracle queries (VaR {q_var:,}, ES {q_es:,}, tail probability {q_one:,}).")
    print(f"VaR lives on the grid, so it is either exact or off by a whole {money(step)} step.")


if __name__ == "__main__":
    main()
