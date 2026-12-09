"""Lesson 05: maximum-likelihood amplitude estimation.

Replace each `raise NotImplementedError` with your code, then run the checks:
    python lessons/academy.py check 05
"""

import math

import numpy as np


def theta_from_a(a: float) -> float:
    """The angle theta in [0, pi/2] with a = sin^2(theta)."""
    raise NotImplementedError


def amplified_prob(a: float, k: int) -> float:
    """Probability of 'good' after k Grover steps: sin^2((2k + 1) * theta)."""
    raise NotImplementedError


def oracle_calls(schedule: list[int], shots: int) -> int:
    """Total calls to A: every shot with k Grover steps costs 2k + 1."""
    raise NotImplementedError


def mle_estimate(schedule: list[int], hits: list[int], shots: int) -> float:
    """Maximum-likelihood estimate of a.

    schedule[j] is a Grover power k, hits[j] how many of `shots` runs with that k measured 'good'.
    Search theta on a fine grid in (0, pi/2), e.g. np.linspace(0, np.pi / 2, 100_001),
    maximise the log-likelihood, and return sin^2(theta_hat).
    """
    raise NotImplementedError
