from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from quentangled import Circuit, Simulator


@pytest.fixture
def seaborn_plot():
    seaborn = Mock()
    axes = Mock()
    bars = Mock()
    axes.containers = [bars]
    matplotlib = SimpleNamespace(
        container=SimpleNamespace(BarContainer=type(bars)), pyplot=Mock()
    )
    matplotlib.pyplot.subplots.return_value = (None, axes)
    with patch.dict("sys.modules", {"seaborn": seaborn, "matplotlib": matplotlib}):
        yield seaborn, axes


def test_plot_probabilities_labels_the_nonzero_bars(seaborn_plot):
    seaborn, axes = seaborn_plot
    circuit = Circuit(2)
    circuit.h(0)
    circuit.cnot(0, 1)
    result = Simulator().execute(circuit)[0]

    assert result.plot_probabilities() is axes
    seaborn.barplot.assert_called_once_with(
        x=["00", "11"],
        y=pytest.approx([0.5, 0.5]),
        order=["00", "11"],
        errorbar=None,
        ax=axes,
    )
    axes.bar_label.assert_called_once_with(axes.containers[0], fmt="%.3g", padding=3)


def test_plot_probabilities_can_include_all_32_basis_states(seaborn_plot):
    seaborn, _ = seaborn_plot
    result = Simulator().execute(Circuit(5))[0]

    result.plot_probabilities(include_zero=True)

    bar = seaborn.barplot.call_args.kwargs
    assert bar["x"] == [f"{index:05b}" for index in range(32)]
    assert bar["y"] == [1.0] + [0.0] * 31


def test_plot_probabilities_top_selects_and_ranks_states(seaborn_plot):
    seaborn, _ = seaborn_plot
    circuit = Circuit(6)
    for qubit in range(1, 6):
        circuit.h(qubit)
    result = Simulator().execute(
        circuit, initial_state=[(0.5, 0.75**0.5)] + [(1, 0)] * 5
    )[0]

    result.plot_probabilities(top=10)

    bar = seaborn.barplot.call_args.kwargs
    assert bar["x"] == [f"{index:06b}" for index in range(1, 20, 2)]
    assert bar["y"] == pytest.approx([0.75 / 32] * 10)


@pytest.mark.parametrize("include_zero", [False, True])
def test_plot_probabilities_top_respects_zero_filtering(seaborn_plot, include_zero):
    seaborn, _ = seaborn_plot
    result = Simulator().execute(Circuit(2))[0]

    result.plot_probabilities(top=2, include_zero=include_zero)

    labels = ["00", "01"] if include_zero else ["00"]
    probabilities = [1.0, 0.0] if include_zero else [1.0]
    bar = seaborn.barplot.call_args.kwargs
    assert bar["x"] == labels
    assert bar["y"] == probabilities


def test_plot_probabilities_requires_top_above_the_full_basis_limit():
    result = Simulator().execute(Circuit(6))[0]

    with pytest.raises(ValueError, match=r"32 basis states.*top=10"):
        result.plot_probabilities()


def test_plot_probabilities_rejects_zero_top():
    result = Simulator().execute(Circuit(1))[0]

    with pytest.raises(ValueError, match="top must be positive"):
        result.plot_probabilities(top=0)


def test_plot_probabilities_has_an_actionable_error_without_seaborn():
    result = Simulator().execute(Circuit(1))[0]

    with (
        patch.dict("sys.modules", {"seaborn": None}),
        pytest.raises(
            ImportError,
            match=r'uv add "quentangled\[plot\]".*uv sync --extra plot',
        ),
    ):
        result.plot_probabilities()


def test_plot_probabilities_can_save_a_figure(tmp_path):
    pytest.importorskip("seaborn")
    pyplot = pytest.importorskip("matplotlib.pyplot")
    pyplot.switch_backend("Agg")
    circuit = Circuit(2)
    circuit.x(1)
    result = Simulator().execute(circuit)[0]
    output = tmp_path / "probabilities.png"

    axes = result.plot_probabilities(include_zero=True)
    figure = axes.get_figure(root=True)
    assert figure is not None
    try:
        figure.savefig(output)
        assert output.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        assert [tick.get_text() for tick in axes.get_xticklabels()] == [
            "00",
            "01",
            "10",
            "11",
        ]
        assert [label.get_text() for label in axes.texts] == ["0", "0", "1", "0"]
    finally:
        pyplot.close(figure)
