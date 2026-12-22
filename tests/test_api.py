import math
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from quentangled import Circuit, ReadoutErrorModel, ReadoutErrorRates, Simulator


class CircuitApiTests(unittest.TestCase):
    def assert_probability_almost_equal(self, result, basis_state, expected):
        probability = result.probability(basis_state)
        if probability is None:
            self.fail(f"basis state {basis_state} is out of range")
        self.assertAlmostEqual(probability, expected)

    def test_bell_state_results_in_entanglement(self):
        circuit = Circuit(2)
        circuit.h(0)
        circuit.cnot(0, 1)

        result = Simulator().execute(circuit)[0]

        self.assertEqual(result.num_qubits, 2)
        self.assert_probability_almost_equal(result, 0, 0.5)
        self.assert_probability_almost_equal(result, 3, 0.5)
        self.assert_probability_almost_equal(result, 1, 0.0)
        self.assertEqual(len(result.amplitudes()), 4)

    def test_draw_bell_state(self):
        circuit = Circuit(2)
        circuit.h(0)
        circuit.cnot(0, 1)

        self.assertEqual(
            circuit.draw(),
            "q0: -[H]---o--\n           |\nq1: ------[X]-",
        )

    def test_draw_connects_nonadjacent_qubits_and_preserves_control_direction(self):
        circuit = Circuit(3)
        circuit.cz(2, 0)
        circuit.swap(2, 0)

        self.assertEqual(
            circuit.draw().splitlines(),
            [
                "q0: -[Z]--x-",
                "      |   |",
                "q1: --+---+-",
                "      |   |",
                "q2: --o---x-",
            ],
        )
        self.assertEqual(
            circuit.draw("latex").splitlines(),
            [
                r"\begin{quantikz}",
                r"\lstick{$q_{0}$} & \gate{Z} & \swap{2} & \\",
                r"\lstick{$q_{1}$} &  &  & \\",
                r"\lstick{$q_{2}$} & \ctrl{-2} & \targX{} &",
                r"\end{quantikz}",
            ],
        )

    def test_draw_updates_only_after_a_gate_is_accepted(self):
        circuit = Circuit(1)
        self.assertEqual(circuit.draw(), "q0: -----")
        with self.assertRaises(ValueError):
            circuit.phase(0, math.nan)
        circuit.phase(0, -0.5)
        circuit.unitary(0, [1, 0, 0, 1])
        self.assertEqual(circuit.draw(), "q0: -[P(-0.5)]--[U]-")
        self.assertIn(r"\gate{P(-0.5)} & \gate{U}", circuit.draw("latex"))
        self.assertEqual(Circuit(0).draw(), "Empty circuit (0 qubits)")

    def test_probability_summaries_for_bell_state(self):
        circuit = Circuit(2)
        circuit.h(0)
        circuit.cnot(0, 1)
        result = Simulator().execute(circuit)[0]

        self.assertAlmostEqual(result.probability_entropy(), 1.0)
        nonzero = result.nonzero_probabilities()
        self.assertEqual([state for state, _ in nonzero], ["00", "11"])
        for (_, probability), expected in zip(nonzero, [0.5, 0.5], strict=True):
            self.assertAlmostEqual(probability, expected)

        thresholded = result.probability_at_least(0.5)
        self.assertEqual([state for state, _ in thresholded], ["00", "11"])
        for (_, probability), expected in zip(thresholded, [0.5, 0.5], strict=True):
            self.assertAlmostEqual(probability, expected)

    def test_probability_summaries_for_deterministic_state(self):
        circuit = Circuit(2)
        circuit.x(1)
        result = Simulator().execute(circuit)[0]

        self.assertEqual(result.probability_entropy(), 0.0)
        self.assertEqual(result.nonzero_probabilities(), [("10", 1.0)])
        self.assertEqual(result.probability_at_least(1.0), [("10", 1.0)])
        self.assertEqual(result.probability_at_least(0.0), result.basis_states())

    def test_probability_at_least_validates_threshold(self):
        result = Simulator().execute(Circuit(1))[0]

        for threshold in (-0.1, 1.1, math.nan, math.inf, -math.inf):
            with (
                self.subTest(threshold=threshold),
                self.assertRaisesRegex(ValueError, "threshold"),
            ):
                result.probability_at_least(threshold)

    def test_probability_summaries_for_state_preparation_error_results(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "quentangled.toml"
            config_path.write_text(
                "[state_prep_error]\np = 0.25\np_x = 0.5\np_z = 0.25\n",
                encoding="utf-8",
            )
            results = Simulator(config_path).execute(Circuit(1))

        self.assertEqual(
            [result.nonzero_probabilities() for result in results],
            [[("0", 1.0)], [("1", 1.0)], [("0", 1.0)]],
        )
        self.assertEqual(
            [result.probability_entropy() for result in results], [0.0] * 3
        )

    def test_execute_releases_gil_for_other_python_threads(self):
        circuit = Circuit(22)
        for qubit in range(circuit.num_qubits):
            circuit.h(qubit)

        other_thread_ran = threading.Event()
        worker = threading.Timer(0.01, other_thread_ran.set)
        worker.start()
        result = Simulator().execute(circuit)[0]
        ran_during_execution = other_thread_ran.is_set()
        worker.join()

        self.assertTrue(ran_during_execution)
        self.assertEqual(result.num_qubits, 22)

    def test_gate_validation_is_reported(self):
        circuit = Circuit(1)

        with self.assertRaisesRegex(ValueError, "out of bounds"):
            circuit.x(1)

        with self.assertRaisesRegex(ValueError, "cannot fill multiple"):
            circuit.cnot(0, 0)

    def test_negative_qubit_counts_and_gate_indices_raise_value_error(self):
        with self.assertRaisesRegex(ValueError, "non-negative"):
            Circuit(-1)

        with self.assertRaisesRegex(ValueError, "non-negative"):
            Circuit(1).x(-(1 << 200))

        with self.assertRaisesRegex(ValueError, "non-negative"):
            Circuit(2).cnot(-1, 0)

    def test_out_of_range_probability_index_returns_none(self):
        result = Simulator().execute(Circuit(1))[0]

        for index in (-1, -(1 << 200), 2, 1 << (sys.maxsize.bit_length() + 1)):
            with self.subTest(index=index):
                self.assertIsNone(result.probability(index))

    def test_remaining_standard_gates(self):
        simulator = Simulator()

        y_circuit = Circuit(1)
        y_circuit.y(0)
        self.assert_probability_almost_equal(simulator.execute(y_circuit)[0], 1, 1.0)

        z_circuit = Circuit(1)
        z_circuit.x(0)
        z_circuit.z(0)
        self.assert_probability_almost_equal(simulator.execute(z_circuit)[0], 1, 1.0)

        cz_circuit = Circuit(2)
        cz_circuit.x(0)
        cz_circuit.x(1)
        cz_circuit.cz(0, 1)
        self.assertAlmostEqual(
            simulator.execute(cz_circuit)[0].amplitudes()[3].real, -1.0
        )

        swap_circuit = Circuit(2)
        swap_circuit.x(0)
        swap_circuit.swap(0, 1)
        self.assert_probability_almost_equal(simulator.execute(swap_circuit)[0], 2, 1.0)

    def test_phase_rejects_non_finite_angle(self):
        with self.assertRaisesRegex(ValueError, "must be finite"):
            Circuit(1).phase(0, math.nan)

    def test_custom_unitary_validates_matrix_size_and_duration(self):
        circuit = Circuit(1)

        with self.assertRaisesRegex(ValueError, "exactly 4 complex values"):
            circuit.unitary(0, [1 + 0j])

        with self.assertRaisesRegex(ValueError, "duration"):
            circuit.unitary(0, [1 + 0j, 0j, 0j, 1 + 0j], duration_ns=-1)

    def test_custom_unitary_executes(self):
        circuit = Circuit(1)
        circuit.unitary(0, [0j, 1 + 0j, 1 + 0j, 0j], duration_ns=3.0)
        simulator = Simulator()

        self.assert_probability_almost_equal(simulator.execute(circuit)[0], 1, 1.0)
        self.assertEqual(simulator.estimated_duration_ns(circuit), 3.0)

    def test_custom_unitary_accepts_optional_error_matrix(self):
        circuit = Circuit(1)
        circuit.unitary(
            0,
            [0j, 1 + 0j, 1 + 0j, 0j],
            error_matrix=[1 + 0j, 0j, 0j, -1 + 0j],
        )

        result = Simulator().execute(circuit)[0]

        self.assert_probability_almost_equal(result, 1, 1.0)
        self.assertAlmostEqual(result.amplitudes()[1].real, -1.0)

    def test_simulator_loads_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "quentangled.toml"
            config_path.write_text(
                "[engine]\nparallel_threshold = 1\n[gates.x]\ntime_ns = 7.0\n",
                encoding="utf-8",
            )
            circuit = Circuit(1)
            circuit.x(0)

            simulator = Simulator(config_path)

            self.assertEqual(simulator.estimated_duration_ns(circuit), 7.0)
            self.assert_probability_almost_equal(simulator.execute(circuit)[0], 1, 1.0)

    def test_execute_accepts_custom_single_qubit_initial_states(self):
        result = Simulator().execute(Circuit(1), initial_state=[(0j, 1 + 0j)])[0]

        self.assert_probability_almost_equal(result, 1, 1.0)

    def test_execute_validates_custom_initial_states(self):
        with self.assertRaisesRegex(
            ValueError, "expected 1 single-qubit initial states"
        ):
            Simulator().execute(Circuit(1), initial_state=[])

        with self.assertRaisesRegex(
            ValueError, "must have finite, normalised amplitudes"
        ):
            Simulator().execute(Circuit(1), initial_state=[(1 + 0j, 1 + 0j)])

    def test_execute_reports_oversized_state_vector(self):
        circuit = Circuit(sys.maxsize.bit_length() + 1)

        with self.assertRaisesRegex(RuntimeError, "state vector.*size limits"):
            Simulator().execute(circuit)

    def test_execute_reports_oversized_result_allocation(self):
        # The assignment count fits in an integer, but reserving one result
        # per assignment exceeds the platform's allocation limit.
        num_qubits = 0
        while 3 ** (num_qubits + 1) <= sys.maxsize:
            num_qubits += 1

        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "quentangled.toml"
            config_path.write_text(
                "[state_prep_error]\np = 0.25\np_x = 0.5\np_z = 0.25\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(RuntimeError, "could not reserve memory"):
                Simulator(config_path).execute(Circuit(num_qubits))

    def test_state_preparation_errors_return_weighted_results(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "quentangled.toml"
            config_path.write_text(
                "[state_prep_error]\np = 0.25\np_x = 0.5\np_z = 0.25\n",
                encoding="utf-8",
            )
            results = Simulator(config_path).execute(Circuit(1))

        self.assertEqual(
            [result.state_prep_errors for result in results],
            [["none"], ["x"], ["z"]],
        )
        self.assertEqual(
            [result.state_prep_error_probability for result in results],
            [0.25, 0.5, 0.25],
        )

    def test_state_preparation_error_probabilities_can_be_overridden_per_qubit(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "quentangled.toml"
            config_path.write_text(
                "[state_prep_error]\np = 1.0\n"
                '[state_prep_error.qubits."1"]\n'
                "p = 0.25\np_x = 0.5\np_z = 0.25\n",
                encoding="utf-8",
            )
            results = Simulator(config_path).execute(Circuit(2))

        assignments = {
            tuple(result.state_prep_errors): result.state_prep_error_probability
            for result in results
        }
        self.assertEqual(
            assignments,
            {
                ("none", "none"): 0.25,
                ("none", "x"): 0.5,
                ("none", "z"): 0.25,
            },
        )

    def test_state_preparation_error_override_must_reference_a_circuit_qubit(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "quentangled.toml"
            config_path.write_text(
                '[state_prep_error.qubits."1"]\np = 1.0\n',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "references qubit 1"):
                Simulator(config_path).execute(Circuit(1))

    def test_invalid_simulator_configuration_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "quentangled.toml"
            config_path.write_text("[engine]\nchunk_size = 0\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "chunk_size"):
                Simulator(config_path)

    def test_missing_simulator_configuration_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "missing.toml"

            with self.assertRaisesRegex(
                RuntimeError, "could not load simulator config"
            ):
                Simulator(config_path)

    def test_bell_state_has_readable_basis_states(self):
        """Basis states should include labels and probabilities."""
        circuit = Circuit(2)
        circuit.h(0)
        circuit.cnot(0, 1)
        result = Simulator().execute(circuit)[0]

        states = result.basis_states()
        self.assertEqual(
            [bitstring for bitstring, _ in states], ["00", "01", "10", "11"]
        )

        for (_, probability), expected in zip(
            states, [0.5, 0.0, 0.0, 0.5], strict=True
        ):
            self.assertAlmostEqual(probability, expected)

        top_states = result.top_states()
        self.assertEqual({bitstring for bitstring, _ in top_states[:2]}, {"00", "11"})
        self.assertIn("2 qubits", repr(result))

    def test_top_states_supports_zero_and_small_limits(self):
        """A top-state limit of zero should return no states."""
        result = Simulator().execute(Circuit(1))[0]

        self.assertEqual(result.top_states(0), [])
        self.assertEqual(result.top_states(1), [("0", 1.0)])
        self.assertEqual(result.top_states(20), [("0", 1.0), ("1", 0.0)])

    def test_three_qubit_top_states_default_to_five(self):
        """The default limit should keep the first five tied basis states."""
        circuit = Circuit(3)
        for qubit in range(3):
            circuit.h(qubit)

        result = Simulator().execute(circuit)[0]

        states = result.basis_states()
        self.assertEqual(result.top_states(), states[:5])
        self.assertEqual(result.top_states(20), states)


class ReadoutErrorTests(unittest.TestCase):
    def test_asymmetric_rates_depend_on_the_measured_bit(self):
        circuit = Circuit(1)
        simulator = Simulator()
        zero = simulator.execute(circuit)[0]
        circuit.x(0)
        one = simulator.execute(circuit)[0]
        rates = ReadoutErrorRates(p_0_to_1=0.125, p_1_to_0=0.25)
        model = ReadoutErrorModel(default_rates=rates)

        self.assertEqual(rates.p_0_to_1, 0.125)
        self.assertEqual(rates.p_1_to_0, 0.25)
        self.assertEqual(zero.readout_probabilities(model), [0.875, 0.125])
        self.assertEqual(one.readout_probabilities(model), [0.25, 0.75])

    def test_per_qubit_rates_override_defaults_in_basis_state_order(self):
        result = Simulator().execute(Circuit(3))[0]
        model = ReadoutErrorModel(
            default_rates=ReadoutErrorRates(p_0_to_1=1.0),
            qubits={0: ReadoutErrorRates(), 2: ReadoutErrorRates(p_0_to_1=0.25)},
        )

        self.assertEqual(
            result.readout_probabilities(model),
            [0.0, 0.0, 0.75, 0.0, 0.0, 0.0, 0.25, 0.0],
        )

    def test_zero_error_model_and_readout_leave_original_result_intact(self):
        circuit = Circuit(1)
        circuit.h(0)
        result = Simulator().execute(circuit)[0]
        amplitudes = result.amplitudes()
        probabilities = result.probabilities()

        self.assertEqual(
            result.readout_probabilities(ReadoutErrorModel()), probabilities
        )
        noisy = result.readout_probabilities(
            ReadoutErrorModel(default_rates=ReadoutErrorRates(p_0_to_1=1.0))
        )
        self.assertAlmostEqual(noisy[0], 0.0)
        self.assertAlmostEqual(noisy[1], 1.0)
        self.assertEqual(result.amplitudes(), amplitudes)
        self.assertEqual(result.probabilities(), probabilities)

    def test_readout_distributions_are_conditional_on_state_preparation(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "quentangled.toml"
            config_path.write_text(
                "[state_prep_error]\np = 0.75\np_x = 0.25\np_z = 0.0\n",
                encoding="utf-8",
            )
            results = Simulator(config_path).execute(Circuit(1))

        model = ReadoutErrorModel(default_rates=ReadoutErrorRates(0.125, 0.25))
        by_assignment = {
            tuple(result.state_prep_errors): (
                result.state_prep_error_probability,
                result.readout_probabilities(model),
            )
            for result in results
        }
        self.assertEqual(
            by_assignment,
            {("none",): (0.75, [0.875, 0.125]), ("x",): (0.25, [0.25, 0.75])},
        )

    def test_invalid_rates_raise_value_error(self):
        result = Simulator().execute(Circuit(1))[0]
        for invalid in (-0.1, 1.1, math.nan, math.inf, -math.inf):
            cases = (
                (
                    "default",
                    ReadoutErrorModel(default_rates=ReadoutErrorRates(invalid)),
                ),
                (
                    "qubit 0",
                    ReadoutErrorModel(qubits={0: ReadoutErrorRates(0.0, invalid)}),
                ),
            )
            for source, model in cases:
                with (
                    self.subTest(source=source, invalid=invalid),
                    self.assertRaisesRegex(ValueError, source),
                ):
                    result.readout_probabilities(model)

    def test_invalid_override_indices_raise_value_error(self):
        result = Simulator().execute(Circuit(1))[0]
        model = ReadoutErrorModel(qubits={1: ReadoutErrorRates()})
        with self.assertRaisesRegex(ValueError, "references qubit 1"):
            result.readout_probabilities(model)

        for invalid in (-1, 1 << 100):
            with (
                self.subTest(index=invalid),
                self.assertRaisesRegex(ValueError, "override index"),
            ):
                ReadoutErrorModel(qubits={invalid: ReadoutErrorRates()})


if __name__ == "__main__":
    unittest.main()
