import copy
import json
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from circuit_engine import Circuit, CircuitError, GATE_INPUTS, build_full_adder, build_half_adder


BG = "#07111F"
PANEL = "#0D1B2D"
PANEL_ALT = "#102239"
CANVAS_BG = "#081525"
CARD = "#13263D"
CARD_HOVER = "#1A3451"
BORDER = "#203954"
TEXT = "#E8F1FB"
MUTED = "#8FA5BD"
ACCENT = "#5CC8FF"
ACCENT_DARK = "#173F59"
GREEN = "#42D6A4"
RED = "#FF6F7D"
AMBER = "#F2B766"
WIRE_OFF = "#53677E"
GRID = "#172C43"
GRID_MAJOR = "#203A55"


class CircuitBenchApp:
    def __init__(self, root):
        self.root = root
        self.root.title("CircuitBench — Digital Logic Studio")
        self.root.geometry("1500x920")
        self.root.minsize(1120, 720)
        self.root.configure(bg=BG)

        self.circuit = Circuit()
        self.selected_node = None
        self.selected_wire = None
        self.mode = "select"
        self.wire_start = None
        self.wire_mouse = None
        self.drag_state = None
        self.palette_drag = None
        self.pan_state = None
        self.zoom = 1.0
        self.offset_x = 90.0
        self.offset_y = 80.0
        self.animation_phase = 0
        self.status_text = "Ready · drag components onto the workspace"
        self.status_color = MUTED
        self.last_validation = []
        self.undo_stack = []
        self.redo_stack = []
        self.project_path = None

        self._build_interface()
        self._bind_shortcuts()
        self.refresh_all()
        self.root.after(160, self.animate_signals)

    def _build_interface(self):
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        self.header = tk.Frame(self.root, bg=PANEL, height=66, highlightthickness=1, highlightbackground=BORDER)
        self.header.grid(row=0, column=0, sticky="ew")
        self.header.grid_propagate(False)
        self.header.grid_columnconfigure(1, weight=1)

        brand = tk.Frame(self.header, bg=PANEL)
        brand.grid(row=0, column=0, sticky="nsw", padx=(22, 18))
        mark = tk.Canvas(brand, width=34, height=34, bg=PANEL, highlightthickness=0)
        mark.pack(side="left", pady=15, padx=(0, 10))
        mark.create_oval(3, 3, 31, 31, outline=ACCENT, width=2)
        mark.create_line(10, 17, 17, 9, 24, 17, 17, 25, 10, 17, fill=ACCENT, width=2)
        tk.Label(brand, text="CIRCUIT", bg=PANEL, fg=TEXT, font=("Segoe UI", 13, "bold")).pack(side="left", pady=(14, 0))
        tk.Label(brand, text="BENCH", bg=PANEL, fg=ACCENT, font=("Segoe UI", 13, "bold")).pack(side="left", pady=(14, 0))

        subtitle = tk.Label(self.header, text="DIGITAL LOGIC STUDIO", bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold"))
        subtitle.grid(row=0, column=1, sticky="w", padx=12)

        actions = tk.Frame(self.header, bg=PANEL)
        actions.grid(row=0, column=2, sticky="e", padx=18)
        self.make_button(actions, "New", self.new_project, quiet=True).pack(side="left", padx=3)
        self.make_button(actions, "Open", self.open_project, quiet=True).pack(side="left", padx=3)
        self.make_button(actions, "Save", self.save_project, primary=True).pack(side="left", padx=3)
        self.make_button(actions, "Undo", self.undo, quiet=True).pack(side="left", padx=(14, 3))
        self.make_button(actions, "Redo", self.redo, quiet=True).pack(side="left", padx=3)
        self.make_button(actions, "Truth table", self.show_truth_table, quiet=True).pack(side="left", padx=(14, 3))
        self.make_button(actions, "Validate", self.validate_circuit, quiet=True).pack(side="left", padx=3)

        self.body = tk.Frame(self.root, bg=BG)
        self.body.grid(row=1, column=0, sticky="nsew")
        self.body.grid_rowconfigure(0, weight=1)
        self.body.grid_columnconfigure(1, weight=1)

        self.sidebar = tk.Frame(self.body, bg=PANEL, width=226, highlightthickness=1, highlightbackground=BORDER)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)
        self._build_sidebar()

        self.center = tk.Frame(self.body, bg=BG)
        self.center.grid(row=0, column=1, sticky="nsew")
        self.center.grid_rowconfigure(1, weight=1)
        self.center.grid_columnconfigure(0, weight=1)
        self._build_workspace()

        self.inspector = tk.Frame(self.body, bg=PANEL, width=250, highlightthickness=1, highlightbackground=BORDER)
        self.inspector.grid(row=0, column=2, sticky="ns")
        self.inspector.grid_propagate(False)
        self._build_inspector()

        self.statusbar = tk.Frame(self.root, bg="#091827", height=30, highlightthickness=1, highlightbackground=BORDER)
        self.statusbar.grid(row=2, column=0, sticky="ew")
        self.statusbar.grid_propagate(False)
        self.status_label = tk.Label(self.statusbar, text=self.status_text, bg="#091827", fg=self.status_color, anchor="w", font=("Segoe UI", 9))
        self.status_label.pack(side="left", padx=16, fill="y")
        self.status_right = tk.Label(self.statusbar, text="SPACE + DRAG  PAN     ·     SCROLL  ZOOM     ·     DEL  DELETE", bg="#091827", fg="#607993", font=("Segoe UI", 8, "bold"))
        self.status_right.pack(side="right", padx=16)

    def make_button(self, parent, text, command, primary=False, quiet=False):
        if primary:
            bg, fg, active = ACCENT_DARK, ACCENT, "#205675"
        elif quiet:
            bg, fg, active = PANEL_ALT, TEXT, CARD_HOVER
        else:
            bg, fg, active = CARD, TEXT, CARD_HOVER
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=active,
            activeforeground=TEXT,
            relief="flat",
            bd=0,
            padx=12,
            pady=7,
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
        )

    def _build_sidebar(self):
        tk.Label(self.sidebar, text="COMPONENTS", bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=18, pady=(20, 10))
        self._palette_item("INPUT", "Input switch", "0 / 1", ACCENT)
        self._palette_item("OUTPUT", "Output indicator", "LED", GREEN)

        tk.Label(self.sidebar, text="LOGIC GATES", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=18, pady=(20, 8))
        gate_rows = [
            ("AND", "A · B", "#6FA8FF"),
            ("OR", "A + B", "#6FA8FF"),
            ("NOT", "¬ A", "#A78BFA"),
            ("XOR", "A ⊕ B", "#B58CFF"),
            ("NAND", "¬(A · B)", "#6FA8FF"),
            ("NOR", "¬(A + B)", "#6FA8FF"),
            ("XNOR", "A ≡ B", "#B58CFF"),
        ]
        for kind, symbol, color in gate_rows:
            self._palette_item(kind, kind, symbol, color)

        tk.Frame(self.sidebar, bg=BORDER, height=1).pack(fill="x", padx=16, pady=(18, 12))
        tk.Label(self.sidebar, text="EXAMPLE CIRCUITS", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=18, pady=(0, 8))
        self.make_button(self.sidebar, "Half adder", self.load_half_adder, quiet=True).pack(fill="x", padx=14, pady=3)
        self.make_button(self.sidebar, "Full adder", self.load_full_adder, quiet=True).pack(fill="x", padx=14, pady=3)

        tk.Frame(self.sidebar, bg=BORDER, height=1).pack(fill="x", padx=16, pady=(18, 12))
        tk.Label(self.sidebar, text="QUICK ACTIONS", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=18, pady=(0, 8))
        self.make_button(self.sidebar, "Generate truth table", self.show_truth_table, quiet=True).pack(fill="x", padx=14, pady=3)
        self.make_button(self.sidebar, "Run validation", self.validate_circuit, quiet=True).pack(fill="x", padx=14, pady=3)
        self.make_button(self.sidebar, "Delete selection", self.delete_selected, quiet=True).pack(fill="x", padx=14, pady=3)

        tk.Label(
            self.sidebar,
            text="Drag a component into the\nworkspace, then connect its pins.",
            bg=PANEL,
            fg="#7188A2",
            justify="left",
            font=("Segoe UI", 8),
        ).pack(anchor="w", padx=18, pady=(22, 10))

    def _palette_item(self, kind, title, symbol, color):
        card = tk.Frame(self.sidebar, bg=CARD, height=43, highlightthickness=1, highlightbackground=BORDER, cursor="hand2")
        card.pack(fill="x", padx=12, pady=3)
        card.pack_propagate(False)
        accent = tk.Frame(card, bg=color, width=3)
        accent.pack(side="left", fill="y")
        tk.Label(card, text=symbol, bg=CARD, fg=color, width=5, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(6, 4))
        tk.Label(card, text=title, bg=CARD, fg=TEXT, font=("Segoe UI", 9, "bold")).pack(side="left")
        for widget in (card, accent, *card.winfo_children()):
            widget.bind("<ButtonPress-1>", lambda event, item=kind: self.palette_press(item, event))
            widget.bind("<Enter>", lambda event, frame=card: frame.configure(bg=CARD_HOVER))
            widget.bind("<Leave>", lambda event, frame=card: frame.configure(bg=CARD))
        card.bind("<ButtonPress-1>", lambda event, item=kind: self.palette_press(item, event))

    def _build_workspace(self):
        toolbar = tk.Frame(self.center, bg=PANEL, height=48, highlightthickness=1, highlightbackground=BORDER)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.grid_propagate(False)
        self.select_button = self.make_button(toolbar, "Select", lambda: self.set_mode("select"), quiet=True)
        self.select_button.pack(side="left", padx=(12, 4), pady=7)
        self.wire_button = self.make_button(toolbar, "Connect wire", lambda: self.set_mode("wire"), quiet=True)
        self.wire_button.pack(side="left", padx=4, pady=7)
        tk.Frame(toolbar, bg=BORDER, width=1, height=24).pack(side="left", padx=12)
        self.make_button(toolbar, "−", lambda: self.zoom_at(0.85), quiet=True).pack(side="left", padx=3, pady=7)
        self.zoom_label = tk.Label(toolbar, text="100%", bg=PANEL, fg=MUTED, width=6, font=("Segoe UI", 9, "bold"))
        self.zoom_label.pack(side="left")
        self.make_button(toolbar, "+", lambda: self.zoom_at(1.18), quiet=True).pack(side="left", padx=3, pady=7)
        self.make_button(toolbar, "Fit", self.fit_workspace, quiet=True).pack(side="left", padx=4, pady=7)
        tk.Frame(toolbar, bg=BORDER, width=1, height=24).pack(side="left", padx=12)
        self.make_button(toolbar, "Delete", self.delete_selected, quiet=True).pack(side="left", padx=4, pady=7)
        self.canvas = tk.Canvas(self.center, bg=CANVAS_BG, highlightthickness=0, cursor="crosshair")
        self.canvas.grid(row=1, column=0, sticky="nsew")
        self.canvas.bind("<ButtonPress-1>", self.canvas_press)
        self.canvas.bind("<B1-Motion>", self.canvas_motion)
        self.canvas.bind("<ButtonRelease-1>", self.canvas_release)
        self.canvas.bind("<ButtonPress-2>", self.pan_start)
        self.canvas.bind("<B2-Motion>", self.pan_motion)
        self.canvas.bind("<ButtonRelease-2>", self.pan_end)
        self.canvas.bind("<MouseWheel>", self.mouse_wheel)
        self.canvas.bind("<Button-4>", lambda event: self.zoom_at(1.12, event.x, event.y))
        self.canvas.bind("<Button-5>", lambda event: self.zoom_at(0.89, event.x, event.y))
        self.canvas.bind("<Configure>", lambda event: self.draw_canvas())

    def _build_inspector(self):
        tk.Label(self.inspector, text="INSPECTOR", bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=18, pady=(20, 12))
        self.inspector_content = tk.Frame(self.inspector, bg=PANEL)
        self.inspector_content.pack(fill="both", expand=True, padx=14)
        self.refresh_inspector()

    def _bind_shortcuts(self):
        self.root.bind_all("<Delete>", lambda event: self.delete_selected())
        self.root.bind_all("<BackSpace>", lambda event: self.delete_selected())
        self.root.bind_all("<Control-z>", lambda event: self.undo())
        self.root.bind_all("<Control-y>", lambda event: self.redo())
        self.root.bind_all("<Control-Shift-Z>", lambda event: self.redo())
        self.root.bind_all("<Control-s>", lambda event: self.save_project())
        self.root.bind_all("<Control-o>", lambda event: self.open_project())
        self.root.bind_all("<Escape>", lambda event: self.cancel_wire())
        self.root.bind_all("<ButtonRelease-1>", self.palette_release, add="+")

    def set_status(self, text, color=MUTED):
        self.status_text = text
        self.status_color = color
        self.status_label.configure(text=text, fg=color)

    def palette_press(self, kind, event):
        self.palette_drag = {
            "kind": kind,
            "x": event.x_root,
            "y": event.y_root,
        }

    def palette_release(self, event):
        if not self.palette_drag:
            return
        drag = self.palette_drag
        self.palette_drag = None
        canvas_left = self.canvas.winfo_rootx()
        canvas_top = self.canvas.winfo_rooty()
        canvas_right = canvas_left + self.canvas.winfo_width()
        canvas_bottom = canvas_top + self.canvas.winfo_height()
        inside = canvas_left <= event.x_root <= canvas_right and canvas_top <= event.y_root <= canvas_bottom
        moved = abs(event.x_root - drag["x"]) + abs(event.y_root - drag["y"]) > 5
        if inside:
            sx = event.x_root - canvas_left
            sy = event.y_root - canvas_top
            wx, wy = self.screen_to_world(sx, sy)
            self.add_component(drag["kind"], wx, wy)
        elif not moved:
            wx, wy = self.screen_to_world(self.canvas.winfo_width() * 0.5, self.canvas.winfo_height() * 0.5)
            self.add_component(drag["kind"], wx, wy)

    def add_component(self, kind, x, y):
        self.push_undo()
        node_id = self.circuit.add_node(kind, x, y)
        self.selected_node = node_id
        self.selected_wire = None
        self.set_mode("select")
        self.refresh_all()
        self.set_status(f"Added {kind.lower()} component", ACCENT)

    def set_mode(self, mode):
        self.mode = mode
        self.wire_start = None
        self.wire_mouse = None
        if mode == "wire":
            self.canvas.configure(cursor="crosshair")
            self.set_status("Wire mode · select an output pin, then an input pin", ACCENT)
            self.wire_button.configure(bg=ACCENT_DARK, fg=ACCENT)
            self.select_button.configure(bg=PANEL_ALT, fg=TEXT)
        else:
            self.canvas.configure(cursor="crosshair")
            self.set_status("Select mode · drag components to move them")
            self.select_button.configure(bg=ACCENT_DARK, fg=ACCENT)
            self.wire_button.configure(bg=PANEL_ALT, fg=TEXT)
        self.draw_canvas()

    def node_size(self, node):
        if node["type"] in ("INPUT", "OUTPUT"):
            return 116, 62
        return 124, 78

    def node_pins(self, node):
        x = node["x"]
        y = node["y"]
        width, height = self.node_size(node)
        kind = node["type"]
        if kind == "INPUT":
            return [{"direction": "out", "index": 0, "x": x + width / 2, "y": y}]
        if kind == "OUTPUT":
            return [{"direction": "in", "index": 0, "x": x - width / 2, "y": y}]
        count = GATE_INPUTS[kind]
        if count == 1:
            input_ys = [y]
        else:
            input_ys = [y - 17, y + 17]
        pins = [
            {"direction": "in", "index": index, "x": x - width / 2, "y": py}
            for index, py in enumerate(input_ys)
        ]
        pins.append({"direction": "out", "index": 0, "x": x + width / 2, "y": y})
        return pins

    def world_to_screen(self, x, y):
        return x * self.zoom + self.offset_x, y * self.zoom + self.offset_y

    def screen_to_world(self, x, y):
        return (x - self.offset_x) / self.zoom, (y - self.offset_y) / self.zoom

    def find_pin_at(self, sx, sy):
        wx, wy = self.screen_to_world(sx, sy)
        radius = 12 / self.zoom
        for node in reversed(list(self.circuit.nodes.values())):
            for pin in self.node_pins(node):
                if (pin["x"] - wx) ** 2 + (pin["y"] - wy) ** 2 <= radius ** 2:
                    return {"node_id": node["id"], **pin}
        return None

    def find_node_at(self, wx, wy):
        for node in reversed(list(self.circuit.nodes.values())):
            width, height = self.node_size(node)
            if abs(wx - node["x"]) <= width / 2 and abs(wy - node["y"]) <= height / 2:
                return node
        return None

    def _pin_click(self, pin):
        if self.wire_start is None:
            if pin["direction"] != "out":
                self.set_status("Start a connection from an output pin", AMBER)
                return
            self.wire_start = pin
            self.wire_mouse = (pin["x"], pin["y"])
            self.set_status("Output selected · choose a destination input pin", ACCENT)
            self.draw_canvas()
            return
        start = self.wire_start
        if start["node_id"] == pin["node_id"] and start["direction"] == pin["direction"]:
            self.cancel_wire()
            return
        if start["direction"] == "out" and pin["direction"] == "in":
            source_id = start["node_id"]
            target_id = pin["node_id"]
            target_pin = pin["index"]
        elif start["direction"] == "in" and pin["direction"] == "out":
            source_id = pin["node_id"]
            target_id = start["node_id"]
            target_pin = start["index"]
        else:
            self.set_status("Connect an output pin to an input pin", AMBER)
            if pin["direction"] == "out":
                self.wire_start = pin
                self.draw_canvas()
            return
        try:
            self.push_undo()
            wire_id = self.circuit.add_wire(source_id, target_id, target_pin)
            self.selected_wire = wire_id
            self.selected_node = None
            self.wire_start = None
            self.wire_mouse = None
            self.refresh_all()
            self.set_status("Wire connected", GREEN)
        except CircuitError as error:
            self.wire_start = None
            self.wire_mouse = None
            self.set_status(str(error), AMBER)
            self.draw_canvas()

    def canvas_press(self, event):
        pin = self.find_pin_at(event.x, event.y)
        if pin is not None:
            self._pin_click(pin)
            return
        if self.mode == "wire":
            if self.wire_start is not None:
                self.cancel_wire()
            return
        wx, wy = self.screen_to_world(event.x, event.y)
        node = self.find_node_at(wx, wy)
        if node is not None:
            self.selected_node = node["id"]
            self.selected_wire = None
            self.drag_state = {
                "node_id": node["id"],
                "offset_x": wx - node["x"],
                "offset_y": wy - node["y"],
                "start_x": event.x,
                "start_y": event.y,
                "moved": False,
                "undo_saved": False,
            }
            self.refresh_inspector()
            self.draw_canvas()
            return
        wire_id = self.find_wire_at(event.x, event.y)
        if wire_id:
            self.selected_wire = wire_id
            self.selected_node = None
            self.refresh_all()
            return
        self.selected_node = None
        self.selected_wire = None
        self.refresh_all()

    def canvas_motion(self, event):
        if self.drag_state is not None:
            drag = self.drag_state
            dx = event.x - drag["start_x"]
            dy = event.y - drag["start_y"]
            if abs(dx) + abs(dy) > 4:
                if not drag["undo_saved"]:
                    self.push_undo()
                    drag["undo_saved"] = True
                drag["moved"] = True
                wx, wy = self.screen_to_world(event.x, event.y)
                self.circuit.move_node(
                    drag["node_id"],
                    wx - drag["offset_x"],
                    wy - drag["offset_y"],
                )
                self.draw_canvas()
                self.refresh_inspector()
        elif self.wire_start is not None:
            self.wire_mouse = self.screen_to_world(event.x, event.y)
            self.draw_canvas()

    def canvas_release(self, event):
        if self.drag_state is not None:
            drag = self.drag_state
            self.drag_state = None
            node = self.circuit.nodes.get(drag["node_id"])
            if node and node["type"] == "INPUT" and not drag["moved"]:
                self.push_undo()
                node["value"] = not node["value"]
                self.set_status(f"{node['label']} switched {'ON' if node['value'] else 'OFF'}", GREEN if node["value"] else MUTED)
            self.refresh_all()

    def find_wire_at(self, sx, sy):
        items = self.canvas.find_overlapping(sx - 7, sy - 7, sx + 7, sy + 7)
        for item in reversed(items):
            for tag in self.canvas.gettags(item):
                if tag.startswith("wireid_"):
                    return tag[len("wireid_"):]
        return None

    def cancel_wire(self):
        self.wire_start = None
        self.wire_mouse = None
        self.draw_canvas()
        if self.mode == "wire":
            self.set_status("Wire connection cancelled")
        return "break"

    def pan_start(self, event):
        self.pan_state = (event.x, event.y, self.offset_x, self.offset_y)
        self.canvas.configure(cursor="fleur")

    def pan_motion(self, event):
        if self.pan_state is None:
            return
        sx, sy, ox, oy = self.pan_state
        self.offset_x = ox + event.x - sx
        self.offset_y = oy + event.y - sy
        self.draw_canvas()

    def pan_end(self, event):
        self.pan_state = None
        self.canvas.configure(cursor="crosshair")

    def mouse_wheel(self, event):
        self.zoom_at(1.12 if event.delta > 0 else 0.89, event.x, event.y)

    def zoom_at(self, factor, sx=None, sy=None):
        if sx is None:
            sx = self.canvas.winfo_width() / 2
        if sy is None:
            sy = self.canvas.winfo_height() / 2
        world_x, world_y = self.screen_to_world(sx, sy)
        self.zoom = max(0.42, min(2.1, self.zoom * factor))
        self.offset_x = sx - world_x * self.zoom
        self.offset_y = sy - world_y * self.zoom
        self.zoom_label.configure(text=f"{int(self.zoom * 100)}%")
        self.draw_canvas()

    def fit_workspace(self):
        if not self.circuit.nodes:
            self.zoom = 1.0
            self.offset_x = 90
            self.offset_y = 80
            self.zoom_label.configure(text="100%")
            self.draw_canvas()
            return
        xs = [node["x"] for node in self.circuit.nodes.values()]
        ys = [node["y"] for node in self.circuit.nodes.values()]
        left = min(xs) - 100
        right = max(xs) + 100
        top = min(ys) - 90
        bottom = max(ys) + 90
        width = max(1, right - left)
        height = max(1, bottom - top)
        available_w = max(200, self.canvas.winfo_width() - 100)
        available_h = max(200, self.canvas.winfo_height() - 100)
        self.zoom = max(0.42, min(1.8, min(available_w / width, available_h / height)))
        self.offset_x = (self.canvas.winfo_width() - (left + right) * self.zoom) / 2
        self.offset_y = (self.canvas.winfo_height() - (top + bottom) * self.zoom) / 2
        self.zoom_label.configure(text=f"{int(self.zoom * 100)}%")
        self.draw_canvas()

    def draw_grid(self):
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        step = 40 * self.zoom
        if step < 8:
            return
        start_x = self.offset_x % step
        start_y = self.offset_y % step
        x = start_x
        while x < width:
            index = round((x - self.offset_x) / step)
            color = GRID_MAJOR if index % 5 == 0 else GRID
            self.canvas.create_line(x, 0, x, height, fill=color, width=1, tags=("grid",))
            x += step
        y = start_y
        while y < height:
            index = round((y - self.offset_y) / step)
            color = GRID_MAJOR if index % 5 == 0 else GRID
            self.canvas.create_line(0, y, width, y, fill=color, width=1, tags=("grid",))
            y += step

    def draw_canvas(self):
        if not hasattr(self, "canvas") or not self.canvas.winfo_exists():
            return
        self.canvas.delete("all")
        self.draw_grid()
        values = self.circuit.evaluate()

        for wire in self.circuit.wires:
            source = self.circuit.nodes.get(wire["from"])
            target = self.circuit.nodes.get(wire["to"])
            if source is None or target is None:
                continue
            source_pin = next((pin for pin in self.node_pins(source) if pin["direction"] == "out"), None)
            target_pin = next((pin for pin in self.node_pins(target) if pin["direction"] == "in" and pin["index"] == wire["pin"]), None)
            if source_pin is None or target_pin is None:
                continue
            sx, sy = self.world_to_screen(source_pin["x"], source_pin["y"])
            tx, ty = self.world_to_screen(target_pin["x"], target_pin["y"])
            mid_x = (sx + tx) / 2
            signal = values.get(source["id"])
            color = GREEN if signal is True else WIRE_OFF if signal is False else AMBER
            width = max(2, 3 * self.zoom)
            if wire["id"] == self.selected_wire:
                self.canvas.create_line(sx, sy, mid_x, sy, mid_x, ty, tx, ty, fill=ACCENT, width=width + 3, smooth=True, tags=("wire_highlight",))
            dash = (9, 6) if signal is True else ()
            self.canvas.create_line(
                sx, sy, mid_x, sy, mid_x, ty, tx, ty,
                fill=color,
                width=width,
                smooth=True,
                dash=dash,
                dashoffset=self.animation_phase if signal is True else 0,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
                tags=("wire", f"wireid_{wire['id']}"),
            )

        for node in self.circuit.nodes.values():
            self.draw_node(node, values.get(node["id"]), values)

        if self.wire_start is not None and self.wire_mouse is not None:
            start_node = self.circuit.nodes.get(self.wire_start["node_id"])
            if start_node:
                start_pin = next((pin for pin in self.node_pins(start_node) if pin["direction"] == "out"), None)
                if start_pin:
                    sx, sy = self.world_to_screen(start_pin["x"], start_pin["y"])
                    tx, ty = self.world_to_screen(*self.wire_mouse)
                    self.canvas.create_line(sx, sy, (sx + tx) / 2, sy, (sx + tx) / 2, ty, tx, ty, fill=ACCENT, width=2, dash=(5, 4), smooth=True)

        self.zoom_label.configure(text=f"{int(self.zoom * 100)}%")

    def draw_node(self, node, value, values):
        x, y = self.world_to_screen(node["x"], node["y"])
        width, height = self.node_size(node)
        w = width * self.zoom
        h = height * self.zoom
        x1, y1, x2, y2 = x - w / 2, y - h / 2, x + w / 2, y + h / 2
        selected = node["id"] == self.selected_node
        kind = node["type"]

        if kind == "INPUT":
            fill = "#102D43"
            edge = ACCENT if selected else "#2D6685"
        elif kind == "OUTPUT":
            fill = "#102E2B" if value is True else "#172B37"
            edge = GREEN if selected or value is True else "#315B5B"
        else:
            fill = "#152B45"
            edge = ACCENT if selected else "#385675"

        self.canvas.create_rectangle(
            x1, y1, x2, y2,
            fill=fill,
            outline=edge,
            width=2 if selected else 1.3,
            tags=("node", f"nodeid_{node['id']}"),
        )

        if kind == "INPUT":
            self.canvas.create_text(x - 20 * self.zoom, y - 5 * self.zoom, text=node["label"], fill=TEXT, font=("Segoe UI", max(8, int(9 * self.zoom)), "bold"))
            self.canvas.create_text(x - 20 * self.zoom, y + 13 * self.zoom, text="INPUT", fill=MUTED, font=("Segoe UI", max(6, int(6 * self.zoom)), "bold"))
            track_x = x + 18 * self.zoom
            track_y = y
            self.canvas.create_rectangle(track_x - 13 * self.zoom, track_y - 8 * self.zoom, track_x + 13 * self.zoom, track_y + 8 * self.zoom, fill=GREEN if value else "#31485C", outline="")
            knob_x = track_x + (6 if value else -6) * self.zoom
            self.canvas.create_oval(knob_x - 5 * self.zoom, track_y - 5 * self.zoom, knob_x + 5 * self.zoom, track_y + 5 * self.zoom, fill="#F2FBFF", outline="")
            self.canvas.create_text(x + 39 * self.zoom, y + 1 * self.zoom, text="1" if value else "0", fill=GREEN if value else MUTED, font=("Segoe UI", max(8, int(9 * self.zoom)), "bold"))
        elif kind == "OUTPUT":
            self.canvas.create_text(x + 6 * self.zoom, y - 7 * self.zoom, text=node["label"], fill=TEXT, font=("Segoe UI", max(8, int(9 * self.zoom)), "bold"))
            self.canvas.create_text(x + 6 * self.zoom, y + 12 * self.zoom, text="OUTPUT", fill=MUTED, font=("Segoe UI", max(6, int(6 * self.zoom)), "bold"))
            led_color = GREEN if value is True else "#43586A" if value is False else AMBER
            self.canvas.create_oval(x - 42 * self.zoom, y - 8 * self.zoom, x - 26 * self.zoom, y + 8 * self.zoom, fill=led_color, outline="#D5F7EC" if value is True else led_color, width=1)
        else:
            self.canvas.create_text(x, y - 12 * self.zoom, text=node["label"], fill=TEXT, font=("Segoe UI", max(8, int(9 * self.zoom)), "bold"))
            self.canvas.create_text(x, y + 11 * self.zoom, text=kind, fill=ACCENT if kind in ("XOR", "XNOR") else "#A9C4DF", font=("Segoe UI", max(8, int(10 * self.zoom)), "bold"))

        for pin in self.node_pins(node):
            px, py = self.world_to_screen(pin["x"], pin["y"])
            pin_color = ACCENT
            if pin["direction"] == "out":
                pin_value = value
            else:
                wire = self.circuit.wire_for_input(node["id"], pin["index"])
                pin_value = values.get(wire["from"]) if wire else None
            if pin_value is True:
                pin_color = GREEN
            elif pin_value is None:
                pin_color = AMBER if pin["direction"] == "in" and self.circuit.wire_for_input(node["id"], pin["index"]) else ACCENT
            radius = max(4, 5 * self.zoom)
            self.canvas.create_oval(px - radius, py - radius, px + radius, py + radius, fill=pin_color, outline=CANVAS_BG, width=1.2)

    def refresh_all(self):
        self.draw_canvas()
        self.refresh_inspector()
        self.update_live_summary()

    def refresh_inspector(self):
        if not hasattr(self, "inspector_content"):
            return
        for child in self.inspector_content.winfo_children():
            child.destroy()

        if self.selected_node and self.selected_node in self.circuit.nodes:
            node = self.circuit.nodes[self.selected_node]
            value = self.circuit.evaluate().get(node["id"])
            tk.Label(self.inspector_content, text="SELECTED COMPONENT", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 10))
            tk.Label(self.inspector_content, text=node["type"], bg=PANEL, fg=ACCENT, font=("Segoe UI", 17, "bold")).pack(anchor="w")
            tk.Label(self.inspector_content, text=f"ID  {node['id']}", bg=PANEL, fg="#68819C", font=("Consolas", 9)).pack(anchor="w", pady=(2, 14))
            tk.Label(self.inspector_content, text="Label", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
            label_var = tk.StringVar(value=node["label"])
            label_entry = tk.Entry(self.inspector_content, textvariable=label_var, bg=PANEL_ALT, fg=TEXT, insertbackground=TEXT, relief="flat", highlightthickness=1, highlightbackground=BORDER)
            label_entry.pack(fill="x", pady=(5, 7), ipady=6)
            self.make_button(self.inspector_content, "Apply label", lambda n=node["id"], v=label_var: self.rename_node(n, v.get()), quiet=True).pack(fill="x", pady=(0, 12))
            state_text = "HIGH · 1" if value is True else "LOW · 0" if value is False else "UNRESOLVED"
            state_color = GREEN if value is True else MUTED if value is False else AMBER
            tk.Label(self.inspector_content, text="LIVE SIGNAL", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
            tk.Label(self.inspector_content, text=state_text, bg=PANEL, fg=state_color, font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(5, 12))
            if node["type"] == "INPUT":
                self.make_button(self.inspector_content, "Toggle input", lambda n=node["id"]: self.toggle_input(n), primary=True).pack(fill="x", pady=(0, 12))
            pin_count = 1 if node["type"] == "OUTPUT" else GATE_INPUTS.get(node["type"], 0)
            connected = sum(self.circuit.wire_for_input(node["id"], pin) is not None for pin in range(pin_count))
            if node["type"] == "INPUT":
                connected = sum(wire["from"] == node["id"] for wire in self.circuit.wires)
                pin_count = 1
            tk.Label(self.inspector_content, text=f"Connections  {connected} / {pin_count}", bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 4))
            self.make_button(self.inspector_content, "Delete component", self.delete_selected, quiet=True).pack(fill="x", pady=(12, 0))
        elif self.selected_wire:
            wire = next((item for item in self.circuit.wires if item["id"] == self.selected_wire), None)
            if wire:
                tk.Label(self.inspector_content, text="SELECTED WIRE", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 10))
                tk.Label(self.inspector_content, text=wire["id"].upper(), bg=PANEL, fg=ACCENT, font=("Segoe UI", 17, "bold")).pack(anchor="w")
                source = self.circuit.nodes[wire["from"]]
                target = self.circuit.nodes[wire["to"]]
                tk.Label(self.inspector_content, text=f"{source['label']}  →  {target['label']}", bg=PANEL, fg=TEXT, wraplength=205, justify="left").pack(anchor="w", pady=(10, 14))
                self.make_button(self.inspector_content, "Delete wire", self.delete_selected, quiet=True).pack(fill="x")
        else:
            tk.Label(self.inspector_content, text="Nothing selected", bg=PANEL, fg=TEXT, font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 6))
            tk.Label(self.inspector_content, text="Select a gate, switch, output, or wire to inspect its properties.", bg=PANEL, fg=MUTED, wraplength=205, justify="left").pack(anchor="w", pady=(0, 18))
            tk.Label(self.inspector_content, text="WORKSPACE TIPS", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 8))
            tips = [
                "Drag components from the left panel.",
                "Click Connect wire, then select two pins.",
                "Click an input switch to toggle 0 / 1.",
                "Middle-drag to pan and scroll to zoom.",
                "Select a wire or component and press Delete.",
            ]
            for tip in tips:
                tk.Label(self.inspector_content, text="•  " + tip, bg=PANEL, fg="#A7B9CB", wraplength=205, justify="left", font=("Segoe UI", 8)).pack(anchor="w", pady=4)

        tk.Frame(self.inspector_content, bg=BORDER, height=1).pack(fill="x", pady=(20, 12))
        tk.Label(self.inspector_content, text="LIVE SIMULATION", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.live_summary = tk.Label(self.inspector_content, text="", bg=PANEL, fg=TEXT, justify="left", font=("Segoe UI", 9))
        self.live_summary.pack(anchor="w", pady=(7, 12))
        tk.Label(self.inspector_content, text="SHORTCUTS", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(5, 6))
        tk.Label(self.inspector_content, text="Ctrl + Z    Undo\nCtrl + Y    Redo\nCtrl + S    Save\nCtrl + O    Open\nEsc             Cancel wire", bg=PANEL, fg="#8198B0", justify="left", font=("Consolas", 8)).pack(anchor="w")

    def update_live_summary(self):
        if not hasattr(self, "live_summary") or not self.live_summary.winfo_exists():
            return
        values = self.circuit.evaluate()
        inputs = len(self.circuit.input_nodes())
        outputs = len(self.circuit.output_nodes())
        high_outputs = sum(values.get(node["id"]) is True for node in self.circuit.output_nodes())
        unresolved = sum(values.get(node["id"]) is None for node in self.circuit.output_nodes())
        self.live_summary.configure(
            text=f"{inputs} inputs   ·   {outputs} outputs\n{high_outputs} outputs HIGH   ·   {unresolved} unresolved"
        )

    def rename_node(self, node_id, label):
        label = label.strip()
        if not label:
            self.set_status("A component label cannot be empty", AMBER)
            return
        if self.circuit.nodes.get(node_id, {}).get("label") == label:
            return
        self.push_undo()
        self.circuit.nodes[node_id]["label"] = label
        self.refresh_all()
        self.set_status("Component label updated", GREEN)

    def toggle_input(self, node_id):
        node = self.circuit.nodes.get(node_id)
        if not node or node["type"] != "INPUT":
            return
        self.push_undo()
        node["value"] = not node["value"]
        self.refresh_all()
        self.set_status(f"{node['label']} switched {'ON' if node['value'] else 'OFF'}", GREEN if node["value"] else MUTED)

    def delete_selected(self):
        if self.selected_node and self.selected_node in self.circuit.nodes:
            node = self.circuit.nodes[self.selected_node]
            self.push_undo()
            self.circuit.remove_node(self.selected_node)
            self.set_status(f"Deleted {node['label']}", AMBER)
            self.selected_node = None
            self.selected_wire = None
            self.refresh_all()
        elif self.selected_wire:
            if any(wire["id"] == self.selected_wire for wire in self.circuit.wires):
                self.push_undo()
                self.circuit.remove_wire(self.selected_wire)
                self.set_status("Wire deleted", AMBER)
            self.selected_wire = None
            self.refresh_all()

    def push_undo(self):
        self.undo_stack.append(copy.deepcopy(self.circuit.to_dict()))
        if len(self.undo_stack) > 100:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def undo(self):
        if not self.undo_stack:
            self.set_status("Nothing to undo")
            return "break"
        self.redo_stack.append(copy.deepcopy(self.circuit.to_dict()))
        self.circuit = Circuit.from_dict(self.undo_stack.pop())
        self.selected_node = None
        self.selected_wire = None
        self.refresh_all()
        self.set_status("Undo complete", ACCENT)
        return "break"

    def redo(self):
        if not self.redo_stack:
            self.set_status("Nothing to redo")
            return "break"
        self.undo_stack.append(copy.deepcopy(self.circuit.to_dict()))
        self.circuit = Circuit.from_dict(self.redo_stack.pop())
        self.selected_node = None
        self.selected_wire = None
        self.refresh_all()
        self.set_status("Redo complete", ACCENT)
        return "break"

    def new_project(self):
        if self.circuit.nodes and not messagebox.askyesno("New circuit", "Start a new circuit? Unsaved changes will be lost."):
            return
        self.circuit = Circuit()
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.selected_node = None
        self.selected_wire = None
        self.project_path = None
        self.offset_x = 90
        self.offset_y = 80
        self.zoom = 1.0
        self.refresh_all()
        self.set_status("New circuit created", GREEN)

    def save_project(self):
        path = self.project_path
        if not path:
            path = filedialog.asksaveasfilename(
                title="Save CircuitBench project",
                defaultextension=".json",
                filetypes=[("CircuitBench JSON", "*.json"), ("JSON files", "*.json")],
                initialfile="untitled-circuit.json",
            )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as file:
                json.dump(self.circuit.to_dict(), file, indent=2)
            self.project_path = path
            self.set_status(f"Saved {path}", GREEN)
        except OSError as error:
            messagebox.showerror("Save failed", str(error))

    def open_project(self):
        path = filedialog.askopenfilename(
            title="Open CircuitBench project",
            filetypes=[("CircuitBench JSON", "*.json"), ("JSON files", "*.json")],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)
            loaded = Circuit.from_dict(data)
            self.circuit = loaded
            self.project_path = path
            self.undo_stack.clear()
            self.redo_stack.clear()
            self.selected_node = None
            self.selected_wire = None
            self.fit_workspace()
            self.refresh_all()
            self.set_status(f"Opened {path}", GREEN)
        except (OSError, json.JSONDecodeError, CircuitError, TypeError, ValueError) as error:
            messagebox.showerror("Open failed", str(error))

    def load_example(self, circuit, name):
        if self.circuit.nodes and not messagebox.askyesno("Load example", f"Replace the current circuit with the {name}?"):
            return
        self.circuit = circuit
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.selected_node = None
        self.selected_wire = None
        self.project_path = None
        self.fit_workspace()
        self.refresh_all()
        self.set_status(f"{name} example loaded", GREEN)

    def load_half_adder(self):
        self.load_example(build_half_adder(), "half-adder")

    def load_full_adder(self):
        self.load_example(build_full_adder(), "full-adder")

    def show_truth_table(self):
        try:
            inputs, outputs, rows = self.circuit.truth_table()
        except CircuitError as error:
            messagebox.showwarning("Truth table unavailable", str(error))
            return

        window = tk.Toplevel(self.root)
        window.title("CircuitBench — Truth table")
        window.configure(bg=PANEL)
        window.geometry("660x470")
        window.transient(self.root)
        window.grid_rowconfigure(1, weight=1)
        window.grid_columnconfigure(0, weight=1)

        heading = tk.Frame(window, bg=PANEL)
        heading.grid(row=0, column=0, sticky="ew", padx=18, pady=16)
        tk.Label(heading, text="TRUTH TABLE", bg=PANEL, fg=ACCENT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(heading, text=f"{len(inputs)} inputs · {len(rows)} combinations", bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 0))

        table_frame = tk.Frame(window, bg=PANEL)
        table_frame.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 18))
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        columns = [f"in_{index}" for index in range(len(inputs))] + [f"out_{index}" for index in range(len(outputs))]
        tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=14)
        style = ttk.Style(window)
        style.theme_use("clam")
        style.configure("Circuit.Treeview", background="#102239", foreground=TEXT, fieldbackground="#102239", rowheight=28, borderwidth=0)
        style.configure("Treeview.Heading", background="#18324D", foreground=TEXT, relief="flat", font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", "#205675")], foreground=[("selected", TEXT)])
        tree.configure(style="Circuit.Treeview")
        for index, node in enumerate(inputs):
            tree.heading(columns[index], text=node["label"])
            tree.column(columns[index], width=90, anchor="center")
        for index, node in enumerate(outputs):
            column = columns[len(inputs) + index]
            tree.heading(column, text=node["label"])
            tree.column(column, width=100, anchor="center")
        for row in rows:
            values = ["1" if bit else "0" for bit in row["inputs"]]
            values.extend("—" if bit is None else "1" if bit else "0" for bit in row["outputs"])
            tree.insert("", "end", values=values)
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

    def validate_circuit(self):
        issues = self.circuit.validate()
        self.last_validation = issues
        errors = [message for level, message in issues if level == "error"]
        warnings = [message for level, message in issues if level == "warning"]
        if not issues:
            messagebox.showinfo("Circuit validation", "Circuit passed validation. No structural issues were found.")
            self.set_status("Validation passed · no issues found", GREEN)
            return
        lines = []
        if errors:
            lines.append(f"ERRORS ({len(errors)})")
            lines.extend("•  " + item for item in errors)
        if warnings:
            if lines:
                lines.append("")
            lines.append(f"WARNINGS ({len(warnings)})")
            lines.extend("•  " + item for item in warnings)
        messagebox.showwarning("Circuit validation", "\n".join(lines))
        self.set_status(f"Validation found {len(errors)} errors and {len(warnings)} warnings", AMBER if errors else MUTED)

    def animate_signals(self):
        self.animation_phase = (self.animation_phase + 2) % 15
        if any(self.circuit.evaluate().get(wire["from"]) is True for wire in self.circuit.wires if wire["from"] in self.circuit.nodes):
            self.draw_canvas()
        self.root.after(160, self.animate_signals)


def main():
    root = tk.Tk()
    CircuitBenchApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
