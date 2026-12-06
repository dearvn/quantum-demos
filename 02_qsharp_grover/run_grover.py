"""Run the Q# Grover search from Python and estimate fault-tolerant resources.

Run:  python run_grover.py
"""

from __future__ import annotations

import math
import warnings
from collections import Counter
from pathlib import Path

from qdk import qsharp

warnings.filterwarnings("ignore", category=DeprecationWarning)

N_QUBITS = 6
SECRET = 42
SHOTS = 200

qsharp.init(project_root=str(Path(__file__).parent))

# 1) Simulate the search on the local sparse simulator.
results = qsharp.run(f"Grover.GroverSearch({N_QUBITS}, {SECRET})", shots=SHOTS)
counts = Counter(results)
iterations = math.floor(math.pi / 4 * math.sqrt(2**N_QUBITS))
hit_rate = counts[SECRET] / SHOTS

print(f"Grover search for secret={SECRET} among {2**N_QUBITS} keys")
print(f"Oracle calls per run : {iterations}  (classical average: {2**N_QUBITS // 2})")
print(f"Success rate         : {hit_rate:.1%} over {SHOTS} shots")
print("Top results          :", counts.most_common(3))

# 2) Resource estimation: what would a real fault-tolerant machine need?
print("\nFault-tolerant resource estimates (surface code, default qubit params):")
print(f"{'key bits':>8} | {'logical q':>9} | {'physical q':>11} | {'runtime':>12}")
for n in (8, 12, 16):
    est = qsharp.estimate(f"Grover.GroverSearch({n}, 1)")
    s = est["physicalCountsFormatted"]
    logical = est["physicalCounts"]["breakdown"]["algorithmicLogicalQubits"]
    print(f"{n:>8} | {logical:>9}"
          f" | {s['physicalQubits']:>11} | {s['runtime']:>12}")
print("\nTakeaway: Grover only gives a sqrt speed-up, so AES-256 stays safe;"
      " Shor (not Grover) is what breaks RSA/ECC -> post-quantum crypto.")
