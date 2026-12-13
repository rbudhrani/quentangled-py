"""Render the operations accepted by the circuit builder."""

type _Operation = tuple[str, int, int | None, float | None]


def draw_circuit(num_qubits: int, operations: list[_Operation], output: str) -> str:
    """Render a validated circuit in the requested format.

    Args:
        num_qubits: Number of qubit wires in the circuit.
        operations: Gates in insertion order. Each tuple contains the gate
            name, first qubit index, optional second qubit index, and
            optional phase angle in radians.
        output: ``"text"`` for an ASCII diagram or ``"latex"`` for Quantikz.

    Returns:
        The requested diagram as a string.

    Raises:
        ValueError: If the output format is unsupported.
    """
    if output == "text":
        return _draw_text(num_qubits, operations)
    if output == "latex":
        return _draw_latex(num_qubits, operations)
    raise ValueError("output must be 'text' or 'latex'")


def _draw_text(num_qubits: int, operations: list[_Operation]) -> str:
    """Render an ASCII diagram with one wire per qubit and one column per gate.

    Qubit 0 appears at the top. Vertical connectors link the two operands
    of controlled and swap gates.

    Args:
        num_qubits: Number of qubit wires in the circuit.
        operations: Validated gates in insertion order, with their qubit
            indices and any phase angle in radians.

    Returns:
        The ASCII diagram as a string, or an empty-circuit message if the
        circuit has zero qubits.
    """
    if num_qubits == 0:
        return "Empty circuit (0 qubits)"

    wires = [[] for _ in range(num_qubits)]
    connectors = [[] for _ in range(num_qubits - 1)]
    for name, first, second, angle in operations:
        if second is None:
            label = f"{name}({angle:.6g})" if angle is not None else name
            symbols = {first: f"[{label}]"}
            top = bottom = first
        else:
            if name == "SWAP":
                symbols = {first: "x", second: "x"}
            else:
                target = "[X]" if name == "CX" else "[Z]"
                symbols = {first: "o", second: target}
            top, bottom = sorted((first, second))

        # Use an odd width so wire crossings and connectors share a center.
        width = max(len(symbol) for symbol in symbols.values()) + 2
        if width % 2 == 0:
            width += 1
        for qubit, wire in enumerate(wires):
            symbol = symbols.get(qubit, "+" if top < qubit < bottom else "-")
            wire.append(symbol.center(width, "-"))
        for qubit, connector in enumerate(connectors):
            symbol = "|" if top <= qubit < bottom else " "
            connector.append(symbol.center(width))

    label_width = len(f"q{num_qubits - 1}:")
    lines = []
    for qubit, wire in enumerate(wires):
        label = f"q{qubit}:"
        lines.append(f"{label:<{label_width}} {''.join(wire) or '-----'}")
        if qubit < len(connectors):
            connector_line = "".join(connectors[qubit]).rstrip()
            if connector_line:
                lines.append(" " * (label_width + 1) + connector_line)
    return "\n".join(lines)


def _draw_latex(num_qubits: int, operations: list[_Operation]) -> str:
    """Render a Quantikz snippet with qubit 0 on the top wire.

    Include the ``quantikz`` package in the containing LaTeX document.

    Args:
        num_qubits: Number of qubit wires in the circuit.
        operations: Validated gates in insertion order, with their qubit
            indices and any phase angle in radians.

    Returns:
        LaTeX source for the circuit diagram, or an emphasized message if
        the circuit has zero qubits.
    """
    if num_qubits == 0:
        return r"\emph{Empty circuit (0 qubits)}"

    wires = [[rf"\lstick{{$q_{{{qubit}}}$}}"] for qubit in range(num_qubits)]
    for name, first, second, angle in operations:
        if second is None:
            label = name
            if angle is not None:
                mantissa, _, exponent = f"{angle:.6g}".partition("e")
                value = (
                    rf"{mantissa}\times 10^{{{int(exponent)}}}"
                    if exponent
                    else mantissa
                )
                label = f"{name}({value})"
            cells = {first: rf"\gate{{{label}}}"}
        elif name == "SWAP":
            top, bottom = sorted((first, second))
            cells = {top: rf"\swap{{{bottom - top}}}", bottom: r"\targX{}"}
        else:
            target = r"\targ{}" if name == "CX" else r"\gate{Z}"
            cells = {first: rf"\ctrl{{{second - first}}}", second: target}

        for qubit, wire in enumerate(wires):
            wire.append(cells.get(qubit, ""))

    rows = [" & ".join(wire) + " &" for wire in wires]
    return "\\begin{quantikz}\n" + " \\\\\n".join(rows) + "\n\\end{quantikz}"
