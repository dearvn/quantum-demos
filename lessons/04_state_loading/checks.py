"""Checks for lesson 04."""

import math

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

# A small log-normal-ish price distribution on 8 grid points, and a call payoff scaled to [0, 1].
PRICES = np.linspace(60, 140, 8)
_raw = np.exp(-0.5 * ((np.log(PRICES / 100)) / 0.2) ** 2) / PRICES
PROBS = list(_raw / _raw.sum())
STRIKE = 100.0
_pay = np.maximum(PRICES - STRIKE, 0)
F = list(_pay / _pay.max())


def _probs(qc, n):
    assert isinstance(qc, QuantumCircuit), f"expected a QuantumCircuit, got {type(qc).__name__}"
    assert qc.num_qubits == n, f"expected {n} qubits, got {qc.num_qubits}"
    try:
        return Statevector(qc).probabilities()
    except Exception as exc:
        raise AssertionError(f"could not simulate the circuit ({exc}). Use StatePreparation, "
                             "not initialize (initialize contains a reset)") from None


def check_amplitudes(m):
    """amplitudes returns √p"""
    got = m.amplitudes([0.25, 0.25, 0.5, 0.0])
    want = [0.5, 0.5, math.sqrt(0.5), 0.0]
    assert np.allclose(got, want), f"amplitudes([.25, .25, .5, 0]) gave {np.round(got, 4).tolist()}"


def check_amplitudes_validates(m):
    """amplitudes raises ValueError when probabilities do not sum to 1"""
    try:
        m.amplitudes([0.5, 0.6])
    except ValueError:
        return
    raise AssertionError("amplitudes([0.5, 0.6]) should raise ValueError (sum is 1.1)")


def check_load_two_qubits(m):
    """load_distribution on 4 points"""
    p = [0.1, 0.2, 0.3, 0.4]
    got = _probs(m.load_distribution(p), 2)
    assert np.allclose(got, p), f"measured {np.round(got, 4).tolist()}, wanted {p}"


def check_load_price_grid(m):
    """load_distribution on an 8-point log-normal price grid"""
    got = _probs(m.load_distribution(PROBS), 3)
    assert np.allclose(got, PROBS, atol=1e-9), "the measured distribution does not match the input"


def check_expectation_size(m):
    """expectation_circuit has n + 1 qubits"""
    _probs(m.expectation_circuit(PROBS, F), 4)


def check_expectation_marginal(m):
    """the price register still holds the distribution"""
    p = _probs(m.expectation_circuit(PROBS, F), 4).reshape(2, 8).sum(axis=0)
    assert np.allclose(p, PROBS, atol=1e-9), "the rotations changed the price distribution (control them)"


def check_expectation_value(m):
    """P(objective = 1) equals E[f(S)] for a call payoff"""
    probs = _probs(m.expectation_circuit(PROBS, F), 4)
    got = probs[8:].sum()
    want = float(np.dot(PROBS, F))
    assert abs(got - want) < 1e-9, f"P(objective=1) = {got:.5f}, but E[f] = {want:.5f}"


def check_expectation_other_f(m):
    """works for any f in [0, 1], not only the call"""
    f = [1, 0, 0.5, 0.25, 0, 1, 0.75, 0.1]
    got = _probs(m.expectation_circuit(PROBS, f), 4)[8:].sum()
    want = float(np.dot(PROBS, f))
    assert abs(got - want) < 1e-9, f"P(objective=1) = {got:.5f}, but E[f] = {want:.5f}"
