# Qubits & Bonds Academy

A hands-on course in quantum computing for finance. Each lesson has four parts:

| File | What it is |
|------|------------|
| `lesson.md` | The theory, a few short pages |
| `exercise.py` | Functions for you to implement |
| `checks.py` | The auto-grader for your exercise |
| `quiz.json` | Four multiple-choice questions |
| `demo.py` | A runnable demo of the idea |

`solution.py` is the reference answer. Try the exercise first.

| # | Lesson | You build |
|---|--------|-----------|
| 01 | [One qubit: an up/down market](01_qubit/lesson.md) | The RY angle for a given probability, and the 1/√N Monte Carlo error |
| 02 | [Two qubits: correlated assets](02_entanglement/lesson.md) | Bell states, Qiskit bit order, independent joint distributions |
| 03 | [Phase and the Bloch sphere](03_phase_bloch/lesson.md) | Complex amplitudes, the Bloch sphere, and phase kickback you can measure |
| 04 | [Loading a price distribution](04_state_loading/lesson.md) | A price grid in qubits, and E[payoff] stored in one qubit |
| 05 | [Amplitude estimation](05_amplitude_estimation/lesson.md) | Maximum-likelihood AE that beats Monte Carlo at equal cost |
| 06 | [Classical ↔ Quantum: the hybrid stack](06_hybrid/lesson.md) | The 2ⁿ simulation wall, a reversible half adder, a hybrid calibration loop |

Coming next: European call pricing, VaR/ES, credit risk, path-dependent options, Greeks, and
"when does quantum beat Monte Carlo?" ([course.json](course.json)).

## Work through a lesson

```bash
make setup                                   # once, from the repo root
.venv/bin/python lessons/01_qubit/demo.py    # see the idea run
$EDITOR lessons/01_qubit/exercise.py         # implement the functions
make check L=01                              # grade it: JSON with one entry per check
```

`make lessons` checks that every reference solution passes and every untouched exercise fails.
`python lessons/academy.py export` prints the whole course (pages, quizzes, starters) as JSON for
any front end.
