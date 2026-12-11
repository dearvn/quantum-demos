"""Cheapest options hedge with D-Wave's Ocean SDK, checked against an exact MILP.

A short index-options book (SPY or SPX) carries too much delta and too much
negative gamma. Pick which contracts to BUY (integer lots, at most MAX_LEGS
different contracts) so that, for the lowest premium:

    |book delta + hedge delta| <= DELTA_BAND     (share-equivalents)
     book gamma + hedge gamma  >= -GAMMA_FLOOR   (change in delta per 1% move)

Both are in units that do not depend on the price level, so the same limits
work for SPY (~$720) and SPX (~7,200).

This is a constrained quadratic model (CQM), the problem class D-Wave's hybrid
solver takes natively. Locally it is turned into a QUBO (penalties + slack bits)
and sampled with simulated annealing, the classical stand-in for the annealer.
With a Leap token, `--solver hybrid` sends the same CQM to D-Wave's
LeapHybridCQMSampler (needs `pip install dwave-system`).

The answer is checked against the exact optimum from scipy's MILP solver.

Data: by default a MODEL chain (Black-Scholes with a skew, not market data).
`--chain file.json` reads a real chain with bid/ask and Greeks, either
  {"rows": [{"strike", "call": {ask, delta, gamma}, "put": {...}}]}   (tradingview_ws)
or a list of {strike_price, ask_call, delta_call, gamma_call, ask_put, ...}.

Run:  python hedge_optimizer.py
      python hedge_optimizer.py --chain spy.json --spot 724.36 [--solver hybrid]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import time
from dataclasses import dataclass

import dimod
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

MULT = 100            # shares per contract (SPY and SPX)
MAX_LOTS = 7          # per contract
MAX_LEGS = 3          # different contracts in the hedge
DELTA_BAND = 150.0    # share-equivalents
GAMMA_FLOOR = 250.0   # share-delta lost per 1% move, at most
WINDOW_PCT = 2.2      # candidate strikes within +-2.2% of spot ...
GRID_PCT = 0.37       # ... one every 0.37% (25 SPX points, ~2.7 SPY dollars)
POLISH_TOP = 5      # cheapest distinct feasible annealing samples to polish


@dataclass
class Contract:
    name: str       # e.g. "6750P"
    ask: float      # premium per option, in underlying points
    delta: float    # per option
    gamma: float    # per option, per 1% move of the underlying (= gamma * spot / 100)


# ---------- data ----------

def _ncdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _npdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def model_chain(spot: float = 6800.0, days: float = 7.0, step: int = 25) -> list[dict]:
    """Black-Scholes chain with a downside skew. Illustrative, not market data."""
    t, r = days / 365.0, 0.04
    rows = []
    for k in np.arange(round(spot / step) * step - 400, spot + 400 + 1, step):
        iv = 0.15 + 0.35 * max(0.0, (spot - k) / spot) - 0.10 * max(0.0, (k - spot) / spot)
        d1 = (math.log(spot / k) + (r + iv * iv / 2) * t) / (iv * math.sqrt(t))
        d2 = d1 - iv * math.sqrt(t)
        call = spot * _ncdf(d1) - k * math.exp(-r * t) * _ncdf(d2)
        put = call - spot + k * math.exp(-r * t)
        gamma = _npdf(d1) / (spot * iv * math.sqrt(t))
        half = lambda p: max(0.05, 0.02 * p)  # noqa: E731  half-spread
        rows.append({
            "strike_price": float(k),
            "ask_call": round(call + half(call), 2), "delta_call": _ncdf(d1), "gamma_call": gamma,
            "ask_put": round(put + half(put), 2), "delta_put": _ncdf(d1) - 1.0, "gamma_put": gamma,
        })
    return rows


def load_chain(path: str) -> list[dict]:
    """Flat rows {strike_price, ask_call, delta_call, gamma_call, ask_put, ...}."""
    with open(path) as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = next((data[k] for k in ("rows", "data", "options", "chain")
                     if isinstance(data.get(k), list)), None)
        if data is None:
            raise SystemExit(f"{path}: no list of rows under rows/data/options/chain")
    rows = []
    for r in data:
        if "call" in r or "put" in r:  # tradingview_ws shape
            flat = {"strike_price": r["strike"]}
            for side in ("call", "put"):
                for k, v in (r.get(side) or {}).items():
                    flat[f"{k}_{side}"] = v
            rows.append(flat)
        else:
            rows.append(r)
    return rows


def contracts_from(rows: list[dict], spot: float) -> dict[str, Contract]:
    """Contracts on a grid every GRID_PCT within WINDOW_PCT of spot (nearest listed
    strike to each grid point), with gamma converted to per-1%-move."""
    quotes: dict[float, dict] = {}
    for row in rows:
        k = float(row.get("strike_price", row.get("strike", 0)) or 0)
        if k > 0:
            quotes[k] = row
    strikes = sorted(quotes)
    n = int(WINDOW_PCT / GRID_PCT)
    grid = sorted({min(strikes, key=lambda k: abs(k - spot * (1 + i * GRID_PCT / 100)))
                   for i in range(-n, n + 1)})
    out: dict[str, Contract] = {}
    for k in grid:
        row = quotes[k]
        for side, tag in (("call", "C"), ("put", "P")):
            ask = float(row.get(f"ask_{side}") or 0)
            delta = float(row.get(f"delta_{side}") or 0)
            gamma = float(row.get(f"gamma_{side}") or 0)
            if ask > 0 and gamma > 0 and delta != 0:
                out[f"{k:g}{tag}"] = Contract(f"{k:g}{tag}", ask, delta, gamma * spot / 100)
    return out


def full_chain(rows: list[dict], spot: float) -> dict[str, Contract]:
    """Every listed contract (to place the book on), gamma per 1% move."""
    out = {}
    for row in rows:
        k = float(row.get("strike_price", row.get("strike", 0)) or 0)
        for side, tag in (("call", "C"), ("put", "P")):
            ask, delta, gamma = (float(row.get(f"{f}_{side}") or 0) for f in ("ask", "delta", "gamma"))
            if k > 0 and ask > 0 and gamma > 0 and delta != 0:
                out[f"{k:g}{tag}"] = Contract(f"{k:g}{tag}", ask, delta, gamma * spot / 100)
    return out


# ---------- problem ----------

@dataclass
class Problem:
    book: dict[str, int]          # contract -> lots (negative = short)
    cands: list[Contract]
    book_delta: float             # share-equivalents
    book_gamma: float             # share-delta per 1% move
    cost_unit: float              # premium scale for the QUBO


def build_problem(rows: list[dict], spot: float) -> Problem:
    every = full_chain(rows, spot)

    def nearest(pct: float, tag: str) -> str:
        ks = [c for c in every if c.endswith(tag)]
        return min(ks, key=lambda c: abs(float(c[:-1]) - spot * (1 + pct / 100)))

    # A short strangle that the market has run into: short puts now near the money.
    book = {nearest(-GRID_PCT, "P"): -20, nearest(WINDOW_PCT, "C"): -8}
    bd = sum(n * every[c].delta * MULT for c, n in book.items())
    bg = sum(n * every[c].gamma * MULT for c, n in book.items())
    grid = contracts_from(rows, spot)
    cands = [c for name, c in sorted(grid.items(), key=lambda kv: (kv[0][-1], float(kv[0][:-1])))
             if name not in book]
    return Problem(book, cands, bd, bg, cost_unit=1.5 * spot)


# Scales that bring every term to order 1 before the CQM becomes a QUBO: premium
# in units of 1.5 x spot (~$10k for SPX), delta and gamma in units of 50 shares.
# Without them the penalties are lost next to premiums of thousands of dollars.
DELTA_UNIT = GAMMA_UNIT = 50.0


def build_cqm(p: Problem) -> dimod.ConstrainedQuadraticModel:
    cqm = dimod.ConstrainedQuadraticModel()
    x = [dimod.Integer(c.name, upper_bound=MAX_LOTS) for c in p.cands]
    y = [dimod.Binary(f"use_{c.name}") for c in p.cands]

    cqm.set_objective(dimod.quicksum(c.ask * MULT / p.cost_unit * xi for c, xi in zip(p.cands, x)))
    net_delta = dimod.quicksum(c.delta * MULT / DELTA_UNIT * xi for c, xi in zip(p.cands, x))
    net_gamma = dimod.quicksum(c.gamma * MULT / GAMMA_UNIT * xi for c, xi in zip(p.cands, x))
    cqm.add_constraint(net_delta <= (DELTA_BAND - p.book_delta) / DELTA_UNIT, label="delta_max")
    cqm.add_constraint(net_delta >= (-DELTA_BAND - p.book_delta) / DELTA_UNIT, label="delta_min")
    cqm.add_constraint(net_gamma >= (-GAMMA_FLOOR - p.book_gamma) / GAMMA_UNIT, label="gamma_floor")
    for c, xi, yi in zip(p.cands, x, y):
        cqm.add_constraint(xi - MAX_LOTS * yi <= 0, label=f"link_{c.name}")
    cqm.add_constraint(dimod.quicksum(y) <= MAX_LEGS, label="max_legs")
    return cqm


# ---------- solvers ----------

def solve_milp(p: Problem) -> np.ndarray:
    """Exact optimum. Variables: lots x_i (integer), use y_i (binary)."""
    n = len(p.cands)
    ask = np.array([c.ask * MULT for c in p.cands])
    dlt = np.array([c.delta * MULT for c in p.cands])
    gam = np.array([c.gamma * MULT for c in p.cands])
    z = np.zeros(n)
    cons = [
        LinearConstraint(np.r_[dlt, z], -DELTA_BAND - p.book_delta, DELTA_BAND - p.book_delta),
        LinearConstraint(np.r_[gam, z], -GAMMA_FLOOR - p.book_gamma, np.inf),
        LinearConstraint(np.hstack([np.eye(n), -MAX_LOTS * np.eye(n)]), -np.inf, 0),
        LinearConstraint(np.r_[z, np.ones(n)], 0, MAX_LEGS),
    ]
    res = milp(np.r_[ask, z], constraints=cons, integrality=np.ones(2 * n),
               bounds=Bounds(0, np.r_[np.full(n, MAX_LOTS), np.ones(n)]))
    if not res.success:
        raise SystemExit(f"MILP: {res.message}")
    return np.round(res.x[:n]).astype(int)


def solve_annealing(p: Problem, cqm: dimod.ConstrainedQuadraticModel, reads: int, seed: int):
    """CQM -> QUBO (penalty weight 1 on the scaled model), sampled by simulated annealing.

    Returns (best raw annealing hedge, best after local polish, stats)."""
    from dwave.samplers import SimulatedAnnealingSampler

    bqm, invert = dimod.cqm_to_bqm(cqm, lagrange_multiplier=1.0)
    t0 = time.perf_counter()
    ss = SimulatedAnnealingSampler().sample(bqm, num_reads=reads, num_sweeps=4000, seed=seed)
    t_anneal = time.perf_counter() - t0
    feasible = []
    for rec in ss.data(["sample"]):
        s = invert(rec.sample)
        lots = np.array([int(round(s[c.name])) for c in p.cands])
        if is_feasible(p, lots):
            feasible.append(lots)
    if not feasible:
        return None, None, {"qubo_vars": bqm.num_variables, "feasible": 0, "reads": reads}
    raw = min(feasible, key=lambda l: cost(p, l))
    t0 = time.perf_counter()
    seeds = sorted({tuple(l) for l in feasible}, key=lambda l: cost(p, np.array(l)))[:POLISH_TOP]
    polished = min((polish(p, np.array(l)) for l in seeds), key=lambda l: cost(p, l))
    stats = {"qubo_vars": bqm.num_variables, "feasible": len(feasible), "reads": reads,
             "anneal_ms": t_anneal * 1e3, "polish_ms": (time.perf_counter() - t0) * 1e3}
    return raw, polished, stats


def polish(p: Problem, lots: np.ndarray) -> np.ndarray:
    """Classical local search from an annealing sample, the classical half of a
    hybrid solver. Moves: change one contract by up to 2 lots, or swap a leg
    (close contract i, open j with 1..MAX_LOTS lots); either may be paired with
    a +-1/2 lot change on one more contract. Take the cheapest feasible move,
    repeat until none helps. All moves are scored at once with numpy."""
    n = len(lots)
    ask, dlt, gam = (np.array([getattr(c, f) * MULT for c in p.cands]) for f in ("ask", "delta", "gamma"))
    eye = np.eye(n, dtype=int)
    tweaks = np.vstack([np.zeros((1, n), int)] + [d * eye for d in (-2, -1, 1, 2)])

    lots = lots.copy()
    while True:
        base = [lots + tweaks[1:]]
        for i in np.flatnonzero(lots):
            for j in np.flatnonzero(lots == 0):
                m = np.repeat(lots[None, :], MAX_LOTS, axis=0)
                m[:, i], m[:, j] = 0, np.arange(1, MAX_LOTS + 1)
                base.append(m)
        cand = (np.vstack(base)[:, None, :] + tweaks[None, :, :]).reshape(-1, n)
        net_d = p.book_delta + cand @ dlt
        net_g = p.book_gamma + cand @ gam
        ok = ((cand >= 0).all(1) & (cand <= MAX_LOTS).all(1) & ((cand > 0).sum(1) <= MAX_LEGS)
              & (np.abs(net_d) <= DELTA_BAND + 1e-6) & (net_g >= -GAMMA_FLOOR - 1e-6))
        if not ok.any():
            return lots
        costs = np.where(ok, cand @ ask, np.inf)
        k = int(np.argmin(costs))
        if costs[k] >= cost(p, lots) - 1e-9:
            return lots
        lots = cand[k]


def solve_hybrid(p: Problem, cqm: dimod.ConstrainedQuadraticModel):
    from dwave.system import LeapHybridCQMSampler  # needs dwave-system + DWAVE_API_TOKEN

    ss = LeapHybridCQMSampler().sample_cqm(cqm, label="qubits-and-bonds hedge")
    ss = ss.filter(lambda d: d.is_feasible)
    if not len(ss):
        return None
    s = ss.first.sample
    return np.array([int(round(s[c.name])) for c in p.cands])


# ---------- report ----------

def cost(p: Problem, lots: np.ndarray) -> float:
    return float(sum(c.ask * MULT * n for c, n in zip(p.cands, lots)))


def is_feasible(p: Problem, lots: np.ndarray) -> bool:
    if lots.min() < 0 or lots.max() > MAX_LOTS or (lots > 0).sum() > MAX_LEGS:
        return False
    d, g = greeks(p, lots)
    return abs(d) <= DELTA_BAND + 1e-6 and g >= -GAMMA_FLOOR - 1e-6


def greeks(p: Problem, lots: np.ndarray) -> tuple[float, float]:
    d = p.book_delta + sum(c.delta * MULT * n for c, n in zip(p.cands, lots))
    g = p.book_gamma + sum(c.gamma * MULT * n for c, n in zip(p.cands, lots))
    return d, g


def describe(p: Problem, lots: np.ndarray) -> str:
    legs = [f"+{n} {c.name}" for c, n in zip(p.cands, lots) if n]
    d, g = greeks(p, lots)
    return f"{', '.join(legs):<28} cost ${cost(p, lots):>8,.0f}   delta {d:+6.1f}   gamma {g:+7.1f}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--chain", help="JSON chain with bid/ask and Greeks (see module doc)")
    ap.add_argument("--spot", type=float, help="underlying price (required with --chain)")
    ap.add_argument("--symbol", help="label for the underlying (default: from the file, or SPX)")
    ap.add_argument("--solver", choices=["local", "hybrid"], default="local")
    ap.add_argument("--reads", type=int, default=200)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--json", help="write the result here (for the video)")
    a = ap.parse_args()

    if a.chain:
        if a.spot is None:
            ap.error("--spot is required with --chain")
        rows, spot = load_chain(a.chain), a.spot
        with open(a.chain) as f:
            meta = json.load(f)
        meta = meta if isinstance(meta, dict) else {}
        symbol = a.symbol or str(meta.get("underlying", "")).split(":")[-1] or "?"
        source = f"market chain {os.path.basename(a.chain)}"
        if meta.get("fetched_utc"):
            source += f", fetched {meta['fetched_utc']} UTC"
    else:
        spot, symbol = 6800.0, a.symbol or "SPX"
        rows, source = model_chain(spot), "MODEL chain (Black-Scholes, illustrative)"

    p = build_problem(rows, spot)
    print(f"{symbol} {spot:,.2f}  ·  {source}")
    print("Book to hedge: " + ", ".join(f"{n:+d} {c}" for c, n in p.book.items()))
    print(f"  delta {p.book_delta:+.1f} shares  ·  gamma {p.book_gamma:+.1f} shares per 1% move")
    print(f"Target: |delta| <= {DELTA_BAND:g}, gamma >= {-GAMMA_FLOOR:g}, "
          f"at most {MAX_LEGS} legs, <= {MAX_LOTS} lots each, buy-only")
    print(f"Candidates: {len(p.cands)} contracts within ±{WINDOW_PCT:g}% of spot  "
          f"→ {(MAX_LOTS + 1) ** len(p.cands):.1e} possible hedges\n")

    cqm = build_cqm(p)

    t0 = time.perf_counter()
    exact = solve_milp(p)
    t_milp = time.perf_counter() - t0
    print(f"Classical MILP (exact)   {describe(p, exact)}   {t_milp * 1e3:6.0f} ms")

    stats: dict = {}
    t0 = time.perf_counter()
    if a.solver == "hybrid":
        raw, label = solve_hybrid(p, cqm), "D-Wave Leap hybrid CQM"
        found = raw
    else:
        raw, found, stats = solve_annealing(p, cqm, a.reads, a.seed)
        label = "Annealing (local SA)"
    t_q = time.perf_counter() - t0
    if found is None:
        print(f"{label:<24} no feasible hedge found (raise --reads)")
        return
    if stats:
        print(f"Annealing, raw sample    {describe(p, raw)}   {stats['anneal_ms']:6.0f} ms")
        print(f"Annealing + polish       {describe(p, found)}   {stats['polish_ms']:6.0f} ms")
        print(f"    {stats['qubo_vars']} QUBO variables · {stats['feasible']}/{stats['reads']} "
              f"annealing samples feasible")
    else:
        print(f"{label:<24} {describe(p, found)}   {t_q * 1e3:6.0f} ms")

    gap = cost(p, found) / cost(p, exact) - 1
    print("\nThe hedge matches the exact optimum." if abs(gap) < 1e-9
          else f"\nThe hedge costs {gap:+.1%} more than the exact optimum.")

    if a.json:
        with open(a.json, "w") as f:
            json.dump({
                "symbol": symbol, "spot": spot, "source": source, "book": p.book,
                "book_delta": p.book_delta, "book_gamma": p.book_gamma,
                "constraints": {"delta_band": DELTA_BAND, "gamma_floor": -GAMMA_FLOOR,
                                "max_legs": MAX_LEGS, "max_lots": MAX_LOTS},
                "candidates": [c.__dict__ for c in p.cands],
                "milp": {"lots": exact.tolist(), "cost": cost(p, exact), "ms": t_milp * 1e3,
                         "greeks": greeks(p, exact)},
                "annealing": {"solver": label, "raw_lots": raw.tolist(), "raw_cost": cost(p, raw),
                              "lots": found.tolist(), "cost": cost(p, found),
                              "greeks": greeks(p, found), **stats},
            }, f, indent=2)
        print(f"Wrote {a.json}")


if __name__ == "__main__":
    main()
