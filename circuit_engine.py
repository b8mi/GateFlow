from itertools import product


GATE_INPUTS = {
    "NOT": 1,
    "AND": 2,
    "OR": 2,
    "XOR": 2,
    "NAND": 2,
    "NOR": 2,
    "XNOR": 2,
}

NODE_TYPES = {"INPUT", "OUTPUT", *GATE_INPUTS}


class CircuitError(ValueError):
    pass


class Circuit:
    def __init__(self):
        self.nodes = {}
        self.wires = []
        self.next_id = 1
        self.next_wire_id = 1

    def add_node(self, kind, x, y, label=None, value=False):
        kind = str(kind).upper()
        if kind not in NODE_TYPES:
            raise CircuitError(f"Unsupported component: {kind}")
        node_id = f"n{self.next_id}"
        self.next_id += 1
        if label is None:
            if kind == "INPUT":
                label = f"IN{sum(n['type'] == 'INPUT' for n in self.nodes.values()) + 1}"
            elif kind == "OUTPUT":
                label = f"OUT{sum(n['type'] == 'OUTPUT' for n in self.nodes.values()) + 1}"
            else:
                label = kind
        self.nodes[node_id] = {
            "id": node_id,
            "type": kind,
            "x": float(x),
            "y": float(y),
            "label": str(label),
            "value": bool(value),
        }
        return node_id

    def move_node(self, node_id, x, y):
        if node_id not in self.nodes:
            raise CircuitError(f"Unknown component: {node_id}")
        self.nodes[node_id]["x"] = float(x)
        self.nodes[node_id]["y"] = float(y)

    def remove_node(self, node_id):
        if node_id not in self.nodes:
            return
        del self.nodes[node_id]
        self.wires = [
            wire for wire in self.wires
            if wire["from"] != node_id and wire["to"] != node_id
        ]

    def input_nodes(self):
        return sorted(
            (node for node in self.nodes.values() if node["type"] == "INPUT"),
            key=lambda node: (node["x"], node["y"], node["id"]),
        )

    def output_nodes(self):
        return sorted(
            (node for node in self.nodes.values() if node["type"] == "OUTPUT"),
            key=lambda node: (node["x"], node["y"], node["id"]),
        )

    def add_wire(self, source_id, target_id, pin=0):
        if source_id not in self.nodes or target_id not in self.nodes:
            raise CircuitError("Both wire endpoints must exist.")
        if source_id == target_id:
            raise CircuitError("A component cannot connect to itself.")
        source = self.nodes[source_id]
        target = self.nodes[target_id]
        if source["type"] == "OUTPUT":
            raise CircuitError("Output indicators cannot drive a wire.")
        if target["type"] == "INPUT":
            raise CircuitError("Input switches cannot receive a wire.")
        pin = int(pin)
        pin_count = 1 if target["type"] == "OUTPUT" else GATE_INPUTS[target["type"]]
        if pin < 0 or pin >= pin_count:
            raise CircuitError("That input pin does not exist.")
        if any(wire["to"] == target_id and wire["pin"] == pin for wire in self.wires):
            raise CircuitError("That input pin is already connected.")
        wire_id = f"w{self.next_wire_id}"
        self.next_wire_id += 1
        self.wires.append({
            "id": wire_id,
            "from": source_id,
            "to": target_id,
            "pin": pin,
        })
        return wire_id

    def wire_for_input(self, node_id, pin):
        for wire in self.wires:
            if wire["to"] == node_id and wire["pin"] == pin:
                return wire
        return None

    def remove_wire(self, wire_id):
        before = len(self.wires)
        self.wires = [wire for wire in self.wires if wire["id"] != wire_id]
        return len(self.wires) != before

    @staticmethod
    def _apply_gate(kind, values):
        if kind == "NOT":
            return not values[0]
        if kind == "AND":
            return values[0] and values[1]
        if kind == "OR":
            return values[0] or values[1]
        if kind == "XOR":
            return values[0] != values[1]
        if kind == "NAND":
            return not (values[0] and values[1])
        if kind == "NOR":
            return not (values[0] or values[1])
        if kind == "XNOR":
            return values[0] == values[1]
        return None

    def evaluate(self, input_overrides=None):
        overrides = input_overrides or {}
        cache = {}
        visiting = set()

        def resolve(node_id):
            if node_id in cache:
                return cache[node_id]
            if node_id in visiting:
                return None
            node = self.nodes.get(node_id)
            if node is None:
                return None
            visiting.add(node_id)
            kind = node["type"]
            if kind == "INPUT":
                result = bool(overrides.get(node_id, node["value"]))
            else:
                count = 1 if kind == "OUTPUT" else GATE_INPUTS[kind]
                values = []
                complete = True
                for pin in range(count):
                    wire = self.wire_for_input(node_id, pin)
                    if wire is None:
                        complete = False
                        values.append(None)
                    else:
                        value = resolve(wire["from"])
                        values.append(value)
                        if value is None:
                            complete = False
                if not complete:
                    result = None
                elif kind == "OUTPUT":
                    result = values[0]
                else:
                    result = self._apply_gate(kind, values)
            visiting.remove(node_id)
            cache[node_id] = result
            return result

        return {node_id: resolve(node_id) for node_id in self.nodes}

    def truth_table(self, max_inputs=8):
        inputs = self.input_nodes()
        outputs = self.output_nodes()
        if not inputs:
            raise CircuitError("Add at least one input switch before generating a truth table.")
        if not outputs:
            raise CircuitError("Add at least one output indicator before generating a truth table.")
        if len(inputs) > max_inputs:
            raise CircuitError(f"Truth tables are limited to {max_inputs} inputs. This circuit has {len(inputs)}.")
        rows = []
        for bits in product((False, True), repeat=len(inputs)):
            overrides = {node["id"]: bit for node, bit in zip(inputs, bits)}
            values = self.evaluate(overrides)
            rows.append({
                "inputs": list(bits),
                "outputs": [values.get(node["id"]) for node in outputs],
            })
        return inputs, outputs, rows

    def validate(self):
        issues = []
        seen_inputs = set()

        for wire in self.wires:
            source = self.nodes.get(wire["from"])
            target = self.nodes.get(wire["to"])
            if source is None or target is None:
                issues.append(("error", f"{wire['id']} has a missing endpoint."))
                continue
            if source["type"] == "OUTPUT":
                issues.append(("error", f"{wire['id']} starts at an output indicator."))
            if target["type"] == "INPUT":
                issues.append(("error", f"{wire['id']} ends at an input switch."))
            key = (wire["to"], wire["pin"])
            if key in seen_inputs:
                issues.append(("error", f"{wire['to']} input {wire['pin'] + 1} has multiple wires."))
            seen_inputs.add(key)
            target_type = target["type"]
            count = 1 if target_type == "OUTPUT" else GATE_INPUTS.get(target_type, 0)
            if wire["pin"] < 0 or wire["pin"] >= count:
                issues.append(("error", f"{wire['id']} targets an invalid input pin."))

        for node in self.nodes.values():
            kind = node["type"]
            if kind in GATE_INPUTS:
                for pin in range(GATE_INPUTS[kind]):
                    if self.wire_for_input(node["id"], pin) is None:
                        issues.append(("error", f"{node['label']} is missing input {pin + 1}."))
            elif kind == "OUTPUT" and self.wire_for_input(node["id"], 0) is None:
                issues.append(("error", f"{node['label']} is not connected."))

        if not self.output_nodes():
            issues.append(("warning", "Add an output indicator to observe the circuit result."))
        if self.has_cycle():
            issues.append(("error", "A feedback loop was detected. Combinational circuits must be acyclic."))

        used_inputs = {
            wire["from"]
            for wire in self.wires
            if wire["from"] in self.nodes and self.nodes[wire["from"]]["type"] == "INPUT"
        }
        for node in self.input_nodes():
            if node["id"] not in used_inputs:
                issues.append(("warning", f"{node['label']} is not connected to the circuit."))

        return issues

    def has_cycle(self):
        adjacency = {node_id: [] for node_id in self.nodes}
        for wire in self.wires:
            if wire["from"] in adjacency and wire["to"] in adjacency:
                adjacency[wire["from"]].append(wire["to"])
        state = {}

        def visit(node_id):
            current = state.get(node_id, 0)
            if current == 1:
                return True
            if current == 2:
                return False
            state[node_id] = 1
            for neighbor in adjacency[node_id]:
                if visit(neighbor):
                    return True
            state[node_id] = 2
            return False

        return any(visit(node_id) for node_id in adjacency if state.get(node_id, 0) == 0)

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict) or data.get("format") != "CircuitBench":
            raise CircuitError("This file is not a CircuitBench project.")
        circuit = cls()
        for raw in data.get("nodes", []):
            kind = str(raw.get("type", "")).upper()
            if kind not in NODE_TYPES:
                raise CircuitError(f"Unsupported component type: {kind}")
            node_id = str(raw.get("id", ""))
            if not node_id or node_id in circuit.nodes:
                raise CircuitError("The project contains an invalid or duplicate component ID.")
            circuit.nodes[node_id] = {
                "id": node_id,
                "type": kind,
                "x": float(raw.get("x", 0)),
                "y": float(raw.get("y", 0)),
                "label": str(raw.get("label", kind)),
                "value": bool(raw.get("value", False)),
            }
        for raw in data.get("wires", []):
            wire_id = str(raw.get("id", ""))
            source_id = str(raw.get("from", ""))
            target_id = str(raw.get("to", ""))
            pin = int(raw.get("pin", 0))
            if not wire_id or source_id not in circuit.nodes or target_id not in circuit.nodes:
                raise CircuitError("The project contains a wire with an invalid endpoint.")
            circuit.wires.append({
                "id": wire_id,
                "from": source_id,
                "to": target_id,
                "pin": pin,
            })
        node_numbers = [
            int(node_id[1:]) for node_id in circuit.nodes
            if node_id.startswith("n") and node_id[1:].isdigit()
        ]
        wire_numbers = [
            int(wire_id[1:]) for wire_id in (wire["id"] for wire in circuit.wires)
            if wire_id.startswith("w") and wire_id[1:].isdigit()
        ]
        circuit.next_id = max(int(data.get("next_id", 1)), max(node_numbers, default=0) + 1)
        circuit.next_wire_id = max(int(data.get("next_wire_id", 1)), max(wire_numbers, default=0) + 1)
        return circuit

    def to_dict(self):
        return {
            "format": "CircuitBench",
            "version": 1,
            "next_id": self.next_id,
            "next_wire_id": self.next_wire_id,
            "nodes": list(self.nodes.values()),
            "wires": list(self.wires),
        }


def build_full_adder():
    circuit = Circuit()
    a = circuit.add_node("INPUT", 80, 120, "A")
    b = circuit.add_node("INPUT", 80, 270, "B")
    cin = circuit.add_node("INPUT", 80, 470, "CIN")
    xor1 = circuit.add_node("XOR", 310, 180, "XOR 1")
    xor2 = circuit.add_node("XOR", 570, 250, "XOR 2")
    and1 = circuit.add_node("AND", 310, 390, "AND 1")
    and2 = circuit.add_node("AND", 570, 440, "AND 2")
    or_gate = circuit.add_node("OR", 820, 390, "OR")
    sum_out = circuit.add_node("OUTPUT", 1060, 250, "SUM")
    carry_out = circuit.add_node("OUTPUT", 1060, 450, "COUT")
    circuit.add_wire(a, xor1, 0)
    circuit.add_wire(b, xor1, 1)
    circuit.add_wire(xor1, xor2, 0)
    circuit.add_wire(cin, xor2, 1)
    circuit.add_wire(a, and1, 0)
    circuit.add_wire(b, and1, 1)
    circuit.add_wire(xor1, and2, 0)
    circuit.add_wire(cin, and2, 1)
    circuit.add_wire(and1, or_gate, 0)
    circuit.add_wire(and2, or_gate, 1)
    circuit.add_wire(xor2, sum_out, 0)
    circuit.add_wire(or_gate, carry_out, 0)
    return circuit


def build_half_adder():
    circuit = Circuit()
    a = circuit.add_node("INPUT", 100, 150, "A")
    b = circuit.add_node("INPUT", 100, 310, "B")
    xor = circuit.add_node("XOR", 340, 150, "XOR")
    and_gate = circuit.add_node("AND", 340, 310, "AND")
    sum_out = circuit.add_node("OUTPUT", 590, 150, "SUM")
    carry_out = circuit.add_node("OUTPUT", 590, 310, "CARRY")
    circuit.add_wire(a, xor, 0)
    circuit.add_wire(b, xor, 1)
    circuit.add_wire(a, and_gate, 0)
    circuit.add_wire(b, and_gate, 1)
    circuit.add_wire(xor, sum_out, 0)
    circuit.add_wire(and_gate, carry_out, 0)
    return circuit
