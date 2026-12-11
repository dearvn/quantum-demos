"""Can a quantum computer spot a fake candle?

A popular trading Short says: in a downtrend, don't buy the hammer (long lower wick)
the moment it prints. Wait for the reaction. If price breaks the wick's low, the
hammer was "fake" and the trend continues.

Part 1 tests that rule on real bars (SPY and BTC, daily and hourly, from tradingview_ws):
  A  buy every downtrend hammer at its close
  B  buy any downtrend bar at its close (is the hammer better than nothing?)
  C  the reaction rule: wait until price breaks the hammer's high or its low,
     then go with the break (long above the high, short below the low)
Every trade is held a fixed 5 bars. No fees, no slippage.

Part 2 asks whether a quantum kernel can tell fake hammers from real ones at the
moment they close, better than classical models. Same 8 features, same
chronological split (first 70% of each market's hammers train, last 30% test):
  - always guess the majority class
  - logistic regression
  - classical SVM (RBF kernel)
  - quantum-kernel SVM: an 8-qubit IQP-style circuit (PennyLane, statevector
    simulator); kernel(x, y) = |<psi(x)|psi(y)>|^2

Data: run fetch_bars.py first (needs ~/www/tradingview_ws). The CSVs stay local.
Run:  python fake_candle.py
"""

from __future__ import annotations

import csv
import glob
import json
import os
import time

import numpy as np
import pennylane as qml
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from sklearn.svm import SVC

HERE = os.path.dirname(os.path.abspath(__file__))
HOLD = 5            # bars each trade is held
WAIT = 5            # bars we wait for the reaction (break of high or low)
LOWER_WICK = 0.60   # hammer: lower wick >= 60% of the bar's range
UPPER_WICK = 0.15   # ... upper wick <= 15% of the range
MIN_SIZE = 0.8      # ... range >= 0.8 x ATR14 (a bar people notice)
TRAIN_FRAC = 0.70
N_QUBITS = 8
SEED = 7

FEATURES = ["lower_wick", "body", "close_pos", "size_atr", "dist_sma_atr",
            "rsi14", "ret5_atr", "vol_ratio"]


# ----------------------------------------------------------------- data
def load(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    cols = {k: np.array([float(r[k]) for r in rows]) for k in ("open", "high", "low", "close", "volume")}
    cols["time"] = [r["datetime"][:16].replace("T", " ") for r in rows]
    return cols


def sma(x, n):
    out = np.full_like(x, np.nan)
    c = np.cumsum(np.insert(x, 0, 0.0))
    out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def atr(h, l, c, n=14):
    prev = np.roll(c, 1)
    prev[0] = c[0]
    tr = np.maximum(h - l, np.maximum(abs(h - prev), abs(l - prev)))
    return sma(tr, n)


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up, dn = np.clip(d, 0, None), np.clip(-d, 0, None)
    a = 1.0 / n
    ru, rd = np.zeros_like(c), np.zeros_like(c)
    for i in range(1, len(c)):
        ru[i] = ru[i - 1] + a * (up[i] - ru[i - 1])
        rd[i] = rd[i - 1] + a * (dn[i] - rd[i - 1])
    return 100 - 100 / (1 + ru / np.maximum(rd, 1e-12))


# ----------------------------------------------------------------- part 1
def scan(d):
    o, h, l, c, v = d["open"], d["high"], d["low"], d["close"], d["volume"]
    n = len(c)
    a, s20, r14, v20 = atr(h, l, c), sma(c, 20), rsi(c), sma(v, 20)
    hammers, downtrend_bars = [], []
    for i in range(25, n - WAIT - HOLD - 1):
        down = c[i - 1] < s20[i - 1] and c[i - 1] < c[i - 6]
        if not down:
            continue
        downtrend_bars.append(i)
        rng = h[i] - l[i]
        if rng <= 0:
            continue
        lw = (min(o[i], c[i]) - l[i]) / rng
        uw = (h[i] - max(o[i], c[i])) / rng
        if lw < LOWER_WICK or uw > UPPER_WICK or rng < MIN_SIZE * a[i - 1]:
            continue

        # the reaction: which side of the hammer breaks first?
        side, j_break = None, None
        for j in range(i + 1, i + 1 + WAIT):
            br_low, br_high = l[j] < l[i], h[j] > h[i]
            if br_low and br_high:
                side = "both"      # same bar: order unknown, skip it
                break
            if br_low or br_high:
                side, j_break = ("fake" if br_low else "real"), j
                break

        trade_c = None
        if side == "fake":   # short at the hammer's low, hold HOLD bars
            trade_c = (l[i] - c[j_break + HOLD - 1]) / l[i]
        elif side == "real":  # long at the hammer's high
            trade_c = (c[j_break + HOLD - 1] - h[i]) / h[i]

        hammers.append({
            "i": i, "time": d["time"][i], "side": side, "atr_pct": a[i - 1] / c[i],
            "ret_a": (c[i + HOLD] - c[i]) / c[i],
            "ret_c": trade_c,
            "x": [lw, abs(c[i] - o[i]) / rng, (c[i] - l[i]) / rng, rng / a[i - 1],
                  (c[i] - s20[i]) / a[i - 1], r14[i], (c[i] - c[i - 5]) / a[i - 1],
                  v[i] / max(v20[i - 1], 1e-9)],
        })
    ret_b = np.array([(c[i + HOLD] - c[i]) / c[i] for i in downtrend_bars])
    ret_b_atr = np.array([(c[i + HOLD] - c[i]) / a[i - 1] for i in downtrend_bars])
    return hammers, ret_b, ret_b_atr


def mean_ci(r, reps=4000, seed=SEED):
    r = np.asarray(r)
    rng = np.random.default_rng(seed)
    means = r[rng.integers(0, len(r), (reps, len(r)))].mean(axis=1)
    return float(r.mean()), *np.percentile(means, [2.5, 97.5])


def stats(r):
    r = np.asarray([x for x in r if x is not None])
    if len(r) == 0:
        return {"n": 0}
    return {"n": int(len(r)), "avg_%": round(100 * r.mean(), 3), "win_%": round(100 * (r > 0).mean(), 1)}


# ----------------------------------------------------------------- part 2
def iqp_state(dev_wires):
    dev = qml.device("default.qubit", wires=dev_wires)

    @qml.qnode(dev)
    def circuit(x):
        for _ in range(2):  # two IQP layers: H, Z(x_i), ZZ(x_i * x_j) on a ring
            for w in range(dev_wires):
                qml.Hadamard(w)
                qml.RZ(x[w], wires=w)
            for w in range(dev_wires):
                nxt = (w + 1) % dev_wires
                qml.IsingZZ(x[w] * x[nxt], wires=[w, nxt])
        return qml.state()
    return circuit


def quantum_kernel(Xa, Xb, states_cache):
    Sa = np.array([states_cache(x) for x in Xa])
    Sb = Sa if Xb is Xa else np.array([states_cache(x) for x in Xb])
    return np.abs(Sa.conj() @ Sb.T) ** 2


def evaluate(name, y_true, score, pred):
    acc = (pred == y_true).mean()
    auc = roc_auc_score(y_true, score) if len(set(y_true)) > 1 else float("nan")
    return {"model": name, "accuracy_%": round(100 * acc, 1), "auc": round(float(auc), 3)}


def bootstrap_acc(y, pred, reps=2000, seed=SEED):
    rng = np.random.default_rng(seed)
    n = len(y)
    accs = [(pred[idx] == y[idx]).mean() for idx in (rng.integers(0, n, n) for _ in range(reps))]
    return np.percentile(accs, [2.5, 97.5]) * 100


def main():
    files = sorted(glob.glob(os.path.join(HERE, "data", "*.csv")))
    if not files:
        print("demo 8 needs real bars: run 08_fake_candle_qml/fetch_bars.py first (uses ~/www/tradingview_ws)")
        return

    print("=" * 78)
    print("PART 1  the 'wait for the reaction' rule on real bars "
          f"(hold {HOLD} bars, no fees)")
    print("=" * 78)
    train, test, report = [], [], {"part1": {}, "pooled": {}, "part2": {}}
    pool = {"A_buy_hammer": [], "B_buy_any_downtrend_bar": [], "C_reaction_rule": [],
            "C_short_fakes": [], "C_long_reals": []}
    pool_sides = []
    for path in files:
        name = os.path.basename(path)[:-4]
        d = load(path)
        hammers, ret_b, ret_b_atr = scan(d)
        sides = [h["side"] for h in hammers]
        resolved = [h for h in hammers if h["side"] in ("fake", "real")]
        n_fake = sides.count("fake")
        row = {
            "bars": len(d["close"]), "from": d["time"][0], "to": d["time"][-1],
            "hammers": len(hammers), "fake": n_fake, "real": sides.count("real"),
            "both_same_bar": sides.count("both"), "neither": sides.count(None),
            "fake_share_%": round(100 * n_fake / max(len(resolved), 1), 1),
            "A_buy_hammer": stats([h["ret_a"] for h in hammers]),
            "B_buy_any_downtrend_bar": stats(ret_b),
            "C_reaction_rule": stats([h["ret_c"] for h in resolved]),
            "C_short_fakes": stats([h["ret_c"] for h in resolved if h["side"] == "fake"]),
            "C_long_reals": stats([h["ret_c"] for h in resolved if h["side"] == "real"]),
        }
        report["part1"][name] = row
        pool["A_buy_hammer"] += [h["ret_a"] / h["atr_pct"] for h in hammers]
        pool["B_buy_any_downtrend_bar"] += list(ret_b_atr)
        pool["C_reaction_rule"] += [h["ret_c"] / h["atr_pct"] for h in resolved]
        pool["C_short_fakes"] += [h["ret_c"] / h["atr_pct"] for h in resolved if h["side"] == "fake"]
        pool["C_long_reals"] += [h["ret_c"] / h["atr_pct"] for h in resolved if h["side"] == "real"]
        pool_sides += sides
        print(f"\n{name}: {row['bars']} bars {row['from']} -> {row['to']} UTC")
        print(f"  downtrend hammers: {row['hammers']}   fake (low broke first): {row['fake']}"
              f"   real (high broke first): {row['real']}   fake share: {row['fake_share_%']}%")
        for k in ("A_buy_hammer", "B_buy_any_downtrend_bar", "C_reaction_rule",
                  "C_short_fakes", "C_long_reals"):
            s = row[k]
            print(f"  {k:<26} n={s['n']:<5} avg {s.get('avg_%', 0):+7.3f}%   win {s.get('win_%', 0):5.1f}%")

        cut = int(len(resolved) * TRAIN_FRAC)
        for k, h in enumerate(resolved):
            (train if k < cut else test).append((h["x"], 1 if h["side"] == "fake" else 0, name))

    n_f, n_r = pool_sides.count("fake"), pool_sides.count("real")
    print(f"\nALL {len(files)} MARKETS POOLED (returns in ATR units, 95% bootstrap CI)")
    print(f"  hammers {len(pool_sides)}   fake {n_f}   real {n_r}   fake share {100 * n_f / (n_f + n_r):.1f}%")
    for k, r in pool.items():
        m, lo, hi = mean_ci(r)
        win = 100 * (np.asarray(r) > 0).mean()
        report["pooled"][k] = {"n": len(r), "avg_atr": round(m, 3), "ci95": [round(lo, 3), round(hi, 3)],
                               "win_%": round(win, 1)}
        print(f"  {k:<26} n={len(r):<6} avg {m:+.3f} ATR  [{lo:+.3f}, {hi:+.3f}]   win {win:5.1f}%")
    report["pooled"]["fake_share_%"] = round(100 * n_f / (n_f + n_r), 1)

    print("\n" + "=" * 78)
    print("PART 2  can a model call 'fake' at the hammer's close?")
    print("=" * 78)
    Xtr = np.array([t[0] for t in train]); ytr = np.array([t[1] for t in train])
    Xte = np.array([t[0] for t in test]); yte = np.array([t[1] for t in test])
    print(f"train {len(ytr)} hammers ({ytr.mean():.0%} fake)   test {len(yte)} hammers ({yte.mean():.0%} fake)")
    print(f"features: {', '.join(FEATURES)}")

    std = StandardScaler().fit(Xtr)
    Ztr, Zte = std.transform(Xtr), std.transform(Xte)
    results = []

    maj = int(ytr.mean() >= 0.5)
    results.append(evaluate("always guess majority", yte, np.full(len(yte), 0.5), np.full(len(yte), maj)))

    lr = LogisticRegression(max_iter=2000).fit(Ztr, ytr)
    results.append(evaluate("logistic regression", yte, lr.predict_proba(Zte)[:, 1], lr.predict(Zte)))

    svm = SVC(kernel="rbf", C=1.0, gamma="scale").fit(Ztr, ytr)
    results.append(evaluate("classical SVM (RBF)", yte, svm.decision_function(Zte), svm.predict(Zte)))

    # quantum kernel: features scaled to [0, pi], one feature per qubit
    mm = MinMaxScaler((0, np.pi)).fit(Xtr)
    Qtr, Qte = np.clip(mm.transform(Xtr), 0, np.pi), np.clip(mm.transform(Xte), 0, np.pi)
    circ = iqp_state(N_QUBITS)
    t0 = time.time()
    Ktr = quantum_kernel(Qtr, Qtr, lambda x: np.asarray(circ(x)))
    Kte = quantum_kernel(Qte, Qtr, lambda x: np.asarray(circ(x)))
    qsvm = SVC(kernel="precomputed", C=1.0).fit(Ktr, ytr)
    sim_s = time.time() - t0
    results.append(evaluate(f"quantum kernel SVM ({N_QUBITS} qubits)", yte,
                            qsvm.decision_function(Kte), qsvm.predict(Kte)))

    preds = {"logistic regression": lr.predict(Zte), "classical SVM (RBF)": svm.predict(Zte),
             f"quantum kernel SVM ({N_QUBITS} qubits)": qsvm.predict(Kte)}
    print(f"\n{'model':<32}{'accuracy':>10}{'95% CI':>18}{'AUC':>8}")
    for r in results:
        ci = bootstrap_acc(yte, preds[r["model"]]) if r["model"] in preds else None
        r["ci_95_%"] = [round(float(x), 1) for x in ci] if ci is not None else None
        cis = f"{ci[0]:.1f}-{ci[1]:.1f}%" if ci is not None else ""
        print(f"{r['model']:<32}{r['accuracy_%']:>9.1f}%{cis:>18}{r['auc']:>8.3f}")
    print(f"\nquantum kernel: {len(Qtr) + len(Qte)} circuits simulated, "
          f"{len(Qtr) ** 2 + len(Qte) * len(Qtr):,} kernel entries, {sim_s:.1f}s")
    off = (np.abs(Ktr - np.eye(len(Ktr)))).sum() / (len(Ktr) ** 2 - len(Ktr))
    print(f"mean off-diagonal kernel value: {off:.3f}  (near 0 = every hammer looks unrelated)")

    report["part2"] = {"train": len(ytr), "test": len(yte), "test_fake_share": round(float(yte.mean()), 3),
                       "results": results, "kernel_mean_offdiag": round(float(off), 4)}
    with open(os.path.join(HERE, "data", "result.json"), "w") as f:
        json.dump(report, f, indent=1)


if __name__ == "__main__":
    main()
