PY ?= .venv/bin/python

.PHONY: setup all qiskit qsharp cirq pennylane go var dwave candle lessons check

setup:
	uv venv --python 3.12 .venv && uv pip install --python .venv -r requirements.txt

all: qiskit qsharp cirq pennylane go var dwave candle

qiskit:    ; $(PY) 01_qiskit_option_pricing/option_pricing_qae.py
qsharp:    ; $(PY) 02_qsharp_grover/run_grover.py
cirq:      ; $(PY) 03_cirq_bb84/bb84.py
pennylane: ; $(PY) 04_pennylane_qaoa_portfolio/qaoa_portfolio.py
go:        ; cd 05_go_pqc_hybrid_tls && go run .
var:       ; $(PY) 06_qiskit_var_cvar/var_cvar_qae.py
dwave:     ; $(PY) 07_dwave_hedge/hedge_optimizer.py
candle:    ; $(PY) 08_fake_candle_qml/fake_candle.py

# Lessons: `make lessons` checks every reference solution; `make check L=01` grades your exercise.
lessons:   ; $(PY) lessons/academy.py selftest
check:     ; $(PY) lessons/academy.py check $(L)
