"""Lesson 06 demo: hit the 2^n wall on your own laptop, then run a classical-quantum hybrid loop."""

import math
import time

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from scipy.optimize import minimize_scalar


def layer_circuit(n: int) -> QuantumCircuit:
    qc = QuantumCircuit(n)
    qc.h(range(n))
    for q in range(n - 1):
        qc.cx(q, q + 1)
    for q in range(n):
        qc.ry(0.1 * (q + 1), q)
    return qc


print("1) The 2^n wall: exact statevector simulation on this machine")
print(f"{'qubits':>7} {'memory':>10} {'time':>9}")
Statevector(layer_circuit(10))  # warm up
prev = None
for n in range(12, 25, 2):
    qc = layer_circuit(n)
    t0 = time.perf_counter()
    Statevector(qc)
    dt = time.perf_counter() - t0
    mem = 16 * 2**n
    unit = f"{mem / 2**20:7.1f} MB" if mem < 2**30 else f"{mem / 2**30:7.2f} GB"
    growth = f"  ×{dt / prev:4.1f} for +2 qubits" if prev else ""
    print(f"{n:>7} {unit:>10} {dt * 1000:7.1f} ms{growth}")
    prev = dt
for n, label in ((30, "a laptop"), (40, "a large cluster"), (50, "beyond any supercomputer")):
    print(f"{n:>7} {16 * 2**n / 2**30:>10,.0f} GB  ({label})")

print("\n2) The hybrid loop: a classical optimizer calibrates a miscalibrated 'QPU'")
OFFSET = 0.37  # unknown to the optimizer
TARGET = 0.30
log = []


def qpu(theta: float) -> float:
    qc = QuantumCircuit(1)
    qc.ry(theta + OFFSET, 0)
    p = float(Statevector(qc).probabilities()[1])
    log.append((theta, p))
    return p


naive = 2 * math.asin(math.sqrt(TARGET))
print(f"   textbook angle 2·asin(√p) = {naive:.4f}  →  device gives P(up) = {qpu(naive):.4f}  (wanted {TARGET})")
log.clear()
res = minimize_scalar(lambda th: (qpu(th) - TARGET) ** 2, bounds=(0.5, math.pi - 0.5), method="bounded")
for i, (th, p) in enumerate(log):
    if i < 5 or i == len(log) - 1:
        print(f"   call {i + 1:>2}: θ = {th:.4f}  P(up) = {p:.4f}")
    elif i == 5:
        print("   ...")
print(f"   calibrated θ = {res.x:.4f} after {len(log)} QPU calls  →  P(up) = {qpu(res.x):.5f}")
print(f"   (it found the hidden offset: textbook − calibrated = {naive - res.x:+.4f}, true {OFFSET:+.2f})")
