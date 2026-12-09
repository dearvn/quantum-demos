"""Lesson 06: the classical ↔ quantum hybrid stack.

Replace each `raise NotImplementedError` with your code, then run the checks:
    python lessons/academy.py check 06
"""

import math
from typing import Callable

from qiskit import QuantumCircuit
from scipy.optimize import minimize_scalar


def simulation_memory(n: int) -> int:
    """Bytes needed to store the statevector of n qubits (complex128: 16 bytes per amplitude)."""
    raise NotImplementedError


def max_simulable_qubits(memory_bytes: int) -> int:
    """The largest n whose statevector fits in memory_bytes."""
    raise NotImplementedError


def half_adder() -> QuantumCircuit:
    """4 qubits: a = q0, b = q1, sum = q2 (a XOR b), carry = q3 (a AND b). Inputs unchanged.

    Hint: CNOT is XOR into the target, Toffoli (qc.ccx) is AND into the target.
    """
    raise NotImplementedError


def calibrate(target_p: float, device: Callable[[float], float]) -> float:
    """Find theta with device(theta) == target_p (within 1e-4) using at most 200 device calls.

    device(theta) is a black-box QPU: it returns P(up) after its RY rotation, but its angle carries
    an unknown offset (at most 0.5 rad). Its response is increasing on [0.5, pi - 0.5], so search there.
    Hint: minimize (device(theta) - target_p) ** 2 with minimize_scalar(..., bounds=..., method="bounded").
    """
    raise NotImplementedError
