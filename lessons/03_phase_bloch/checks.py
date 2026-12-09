"""Checks for lesson 03."""

import math

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator, Statevector

R = 1 / math.sqrt(2)


def _vec(m, state):
    v = m.bloch_vector(np.asarray(state, dtype=complex))
    assert len(v) == 3, f"bloch_vector should return (x, y, z), got {v}"
    return np.array([float(c) for c in v])


def check_angles_poles(m):
    """state_from_angles: θ=0 is |0⟩, θ=π is |1⟩"""
    assert np.allclose(m.state_from_angles(0, 0), [1, 0]), f"θ=0 gave {m.state_from_angles(0, 0)}"
    assert np.allclose(m.state_from_angles(math.pi, 0), [0, 1]), f"θ=π gave {m.state_from_angles(math.pi, 0)}"


def check_angles_phase(m):
    """state_from_angles puts the phase e^{iφ} on the |1⟩ amplitude"""
    got = np.asarray(m.state_from_angles(math.pi / 2, math.pi / 2), dtype=complex)
    assert np.allclose(got, [R, 1j * R]), f"θ=π/2, φ=π/2 should be [1/√2, i/√2], got {np.round(got, 4)}"


def check_bloch_cardinal(m):
    """bloch_vector of |0⟩, |1⟩, |+⟩, |−⟩, |+i⟩"""
    cases = {"|0⟩": ([1, 0], [0, 0, 1]), "|1⟩": ([0, 1], [0, 0, -1]), "|+⟩": ([R, R], [1, 0, 0]),
             "|−⟩": ([R, -R], [-1, 0, 0]), "|+i⟩": ([R, 1j * R], [0, 1, 0])}
    for name, (state, want) in cases.items():
        got = _vec(m, state)
        assert np.allclose(got, want, atol=1e-9), f"{name}: expected {want}, got {np.round(got, 4).tolist()}"


def check_bloch_global_phase(m):
    """bloch_vector ignores a global phase e^{iγ}"""
    s = np.array([math.cos(0.6), np.exp(0.9j) * math.sin(0.6)])
    a = _vec(m, s)
    b = _vec(m, np.exp(2.1j) * s)
    assert np.allclose(a, b, atol=1e-9), f"the same state times e^(2.1i) moved from {np.round(a, 3)} to {np.round(b, 3)}"


def check_bloch_roundtrip(m):
    """state_from_angles → bloch_vector lands on (sinθ cosφ, sinθ sinφ, cosθ)"""
    for th, ph in ((0.3, 1.0), (1.2, -2.0), (2.7, 4.0)):
        got = _vec(m, m.state_from_angles(th, ph))
        want = [math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)]
        assert np.allclose(got, want, atol=1e-9), f"θ={th}, φ={ph}: got {np.round(got, 4).tolist()}"


def check_interferometer(m):
    """interferometer turns phase into probability: P(1) = sin²(φ/2)"""
    for phi in (0.0, math.pi / 4, math.pi / 2, 2.0, math.pi):
        qc = m.interferometer(phi)
        assert isinstance(qc, QuantumCircuit) and qc.num_qubits == 1, "expected a 1-qubit QuantumCircuit"
        p1 = Statevector(qc).probabilities()[1]
        assert abs(p1 - math.sin(phi / 2) ** 2) < 1e-9, f"φ={phi:.3f}: P(1) = {p1:.4f}, expected {math.sin(phi / 2) ** 2:.4f}"


def check_interferometer_needs_h(m):
    """the circuit is built as H … phase gate … H"""
    qc = m.interferometer(1.0)
    ops = [inst.operation.name for inst in qc.data]
    assert ops.count("h") >= 2, f"expected H … H around the phase gate, got gates {ops}"


def check_oracle(m):
    """phase_oracle flips the sign of exactly the marked basis state"""
    for marked in range(4):
        qc = m.phase_oracle(marked)
        assert isinstance(qc, QuantumCircuit) and qc.num_qubits == 2, "expected a 2-qubit QuantumCircuit"
        want = np.diag([(-1 if i == marked else 1) for i in range(4)])
        got = Operator(qc)
        if not got.equiv(Operator(want)):
            diag = np.round(np.real(np.diag(got.data)), 3).tolist()
            raise AssertionError(f"marked={marked} (|{marked >> 1}{marked & 1}⟩): the circuit's diagonal is {diag}")


def check_oracle_invisible(m):
    """an oracle alone never changes measurement odds"""
    prep = QuantumCircuit(2)
    prep.h([0, 1])
    p = Statevector(prep.compose(m.phase_oracle(2))).probabilities()
    assert np.allclose(p, 0.25), f"after the oracle on a uniform state: {np.round(p, 3).tolist()} (should stay 25% each)"
