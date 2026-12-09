"""Lesson 03 reference solution."""

import math

import numpy as np
from qiskit import QuantumCircuit


def state_from_angles(theta: float, phi: float) -> np.ndarray:
    return np.array([math.cos(theta / 2), np.exp(1j * phi) * math.sin(theta / 2)], dtype=complex)


def bloch_vector(state) -> tuple[float, float, float]:
    alpha, beta = complex(state[0]), complex(state[1])
    c = alpha.conjugate() * beta
    return (2 * c.real, 2 * c.imag, abs(alpha) ** 2 - abs(beta) ** 2)


def interferometer(phi: float) -> QuantumCircuit:
    qc = QuantumCircuit(1)
    qc.h(0)
    qc.rz(phi, 0)
    qc.h(0)
    return qc


def phase_oracle(marked: int) -> QuantumCircuit:
    qc = QuantumCircuit(2)
    zeros = [q for q in range(2) if not (marked >> q) & 1]
    if zeros:
        qc.x(zeros)
    qc.cz(0, 1)
    if zeros:
        qc.x(zeros)
    return qc
