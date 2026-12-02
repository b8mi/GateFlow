# CircuitBench

CircuitBench is a desktop application for designing and simulating digital logic circuits. Build circuits on an interactive grid, connect component pins with wires, toggle inputs, and watch signals update live.

## Features

- Drag-and-drop input switches, output indicators, and logic gates
- AND, OR, NOT, XOR, NAND, NOR, and XNOR gates
- Pin-to-pin wire connections
- Live circuit simulation with animated HIGH signals
- Truth-table generation for circuits with up to eight inputs
- Circuit validation for missing connections and feedback loops
- Component movement, relabeling, selection, and deletion
- Workspace zoom, fit-to-circuit, and middle-mouse panning
- Undo and redo
- Save and load circuits as JSON
- Built-in half-adder and full-adder examples

## Requirements

- Python 3.10 or newer
- Tkinter

Tkinter is included with most standard Python installations. On Debian or Ubuntu, install it with:

```bash
sudo apt install python3-tk
```

CircuitBench has no third-party Python package dependencies, so `requirements.txt` is intentionally empty.

## Run

From the project folder:

```bash
python main.py
```

On Windows, this also works:

```bash
py main.py
```

## Basic workflow

1. Drag an input switch, logic gate, or output indicator from the Components panel onto the workspace.
2. Choose **Connect wire**.
3. Click a component's output pin, then click a gate or output indicator input pin.
4. Click an input switch to toggle its signal between `0` and `1`.
5. Select a component or wire and press **Delete** to remove it.
6. Choose **Truth table** to list every input combination and its outputs.
7. Choose **Validate** to check the circuit structure.
8. Use **Save** or **Open** to work with CircuitBench JSON files.

## Workspace controls

| Action | Control |
|---|---|
| Move a component | Drag with the left mouse button |
| Connect components | Choose Connect wire, then click output and input pins |
| Toggle an input | Click an input switch |
| Pan workspace | Drag with the middle mouse button |
| Zoom | Mouse wheel or the `+` / `−` buttons |
| Fit circuit | Fit button |
| Delete selection | Delete or Backspace |
| Undo / redo | Ctrl+Z / Ctrl+Y |
| Save / open | Ctrl+S / Ctrl+O |
| Cancel a wire | Esc |

## Example circuits

Choose **Half adder** or **Full adder** in the left panel to load a working example. Both examples can be edited, simulated, validated, and saved like circuits built from scratch.

## Project structure

```text
CircuitBench/
├── main.py
├── circuit_engine.py
├── README.md
├── requirements.txt
└── .gitignore
```

`main.py` contains the Tkinter interface. `circuit_engine.py` contains the circuit model, validation, simulation, truth-table generation, and built-in examples.
