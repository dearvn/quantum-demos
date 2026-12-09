# Amplitude estimation: beating 1/√N

## The problem

Lesson 4 left the expected payoff in one number: `a = P(objective = 1)`. The obvious way to read it
is to measure many times and count. That is Monte Carlo, with error `~1/√N`. To get 10× more
accurate you pay 100× more runs.

Amplitude estimation (AE) reaches the same accuracy with roughly `1/N` error, a **quadratic**
speed-up. The idea: do not just sample `a`; **rotate it** first, so the answer turns into a fast
oscillation that is easier to pin down.

## The Grover operator rotates by 2θ

Write `a = sin²(θ)`, with `θ` between 0 and π/2. The circuit `A` that prepares the state
(lesson 4) gives

```
A|0⟩ = cos θ |bad⟩ + sin θ |good⟩        (good = objective qubit is 1)
```

The **Grover operator** `Q` reflects about `bad`, then about `A|0⟩`. Two reflections make a rotation
by `2θ`. After applying `Q` `k` times:

```
QᵏA|0⟩ = cos((2k+1)θ) |bad⟩ + sin((2k+1)θ) |good⟩

P(good after k) = sin²((2k+1)θ)
```

Each run with `k` Grover steps costs `2k + 1` calls to `A` (the **oracle calls**), but the
probability now oscillates `2k + 1` times faster in `θ`. A tiny change in `θ` moves the measured
frequency a lot, so each measurement carries more information.

## Maximum-likelihood AE

The original AE algorithm needs a quantum Fourier transform. Suzuki et al. (2019) showed that
plain measurements are enough: run a **schedule** of Grover powers, for example
`k ∈ {0, 1, 2, 4, 8, 16}`, with `N` shots each, and record the hits `hₖ`. Then pick the `θ` that
best explains all the data:

```
log L(θ) = Σₖ  hₖ · log sin²((2k+1)θ)  +  (N − hₖ) · log cos²((2k+1)θ)

θ̂ = argmax log L(θ),    â = sin²(θ̂)
```

A fine grid search over `θ ∈ (0, π/2)` is enough. Total cost: `Σₖ N·(2k + 1)` oracle calls.

The `k = 0` run alone is ordinary Monte Carlo. Each larger `k` makes the likelihood peak narrower.
The **Play** tab shows this: add Grover powers and watch the peak sharpen.

## The honest caveats

- Large `k` needs **deep, coherent circuits**: thousands of Grover steps without errors. That needs
  error-corrected (fault-tolerant) hardware. Today's noisy devices lose the advantage.
- The constants are large. Chakrabarti et al. (2021) estimate about **7,500 logical qubits** and a
  T-depth of about **54 million** to price a realistic derivative faster than Monte Carlo.
- The loading cost from lesson 4 has to be paid inside every one of those oracle calls.

So AE is a real, provable speed-up, and also one that is several hardware generations away. Lesson
12 does this arithmetic properly.

## Your exercise

All numpy, no circuits:

1. `theta_from_a(a)`: `θ = asin(√a)`.
2. `amplified_prob(a, k)`: `sin²((2k+1)θ)`.
3. `oracle_calls(schedule, shots)`: the total `Σₖ shots·(2k+1)`.
4. `mle_estimate(schedule, hits, shots)`: `â` from the maximum of `log L(θ)` on a fine grid.
   Keep `sin²` and `cos²` away from 0 (clip at `1e-12`) before taking logs.

The final check runs 200 simulated experiments and compares your MLE with Monte Carlo at the
**same number of oracle calls**. If your estimator is right, it wins clearly.
