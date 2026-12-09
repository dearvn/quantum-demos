"""Lesson 04: loading a price distribution into qubits.

Replace each `raise NotImplementedError` with your code, then run the checks:
    python lessons/academy.py check 04
"""

import math

from qiskit import QuantumCircuit
from qiskit.circuit.library import RYGate, StatePreparation


def amplitudes(probs: list[float]) -> list[float]:
    """Square roots of the probabilities. Raise ValueError if they do not sum to 1 (within 1e-9)."""
    raise NotImplementedError


def load_distribution(probs: list[float]) -> QuantumCircuit:
    """n qubits (2**n == len(probs)) that measure i with probability probs[i]."""
    raise NotImplementedError


def expectation_circuit(probs: list[float], f: list[float]) -> QuantumCircuit:
    """n + 1 qubits: the distribution on qubits 0..n-1, plus objective qubit n.

    The objective qubit must read 1 with probability sum(p_i * f_i), with every f_i in [0, 1].
    Hint: RYGate(2 * math.asin(math.sqrt(f_i))).control(n, ctrl_state=i)
    """
    raise NotImplementedError
