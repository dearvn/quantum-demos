"""Lesson 02 reference solution."""

import math

from qiskit import QuantumCircuit


def bell_circuit() -> QuantumCircuit:
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    return qc


def anti_correlated_circuit() -> QuantumCircuit:
    qc = bell_circuit()
    qc.x(1)
    return qc


def joint_probs(p_a: float, p_b: float) -> dict[str, float]:
    pa = {"0": 1 - p_a, "1": p_a}
    pb = {"0": 1 - p_b, "1": p_b}
    return {b1 + b0: pb[b1] * pa[b0] for b1 in "01" for b0 in "01"}


def independent_circuit(p_a: float, p_b: float) -> QuantumCircuit:
    qc = QuantumCircuit(2)
    qc.ry(2 * math.asin(math.sqrt(p_a)), 0)
    qc.ry(2 * math.asin(math.sqrt(p_b)), 1)
    return qc
