# CircuitBench

A desktop tool for building, testing, and simulating digital logic circuits. Place components on an interactive workspace, connect their pins, change input values, and observe signal changes in real time.

## Features

- Drag-and-drop switches, logic gates, and output indicators
- Supports AND, OR, NOT, XOR, NAND, NOR, and XNOR gates
- Direct pin-to-pin wiring
- Real-time simulation with animated HIGH signals
- Truth tables supporting up to eight inputs
- Detection of feedback loops and missing connections
- Move, rename, select, and delete components
- Adjustable zoom, workspace panning, and fit-to-circuit
- Undo and redo support
- JSON-based circuit saving and loading
- Ready-to-use half-adder and full-adder circuits

## Requirements

- Python 3.10+
- Tkinter

Most Python installations already include Tkinter. Debian and Ubuntu users can install it using:

```bash
sudo apt install python3-tk
```

No external Python packages are required. The `requirements.txt` file is intentionally empty.

## Getting Started

Open the project directory and run:

```bash
python main.py
```

Alternatively, on Windows:

```bash
py main.py
```

## Building a Circuit

1. Place components onto the workspace by dragging them from the Components panel.
2. Select **Connect wire** to begin wiring.
3. Click an output pin followed by an input pin.
4. Toggle input switches between `0` and `1` to simulate signals.
5. Select unwanted components or wires and press **Delete**.
6. Open **Truth table** to view all possible input combinations and corresponding outputs.
7. Select **Validate** to identify structural circuit problems.
8. Use **Save** and **Open** to manage circuit JSON files.

## Controls

| Function | Shortcut / Action |
|---|---|
| Move component | Left mouse button and drag |
| Create connection | Connect wire, then select output and input pins |
| Change input signal | Click the input switch |
| Pan | Middle mouse button and drag |
| Zoom in/out | Mouse wheel or `+` / `−` |
| Fit workspace | Fit button |
| Remove selection | Delete / Backspace |
| Undo | Ctrl+Z |
| Redo | Ctrl+Y |
| Save circuit | Ctrl+S |
| Open circuit | Ctrl+O |
| Cancel connection | Esc |

## Built-in Examples

The left panel includes two example circuits:

- Half adder
- Full adder

Both examples support editing, simulation, validation, and saving, just like manually created circuits.

## Project Structure

```text
CircuitBench/
├── main.py
├── circuit_engine.py
├── README.md
├── requirements.txt
└── .gitignore
```

- `main.py` handles the Tkinter user interface.
- `circuit_engine.py` manages the circuit model, signal simulation, validation, truth tables, and example circuits.
