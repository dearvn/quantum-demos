# Loading a price distribution

## Prices on a grid, probabilities in amplitudes

To price an option you need the distribution of tomorrow's price `S`. Cut the price range into
`2ⁿ` grid points `S₀ … S₂ⁿ₋₁` with probabilities `p₀ … p₂ⁿ₋₁` (for example from a log-normal
model). Then store them in `n` qubits by making each amplitude the **square root** of its
probability:

```
|ψ⟩ = Σᵢ √pᵢ |i⟩          so that measuring gives i with probability pᵢ
```

Basis state `|i⟩` is price `Sᵢ`, with `i` written in binary across the qubits (qubit 0 is the
lowest bit, as in lesson 2). Five qubits give a 32-point grid; that is exactly what demo 1 uses.

## How a loader is built

A loading circuit is a binary tree of **RY rotations**. The first rotation splits the probability
between the lower and upper half of the grid. Then a controlled rotation splits each half, and so
on down to single grid points (the Grover–Rudolph construction). Qiskit builds one for you:

```
from qiskit.circuit.library import StatePreparation
qc.append(StatePreparation(amplitudes), range(n))
```

> **The catch.** A general loader needs about `2ⁿ` controlled rotations, so loading a distribution
> can cost as much as the classical work you hoped to avoid. Real quantum-finance proposals use
> distributions with a cheap circuit (or load once and reuse many times). Every honest speed-up
> claim has to pay for this step.

## An expectation in one qubit

Now the trick that turns pricing into a probability. Take any function `f` with values in `[0, 1]`,
for example a payoff divided by its maximum. Add one extra qubit (the **objective qubit**) and, for
every grid point `i`, rotate it by `RY(2·asin(√fᵢ))`, controlled on the register being exactly `|i⟩`:

```
Σᵢ √pᵢ |i⟩ ( √(1 − fᵢ) |0⟩ + √fᵢ |1⟩ )
```

The probability that the objective qubit reads `1` is then

```
P(objective = 1) = Σᵢ pᵢ fᵢ = E[f(S)]
```

The expected payoff is now **one number stored in one qubit's amplitude**. Estimating it is the
job of amplitude estimation in lesson 5.

In Qiskit, a rotation controlled on the register being exactly `|i⟩` is

```
from qiskit.circuit.library import RYGate
gate = RYGate(angle).control(n, ctrl_state=i)
qc.append(gate, [*range(n), n])        # controls 0..n-1, target n
```

## Your exercise

1. `amplitudes(probs)`: the list of `√pᵢ`. Raise `ValueError` if the probabilities do not sum to 1.
2. `load_distribution(probs)`: an `n`-qubit circuit (`2ⁿ = len(probs)`) that measures `i` with
   probability `probs[i]`. Use `StatePreparation`, not `initialize`: `initialize` adds a reset,
   which is not a unitary gate.
3. `expectation_circuit(probs, f)`: `n + 1` qubits: the distribution on qubits `0 … n−1`, and the
   objective qubit `n` reading `1` with probability `Σ pᵢ fᵢ`.
