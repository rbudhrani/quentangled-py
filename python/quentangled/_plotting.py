"""Seaborn charts for simulation results."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from matplotlib.axes import Axes

    from ._quentangled import SimulationResult


_MAX_FULL_PLOT_STATES = 32


def plot_probabilities(
    result: SimulationResult, top: int | None, include_zero: bool
) -> Axes:
    """Draw a bar chart with basis-state labels and probability values.

    Args:
        result: The simulation result whose measurement probabilities to plot.
        top: A positive limit on the number of bars, ordered by descending
            probability with ties broken by ascending basis-state index.
            With ``None``, use basis-index order and allow at most 32 basis
            states in the full result.
        include_zero: Whether to include states with zero probability.
            This choice does not affect the 32-state limit.

    Returns:
        The Matplotlib Axes containing the Seaborn chart. Call
        ``matplotlib.pyplot.show()`` to display it or use
        ``axes.figure.savefig(...)`` to save it.

    Raises:
        ValueError: If ``top`` is zero or the full result has more than 32
            basis states and ``top`` is ``None``.
        ImportError: If Seaborn is unavailable. Enable plotting with
            ``uv sync --extra plot`` from a Quentangled checkout.
    """
    if top == 0:
        raise ValueError("top must be positive")
    if top is None and (1 << result.num_qubits) > _MAX_FULL_PLOT_STATES:
        raise ValueError(
            f"Plotting without top supports at most {_MAX_FULL_PLOT_STATES} basis "
            "states. Pass top=10 to plot the highest-probability states."
        )

    try:
        import seaborn as sns
    except ModuleNotFoundError as error:
        if error.name != "seaborn":
            raise
        raise ImportError(
            "Probability plotting requires Seaborn. "
            'Run `uv add "quentangled[plot]"` in your project or '
            "`uv sync --extra plot` in a Quentangled checkout."
        ) from error

    from matplotlib import container, pyplot

    states = result.basis_states() if top is None else result.top_states(top)
    if not include_zero:
        states = [
            (state, probability) for state, probability in states if probability > 0
        ]

    labels = [state for state, _ in states]
    probabilities = [probability for _, probability in states]
    width = max(6.4, 0.45 * min(len(states), _MAX_FULL_PLOT_STATES))
    _, axes = pyplot.subplots(figsize=(width, 4.8), layout="constrained")
    sns.barplot(x=labels, y=probabilities, order=labels, errorbar=None, ax=axes)
    for bars in axes.containers:
        if isinstance(bars, container.BarContainer):
            axes.bar_label(bars, fmt="%.3g", padding=3)
    axes.set_xlabel("Basis state")
    axes.set_ylabel("Probability")
    axes.tick_params(axis="x", labelrotation=45)
    axes.margins(y=0.15)
    axes.set_ylim(bottom=0)
    sns.despine(ax=axes)
    return axes
