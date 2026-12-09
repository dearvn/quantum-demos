# Phase and the Bloch sphere

## Amplitudes are complex numbers

So far every amplitude was a real number. In general they are **complex**:

```
|ψ⟩ = α|0⟩ + β|1⟩        α, β complex,   |α|² + |β|² = 1
```

Two facts cut the freedom down to two angles:
- Multiplying the whole state by `e^{iγ}` (a **global phase**) changes nothing you can ever measure,
  so we may take `α` real and non-negative.
- What is left is the size of `β` and its angle relative to `α`: the **relative phase** `φ`.

```
|ψ⟩ = cos(θ/2) |0⟩ + e^{iφ} sin(θ/2) |1⟩
```

`θ` sets the odds, exactly as in lesson 1: `P(1) = sin²(θ/2)`. `φ` is new. It does not change the
odds at all, yet it is the ingredient that makes quantum algorithms work.

## The Bloch sphere

`θ` and `φ` are the latitude and longitude of a point on a sphere:

```
x = sin θ · cos φ       y = sin θ · sin φ       z = cos θ
```

- North pole `z = +1` is `|0⟩`, south pole `z = −1` is `|1⟩`.
- The equator holds the 50/50 states: `|+⟩` at `x = +1`, `|−⟩` at `x = −1`, `|+i⟩` at `y = +1`,
  `|−i⟩` at `y = −1`. They all measure 50/50, but they are four **different** states.
- A measurement only sees the height: `P(1) = (1 − z) / 2`. Longitude (the phase) is invisible to it.

From the amplitudes directly:

```
x = 2·Re(ᾱβ)        y = 2·Im(ᾱβ)        z = |α|² − |β|²
```

Every 1-qubit gate is a **rotation of this sphere**. That is why the Play tab can show any gate as
an animation.

## Phase gates spin around the z-axis

```
gate      rotation of the sphere            effect on |1⟩
Z         π   about z                       × −1
S         π/2 about z                       × i
T         π/4 about z                       × e^{iπ/4}
RZ(λ)     λ   about z                       × e^{iλ}  (up to global phase)
X, RY(θ)  about x, about y                  change the odds
H         π   about the diagonal (x+z)/√2   swaps the z and x axes
```

A phase gate moves the arrow **along a line of latitude**. The height stays the same, so `P(1)`
stays the same. If you measured right after a T gate you could never tell it was there.

## Interference makes phase visible

Sandwich a phase gate between two Hadamards:

```
|0⟩ ── H ── RZ(φ) ── H ── measure        P(1) = sin²(φ/2)
```

The first H puts the arrow on the equator. RZ turns it around the equator by `φ`. The second H tips
the equator back up to the poles, so the longitude you added becomes a latitude, which a
measurement can see. This is an **interferometer**: two paths (`|0⟩` and `|1⟩`) recombine, and
their phase difference decides which detector clicks.

Every quantum speed-up in this course has this shape. Grover and amplitude estimation (lesson 5)
**mark** the good outcomes by flipping their phase (`−1`), then use a "diffusion" step built from H
gates to turn that hidden phase into a higher probability of measuring them.

## The phase oracle

A **phase oracle** multiplies one basis state by `−1` and leaves the rest alone:

```
O|i⟩ = −|i⟩ if i is marked,   |i⟩ otherwise
```

On 2 qubits, `CZ` marks `|11⟩`. To mark any other state, flip the qubits that should be `0` with
`X`, apply `CZ`, and flip them back. In amplitude estimation the oracle marks the states where the
objective qubit is `1`, the "good" outcomes whose probability is the price.

## Your exercise

1. `state_from_angles(theta, phi)`: the 2 amplitudes `[cos(θ/2), e^{iφ} sin(θ/2)]` as a numpy array.
2. `bloch_vector(state)`: the `(x, y, z)` of any 2-amplitude state. It must ignore global phase.
3. `interferometer(phi)`: a 1-qubit circuit `H → RZ(φ) → H` (no measurement): `P(1) = sin²(φ/2)`.
4. `phase_oracle(marked)`: a 2-qubit circuit that multiplies basis state `|marked⟩` (0–3, Qiskit
   order) by `−1` and leaves the other three unchanged.
