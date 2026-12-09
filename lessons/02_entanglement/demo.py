"""Lesson 02 demo: independent versus entangled 'assets', sampled 2,000 times each."""

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

SHOTS = 2_000

independent = QuantumCircuit(2, name="independent")
independent.h(0)
independent.h(1)

bell = QuantumCircuit(2, name="bell")
bell.h(0)
bell.cx(0, 1)

for qc in (independent, bell):
    sv = Statevector(qc)
    sv.seed(11)
    counts = sv.sample_counts(SHOTS)
    print(f"--- {qc.name} ---")
    print(qc.draw())
    for k in ("00", "01", "10", "11"):
        n = counts.get(k, 0)
        print(f"  {k}  {'█' * (n // 25):<40} {n / SHOTS:6.1%}")
    agree = (counts.get("00", 0) + counts.get("11", 0)) / SHOTS
    print(f"  assets move the same way: {agree:.1%}\n")
