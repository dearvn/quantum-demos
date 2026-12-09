"""Checks for lesson 01. Each check_* gets the student's module; its docstring is the check's name."""

import math

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector


def check_angle_edges(m):
    """ry_angle gives 0 for p=0 and π for p=1"""
    assert abs(m.ry_angle(0.0)) < 1e-9, f"ry_angle(0) should be 0, got {m.ry_angle(0.0)}"
    assert abs(m.ry_angle(1.0) - math.pi) < 1e-9, f"ry_angle(1) should be π, got {m.ry_angle(1.0)}"


def check_angle_half(m):
    """ry_angle(0.5) is π/2 (a fair coin)"""
    got = m.ry_angle(0.5)
    assert abs(got - math.pi / 2) < 1e-9, f"expected π/2 ≈ 1.5708, got {got:.4f}"


def check_angle_inverts(m):
    """sin²(ry_angle(p)/2) == p for many p"""
    for p in (0.1, 0.25, 0.6, 0.93):
        got = math.sin(m.ry_angle(p) / 2) ** 2
        assert abs(got - p) < 1e-9, f"for p={p}: sin²(θ/2) = {got:.4f}"


def check_circuit_shape(m):
    """up_down_circuit returns a 1-qubit circuit without measurements"""
    qc = m.up_down_circuit(0.3)
    assert isinstance(qc, QuantumCircuit), f"expected a QuantumCircuit, got {type(qc).__name__}"
    assert qc.num_qubits == 1, f"expected 1 qubit, got {qc.num_qubits}"
    assert "measure" not in qc.count_ops(), "leave measurements out: we read the exact state"


def check_circuit_probability(m):
    """the circuit measures 1 with probability p_up"""
    for p in (0.0, 0.2, 0.6, 1.0):
        probs = Statevector(m.up_down_circuit(p)).probabilities()
        assert abs(probs[1] - p) < 1e-9, f"for p_up={p}: P(1) = {probs[1]:.4f}"


def check_sampling_error(m):
    """sampling_error matches √(p(1−p)/N)"""
    got = m.sampling_error(0.5, 100)
    assert abs(got - 0.05) < 1e-12, f"p=0.5, N=100 should give 0.05, got {got}"
    assert abs(m.sampling_error(0.2, 10_000) - 0.004) < 1e-12, "p=0.2, N=10000 should give 0.004"


def check_sampling_scaling(m):
    """100× more shots makes the error exactly 10× smaller"""
    ratio = m.sampling_error(0.3, 100) / m.sampling_error(0.3, 10_000)
    assert abs(ratio - 10) < 1e-9, f"ratio should be 10, got {ratio:.3f}"
