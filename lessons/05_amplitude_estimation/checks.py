"""Checks for lesson 05."""

import math

import numpy as np

SCHEDULE = [0, 1, 2, 4, 8, 16]


def check_theta(m):
    """theta_from_a inverts a = sin²θ"""
    assert abs(m.theta_from_a(0.5) - math.pi / 4) < 1e-9, f"θ(0.5) should be π/4, got {m.theta_from_a(0.5)}"
    for a in (0.0, 0.1, 0.37, 1.0):
        assert abs(math.sin(m.theta_from_a(a)) ** 2 - a) < 1e-9, f"sin²(θ({a})) ≠ {a}"


def check_amplified_k0(m):
    """with k = 0 nothing is amplified: P = a"""
    for a in (0.05, 0.3, 0.8):
        assert abs(m.amplified_prob(a, 0) - a) < 1e-9, f"amplified_prob({a}, 0) should be {a}"


def check_amplified(m):
    """amplified_prob follows sin²((2k+1)θ)"""
    assert abs(m.amplified_prob(0.25, 1) - 1.0) < 1e-9, \
        "a = 0.25 means θ = π/6; one Grover step gives sin²(π/2) = 1"
    got = m.amplified_prob(0.1, 4)
    want = math.sin(9 * math.asin(math.sqrt(0.1))) ** 2
    assert abs(got - want) < 1e-9, f"amplified_prob(0.1, 4) = {got:.5f}, expected {want:.5f}"


def check_oracle_calls(m):
    """oracle_calls counts 2k + 1 per shot"""
    assert m.oracle_calls([0], 100) == 100, "k = 0 costs 1 call per shot"
    got = m.oracle_calls(SCHEDULE, 100)
    assert got == 100 * (1 + 3 + 5 + 9 + 17 + 33), f"expected 6800 for the standard schedule, got {got}"


def check_mle_exact_data(m):
    """MLE recovers a from noise-free hit counts"""
    for a in (0.12, 0.31, 0.47):
        hits = [round(100 * math.sin((2 * k + 1) * math.asin(math.sqrt(a))) ** 2) for k in SCHEDULE]
        got = m.mle_estimate(SCHEDULE, hits, 100)
        assert abs(got - a) < 2e-3, f"true a = {a}, estimate {got:.4f}"


def check_mle_k0_is_frequency(m):
    """with only k = 0, the MLE is the plain hit frequency"""
    got = m.mle_estimate([0], [37], 100)
    assert abs(got - 0.37) < 1e-3, f"hits 37 of 100 with k = 0 should give 0.37, got {got:.4f}"


def check_beats_monte_carlo(m):
    """at equal oracle calls, MLE-AE is clearly more accurate than Monte Carlo"""
    rng = np.random.default_rng(2024)
    a, shots, trials = 0.2, 100, 200
    budget = m.oracle_calls(SCHEDULE, shots)
    err_ae, err_mc = [], []
    for _ in range(trials):
        hits = [int(rng.binomial(shots, math.sin((2 * k + 1) * math.asin(math.sqrt(a))) ** 2)) for k in SCHEDULE]
        err_ae.append(abs(m.mle_estimate(SCHEDULE, hits, shots) - a))
        err_mc.append(abs(rng.binomial(budget, a) / budget - a))
    ae, mc = float(np.mean(err_ae)), float(np.mean(err_mc))
    assert ae < mc / 2, f"mean error AE {ae:.5f} vs MC {mc:.5f} with {budget} oracle calls each"
