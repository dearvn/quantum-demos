"""Lesson 01 reference solution."""

import math

from qiskit import QuantumCircuit


def ry_angle(p_up: float) -> float:
    return 2 * math.asin(math.sqrt(p_up))


def up_down_circuit(p_up: float) -> QuantumCircuit:
    qc = QuantumCircuit(1)
    qc.ry(ry_angle(p_up), 0)
    return qc


def sampling_error(p: float, shots: int) -> float:
    return math.sqrt(p * (1 - p) / shots)
