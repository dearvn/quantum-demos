"""Lesson 04 demo: a log-normal price grid in 4 qubits and a call payoff in one objective qubit."""

import math

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import RYGate, StatePreparation
from qiskit.quantum_info import Statevector

N, S0, SIGMA, K = 4, 100.0, 0.25, 105.0
prices = np.linspace(S0 * 0.5, S0 * 1.6, 2**N)
raw = np.exp(-0.5 * (np.log(prices / S0) / SIGMA) ** 2) / prices
p = raw / raw.sum()
payoff = np.maximum(prices - K, 0)
f = payoff / payoff.max()

qc = QuantumCircuit(N + 1)
qc.append(StatePreparation(np.sqrt(p)), range(N))
for i, fi in enumerate(f):
    if fi > 0:
        qc.append(RYGate(2 * math.asin(math.sqrt(fi))).control(N, ctrl_state=i), [*range(N), N])

probs = Statevector(qc).probabilities()
p_one = probs[2**N:].sum()
print(f"{2**N} prices from ${prices[0]:.0f} to ${prices[-1]:.0f} on {N} qubits; strike K = ${K:.0f}\n")
for i in range(2**N):
    print(f"  ${prices[i]:6.1f}  p={p[i]:.3f} {'█' * int(p[i] * 150):<22} f={f[i]:.2f}")
print(f"\nP(objective = 1)          = {p_one:.5f}")
print(f"E[f(S)] classically       = {np.dot(p, f):.5f}")
print(f"expected payoff E[(S-K)+] = {p_one * payoff.max():.3f} dollars")

ops = transpile(qc, basis_gates=["cx", "ry", "rz", "x", "h"], optimization_level=1).count_ops()
print(f"\ncost after compiling to CNOT + rotations: {ops.get('cx', 0)} CNOTs for {N} + 1 qubits")
print("Double the grid and this roughly doubles: loading is the expensive part.")
