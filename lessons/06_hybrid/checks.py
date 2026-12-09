"""Checks for lesson 06."""

import math

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

GB = 1024**3


def check_memory(m):
    """simulation_memory is 16 · 2ⁿ bytes"""
    assert m.simulation_memory(1) == 32, f"1 qubit = 2 amplitudes × 16 bytes = 32, got {m.simulation_memory(1)}"
    got = m.simulation_memory(30)
    assert got == 16 * GB, f"30 qubits should need exactly 16 GiB ({16 * GB} bytes), got {got}"


def check_memory_doubles(m):
    """one more qubit doubles the memory"""
    for n in (5, 20, 50):
        r = m.simulation_memory(n + 1) / m.simulation_memory(n)
        assert r == 2, f"simulation_memory({n + 1}) / simulation_memory({n}) = {r}, should be 2"


def check_max_qubits(m):
    """max_simulable_qubits: 16 GiB holds 30 qubits, 18 GiB still 30, 1 PiB holds 46"""
    assert m.max_simulable_qubits(16 * GB) == 30, f"16 GiB → {m.max_simulable_qubits(16 * GB)}, expected 30"
    assert m.max_simulable_qubits(18 * GB) == 30, f"18 GiB → {m.max_simulable_qubits(18 * GB)}, expected 30"
    assert m.max_simulable_qubits(1024**5) == 46, f"1 PiB → {m.max_simulable_qubits(1024**5)}, expected 46"


def _run_adder(qc, a, b):
    prep = QuantumCircuit(4)
    if a:
        prep.x(0)
    if b:
        prep.x(1)
    probs = Statevector(prep.compose(qc)).probabilities_dict()
    out = max(probs, key=probs.get)
    assert probs[out] > 1 - 1e-9, f"inputs a={a}, b={b}: the output is not a single classical bit string"
    return out  # Qiskit order: q3 q2 q1 q0


def check_adder_shape(m):
    """half_adder is a 4-qubit circuit without measurements"""
    qc = m.half_adder()
    assert isinstance(qc, QuantumCircuit), f"expected a QuantumCircuit, got {type(qc).__name__}"
    assert qc.num_qubits == 4, f"expected 4 qubits, got {qc.num_qubits}"
    assert "measure" not in qc.count_ops(), "leave measurements out"


def check_adder_truth_table(m):
    """half_adder: sum = a XOR b, carry = a AND b, inputs kept"""
    qc = m.half_adder()
    for a in (0, 1):
        for b in (0, 1):
            out = _run_adder(qc, a, b)
            want = f"{a & b}{a ^ b}{b}{a}"
            assert out == want, (f"a={a}, b={b}: got q3q2q1q0 = {out}, expected {want} "
                                 f"(carry={a & b}, sum={a ^ b}, b={b}, a={a})")


def check_adder_superposition(m):
    """on a superposition of all inputs it computes every row at once"""
    prep = QuantumCircuit(4)
    prep.h([0, 1])
    probs = Statevector(prep.compose(m.half_adder())).probabilities_dict()
    want = {f"{a & b}{a ^ b}{b}{a}" for a in (0, 1) for b in (0, 1)}
    got = {k for k, v in probs.items() if v > 1e-9}
    assert got == want, f"expected the four rows {sorted(want)}, got {sorted(got)}"


def _device(offset, calls):
    def device(theta):
        calls.append(theta)
        qc = QuantumCircuit(1)
        qc.ry(theta + offset, 0)
        return float(Statevector(qc).probabilities()[1])
    return device


def check_calibrate(m):
    """calibrate hits the target on a miscalibrated device"""
    for target, offset in ((0.3, 0.37), (0.5, -0.42), (0.7, 0.21)):
        calls = []
        dev = _device(offset, calls)
        theta = m.calibrate(target, dev)
        got = _device(offset, [])(theta)
        assert abs(got - target) < 1e-4, (f"target {target}, device offset {offset:+.2f}: device({theta:.4f}) = "
                                          f"{got:.5f}. Did you assume a perfect device?")
        assert len(calls) <= 200, f"used {len(calls)} device calls; the budget is 200"
        assert calls, "calibrate never called the device: the loop must query the QPU"


def check_calibrate_not_closed_form(m):
    """the answer depends on the device, not only on the target"""
    a = m.calibrate(0.5, _device(0.3, []))
    b = m.calibrate(0.5, _device(-0.3, []))
    assert abs((a - b) - (-0.6)) < 1e-3, f"offsets +0.3 and −0.3 should shift θ by 0.6; got {b - a:+.4f}"
