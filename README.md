# Quentangled
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![CI](https://github.com/rbudhrani/quentangled-py/actions/workflows/ci.yml/badge.svg)](https://github.com/rbudhrani/quentangled-py/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/quentangled?cacheSeconds=300)](https://pypi.org/project/quentangled/)
[![Python versions](https://img.shields.io/pypi/pyversions/quentangled?cacheSeconds=300)](https://pypi.org/project/quentangled/)
[![Documentation](https://img.shields.io/badge/docs-online-blue)](https://rbudhrani.github.io/quentangled-py/)

A high-performance, multithreaded state vector based quantum circuit simulator for Python, powered by a core Rust backend. Designed for speed, thread safety, and a clean, familiar developer experience.

## 🚀 Installation
This package is built with PyO3 and managed via `maturin`.
To build and install it locally for development:
```zsh
uv run maturin develop
```

## 💻 Usage
Here is how to build a simple Bell state generator and extract measurement probabilities:
```python
from quentangled import Circuit, Simulator

# Initialise a circuit with 2 qubits
circuit = Circuit(2)

# Apply a Hadamard gate to qubit 0 to create superposition
circuit.h(0)

# Apply a CNOT gate with control 0 and target 1 to entangle them
circuit.cnot(0, 1)

results = Simulator().execute(circuit)
print("State probabilities:", results[0].probabilities())
```

### Readout errors

Use `result.readout_probabilities(model)` to calculate the probabilities of recorded outcomes after a simulation. 
Set `p_0_to_1` for the chance of recording `1` when the measured bit is `0`, and `p_1_to_0` for the reverse. 
Both rates must be finite and in `[0, 1]`. 
Per-qubit rates override the shared defaults, which are zero when omitted.

```python
from quentangled import Circuit, ReadoutErrorModel, ReadoutErrorRates, Simulator

result = Simulator().execute(Circuit(2))[0]
model = ReadoutErrorModel(
    default_rates=ReadoutErrorRates(p_0_to_1=0.02, p_1_to_0=0.08),
    qubits={1: ReadoutErrorRates(p_0_to_1=0.04, p_1_to_0=0.10)},
)
print(result.readout_probabilities(model))
```

The returned list uses the same basis-state order as `probabilities()`, with qubit 0 at the least significant bit. The calculation uses the existing result and leaves its amplitudes and `probabilities()` intact. With state-preparation errors enabled, each recorded-outcome distribution is conditional on its result's assignment. To combine results, weight each distribution by its `state_prep_error_probability` and sum them element by element.

## Configuration
Gate durations, rotation-angle errors, and state-preparation error probabilities can be set in a TOML file:
```toml
[gates.x]
time_ns = 25.0
rot_angle_err_rad = 0.2

[gates.cnot]
time_ns = 150.0

[state_prep_error.qubits."1"]
p = 0.9
p_x = 0.05
p_z = 0.05
```

Pass the file path when creating the simulator:
```python
# Create a simulatorinstance with the configuration file
simulator = Simulator("quentangled.toml")

# Then run the circuit created (e.g. the one created above)
results = simulator.execute(circuit)

print("Estimated duration (ns):", simulator.estimated_duration_ns(circuit))
print("State probabilities:", results[0].probabilities())
```

`execute()` returns one `SimulationResult` for each non-zero-probability state-preparation error assignment. With the default configuration there is one result. Configure `p`, `p_x`, and `p_z` in `[state_prep_error]` to set default per-qubit probabilities of no error, an X error, and a Z error. Optional `[state_prep_error.qubits."<index>"]` tables override those defaults for individual zero-based qubit indices. Each result reports its per-qubit assignment and probability.

## 🛠️ Contributing
To contribute to this project, please open an issue and then create a pull request from it. To trigger the automated release job of the pipeline, the commits in the `main` branch must follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/). `release-please` parses commits using this specification and then decides whether the MAJOR, MINOR or PATCH version should be updated and updates the `CHANGELOG` using the commits as descriptions, so the commit message is very important. Before merging the PR ensure that the squashed commit message follows the conventional commit convention. `release-please` opens up a release pull request that is updated with the latest commits in `main`. Once this pull request is merged, a new tag is created along with a corresponding GitHub release.

The following commits will result in a version bump:
1. **fix:** a commit of the _type_ `fix` patches a bug in your codebase (this correlates with [`PATCH`](http://semver.org/#summary) in Semantic Versioning).
2. **feat:** a commit of the _type_ `feat` introduces a new feature to the codebase (this correlates with [`MINOR`](http://semver.org/#summary) in Semantic Versioning).
3. **BREAKING CHANGE:** a commit that has a footer `BREAKING CHANGE:`, or appends a `!` after the type/scope, introduces a breaking API change (correlating with [`MAJOR`](http://semver.org/#summary) in Semantic Versioning).
A BREAKING CHANGE can be part of commits of any _type_.
4. _types_ other than `fix:` and `feat:` are allowed, for example [@commitlint/config-conventional](https://github.com/conventional-changelog/commitlint/tree/master/%40commitlint/config-conventional) (based on the [Angular convention](https://github.com/angular/angular/blob/22b96b9/CONTRIBUTING.md#-commit-message-guidelines)) recommends `build:`, `chore:`,
  `ci:`, `docs:`, `style:`, `refactor:`, `perf:`, `test:`, and others..
5. _footers_ other than `BREAKING CHANGE: <description>` may be provided and follow a convention similar to
  [git trailer format](https://git-scm.com/docs/git-interpret-trailers).

Additional types are not mandated by the Conventional Commits specification, and have no implicit effect in Semantic Versioning (unless they include a BREAKING CHANGE).