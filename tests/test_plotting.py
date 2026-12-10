from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from quentangled import Circuit, Simulator


@pytest.fixture
def plot_axes():
    axes = Mock()
    pyplot = Mock()
    pyplot.subplots.return_value = (None, axes)
    with patch.dict("sys.modules", {"matplotlib": SimpleNamespace(pyplot=pyplot)}):
        yield axes


def test_plot_probabilities_labels_the_nonzero_bars(plot_axes):
    circuit = Circuit(2)
    circuit.h(0)
    circuit.cnot(0, 1)
    result = Simulator().execute(circuit)[0]

    assert result.plot_probabilities() is plot_axes
    plot_axes.bar.assert_called_once_with(["00", "11"], pytest.approx([0.5, 0.5]))
    plot_axes.bar_label.assert_called_once_with(
        plot_axes.bar.return_value, fmt="%.3g", padding=3
    )
    plot_axes.set_xlabel.assert_called_once_with("Basis state")
    plot_axes.set_ylabel.assert_called_once_with("Probability")


def test_plot_probabilities_can_include_all_32_basis_states(plot_axes):
    result = Simulator().execute(Circuit(5))[0]

    result.plot_probabilities(include_zero=True)

    plot_axes.bar.assert_called_once_with(
        [f"{index:05b}" for index in range(32)], [1.0] + [0.0] * 31
    )


def test_plot_probabilities_top_selects_and_ranks_states(plot_axes):
    circuit = Circuit(6)
    for qubit in range(1, 6):
        circuit.h(qubit)
    result = Simulator().execute(
        circuit, initial_state=[(0.5, 0.75**0.5)] + [(1, 0)] * 5
    )[0]

    result.plot_probabilities(top=10)

    plot_axes.bar.assert_called_once_with(
        [f"{index:06b}" for index in range(1, 20, 2)], pytest.approx([0.75 / 32] * 10)
    )


@pytest.mark.parametrize("include_zero", [False, True])
def test_plot_probabilities_top_respects_zero_filtering(plot_axes, include_zero):
    result = Simulator().execute(Circuit(2))[0]

    result.plot_probabilities(top=2, include_zero=include_zero)

    labels = ["00", "01"] if include_zero else ["00"]
    probabilities = [1.0, 0.0] if include_zero else [1.0]
    plot_axes.bar.assert_called_once_with(labels, probabilities)


def test_plot_probabilities_requires_top_above_the_full_basis_limit():
    result = Simulator().execute(Circuit(6))[0]

    with pytest.raises(ValueError, match=r"32 basis states.*top=10"):
        result.plot_probabilities()


def test_plot_probabilities_rejects_zero_top():
    result = Simulator().execute(Circuit(1))[0]

    with pytest.raises(ValueError, match="top must be positive"):
        result.plot_probabilities(top=0)


def test_plot_probabilities_has_an_actionable_error_without_matplotlib():
    result = Simulator().execute(Circuit(1))[0]

    with (
        patch.dict("sys.modules", {"matplotlib": None}),
        pytest.raises(
            ImportError,
            match=r'uv add "quentangled\[plot\]".*uv sync --extra plot',
        ),
    ):
        result.plot_probabilities()


def test_plot_probabilities_can_save_a_figure(tmp_path):
    pyplot = pytest.importorskip("matplotlib.pyplot")
    pyplot.switch_backend("Agg")
    result = Simulator().execute(Circuit(1))[0]
    output = tmp_path / "probabilities.png"

    axes = result.plot_probabilities()
    figure = axes.get_figure(root=True)
    assert figure is not None
    try:
        figure.savefig(output)
        assert output.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        assert [label.get_text() for label in axes.texts] == ["1"]
    finally:
        pyplot.close(figure)
