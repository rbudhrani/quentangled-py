# Simulator configuration

`Simulator` optionally accepts a path to a TOML file. The file can configure the execution engine, state-preparation error probabilities, and per-gate duration and rotation-angle error:

```toml
[engine]
parallel_threshold = 1

[state_prep_error]
p = 0.98
p_x = 0.01
p_z = 0.01

[state_prep_error.qubits."1"]
p = 0.9
p_x = 0.05
p_z = 0.05

[gates.x]
time_ns = 25.0
rot_angle_err_rad = 0.2

[gates.cnot]
time_ns = 150.0
```

Load the settings when creating a simulator:

```python
from quentangled import Circuit, Simulator

circuit = Circuit(2)
circuit.h(0)
circuit.cnot(0, 1)

simulator = Simulator("quentangled.toml")
results = simulator.execute(circuit)
print("Estimated duration (ns):", simulator.estimated_duration_ns(circuit))
```

The simulator uses default settings when no path is supplied. Invalid values raise `ValueError`; file access or parsing failures raise `RuntimeError`. Duration estimates are reported in nanoseconds. The default state-preparation probabilities `p`, `p_x`, and `p_z` must be finite values in `[0, 1]` that sum to one. Optional `[state_prep_error.qubits."<index>"]` tables use zero-based qubit indices to override those defaults; each override must also contain valid probabilities that sum to one. Qubits without an override use the defaults, and an override for a qubit outside the circuit raises `ValueError` during execution. `execute()` returns one result per non-zero-probability assignment; each result exposes `state_prep_errors` (`"none"`, `"x"`, or `"z"` per qubit) and `state_prep_error_probability`.
