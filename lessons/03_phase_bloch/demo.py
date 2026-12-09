"""Lesson 03 demo: phase on the Bloch sphere, an interferometer, and a phase oracle at work."""

import math

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector


def bloch(qc: QuantumCircuit) -> str:
    a, b = Statevector(qc).data
    c = np.conj(a) * b
    x, y, z = 2 * c.real, 2 * c.imag, abs(a) ** 2 - abs(b) ** 2
    return f"x={x:+.2f} y={y:+.2f} z={z:+.2f}   P(1)={abs(b) ** 2:.3f}"


print("1) Same odds, different states: phase gates move along the equator")
for gates in (["h"], ["h", "s"], ["h", "z"], ["h", "t"]):
    qc = QuantumCircuit(1)
    for g in gates:
        getattr(qc, g)(0)
    print(f"   {' → '.join(g.upper() for g in gates):<8} {bloch(qc)}")

print("\n2) Interferometer H → RZ(φ) → H turns phase into probability")
for k in range(9):
    phi = k * math.pi / 8
    qc = QuantumCircuit(1)
    qc.h(0)
    qc.rz(phi, 0)
    qc.h(0)
    p1 = Statevector(qc).probabilities()[1]
    print(f"   φ = {k}π/8  P(1) = {p1:.3f}  {'█' * int(p1 * 40)}")

print("\n3) A phase oracle is invisible, until diffusion turns it into probability (2-qubit Grover)")
MARKED = 2  # |10⟩
qc = QuantumCircuit(2)
qc.h([0, 1])
print(f"   uniform start       {np.round(Statevector(qc).probabilities(), 3).tolist()}")
qc.x(0)   # mark |10⟩: flip qubit 0 (its bit is 0), CZ, flip back
qc.cz(0, 1)
qc.x(0)
print(f"   after the oracle    {np.round(Statevector(qc).probabilities(), 3).tolist()}   <- unchanged odds")
amps = Statevector(qc).data.real
print(f"   ...but amplitudes   {np.round(amps, 3).tolist()}   <- |10⟩ now has a minus sign")
qc.h([0, 1])  # diffusion: reflect about the uniform state
qc.x([0, 1])
qc.cz(0, 1)
qc.x([0, 1])
qc.h([0, 1])
print(f"   after diffusion     {np.round(Statevector(qc).probabilities(), 3).tolist()}   <- |10⟩ with certainty")
