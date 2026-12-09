"""Lesson 03: phase and the Bloch sphere.

Replace each `raise NotImplementedError` with your code, then run the checks:
    python lessons/academy.py check 03
"""

import math

import numpy as np
from qiskit import QuantumCircuit


def state_from_angles(theta: float, phi: float) -> np.ndarray:
    """Amplitudes [cos(theta/2), e^{i phi} sin(theta/2)] as a complex numpy array."""
    raise NotImplementedError


def bloch_vector(state) -> tuple[float, float, float]:
    """(x, y, z) on the Bloch sphere for a 2-amplitude state [alpha, beta].

    x = 2 Re(conj(alpha) * beta), y = 2 Im(conj(alpha) * beta), z = |alpha|^2 - |beta|^2
    """
    raise NotImplementedError


def interferometer(phi: float) -> QuantumCircuit:
    """1 qubit: H, then RZ(phi), then H. No measurement. Measures 1 with probability sin^2(phi/2)."""
    raise NotImplementedError


def phase_oracle(marked: int) -> QuantumCircuit:
    """2 qubits: multiply basis state |marked> (0..3, Qiskit order: bit j = qubit j) by -1.

    Hint: qc.cz(0, 1) marks |11>. Flip with X the qubits whose bit in `marked` is 0, apply CZ,
    then flip them back.
    """
    raise NotImplementedError
