# Quickstart

## Install

Quentangled requires Python 3.14 or newer.

### With uv

Add Quentangled to your project.

```console
uv add quentangled
```

Run scripts in the project environment with `uv run python your_script.py`.

### With pip

Create a virtual environment.

```console
python -m venv .venv
```

Activate it on macOS or Linux.

```console
source .venv/bin/activate
```

On Windows Command Prompt, run `.venv\Scripts\activate.bat`. On PowerShell,
run `.\.venv\Scripts\Activate.ps1`.

Install Quentangled into the active environment.

```console
python -m pip install quentangled
```

## Create and run a circuit

This example prepares a Bell state, an entangled two-qubit state:

```python
from quentangled import Circuit, Simulator

circuit = Circuit(2)
circuit.h(0)
circuit.cnot(0, 1)

results = Simulator().execute(circuit)
print(results[0].probabilities())
```

The probabilities for basis states `00` and `11` are each `0.5`; the other two basis states have probability zero. `probabilities()` and `amplitudes()` are ordered by basis-state index. For two qubits, the entries correspond to `00`, `01`, `10`, and `11`.
Qubit 0 is the rightmost bit in each basis-state label.

Qubits are indexed from zero. Gates that refer to an invalid qubit or otherwise violate circuit constraints raise `ValueError`.

The Rust simulation runs without holding Python's global interpreter lock (GIL), so other Python threads can continue while `execute()` is computing. Execution uses a snapshot of the circuit taken when `execute()` is called. `execute()` returns a list of results, one per non-zero-probability state preparation error assignment. The default configuration produces one result.

To supply a custom product input state, pass a normalised `(amplitude_0, amplitude_1)` pair for each qubit:

```python
results = Simulator().execute(
    Circuit(1),
    initial_state=[(1 / 2**0.5, 1 / 2**0.5)],
)
```

This specifies each qubit independently and cannot represent an entangled initial state.

## Draw a circuit

Pass the circuit's diagram to `print` to view it in a terminal.

```python
print(circuit.draw())
```

```text
q0: -[H]---o--
           |
q1: ------[X]-
```

Qubits appear in index order from the top, and gates appear in the order they
were added from left to right. An `o` marks a control and paired `x` markers
indicate a swap. Phase gate labels show the angle in radians.

For LaTeX, use `circuit.draw("latex")` and paste the output into a document with
`\usepackage{quantikz}` in its preamble.

## Inspect a result

```python
result.num_qubits
result.amplitudes()
result.probability(0)
```

`probability(index)` returns `None` if the basis-state index is out of range.

## Plot measurement probabilities

Enable plotting with `uv add "quentangled[plot]"` in a uv project or
`python -m pip install "quentangled[plot]"` in an activated virtual environment.
If you are working in a checkout of this repository, run `uv sync --extra plot`.

The chart uses the measurement probabilities from one simulation result.
Seaborn draws the chart on Matplotlib axes, which you can customize or save.

```python
axes = results[0].plot_probabilities()
axes.figure.savefig("probabilities.png")
```

To display the chart from a script, call `matplotlib.pyplot.show()` after
creating it.

Bars are labeled with their probabilities. The default chart shows nonzero
states in basis-index order. Use `include_zero=True` to display zero-probability
states too. The full basis can contain at most 32 states when `top` is omitted,
even if some states have zero probability. For larger results, use
`results[0].plot_probabilities(top=10)` to show up to ten states in descending
probability order. Ties are ordered by ascending basis-state index.
