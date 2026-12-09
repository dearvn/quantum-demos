"""Lesson 06 reference solution."""

import math
from typing import Callable

from qiskit import QuantumCircuit
from scipy.optimize import minimize_scalar


def simulation_memory(n: int) -> int:
    return 16 * 2**n


def max_simulable_qubits(memory_bytes: int) -> int:
    n = 0
    while simulation_memory(n + 1) <= memory_bytes:
        n += 1
    return n


def half_adder() -> QuantumCircuit:
    qc = QuantumCircuit(4)
    qc.cx(0, 2)
    qc.cx(1, 2)
    qc.ccx(0, 1, 3)
    return qc


def calibrate(target_p: float, device: Callable[[float], float]) -> float:
    res = minimize_scalar(lambda th: (device(th) - target_p) ** 2,
                          bounds=(0.5, math.pi - 0.5), method="bounded", options={"xatol": 1e-9})
    return float(res.x)
