"""Lesson 01: one qubit as an up/down market.

Replace each `raise NotImplementedError` with your code, then run the checks:
    python lessons/academy.py check 01
"""

import math

from qiskit import QuantumCircuit


def ry_angle(p_up: float) -> float:
    """Angle theta such that RY(theta)|0> measures 1 with probability p_up.

    Hint: P(1) = sin^2(theta / 2). Solve for theta.
    """
    raise NotImplementedError


def up_down_circuit(p_up: float) -> QuantumCircuit:
    """A 1-qubit circuit (no measurement) whose state measures 1 with probability p_up."""
    raise NotImplementedError


def sampling_error(p: float, shots: int) -> float:
    """Standard error of the estimate hits/shots when the true probability is p."""
    raise NotImplementedError
