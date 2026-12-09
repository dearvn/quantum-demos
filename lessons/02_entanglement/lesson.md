# Two qubits: correlated assets

## n qubits hold 2ⁿ amplitudes

Two qubits have four basis states, one per joint outcome: `|00⟩, |01⟩, |10⟩, |11⟩`. Their state is
four amplitudes. Three qubits give eight, and `n` qubits give `2ⁿ`.

If the qubits are independent, the joint state is the **tensor product** of the single-qubit states,
and the probabilities multiply like independent coin flips:

```
(α₀|0⟩ + β₀|1⟩) ⊗ (α₁|0⟩ + β₁|1⟩)   →   P(both up) = |β₀|²·|β₁|²
```

This doubling is the reason quantum finance is interesting at all. With 30 qubits you hold
`2³⁰ ≈ 1 billion` amplitudes: enough for a price distribution on a billion grid points. Lesson 4
uses it.

## Qiskit reads bit strings right to left

When Qiskit prints an outcome like `'10'`, the **rightmost** character is qubit 0:

```
'10'   means   qubit 1 = 1, qubit 0 = 0
```

Basis state number `i` has qubit `j` equal to bit `j` of `i`. This "little-endian" order trips up
everyone once. Learn it now, because every finance circuit maps a price index `i` to a register of
qubits in exactly this way.

## CNOT and the Bell state

**CNOT** (controlled-X) flips the target qubit only when the control is `1`. Put a qubit in a 50/50
coin with **H**, then CNOT it onto a second qubit:

```
qc.h(0)
qc.cx(0, 1)        →   (|00⟩ + |11⟩) / √2
```

Now the two "assets" always move together: both down or both up, never one without the other. This
**Bell state** cannot be written as a product of two single-qubit states. That is what
**entanglement** means.

> Entanglement looks like perfect correlation, but correlation alone is not the quantum part: a
> classical coin copied twice is correlated too. The quantum part shows up when you rotate and
> interfere these amplitudes, which is what amplitude estimation does in lesson 5.

## Your exercise

1. `bell_circuit()`: 2 qubits ending in `(|00⟩ + |11⟩)/√2`.
2. `anti_correlated_circuit()`: 2 qubits ending in `(|01⟩ + |10⟩)/√2`: always opposite moves.
3. `joint_probs(p_a, p_b)`: for two **independent** qubits, qubit 0 up with probability `p_a` and
   qubit 1 up with `p_b`, return a dict `{'00': …, '01': …, '10': …, '11': …}` keyed in Qiskit's
   bit order.
4. `independent_circuit(p_a, p_b)`: a circuit whose measurement probabilities equal `joint_probs`.

Use the **Play** tab to build these circuits gate by gate before you code them.
