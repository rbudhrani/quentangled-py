from collections.abc import Sequence
from os import PathLike
from typing import Literal

class Circuit:
    """Validated quantum circuit built from indexed qubit gates."""

    def __init__(self, num_qubits: int) -> None: ...
    @property
    def num_qubits(self) -> int: ...
    def x(self, target: int) -> None: ...
    def y(self, target: int) -> None: ...
    def z(self, target: int) -> None: ...
    def h(self, target: int) -> None: ...
    def phase(self, target: int, theta: float) -> None: ...
    def cnot(self, control: int, target: int) -> None: ...
    def cz(self, control: int, target: int) -> None: ...
    def swap(self, q1: int, q2: int) -> None: ...
    def unitary(
        self,
        target: int,
        matrix: Sequence[complex],
        error_matrix: Sequence[complex] | None = None,
        duration_ns: float = 0.0,
    ) -> None: ...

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
    def probability(self, basis_state: int) -> float | None:
        """Return the probability of one computational-basis state.

        Args:
            basis_state: Integer index of the basis state. Valid indices range
                from ``0`` through ``2**num_qubits - 1``.

        Returns:
            The state's probability, or ``None`` if the index is negative or
            outside the range represented by this result.

        Raises:
            TypeError: If ``basis_state`` is not an integer.
            OverflowError: If the index cannot be represented by the platform.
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
        basis-index order.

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
    """Simulator configured for one execution engine and gate settings."""

    def __init__(self, config_path: str | PathLike[str] | None = None) -> None: ...
    def execute(
        self,
        circuit: Circuit,
        initial_state: Sequence[tuple[complex, complex]] | None = None,
    ) -> list[SimulationResult]: ...
    def estimated_duration_ns(self, circuit: Circuit) -> float: ...
