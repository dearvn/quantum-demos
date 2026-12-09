"""Lesson 05 reference solution."""

import math

import numpy as np


def theta_from_a(a: float) -> float:
    return math.asin(math.sqrt(a))


def amplified_prob(a: float, k: int) -> float:
    return math.sin((2 * k + 1) * theta_from_a(a)) ** 2


def oracle_calls(schedule: list[int], shots: int) -> int:
    return sum(shots * (2 * k + 1) for k in schedule)


def mle_estimate(schedule: list[int], hits: list[int], shots: int) -> float:
    theta = np.linspace(0, np.pi / 2, 100_001)
    log_l = np.zeros_like(theta)
    for k, h in zip(schedule, hits):
        p = np.clip(np.sin((2 * k + 1) * theta) ** 2, 1e-12, 1 - 1e-12)
        log_l += h * np.log(p) + (shots - h) * np.log(1 - p)
    return float(np.sin(theta[np.argmax(log_l)]) ** 2)
