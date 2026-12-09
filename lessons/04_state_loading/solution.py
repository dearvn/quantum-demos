"""Lesson 04 reference solution."""

import math

from qiskit import QuantumCircuit
from qiskit.circuit.library import RYGate, StatePreparation


def amplitudes(probs: list[float]) -> list[float]:
    if abs(sum(probs) - 1) > 1e-9:
        raise ValueError(f"probabilities sum to {sum(probs)}, not 1")
    return [math.sqrt(p) for p in probs]


def load_distribution(probs: list[float]) -> QuantumCircuit:
    n = int(math.log2(len(probs)))
    qc = QuantumCircuit(n)
    qc.append(StatePreparation(amplitudes(probs)), range(n))
    return qc


def expectation_circuit(probs: list[float], f: list[float]) -> QuantumCircuit:
    n = int(math.log2(len(probs)))
    qc = QuantumCircuit(n + 1)
    qc.compose(load_distribution(probs), range(n), inplace=True)
    for i, fi in enumerate(f):
        if fi > 0:
            qc.append(RYGate(2 * math.asin(math.sqrt(fi))).control(n, ctrl_state=i), [*range(n), n])
    return qc
