# One qubit: an up/down market

## A qubit is two amplitudes

A classical bit is 0 or 1. A qubit's state is a pair of numbers, called **amplitudes**:

```
|ψ⟩ = α|0⟩ + β|1⟩        with  |α|² + |β|² = 1
```

When you measure it you get `0` with probability `|α|²` and `1` with probability `|β|²`. After the
measurement the amplitudes are gone: you only ever see one bit.

Give it a finance meaning: let `|0⟩` be **"the stock goes down tomorrow"** and `|1⟩` be
**"the stock goes up"**. A qubit with `|β|² = 0.6` is a market that goes up 60% of the time.

> Amplitudes are not probabilities. They can be negative (or complex), and they add like waves
> before you square them. That interference is where every quantum speed-up comes from.

In this course all amplitudes stay real, so you can picture the state as an arrow on a circle:
`α` is its x coordinate and `β` its y coordinate.

## Gates rotate the arrow

A qubit always starts in `|0⟩`: the arrow points along x. Gates are rotations. The one you will use
everywhere in finance is **RY(θ)**:

```
RY(θ) = [ cos(θ/2)  -sin(θ/2) ]
        [ sin(θ/2)   cos(θ/2) ]

RY(θ)|0⟩ = cos(θ/2)|0⟩ + sin(θ/2)|1⟩
```

So the probability of "up" is

```
P(1) = sin²(θ/2)
```

and to build a market with `P(up) = p` you solve for the angle: `θ = 2·asin(√p)`.

Two special cases:
- `θ = π` flips `|0⟩` to `|1⟩` (the same as the **X** gate).
- `θ = π/2` gives a 50/50 coin. The **H** (Hadamard) gate also makes a 50/50 coin.

In Qiskit:

```
from qiskit import QuantumCircuit
qc = QuantumCircuit(1)
qc.ry(theta, 0)
```

## Measuring is sampling

You cannot read `p` off a qubit. You prepare it, measure, and repeat. Each run ("shot") is one
coin flip. With `N` shots your estimate `p̂ = hits / N` has a standard error of

```
σ = √( p(1 − p) / N )
```

That is exactly **classical Monte Carlo**: to make the error 10× smaller you need **100× more
shots**. Keep that `1/√N` in mind. In lesson 5 amplitude estimation brings the error down to
roughly `1/N`. That is the speed-up the whole quantum-finance field is built on.

## Your exercise

Open the **Code** tab and implement three functions in `exercise.py`:

1. `ry_angle(p_up)`: the angle θ so that `RY(θ)|0⟩` measures `1` with probability `p_up`.
2. `up_down_circuit(p_up)`: a 1-qubit `QuantumCircuit` (no measurement) with `P(1) = p_up`.
3. `sampling_error(p, shots)`: the Monte Carlo standard error for `shots` samples.

Press **Run checks**. Every green check earns XP; all green completes the lesson's code part.
