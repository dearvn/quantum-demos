"""Lesson 01 demo: sample an up/down qubit and watch the Monte Carlo error shrink like 1/sqrt(N)."""

import math

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

P_UP = 0.6
theta = 2 * math.asin(math.sqrt(P_UP))
qc = QuantumCircuit(1)
qc.ry(theta, 0)
state = Statevector(qc)
print(qc.draw())
print(f"RY angle θ = {theta:.4f} rad   amplitudes = {np.round(state.data.real, 4)}")
print(f"exact P(up) = {state.probabilities()[1]:.4f}\n")

state.seed(7)
print(f"{'shots':>9} {'estimate':>9} {'|error|':>9} {'theory σ':>9}")
for shots in (10, 100, 1_000, 10_000, 100_000):
    counts = state.sample_counts(shots)
    p_hat = counts.get("1", 0) / shots
    sigma = math.sqrt(P_UP * (1 - P_UP) / shots)
    print(f"{shots:>9,} {p_hat:>9.4f} {abs(p_hat - P_UP):>9.4f} {sigma:>9.4f}")
print("\n10× more accuracy costs 100× more shots: that is the 1/√N wall.")
