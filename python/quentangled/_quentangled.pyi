from collections.abc import Sequence
from os import PathLike
from typing import Literal

from matplotlib.axes import Axes

class Circuit:
    """A validated quantum circuit built from indexed qubit gates.

    Qubits are indexed from zero through ``num_qubits - 1``. Gate methods
    validate qubit indices and gate parameters as the circuit is built.
    """

    def __init__(self, num_qubits: int) -> None:
        """Create an empty circuit containing ``num_qubits`` qubits.

        Args:
            num_qubits: Number of qubits in the circuit.

        Raises:
            ValueError: If ``num_qubits`` is negative.
        """
    @property
    def num_qubits(self) -> int:
        """Return the number of qubits in the circuit.

        Returns:
            The circuit width.
        """
    def draw(self, output: Literal["text", "latex"] = "text") -> str:
        """Draw the circuit with qubit 0 on top and gates in insertion order.

        Args:
            output: ``"text"`` for a terminal diagram or ``"latex"`` for a
                Quantikz snippet to use with the LaTeX ``quantikz`` package.

        Returns:
            The diagram as a string.

        Raises:
            ValueError: If ``output`` is unsupported.
        """
    def x(self, target: int) -> None:
        """Apply an X (bit-flip) gate to a qubit.

        Args:
            target: Index of the target qubit.

        Raises:
            ValueError: If ``target`` is outside the circuit.
        """
    def y(self, target: int) -> None:
        """Apply a Y gate to a qubit.

        Args:
            target: Index of the target qubit.

        Raises:
            ValueError: If ``target`` is outside the circuit.
        """
    def z(self, target: int) -> None:
        """Apply a Z (phase-flip) gate to a qubit.

        Args:
            target: Index of the target qubit.

        Raises:
            ValueError: If ``target`` is outside the circuit.
        """
    def h(self, target: int) -> None:
        """Apply a Hadamard gate to a qubit.

        Args:
            target: Index of the target qubit.

        Raises:
            ValueError: If ``target`` is outside the circuit.
        """
    def phase(self, target: int, theta: float) -> None:
        """Apply a phase gate to a qubit.

        Args:
            target: Index of the target qubit.
            theta: Phase angle in radians.

        Raises:
            ValueError: If ``target`` is outside the circuit or ``theta`` is
                not finite.
        """
    def cnot(self, control: int, target: int) -> None:
        """Apply a controlled-NOT gate.

        Args:
            control: Index of the control qubit.
            target: Index of the target qubit.

        Raises:
            ValueError: If either index is outside the circuit or the control
                and target are the same qubit.
        """
    def cz(self, control: int, target: int) -> None:
        """Apply a controlled-Z gate.

        Args:
            control: Index of the control qubit.
            target: Index of the target qubit.

        Raises:
            ValueError: If either index is outside the circuit or the control
                and target are the same qubit.
        """
    def swap(self, q1: int, q2: int) -> None:
        """Swap the states of two qubits.

        Args:
            q1: Index of the first qubit.
            q2: Index of the second qubit.

        Raises:
            ValueError: If either index is outside the circuit or both indices
                refer to the same qubit.
        """
    def unitary(
        self,
        target: int,
        matrix: Sequence[complex],
        error_matrix: Sequence[complex] | None = None,
        duration_ns: float = 0.0,
    ) -> None:
        """Apply a custom 2x2 gate to one qubit.

        Matrix entries are supplied in row-major order. An optional error
        matrix is applied as the gate's error model. ``duration_ns`` is
        recorded for simulator duration estimates.

        Args:
            target: Index of the target qubit.
            matrix: Exactly four complex values representing the 2x2 gate
                matrix in row-major order.
            error_matrix: Optional four complex values representing the 2x2
                error matrix in row-major order.
            duration_ns: Gate duration in nanoseconds. Defaults to ``0.0``.

        Raises:
            ValueError: If a matrix does not contain exactly four complex
                values, ``target`` is outside the circuit, or a gate parameter
                is invalid.
        """

class ReadoutErrorRates:
    """Probabilities of misreporting a measured qubit in either direction."""

    def __init__(self, p_0_to_1: float = 0.0, p_1_to_0: float = 0.0) -> None:
        """Create a pair of rates, each defaulting to zero.

        Rates must be finite and in ``[0, 1]`` when the model is applied.
        """
    @property
    def p_0_to_1(self) -> float:
        """Probability of recording one when the measured bit is zero."""
    @property
    def p_1_to_0(self) -> float:
        """Probability of recording zero when the measured bit is one."""

class ReadoutErrorModel:
    """Independent readout error rates for final computational-basis measurements."""

    def __init__(
        self,
        default_rates: ReadoutErrorRates | None = None,
        qubits: dict[int, ReadoutErrorRates] | None = None,
    ) -> None:
        """Create a readout model with optional per-qubit overrides.

        Args:
            default_rates: Rates for qubits without an override. Defaults to zero.
            qubits: Dictionary of overrides keyed by zero-based qubit index.

        Raises:
            ValueError: If an override index is negative or exceeds the platform range.
        """

class SimulationResult:
    """Final state amplitudes and measurement probabilities from a simulation.

    A result describes one state-preparation error assignment. When state
    preparation errors are configured, ``Simulator.execute()`` may return
    multiple results, each with its own assignment and probability weight.

    Amplitudes and probabilities are ordered by computational-basis index.
    """

    @property
    def num_qubits(self) -> int:
        """Return the number of qubits represented by this result.

        Returns:
            The number of qubits in the simulated state.
        """
    def amplitudes(self) -> list[complex]:
        """Return the state-vector amplitudes.

        Amplitudes are ordered by computational-basis index, from ``0`` to
        ``2**num_qubits - 1``.

        Returns:
            A list of complex amplitudes, one for each basis state.
        """
    def probabilities(self) -> list[float]:
        """Return the measurement probability of every basis state.

        Probabilities are ordered by computational-basis index, from ``0`` to
        ``2**num_qubits - 1``.

        Returns:
            A list of probabilities, one for each basis state.
        """
    def readout_probabilities(self, model: ReadoutErrorModel) -> list[float]:
        """Return the recorded-outcome probabilities after applying a readout model.

        The distribution is conditional on this result's state preparation
        assignment and uses the same ordering as ``probabilities()``.

        Args:
            model: Readout error model to apply to this result.

        Returns:
            A list of probabilities in basis-state order, with qubit 0 at the
            least significant bit.

        Raises:
            ValueError: If a rate is non-finite or outside ``[0, 1]``, or an
                override references a qubit outside this result.
        """
    def probability(self, basis_state: int) -> float | None:
        """Return the probability of one computational-basis state.

        Args:
            basis_state: Integer index of the basis state. Valid indices range
                from ``0`` through ``2**num_qubits - 1``.

        Returns:
            The state's probability, or ``None`` if the index is negative or
            outside the range represented by this result.

        Raises:
            TypeError: If ``basis_state`` cannot be interpreted as an integer.
        """
    def probability_entropy(self) -> float:
        """Calculate the Shannon entropy of measurement probabilities in bits.

        Zero-probability states are ignored. A deterministic result has an
        entropy of ``0.0``.

        Returns:
            Shannon entropy in bits.
        """
    def nonzero_probabilities(self) -> list[tuple[str, float]]:
        """Return basis states with non-zero measurement probabilities.

        States are ordered by basis-state index. Each bit string is padded to
        exactly the number of qubits represented by this result.

        Returns:
            A list of ``(bit_string, probability)`` pairs.
        """
    def probability_at_least(self, threshold: float) -> list[tuple[str, float]]:
        """Return basis states whose probability meets a threshold.

        States are ordered by basis-state index. Each bit string is padded to
        exactly the number of qubits represented by this result.

        Args:
            threshold: Minimum probability to include, between ``0.0`` and
                ``1.0`` inclusive.

        Returns:
            A list of ``(bit_string, probability)`` pairs.

        Raises:
            ValueError: If ``threshold`` is not finite or is outside the
                inclusive range ``[0.0, 1.0]``.
        """
    def basis_states(self) -> list[tuple[str, float]]:
        """Return every basis state as a bit string with its probability.

        Each bit string is the binary representation of its basis-state index,
        padded to ``num_qubits`` characters. Pairs are returned in ascending
        basis-index order. Qubit 0 is the rightmost (least-significant) bit.

        Returns:
            A list of ``(bit_string, probability)`` pairs. Its length is
            ``2**num_qubits``.
        """
    def top_states(self, limit: int = 5) -> list[tuple[str, float]]:
        """Return the basis states with the highest probabilities.

        Results are ordered by descending probability. If states have equal
        probabilities, they are ordered by ascending basis-state index. States
        with zero probability may be included if there are fewer than
        ``limit`` higher-probability states.

        Args:
            limit: Maximum number of states to return. Defaults to ``5``.
                A value of ``0`` returns an empty list.

        Returns:
            Up to ``limit`` ``(bit_string, probability)`` pairs.

        Raises:
            TypeError: If ``limit`` cannot be interpreted as an integer.
            OverflowError: If ``limit`` is negative or exceeds the platform's
                integer range.
        """
    def plot_probabilities(
        self, *, top: int | None = None, include_zero: bool = False
    ) -> Axes:
        """Plot this result's measurement probabilities as a labeled bar chart.

        Install the ``plot`` extra with ``uv add "quentangled[plot]"``.
        With no ``top`` argument, states appear in basis-index order and the
        full basis must contain at most 32 states, even when zeros are hidden.

        Args:
            top: Display up to this many states in descending probability
                order, breaking ties by ascending basis-state index. Must be
                positive.
            include_zero: Include states whose probability is zero. Defaults
                to ``False``.

        Returns:
            The Matplotlib Axes containing the Seaborn chart.

        Raises:
            ValueError: If ``top`` is zero or the full basis exceeds 32 states
                and ``top`` is omitted.
            TypeError: If ``top`` cannot be interpreted as an integer.
            OverflowError: If ``top`` is negative or exceeds the platform range.
            ImportError: If Seaborn is missing.
        """
    @property
    def state_prep_errors(
        self,
    ) -> list[Literal["none", "x", "z"]]:
        """Return the state-preparation error applied to each qubit.

        Returns:
            A list containing ``"none"``, ``"x"``, or ``"z"`` for each qubit.
        """
    @property
    def state_prep_error_probability(self) -> float:
        """Return the probability weight of this error assignment.

        Returns:
            The probability of the state-preparation error assignment
            represented by this result.
        """

class Simulator:
    """A simulator configured for one execution engine and gate settings.

    Create a simulator with the default configuration or load configuration
    from a TOML file.
    """

    def __init__(self, config_path: str | PathLike[str] | None = None) -> None:
        """Create a simulator, optionally loading settings from a TOML file.

        Args:
            config_path: Optional path to a TOML configuration file. A string
                or path-like object is accepted. Defaults to ``None``.

        Raises:
            ValueError: If the configuration is invalid or the simulator cannot
                be created from it.
            RuntimeError: If the file cannot be read or parsed.
        """
    def execute(
        self,
        circuit: Circuit,
        initial_state: Sequence[tuple[complex, complex]] | None = None,
    ) -> list[SimulationResult]:
        """Execute a circuit for every applicable state-preparation assignment.

        Args:
            circuit: Circuit to simulate.
            initial_state: Optional sequence of ``(amplitude_0, amplitude_1)``
                pairs, one normalised single-qubit state per qubit. Defaults to
                all qubits in ``|0>``.

        Returns:
            A list of :class:`SimulationResult` objects, one for each
            non-zero-probability state-preparation error assignment.

        Raises:
            ValueError: If ``initial_state`` has the wrong size or contains a
                non-finite or non-normalised state, or if a state-preparation
                override refers to a qubit outside the circuit.
            RuntimeError: If the state vector or number of state preparation
                assignments exceeds platform limits, or if memory for the
                simulation cannot be reserved.
        """
    def estimated_duration_ns(self, circuit: Circuit) -> float:
        """Estimate a circuit's total duration in nanoseconds.

        The estimate uses configured gate durations; it does not measure
        wall-clock execution time.

        Args:
            circuit: Circuit whose duration should be estimated.

        Returns:
            Estimated duration in nanoseconds.
        """
