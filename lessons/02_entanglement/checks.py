"""Checks for lesson 02."""

import math

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

R = 1 / math.sqrt(2)


def _state(qc):
    assert isinstance(qc, QuantumCircuit), f"expected a QuantumCircuit, got {type(qc).__name__}"
    assert qc.num_qubits == 2, f"expected 2 qubits, got {qc.num_qubits}"
    assert "measure" not in qc.count_ops(), "leave measurements out"
    return Statevector(qc)


def _same_up_to_phase(got, want):
    return abs(abs(np.vdot(want, got.data)) - 1) < 1e-9


def check_bell(m):
    """bell_circuit makes (|00⟩ + |11⟩)/√2"""
    sv = _state(m.bell_circuit())
    p = sv.probabilities_dict()
    assert _same_up_to_phase(sv, [R, 0, 0, R]), f"got probabilities {_fmt(p)}"


def check_anti(m):
    """anti_correlated_circuit makes (|01⟩ + |10⟩)/√2"""
    sv = _state(m.anti_correlated_circuit())
    assert _same_up_to_phase(sv, [0, R, R, 0]), f"got probabilities {_fmt(sv.probabilities_dict())}"


def check_joint_keys(m):
    """joint_probs returns the four keys and sums to 1"""
    jp = m.joint_probs(0.3, 0.8)
    assert set(jp) == {"00", "01", "10", "11"}, f"keys should be '00','01','10','11', got {sorted(jp)}"
    assert abs(sum(jp.values()) - 1) < 1e-9, f"probabilities sum to {sum(jp.values()):.4f}"


def check_joint_order(m):
    """joint_probs uses Qiskit order: '01' means qubit 0 up, qubit 1 down"""
    jp = m.joint_probs(0.9, 0.1)
    want = {"00": 0.09, "01": 0.81, "10": 0.01, "11": 0.09}
    for k, v in want.items():
        assert abs(jp[k] - v) < 1e-9, (f"p_a=0.9, p_b=0.1: expected '{k}' = {v}, got {jp[k]:.4f}. "
                                       "Remember: the rightmost bit is qubit 0")


def check_independent(m):
    """independent_circuit reproduces joint_probs"""
    for pa, pb in ((0.3, 0.8), (0.9, 0.1), (0.5, 0.5)):
        got = _state(m.independent_circuit(pa, pb)).probabilities_dict()
        want = m.joint_probs(pa, pb)
        for k in want:
            assert abs(got.get(k, 0) - want[k]) < 1e-9, f"p_a={pa}, p_b={pb}: circuit gives {_fmt(got)}"


def check_not_product(m):
    """the Bell state is not a product of single-qubit states"""
    p = _state(m.bell_circuit()).probabilities_dict()
    pa = p.get("01", 0) + p.get("11", 0)
    pb = p.get("10", 0) + p.get("11", 0)
    assert abs(p.get("11", 0) - pa * pb) > 0.1, "P(11) equals P(q0=1)·P(q1=1): your Bell state is not entangled"


def _fmt(p):
    return "{" + ", ".join(f"'{k}': {v:.3f}" for k, v in sorted(p.items()) if v > 1e-9) + "}"
