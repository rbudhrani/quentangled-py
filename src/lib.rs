use num_complex::Complex64;
use pyo3::exceptions::{PyOverflowError, PyRuntimeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::PyDict;
use quentangled::{
    Circuit, ConfigError, ReadoutErrorModel, ReadoutErrorRates, SimulationError, SimulationResult,
    Simulator, SimulatorConfig, StatePrepError,
};
use std::path::PathBuf;

// Gate name, first qubit, optional second qubit, optional phase angle.
type DrawingOperation = (&'static str, usize, Option<usize>, Option<f64>);

#[pyclass(name = "Circuit")]
/// A validated quantum circuit built from indexed qubit gates.
struct PyCircuit {
    inner: Circuit,
    // The Rust simulator does not expose its operation list.
    drawing_operations: Vec<DrawingOperation>,
}

#[pymethods]
impl PyCircuit {
    #[new]
    /// Create an empty circuit containing the requested number of qubits.
    ///
    /// Args:
    ///     num_qubits: Number of qubits in the circuit. Qubits are indexed
    ///         from zero through ``num_qubits - 1``.
    ///
    /// Returns:
    ///     A new empty :class:`Circuit`.
    ///
    /// Raises:
    ///     ValueError: If ``num_qubits`` is negative.
    fn new(#[pyo3(from_py_with = nonnegative_usize)] num_qubits: usize) -> Self {
        Self {
            inner: Circuit::new(num_qubits),
            drawing_operations: Vec::new(),
        }
    }

    #[getter]
    /// Get the number of qubits in this circuit.
    ///
    /// Returns:
    ///     The number of qubits as an integer.
    fn num_qubits(&self) -> usize {
        self.inner.num_qubits()
    }

    #[pyo3(signature = (output="text"))]
    /// Draw the circuit with qubit 0 on top and gates in insertion order.
    ///
    /// Args:
    ///     output: ``"text"`` for a terminal diagram or ``"latex"`` for a
    ///         Quantikz snippet to use with the LaTeX ``quantikz`` package.
    /// Returns:
    ///     The diagram as a string.
    /// Raises:
    ///     ValueError: If ``output`` is unsupported.
    fn draw(&self, py: Python<'_>, output: &str) -> PyResult<String> {
        py.import("quentangled._drawing")?
            .call_method1(
                "draw_circuit",
                (self.num_qubits(), &self.drawing_operations, output),
            )?
            .extract()
    }

    /// Apply an X (bit-flip) gate.
    ///
    /// Args:
    ///     target: Index of the qubit to operate on.
    ///
    /// Returns:
    ///     ``None``.
    ///
    /// Raises:
    ///     ValueError: If ``target`` is outside the circuit.
    fn x(&mut self, #[pyo3(from_py_with = nonnegative_usize)] target: usize) -> PyResult<()> {
        self.inner.x(target).map_err(circuit_error)?;
        self.drawing_operations.push(("X", target, None, None));
        Ok(())
    }

    /// Apply a Y gate.
    ///
    /// Args:
    ///     target: Index of the qubit to operate on.
    ///
    /// Returns:
    ///     ``None``.
    ///
    /// Raises:
    ///     ValueError: If ``target`` is outside the circuit.
    fn y(&mut self, #[pyo3(from_py_with = nonnegative_usize)] target: usize) -> PyResult<()> {
        self.inner.y(target).map_err(circuit_error)?;
        self.drawing_operations.push(("Y", target, None, None));
        Ok(())
    }

    /// Apply a Z (phase-flip) gate.
    ///
    /// Args:
    ///     target: Index of the qubit to operate on.
    ///
    /// Returns:
    ///     ``None``.
    ///
    /// Raises:
    ///     ValueError: If ``target`` is outside the circuit.
    fn z(&mut self, #[pyo3(from_py_with = nonnegative_usize)] target: usize) -> PyResult<()> {
        self.inner.z(target).map_err(circuit_error)?;
        self.drawing_operations.push(("Z", target, None, None));
        Ok(())
    }

    /// Apply a Hadamard gate.
    ///
    /// Args:
    ///     target: Index of the qubit to operate on.
    ///
    /// Returns:
    ///     ``None``.
    ///
    /// Raises:
    ///     ValueError: If ``target`` is outside the circuit.
    fn h(&mut self, #[pyo3(from_py_with = nonnegative_usize)] target: usize) -> PyResult<()> {
        self.inner.h(target).map_err(circuit_error)?;
        self.drawing_operations.push(("H", target, None, None));
        Ok(())
    }

    /// Apply a phase gate.
    ///
    /// Args:
    ///     target: Index of the qubit to operate on.
    ///     theta: Phase angle in radians.
    ///
    /// Returns:
    ///     ``None``.
    ///
    /// Raises:
    ///     ValueError: If ``target`` is outside the circuit or ``theta`` is
    ///         not finite.
    fn phase(
        &mut self,
        #[pyo3(from_py_with = nonnegative_usize)] target: usize,
        theta: f64,
    ) -> PyResult<()> {
        self.inner.phase(target, theta).map_err(circuit_error)?;
        self.drawing_operations
            .push(("P", target, None, Some(theta)));
        Ok(())
    }

    #[pyo3(signature = (target, matrix, error_matrix=None, duration_ns=0.0))]
    /// Apply a custom 2x2 gate to one qubit.
    ///
    /// Matrix entries are supplied in row-major order. If ``error_matrix`` is
    /// supplied, it is applied as the gate's error model. ``duration_ns`` is
    /// recorded for simulator duration estimates.
    ///
    /// Args:
    ///     target: Index of the qubit to operate on.
    ///     matrix: Four complex values representing the 2x2 gate matrix in
    ///         row-major order.
    ///     error_matrix: Optional four complex values representing a 2x2
    ///         error matrix in row-major order. Defaults to ``None``.
    ///     duration_ns: Gate duration in nanoseconds. Defaults to ``0.0``.
    ///
    /// Returns:
    ///     ``None``.
    ///
    /// Raises:
    ///     ValueError: If either matrix does not contain exactly four complex
    ///         values, if ``target`` is outside the circuit, or if the gate
    ///         parameters are invalid.
    fn unitary(
        &mut self,
        #[pyo3(from_py_with = nonnegative_usize)] target: usize,
        matrix: &Bound<'_, PyAny>,
        error_matrix: Option<&Bound<'_, PyAny>>,
        duration_ns: f64,
    ) -> PyResult<()> {
        let matrix = matrix_array(matrix)?;
        let error_matrix = error_matrix.map(matrix_array).transpose()?;
        self.inner
            .unitary(target, matrix, error_matrix, duration_ns)
            .map_err(circuit_error)?;
        self.drawing_operations.push(("U", target, None, None));
        Ok(())
    }

    /// Apply a controlled-NOT (CNOT) gate.
    ///
    /// Args:
    ///     control: Index of the control qubit.
    ///     target: Index of the target qubit.
    ///
    /// Returns:
    ///     ``None``.
    ///
    /// Raises:
    ///     ValueError: If either qubit is outside the circuit or the control
    ///         and target are the same qubit.
    fn cnot(
        &mut self,
        #[pyo3(from_py_with = nonnegative_usize)] control: usize,
        #[pyo3(from_py_with = nonnegative_usize)] target: usize,
    ) -> PyResult<()> {
        self.inner.cnot(control, target).map_err(circuit_error)?;
        self.drawing_operations
            .push(("CX", control, Some(target), None));
        Ok(())
    }

    /// Apply a controlled-Z (CZ) gate.
    ///
    /// Args:
    ///     control: Index of the control qubit.
    ///     target: Index of the target qubit.
    ///
    /// Returns:
    ///     ``None``.
    ///
    /// Raises:
    ///     ValueError: If either qubit is outside the circuit or the control
    ///         and target are the same qubit.
    fn cz(
        &mut self,
        #[pyo3(from_py_with = nonnegative_usize)] control: usize,
        #[pyo3(from_py_with = nonnegative_usize)] target: usize,
    ) -> PyResult<()> {
        self.inner.cz(control, target).map_err(circuit_error)?;
        self.drawing_operations
            .push(("CZ", control, Some(target), None));
        Ok(())
    }

    /// Swap the states of two qubits.
    ///
    /// Args:
    ///     q1: Index of the first qubit.
    ///     q2: Index of the second qubit.
    ///
    /// Returns:
    ///     ``None``.
    ///
    /// Raises:
    ///     ValueError: If either qubit is outside the circuit or both indices
    ///         refer to the same qubit.
    fn swap(
        &mut self,
        #[pyo3(from_py_with = nonnegative_usize)] q1: usize,
        #[pyo3(from_py_with = nonnegative_usize)] q2: usize,
    ) -> PyResult<()> {
        self.inner.swap(q1, q2).map_err(circuit_error)?;
        self.drawing_operations.push(("SWAP", q1, Some(q2), None));
        Ok(())
    }
}

#[pyclass(name = "ReadoutErrorRates", module = "quentangled", frozen)]
/// Probabilities of misreporting a measured qubit in either direction.
/// Both rates default to zero and must be finite and in ``[0, 1]`` when
/// the model is applied.
///
/// Args:
///     p_0_to_1: Probability of recording one when the measured bit is zero.
///     p_1_to_0: Probability of recording zero when the measured bit is one.
struct PyReadoutErrorRates {
    inner: ReadoutErrorRates,
}

#[pymethods]
impl PyReadoutErrorRates {
    #[new]
    #[pyo3(signature = (p_0_to_1=0.0, p_1_to_0=0.0))]
    fn new(p_0_to_1: f64, p_1_to_0: f64) -> Self {
        Self {
            inner: ReadoutErrorRates { p_0_to_1, p_1_to_0 },
        }
    }

    #[getter]
    /// Probability of recording one when the measured bit is zero.
    fn p_0_to_1(&self) -> f64 {
        self.inner.p_0_to_1
    }

    #[getter]
    /// Probability of recording zero when the measured bit is one.
    fn p_1_to_0(&self) -> f64 {
        self.inner.p_1_to_0
    }
}

#[pyclass(name = "ReadoutErrorModel", module = "quentangled", frozen)]
/// Independent readout error rates for final computational-basis measurements.
///
/// Args:
///     default_rates: Rates for qubits without an override. Defaults to zero.
///     qubits: Dictionary of overrides keyed by zero-based qubit index.
///
/// Raises:
///     ValueError: If an override index is negative or exceeds the platform range.
struct PyReadoutErrorModel {
    inner: ReadoutErrorModel,
}

#[pymethods]
impl PyReadoutErrorModel {
    #[new]
    #[pyo3(signature = (default_rates=None, qubits=None))]
    fn new(
        default_rates: Option<&PyReadoutErrorRates>,
        qubits: Option<&Bound<'_, PyDict>>,
    ) -> PyResult<Self> {
        let mut inner = ReadoutErrorModel::default();
        if let Some(default_rates) = default_rates {
            inner.default_rates = default_rates.inner;
        }
        if let Some(qubits) = qubits {
            // Index conversion can call Python while the input dictionary is shared.
            for (index, rates) in qubits.copy()?.iter() {
                let index = index.extract::<usize>().map_err(|error| {
                    if error.is_instance_of::<PyOverflowError>(index.py()) {
                        PyValueError::new_err(
                            "readout override index is outside the platform range",
                        )
                    } else {
                        error
                    }
                })?;
                let rates = rates.extract::<PyRef<'_, PyReadoutErrorRates>>()?;
                inner.qubits.insert(index, rates.inner);
            }
        }
        Ok(Self { inner })
    }
}

#[pyclass(name = "SimulationResult")]
/// Final state amplitudes and measurement probabilities from a simulation.
struct PySimulationResult {
    inner: SimulationResult,
}

impl PySimulationResult {
    fn indexed_probabilities(&self) -> impl Iterator<Item = (usize, f64)> + '_ {
        self.inner
            .amplitudes()
            .iter()
            .map(Complex64::norm_sqr)
            .enumerate()
    }

    fn labeled_basis_states(
        &self,
        states: impl IntoIterator<Item = (usize, f64)>,
    ) -> Vec<(String, f64)> {
        let width = self.inner.num_qubits();
        states
            .into_iter()
            .map(|(index, probability)| (format!("{index:0width$b}", width = width), probability))
            .collect()
    }
}

#[pymethods]
impl PySimulationResult {
    #[getter]
    /// Get the number of qubits represented by this result.
    ///
    /// Returns:
    ///     The number of qubits as an integer.
    fn num_qubits(&self) -> usize {
        self.inner.num_qubits()
    }

    /// Return the state-vector amplitudes.
    ///
    /// Amplitudes are ordered by basis-state index, from zero to
    /// ``2**num_qubits - 1``.
    ///
    /// Returns:
    ///     A list of complex amplitudes.
    fn amplitudes(&self) -> Vec<Complex64> {
        self.inner.amplitudes().to_vec()
    }

    /// Return measurement probabilities for every basis state.
    ///
    /// Probabilities are ordered by basis-state index, from zero to
    /// ``2**num_qubits - 1``.
    ///
    /// Returns:
    ///     A list of floating-point probabilities.
    fn probabilities(&self) -> Vec<f64> {
        self.inner.probabilities()
    }

    /// Return the recorded-outcome probabilities after applying a readout model.
    ///
    /// The distribution is conditional on this result's state preparation
    /// assignment and uses the same ordering as ``probabilities()``.
    ///
    /// Args:
    ///     model: Readout error model to apply to this result.
    ///
    /// Returns:
    ///     A list of probabilities in basis-state order, with qubit 0 at the
    ///     least significant bit.
    ///
    /// Raises:
    ///     ValueError: If a rate is non-finite or outside ``[0, 1]``, or an
    ///         override references a qubit outside this result.
    fn readout_probabilities(
        &self,
        py: Python<'_>,
        model: &PyReadoutErrorModel,
    ) -> PyResult<Vec<f64>> {
        py.detach(|| self.inner.readout_probabilities(&model.inner))
            .map_err(|error| PyValueError::new_err(error.to_string()))
    }

    /// Return the probability of one basis state.
    ///
    /// Args:
    ///     basis_state: Integer index of the computational basis state.
    ///
    /// Returns:
    ///     The state's probability, or ``None`` if ``basis_state`` is outside
    ///     the range represented by this result.
    /// Raises:
    ///     TypeError: If ``basis_state`` cannot be interpreted as an integer.
    fn probability(
        &self,
        #[pyo3(from_py_with = probability_index)] basis_state: Option<usize>,
    ) -> Option<f64> {
        basis_state.and_then(|index| self.inner.probability(index))
    }

    /// Calculate the Shannon entropy of the measurement probabilities in bits.
    ///
    /// Zero-probability states are ignored. A deterministic result has an
    /// entropy of ``0.0``.
    ///
    /// Returns:
    ///     Shannon entropy in bits.
    fn probability_entropy(&self) -> f64 {
        self.inner
            .probabilities()
            .into_iter()
            .filter(|probability| *probability > 0.0)
            .map(|probability| -probability * probability.log2())
            .sum()
    }

    /// Return basis states with non-zero measurement probabilities.
    ///
    /// States are ordered by basis-state index. Each bit string is padded to
    /// exactly the number of qubits represented by this result.
    ///
    /// Returns:
    ///     A list of ``(bit_string, probability)`` pairs.
    fn nonzero_probabilities(&self) -> Vec<(String, f64)> {
        self.labeled_basis_states(
            self.indexed_probabilities()
                .filter(|(_, probability)| *probability > 0.0),
        )
    }

    /// Return basis states whose measurement probability meets a threshold.
    ///
    /// States are ordered by basis-state index. Each bit string is padded to
    /// exactly the number of qubits represented by this result.
    ///
    /// Args:
    ///     threshold: Minimum probability to include, between ``0.0`` and
    ///         ``1.0`` inclusive.
    ///
    /// Returns:
    ///     A list of ``(bit_string, probability)`` pairs.
    ///
    /// Raises:
    ///     ValueError: If ``threshold`` is not finite or is outside the
    ///         inclusive range ``[0.0, 1.0]``.
    fn probability_at_least(&self, threshold: f64) -> PyResult<Vec<(String, f64)>> {
        if !threshold.is_finite() || !(0.0..=1.0).contains(&threshold) {
            return Err(PyValueError::new_err(
                "threshold must be between 0.0 and 1.0 inclusive",
            ));
        }

        Ok(self.labeled_basis_states(
            self.indexed_probabilities()
                .filter(|(_, probability)| *probability >= threshold),
        ))
    }

    #[getter]
    /// Get the state preparation error applied to each qubit.
    ///
    /// Returns:
    ///     A list containing ``"none"``, ``"x"``, or ``"z"`` for each qubit.
    fn state_prep_errors(&self) -> Vec<&'static str> {
        self.inner
            .state_prep_errors()
            .iter()
            .map(|error| match error {
                StatePrepError::NoError => "none",
                StatePrepError::X => "x",
                StatePrepError::Z => "z",
            })
            .collect()
    }

    #[getter]
    /// Get the probability of this state preparation error assignment.
    fn state_prep_error_probability(&self) -> f64 {
        self.inner.state_prep_error_probability()
    }

    /// Return every computational-basis state and its measurement probability.
    ///
    /// The returned pairs are ordered by basis-state index. For `n` qubits,
    /// each bit string is padded to exactly `n` characters. Basis index zero
    /// corresponds to `"00...0"` and index `2^n - 1` corresponds to
    /// `"11...1"`. Qubit 0 is the rightmost (least-significant) bit.
    ///
    /// Returns:
    ///     A list of `(bit_string, probability)` pairs.
    fn basis_states(&self) -> Vec<(String, f64)> {
        self.labeled_basis_states(self.indexed_probabilities())
    }

    #[pyo3(signature = (limit=5))]
    /// Return the states with the highest measurement probabilities.
    ///
    /// States are ranked in descending probability order. When probabilities
    /// are tied, basis indices are ordered from lowest to highest. Zero
    /// probabilities are included if they fit within `limit`.
    ///
    /// Args:
    ///     limit: Maximum number of states to return. Defaults to `5`.
    ///
    /// Returns:
    ///     A list of `(bit_string, probability)` pairs.
    ///
    /// Raises:
    ///     TypeError: If `limit` is not an integer.
    ///     OverflowError: If `limit` is negative or exceeds the platform range.
    fn top_states(&self, limit: usize) -> Vec<(String, f64)> {
        if limit == 0 {
            return Vec::new();
        }

        let mut states: Vec<_> = self.indexed_probabilities().collect();
        let rank = |(left_index, left_probability): &(usize, f64),
                    (right_index, right_probability): &(usize, f64)| {
            right_probability
                .total_cmp(left_probability)
                .then_with(|| left_index.cmp(right_index))
        };

        if limit < states.len() {
            states.select_nth_unstable_by(limit, rank);
            states.truncate(limit);
        }
        states.sort_unstable_by(rank);
        self.labeled_basis_states(states)
    }

    #[pyo3(signature = (*, top=None, include_zero=false))]
    /// Plot this result's measurement probabilities as a labeled bar chart.
    ///
    /// Install the ``plot`` extra with ``uv add "quentangled[plot]"``.
    /// With no ``top`` argument, states appear in basis-index order and the
    /// full basis must contain at most 32 states, even when zeros are hidden.
    ///
    /// Args:
    ///     top: Display up to this many states in descending probability order,
    ///         breaking ties by ascending basis-state index. Must be positive.
    ///     include_zero: Include states whose probability is zero. Defaults to
    ///         ``False``.
    /// Returns:
    ///     The Matplotlib Axes containing the Seaborn chart.
    /// Raises:
    ///     ValueError: If ``top`` is zero or the full basis exceeds 32 states
    ///         and ``top`` is omitted.
    ///     TypeError: If ``top`` cannot be interpreted as an integer.
    ///     OverflowError: If ``top`` is negative or exceeds the platform range.
    ///     ImportError: If Seaborn is missing.
    fn plot_probabilities(
        slf: PyRef<'_, Self>,
        py: Python<'_>,
        top: Option<usize>,
        include_zero: bool,
    ) -> PyResult<Py<PyAny>> {
        py.import("quentangled._plotting")?
            .call_method1("plot_probabilities", (slf, top, include_zero))
            .map(Bound::unbind)
    }

    /// Return a concise textual representation of this simulation result.
    ///
    /// The representation includes the qubit count, the highest-probability
    /// basis states, and the state-preparation error probability when it is
    /// not `1.0`. Probabilities are formatted with six significant digits.
    ///
    /// Returns:
    ///     A readable string summarizing the result.
    fn __repr__(&self) -> String {
        let qubit_label = if self.inner.num_qubits() == 1 {
            "qubit"
        } else {
            "qubits"
        };

        let states: Vec<String> = self
            .top_states(5)
            .into_iter()
            .filter(|(_, probability)| *probability > 0.0)
            .map(|(bitstring, probability)| format!("{bitstring}: {probability:.6}"))
            .collect();

        let probability_summary = if states.is_empty() {
            "(no non-zero probabilities)".to_string()
        } else {
            states.join(", ")
        };

        let error_probability = self.inner.state_prep_error_probability();
        if error_probability < 1.0 {
            format!(
                "SimulationResult({} {}, error_probability={:.6}, probabilities=[{}])",
                self.inner.num_qubits(),
                qubit_label,
                error_probability,
                probability_summary,
            )
        } else {
            format!(
                "SimulationResult({} {}, probabilities=[{}])",
                self.inner.num_qubits(),
                qubit_label,
                probability_summary,
            )
        }
    }
}

#[pyclass(name = "Simulator")]
/// Simulator configured for one execution engine and set of gate parameters.
struct PySimulator {
    inner: Simulator,
}

#[pymethods]
impl PySimulator {
    #[new]
    #[pyo3(signature = (config_path=None))]
    /// Create a simulator, optionally loading settings from a TOML file.
    ///
    /// With no path, the simulator uses the default configuration.
    ///
    /// Args:
    ///     config_path: Optional path to a TOML configuration file. Accepts a
    ///         string or path-like object. Defaults to ``None``.
    ///
    /// Returns:
    ///     A configured :class:`Simulator`.
    ///
    /// Raises:
    ///     ValueError: If the configuration contains invalid settings or the
    ///         simulator cannot be created from them.
    ///     RuntimeError: If the file cannot be read or parsed.
    fn new(config_path: Option<PathBuf>) -> PyResult<Self> {
        let config = match config_path {
            Some(path) => SimulatorConfig::from_file(path).map_err(|error| {
                if error.downcast_ref::<ConfigError>().is_some() {
                    PyValueError::new_err(error.to_string())
                } else {
                    PyRuntimeError::new_err(format!("could not load simulator config: {error}"))
                }
            })?,
            None => SimulatorConfig::default(),
        };
        let inner =
            Simulator::new(config).map_err(|error| PyValueError::new_err(error.to_string()))?;
        Ok(Self { inner })
    }

    /// Execute a circuit for every possible state preparation error assignment.
    ///
    /// Args:
    ///     circuit: Circuit to simulate.
    ///     initial_state: Optional sequence of ``(amplitude_0, amplitude_1)``
    ///         pairs, one normalised single-qubit state per qubit. Defaults
    ///         to all qubits in ``|0>``.
    ///
    /// Returns:
    ///     A list of :class:`SimulationResult` objects, one for each
    ///     non-zero-probability state preparation error assignment.
    ///
    /// Raises:
    ///     ValueError: If ``initial_state`` has the wrong number of qubits or
    ///         contains a non-finite or non-normalised state, or if a
    ///         state-preparation override refers to a qubit outside the circuit.
    ///     RuntimeError: If the state vector or number of state preparation
    ///         assignments exceeds platform limits, or if memory for the
    ///         simulation cannot be reserved.
    ///
    /// The Rust simulation runs without holding Python's GIL, allowing other
    /// Python threads to run while the circuit is executing.
    #[pyo3(signature = (circuit, initial_state=None))]
    fn execute(
        &self,
        py: Python<'_>,
        circuit: PyRef<'_, PyCircuit>,
        initial_state: Option<Vec<(Complex64, Complex64)>>,
    ) -> PyResult<Vec<PySimulationResult>> {
        let simulator = self.inner.clone();
        let circuit_snapshot = circuit.inner.clone();
        drop(circuit);

        py.detach(move || simulator.execute(&circuit_snapshot, initial_state.as_deref()))
            .map(|results| {
                results
                    .into_iter()
                    .map(|inner| PySimulationResult { inner })
                    .collect()
            })
            .map_err(simulation_error)
    }

    /// Estimate a circuit's total duration.
    ///
    /// The estimate is based on the configured durations of the gates in the
    /// circuit; it does not measure wall-clock execution time.
    ///
    /// Args:
    ///     circuit: Circuit whose duration should be estimated.
    ///
    /// Returns:
    ///     Estimated duration in nanoseconds as a floating-point number.
    fn estimated_duration_ns(&self, circuit: PyRef<'_, PyCircuit>) -> f64 {
        self.inner.estimated_duration_ns(&circuit.inner)
    }
}

fn matrix_array(matrix: &Bound<'_, PyAny>) -> PyResult<[Complex64; 4]> {
    // Extract explicitly because PyO3 does not accept Vec<Complex64> as a direct argument.
    let matrix: Vec<Complex64> = matrix.extract()?;
    matrix.try_into().map_err(|matrix: Vec<Complex64>| {
        PyValueError::new_err(format!(
            "a 2x2 matrix must contain exactly 4 complex values, got {}",
            matrix.len()
        ))
    })
}

fn nonnegative_usize(value: &Bound<'_, PyAny>) -> PyResult<usize> {
    match value.extract::<usize>() {
        Ok(index) => Ok(index),
        Err(error) => {
            if value.is_instance_of::<pyo3::types::PyInt>() && value.lt(0)? {
                Err(PyValueError::new_err("value must be non-negative"))
            } else {
                Err(error)
            }
        }
    }
}

fn probability_index(value: &Bound<'_, PyAny>) -> PyResult<Option<usize>> {
    match value.extract::<usize>() {
        Ok(index) => Ok(Some(index)),
        Err(error)
            if value.is_instance_of::<pyo3::types::PyInt>()
                && error.is_instance_of::<PyOverflowError>(value.py()) =>
        {
            Ok(None)
        }
        Err(error) => Err(error),
    }
}

fn circuit_error(error: quentangled::CircuitError) -> PyErr {
    PyValueError::new_err(error.to_string())
}

fn simulation_error(error: SimulationError) -> PyErr {
    match error {
        SimulationError::InitialStateQubitCountMismatch { .. }
        | SimulationError::InvalidInitialQubitState { .. }
        | SimulationError::StatePrepErrorQubitOutOfRange { .. } => {
            PyValueError::new_err(error.to_string())
        }
        SimulationError::StatePrepPermutationCountOverflow
        | SimulationError::StateVectorSizeOverflow { .. }
        | SimulationError::AllocationFailed { .. } => PyRuntimeError::new_err(error.to_string()),
    }
}

#[pymodule]
fn _quentangled(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_class::<PyCircuit>()?;
    module.add_class::<PyReadoutErrorRates>()?;
    module.add_class::<PyReadoutErrorModel>()?;
    module.add_class::<PySimulationResult>()?;
    module.add_class::<PySimulator>()?;
    Ok(())
}
