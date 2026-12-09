"""Lesson 02: two qubits as correlated assets.

Replace each `raise NotImplementedError` with your code, then run the checks:
    python lessons/academy.py check 02
"""

import math

from qiskit import QuantumCircuit


def bell_circuit() -> QuantumCircuit:
    """2 qubits ending in (|00> + |11>) / sqrt(2). Hint: H then CNOT."""
    raise NotImplementedError


def anti_correlated_circuit() -> QuantumCircuit:
    """2 qubits ending in (|01> + |10>) / sqrt(2): the assets always move in opposite directions."""
    raise NotImplementedError


def joint_probs(p_a: float, p_b: float) -> dict[str, float]:
    """Independent qubits: qubit 0 is 1 with probability p_a, qubit 1 with p_b.

    Return {'00': ..., '01': ..., '10': ..., '11': ...} in Qiskit order (rightmost bit = qubit 0).
    """
    raise NotImplementedError


def independent_circuit(p_a: float, p_b: float) -> QuantumCircuit:
    """A 2-qubit circuit whose measurement probabilities equal joint_probs(p_a, p_b)."""
    raise NotImplementedError
