# Classical ↔ Quantum: the hybrid stack

## A quantum computer is a coprocessor

A quantum computer will not replace your laptop. It is an **accelerator**, like a GPU: a classical
computer drives it at every step.

```
classical: build the circuit  →  compile (transpile) to the chip's native gates
quantum:   run it, measure  →  a list of bit strings ("shots")
classical: post-process the shots  →  maybe build the next circuit  →  repeat
```

You have already done the classical half. In lesson 5 the QPU only returned hit counts. The
**maximum-likelihood estimate** that turned them into a price ran on an ordinary CPU. Every useful
quantum algorithm is a hybrid like this.

Error correction makes the coupling even tighter. A fault-tolerant machine measures its error
syndromes every microsecond, and a classical **decoder** must keep up in real time.

## Classical logic runs inside quantum circuits

Quantum gates are reversible (unitary), so a gate like AND, which throws information away, cannot
be applied directly. The fix is to write the answer into a fresh qubit and keep the inputs:

```
CNOT     |a, b⟩    → |a, a ⊕ b⟩          XOR
Toffoli  |a, b, 0⟩ → |a, b, a ∧ b⟩       AND
X        |a⟩       → |¬a⟩                NOT
```

With these three gates any classical function can run on qubits. Adders, comparators and
multipliers in finance circuits work this way. The *"is the price above the strike?"* test inside
an option-pricing circuit is a reversible comparator.

The quantum part is that these circuits act on **superpositions**: one Toffoli run on a register
holding every input at once computes the AND for all of them in a single pass. You still only read
out one answer per shot, which is why lesson 5 needed interference to get anything useful from it.

## The 2ⁿ wall: why classical computers cannot simply simulate

The simulator you use stores every amplitude: `2ⁿ` complex numbers of 16 bytes each.

```
n = 30   →   16 GB          a laptop
n = 40   →   16 TB          a large cluster
n = 50   →   16 PB          more than the largest supercomputers
n = 266  →   more bytes than atoms in the observable universe
```

Each added qubit **doubles** the memory and the time. This wall is the real dividing line: below
about 45 qubits a classical computer can check any quantum computation exactly; above it you need
the quantum hardware (or clever approximations that only work for some circuits).

> All the demos in this repo use 4–8 qubits, so your laptop simulates them instantly. That is a
> feature: you can check every result exactly. It also means none of them is faster than a
> classical computer. Advantage only starts beyond the wall.

## The I/O bottleneck

The wall works in your favour inside the machine and against you at its edges:
- **Input.** Loading `2ⁿ` numbers takes about `2ⁿ` gates (lesson 4). If your data is big and
  unstructured, loading it can cost more than the speed-up saves.
- **Output.** Measuring `n` qubits gives `n` bits, not `2ⁿ` amplitudes. Reading the whole state
  would need exponentially many shots.

So good quantum algorithms take a **small input** (a model with a few parameters) and return a
**small output** (one price, one risk number), with an exponentially large state in between.

## The hybrid loop: classical optimizer, quantum function

Variational algorithms (VQE in chemistry, QAOA for portfolios in demo 4) treat the circuit as a
function with knobs:

```
θ  →  [ quantum circuit RY(θ)… ]  →  measured cost(θ)
       ↑                                    │
       └──── classical optimizer (SciPy) ←──┘
```

The optimizer never sees the amplitudes. It only gets measured numbers back and picks the next
`θ`. This also handles **imperfect hardware**: if the device rotates by a slightly wrong angle, the
loop calibrates around it without knowing why.

## Your exercise

1. `simulation_memory(n)`: bytes to store an `n`-qubit statevector (16 bytes per amplitude).
2. `max_simulable_qubits(memory_bytes)`: the largest `n` whose statevector fits.
3. `half_adder()`: 4 qubits, inputs `a` (qubit 0) and `b` (qubit 1). Write `a XOR b` (the sum) into
   qubit 2 and `a AND b` (the carry) into qubit 3, leaving the inputs unchanged.
4. `calibrate(target_p, device)`: `device(theta)` is a **black-box QPU**. It returns the measured
   P(up) of its rotation, but its angle is miscalibrated by an unknown offset. Use a classical
   optimizer to find a `theta` where `device(theta)` matches `target_p` within 1e-4, in at most 200
   calls. `math.asin` will not save you here.
