"""
Graphical User Interface (Tkinter + embedded Matplotlib).
Handles user inputs (shapes, colors, transformations, undo/reset) and displays
the NumPy FrameBuffer inside a Cartesian Matplotlib plot with visual guides.
"""

import copy
import tkinter as tk
from tkinter import ttk, colorchooser, messagebox

import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from algorithms import (
    mat_translate,
    mat_scale,
    mat_rotate,
    mat_reflect,
    mat_shear,
)
from engine.framebuffer import FrameBuffer
from engine.shapes import Shape


def hex_to_rgb(hex_color):
    """Convert a Tkinter hex color string (e.g. '#3B82F6') to float RGB in [0.0, 1.0]."""
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


class CGProjectApp:
    """Main desktop application controller tying together the UI, Shape, and FrameBuffer."""

    def __init__(self, root):
        self.root = root
        self.root.title("Interactive 2D Multi-Shape Rasterizer & Transformer")
        self.root.geometry("1220x800")

        # Framebuffer & shape state management (including history stack for Undo & Shadow)
        self.fb = FrameBuffer(half_size=200)
        self.current_shape = None
        self.original_shape = None
        self.previous_shape = None
        self.history = []
        self.last_matrix = np.eye(3)

        # Default UI colors
        self.outline_hex = "#1E293B"
        self.fill1_hex = "#3B82F6"
        self.fill2_hex = "#EC4899"

        # Tkinter control variables bound to dropdowns and checkboxes
        self.shape_var = tk.StringVar(value="Triangle")
        self.fill_mode_var = tk.StringVar(value="Solid Fill")
        self.grad_dir_var = tk.StringVar(value="Vertical")
        self.transform_var = tk.StringVar(value="Translation")
        self.pivot_var = tk.StringVar(value="Origin (0,0)")
        self.reflect_axis_var = tk.StringVar(value="X-axis")
        self.show_shadow_var = tk.BooleanVar(value=True)

        # Dictionaries storing dynamic Entry widgets so we can read user numbers easily
        self.shape_entries = {}
        self.transform_entries = {}
        self.pivot_entries = {}
        self.reflect_entries = {}

        # Sub-frames for optional inputs (custom fixed point F and custom reflection line c)
        self.pivot_custom_frame = None
        self.reflect_val_frame = None

        # Build the interface and draw an initial default triangle on launch
        self._build_layout()
        self._build_shape_inputs()
        self._build_transform_inputs()
        self.draw_new_shape()

    # ==========================================================================
    # 1. WINDOW LAYOUT CONSTRUCTION
    # ==========================================================================

    def _build_layout(self):
        """Create the left scrollable control sidebar and the right Matplotlib canvas."""
        # --- Left scrollable sidebar ---
        left_outer = ttk.Frame(self.root, width=370)
        left_outer.pack(side=tk.LEFT, fill=tk.Y, padx=6, pady=6)
        left_outer.pack_propagate(False)

        canvas_scroll = tk.Canvas(left_outer, highlightthickness=0)
        scrollbar = ttk.Scrollbar(left_outer, orient="vertical", command=canvas_scroll.yview)
        self.ctrl_frame = ttk.Frame(canvas_scroll)

        # Update scroll region whenever dynamic input widgets expand or collapse
        self.ctrl_frame.bind(
            "<Configure>",
            lambda e: canvas_scroll.configure(scrollregion=canvas_scroll.bbox("all")),
        )
        canvas_scroll.create_window((0, 0), window=self.ctrl_frame, anchor="nw", width=350)
        canvas_scroll.configure(yscrollcommand=scrollbar.set)

        canvas_scroll.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Enable mousewheel scrolling across Windows, macOS, and Linux
        canvas_scroll.bind_all(
            "<MouseWheel>", lambda e: canvas_scroll.yview_scroll(int(-1 * (e.delta / 120)), "units")
        )
        canvas_scroll.bind_all("<Button-4>", lambda e: canvas_scroll.yview_scroll(-1, "units"))
        canvas_scroll.bind_all("<Button-5>", lambda e: canvas_scroll.yview_scroll(1, "units"))

        # --- SECTION 1: SHAPE SELECTION & COORDINATES ---
        sec_shape = ttk.LabelFrame(self.ctrl_frame, text="1. Shape & Points", padding=8)
        sec_shape.pack(fill=tk.X, pady=(0, 8))

        row = ttk.Frame(sec_shape)
        row.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(row, text="Shape:").pack(side=tk.LEFT)
        shape_cb = ttk.Combobox(
            row,
            textvariable=self.shape_var,
            values=["Triangle", "Rectangle", "Square", "Circle", "Ellipse"],
            state="readonly",
            width=20,
        )
        shape_cb.pack(side=tk.RIGHT)
        shape_cb.bind("<<ComboboxSelected>>", lambda e: self._build_shape_inputs())

        self.shape_inputs_frame = ttk.Frame(sec_shape)
        self.shape_inputs_frame.pack(fill=tk.X, pady=4)
        ttk.Button(sec_shape, text="Draw Shape", command=self.draw_new_shape).pack(fill=tk.X, pady=(4, 0))

        # --- SECTION 2: COLORS & SCAN-LINE FILL ---
        sec_color = ttk.LabelFrame(self.ctrl_frame, text="2. Colors & Scan-Line Fill", padding=8)
        sec_color.pack(fill=tk.X, pady=(0, 8))

        row_mode = ttk.Frame(sec_color)
        row_mode.pack(fill=tk.X, pady=2)
        ttk.Label(row_mode, text="Fill Mode:").pack(side=tk.LEFT)
        mode_cb = ttk.Combobox(
            row_mode,
            textvariable=self.fill_mode_var,
            values=["No Fill", "Solid Fill", "2-Color Gradient"],
            state="readonly",
            width=20,
        )
        mode_cb.pack(side=tk.RIGHT)
        mode_cb.bind("<<ComboboxSelected>>", lambda e: self.redraw_canvas())

        row_dir = ttk.Frame(sec_color)
        row_dir.pack(fill=tk.X, pady=2)
        ttk.Label(row_dir, text="Gradient Dir:").pack(side=tk.LEFT)
        dir_cb = ttk.Combobox(
            row_dir,
            textvariable=self.grad_dir_var,
            values=["Vertical", "Horizontal"],
            state="readonly",
            width=20,
        )
        dir_cb.pack(side=tk.RIGHT)
        dir_cb.bind("<<ComboboxSelected>>", lambda e: self.redraw_canvas())

        # Color picker buttons for outline, fill color 1, and gradient color 2
        btn_row = ttk.Frame(sec_color)
        btn_row.pack(fill=tk.X, pady=(6, 2))

        self.btn_outline = tk.Button(
            btn_row, text="Outline", bg=self.outline_hex, fg="white",
            command=lambda: self._pick_color("outline"),
        )
        self.btn_outline.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))

        self.btn_fill1 = tk.Button(
            btn_row, text="Fill Color 1", bg=self.fill1_hex, fg="white",
            command=lambda: self._pick_color("fill1"),
        )
        self.btn_fill1.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=3)

        self.btn_fill2 = tk.Button(
            btn_row, text="Fill Color 2", bg=self.fill2_hex, fg="white",
            command=lambda: self._pick_color("fill2"),
        )
        self.btn_fill2.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(3, 0))

        # --- SECTION 3: 2D HOMOGENEOUS TRANSFORMATIONS ---
        sec_trans = ttk.LabelFrame(self.ctrl_frame, text="3. 2D Transformations", padding=8)
        sec_trans.pack(fill=tk.X, pady=(0, 8))

        row_t = ttk.Frame(sec_trans)
        row_t.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(row_t, text="Operation:").pack(side=tk.LEFT)
        self.trans_cb = ttk.Combobox(
            row_t,
            textvariable=self.transform_var,
            values=["Translation", "Scaling", "Rotation", "Reflection", "Shearing"],
            state="readonly",
            width=20,
        )
        self.trans_cb.pack(side=tk.RIGHT)
        self.trans_cb.bind("<<ComboboxSelected>>", lambda e: self._build_transform_inputs())

        self.trans_inputs_frame = ttk.Frame(sec_trans)
        self.trans_inputs_frame.pack(fill=tk.X, pady=4)

        # Warning label shown when an unsupported curve transform is selected
        self.curve_notice = ttk.Label(
            sec_trans, text="", foreground="#B91C1C", wraplength=320, font=("TkDefaultFont", 8)
        )
        self.curve_notice.pack(fill=tk.X, pady=(0, 4))

        self.apply_trans_btn = ttk.Button(
            sec_trans, text="Apply Transformation", command=self.apply_transformation
        )
        self.apply_trans_btn.pack(fill=tk.X, pady=(2, 6))

        act_row = ttk.Frame(sec_trans)
        act_row.pack(fill=tk.X, pady=(0, 4))
        ttk.Button(act_row, text="Undo", command=self.undo_transform).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3)
        )
        ttk.Button(act_row, text="Reset Original", command=self.reset_shape).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=(3, 0)
        )

        ttk.Checkbutton(
            sec_trans,
            text="Show previous position as shadow",
            variable=self.show_shadow_var,
            command=self.redraw_canvas,
        ).pack(anchor="w", pady=(4, 0))

        # --- SECTION 4: LIVE 3x3 TRANSFORMATION MATRIX DISPLAY ---
        sec_mat = ttk.LabelFrame(self.ctrl_frame, text="4. Last 3x3 Matrix M", padding=8)
        sec_mat.pack(fill=tk.X, pady=(0, 8))

        self.matrix_label = ttk.Label(
            sec_mat,
            text=self._format_matrix(self.last_matrix),
            font=("Monospace", 9),
            justify=tk.LEFT,
        )
        self.matrix_label.pack(anchor="w")

        # --- Right panel: Embedded Matplotlib Figure + Zoom Toolbar + Status Bar ---
        right_frame = ttk.Frame(self.root)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=6, pady=6)

        self.fig = Figure(figsize=(7, 7), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.fig.subplots_adjust(left=0.13, right=0.96, top=0.93, bottom=0.09)

        self.canvas = FigureCanvasTkAgg(self.fig, master=right_frame)
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        toolbar = NavigationToolbar2Tk(self.canvas, right_frame)
        toolbar.update()
        toolbar.pack(side=tk.BOTTOM, fill=tk.X)

        self.status_label = ttk.Label(
            right_frame, text="Ready", relief=tk.SUNKEN, anchor="w", padding=(6, 3)
        )
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X, pady=(4, 0))

    # ==========================================================================
    # 2. DYNAMIC FORM INPUT BUILDERS
    # ==========================================================================

    def _add_pair_row(self, parent, label_text, key1, def1, key2, def2, store):
        """Helper: add a labeled row containing two side-by-side numeric entry boxes."""
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text=label_text, width=15).pack(side=tk.LEFT)
        e1 = ttk.Entry(row, width=8)
        e1.insert(0, str(def1))
        e1.pack(side=tk.LEFT, padx=3)
        e2 = ttk.Entry(row, width=8)
        e2.insert(0, str(def2))
        e2.pack(side=tk.LEFT, padx=3)
        store[key1] = e1
        store[key2] = e2

    def _add_single_row(self, parent, label_text, key, default_val, store):
        """Helper: add a labeled row containing one numeric entry box."""
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text=label_text, width=15).pack(side=tk.LEFT)
        e = ttk.Entry(row, width=18)
        e.insert(0, str(default_val))
        e.pack(side=tk.LEFT, padx=3)
        store[key] = e

    def _build_shape_inputs(self):
        """Rebuild the point/radius input boxes whenever the user picks a different shape."""
        for w in self.shape_inputs_frame.winfo_children():
            w.destroy()
        self.shape_entries.clear()

        kind = self.shape_var.get()
        if kind == "Triangle":
            self._add_pair_row(self.shape_inputs_frame, "Point A (x, y):", "ax", 20, "ay", 20, self.shape_entries)
            self._add_pair_row(self.shape_inputs_frame, "Point B (x, y):", "bx", 120, "by", 30, self.shape_entries)
            self._add_pair_row(self.shape_inputs_frame, "Point C (x, y):", "cx", 60, "cy", 120, self.shape_entries)
        elif kind == "Rectangle":
            self._add_pair_row(self.shape_inputs_frame, "Corner 1 (x,y):", "x1", 20, "y1", 20, self.shape_entries)
            self._add_pair_row(self.shape_inputs_frame, "Corner 2 (x,y):", "x2", 130, "y2", 90, self.shape_entries)
        elif kind == "Square":
            self._add_pair_row(self.shape_inputs_frame, "Corner (x, y):", "x", 20, "y", 20, self.shape_entries)
            self._add_single_row(self.shape_inputs_frame, "Side Length:", "side", 80, self.shape_entries)
        elif kind == "Circle":
            self._add_pair_row(self.shape_inputs_frame, "Center (x, y):", "cx", 40, "cy", 40, self.shape_entries)
            self._add_single_row(self.shape_inputs_frame, "Radius (R):", "r", 55, self.shape_entries)
        elif kind == "Ellipse":
            self._add_pair_row(self.shape_inputs_frame, "Center (x, y):", "cx", 40, "cy", 40, self.shape_entries)
            self._add_pair_row(self.shape_inputs_frame, "Radii (a, b):", "rx", 75, "ry", 40, self.shape_entries)

    def _build_transform_inputs(self):
        """Rebuild parameter inputs whenever the user switches the transformation operation."""
        for w in self.trans_inputs_frame.winfo_children():
            w.destroy()
        self.transform_entries.clear()
        self.pivot_entries.clear()
        self.reflect_entries.clear()
        self.pivot_custom_frame = None
        self.reflect_val_frame = None

        op = self.transform_var.get()

        if op == "Translation":
            self._add_pair_row(self.trans_inputs_frame, "Shift (Tx, Ty):", "tx", -80, "ty", 30, self.transform_entries)

        elif op == "Scaling":
            self._add_pair_row(self.trans_inputs_frame, "Factor (Sx,Sy):", "sx", 1.3, "sy", 1.3, self.transform_entries)
            self._add_pivot_selector(self.trans_inputs_frame)

        elif op == "Rotation":
            self._add_single_row(self.trans_inputs_frame, "Angle (theta):", "angle", 45, self.transform_entries)
            self._add_pivot_selector(self.trans_inputs_frame)

        elif op == "Reflection":
            row = ttk.Frame(self.trans_inputs_frame)
            row.pack(fill=tk.X, pady=2)
            ttk.Label(row, text="Reflect Across:", width=15).pack(side=tk.LEFT)
            cb = ttk.Combobox(
                row,
                textvariable=self.reflect_axis_var,
                values=[
                    "X-axis", "Y-axis", "Origin",
                    "Line y = x", "Line y = -x",
                    "Line y = c", "Line x = c",
                ],
                state="readonly",
                width=17,
            )
            cb.pack(side=tk.LEFT, padx=3)
            cb.bind("<<ComboboxSelected>>", lambda e: self._update_reflect_extra_input())

            # Sub-frame for typing constant c when Line y = c or Line x = c is selected
            self.reflect_val_frame = ttk.Frame(self.trans_inputs_frame)
            self.reflect_val_frame.pack(fill=tk.X)
            self._update_reflect_extra_input(redraw=False)

        elif op == "Shearing":
            self._add_pair_row(self.trans_inputs_frame, "Shear (Shx,Shy):", "shx", 0.5, "shy", 0.0, self.transform_entries)
            self._add_pivot_selector(self.trans_inputs_frame)

        self._update_transform_availability()
        if self.current_shape is not None:
            self.redraw_canvas()

    def _add_pivot_selector(self, parent):
        """Add fixed-point selector F = (a, b): Origin, Shape Center, or Custom Point."""
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="Fixed Point F:", width=15).pack(side=tk.LEFT)
        cb = ttk.Combobox(
            row,
            textvariable=self.pivot_var,
            values=["Origin (0,0)", "Shape Center", "Custom Point F(a,b)"],
            state="readonly",
            width=17,
        )
        cb.pack(side=tk.LEFT, padx=3)
        cb.bind("<<ComboboxSelected>>", lambda e: self._update_pivot_extra_input())

        # Sub-frame for custom (a, b) coordinates
        self.pivot_custom_frame = ttk.Frame(parent)
        self.pivot_custom_frame.pack(fill=tk.X)
        self._update_pivot_extra_input(redraw=False)

    def _update_pivot_extra_input(self, redraw=True):
        """Show (a, b) text boxes only when 'Custom Point F(a,b)' is selected."""
        if self.pivot_custom_frame is None:
            return
        for w in self.pivot_custom_frame.winfo_children():
            w.destroy()
        self.pivot_entries.clear()

        if self.pivot_var.get() == "Custom Point F(a,b)":
            self._add_pair_row(self.pivot_custom_frame, "Custom F (a,b):", "fa", 20, "fb", 20, self.pivot_entries)

        if redraw and self.current_shape is not None:
            self.redraw_canvas()

    def _update_reflect_extra_input(self, redraw=True):
        """Show the constant 'c' input box only when reflecting across Line y = c or Line x = c."""
        if self.reflect_val_frame is None:
            return
        for w in self.reflect_val_frame.winfo_children():
            w.destroy()
        self.reflect_entries.clear()

        axis = self.reflect_axis_var.get()
        if axis == "Line y = c":
            self._add_single_row(self.reflect_val_frame, "Line value c:", "c", 20, self.reflect_entries)
        elif axis == "Line x = c":
            self._add_single_row(self.reflect_val_frame, "Line value c:", "c", 20, self.reflect_entries)

        if redraw and self.current_shape is not None:
            self.redraw_canvas()

    def _update_transform_availability(self):
        """Disable Rotation and Shearing for Circles/Ellipses so Midpoint algorithms stay exact."""
        op = self.transform_var.get()
        if self.current_shape and self.current_shape.is_curve and op in ("Rotation", "Shearing"):
            self.apply_trans_btn.config(state=tk.DISABLED)
            self.curve_notice.config(
                text=f"{op} is disabled for {self.current_shape.kind} to keep Midpoint algorithms exact. "
                     "Use Translation, Scaling, or Reflection."
            )
        else:
            self.apply_trans_btn.config(state=tk.NORMAL)
            self.curve_notice.config(text="")

    # ==========================================================================
    # 3. USER ACTIONS (COLORS, DRAWING, TRANSFORMING, UNDO, RESET)
    # ==========================================================================

    def _pick_color(self, target):
        """Open a color picker dialog and redraw the shape with the chosen color."""
        current = {"outline": self.outline_hex, "fill1": self.fill1_hex, "fill2": self.fill2_hex}[target]
        _, hex_val = colorchooser.askcolor(color=current, title="Choose Color")
        if not hex_val:
            return

        if target == "outline":
            self.outline_hex = hex_val
            self.btn_outline.config(bg=hex_val)
        elif target == "fill1":
            self.fill1_hex = hex_val
            self.btn_fill1.config(bg=hex_val)
        elif target == "fill2":
            self.fill2_hex = hex_val
            self.btn_fill2.config(bg=hex_val)

        self.redraw_canvas()

    def _get_float(self, entry_dict, key):
        """Parse and return a float from a named Entry widget."""
        return float(entry_dict[key].get().strip())

    def _get_fixed_point(self):
        """Return the currently selected fixed point F = (a, b) for Scaling, Rotation, or Shearing."""
        mode = self.pivot_var.get()
        if mode == "Shape Center" and self.current_shape is not None:
            return self.current_shape.center()
        if mode == "Custom Point F(a,b)":
            return (
                self._get_float(self.pivot_entries, "fa"),
                self._get_float(self.pivot_entries, "fb"),
            )
        return (0.0, 0.0)

    def draw_new_shape(self):
        """Read the user's shape parameters, construct a new Shape, and reset history."""
        kind = self.shape_var.get()
        try:
            if kind == "Triangle":
                verts = [
                    (self._get_float(self.shape_entries, "ax"), self._get_float(self.shape_entries, "ay")),
                    (self._get_float(self.shape_entries, "bx"), self._get_float(self.shape_entries, "by")),
                    (self._get_float(self.shape_entries, "cx"), self._get_float(self.shape_entries, "cy")),
                ]
                shape = Shape("Triangle", vertices=verts)

            elif kind == "Rectangle":
                x1, y1 = self._get_float(self.shape_entries, "x1"), self._get_float(self.shape_entries, "y1")
                x2, y2 = self._get_float(self.shape_entries, "x2"), self._get_float(self.shape_entries, "y2")
                shape = Shape("Rectangle", vertices=[(x1, y1), (x2, y1), (x2, y2), (x1, y2)])

            elif kind == "Square":
                x, y = self._get_float(self.shape_entries, "x"), self._get_float(self.shape_entries, "y")
                s = self._get_float(self.shape_entries, "side")
                if s <= 0:
                    raise ValueError("Side length must be positive.")
                shape = Shape("Square", vertices=[(x, y), (x + s, y), (x + s, y + s), (x, y + s)])

            elif kind == "Circle":
                cx, cy = self._get_float(self.shape_entries, "cx"), self._get_float(self.shape_entries, "cy")
                r = self._get_float(self.shape_entries, "r")
                if r <= 0:
                    raise ValueError("Radius must be positive.")
                shape = Shape("Circle", cx=cx, cy=cy, rx=r, ry=r)

            elif kind == "Ellipse":
                cx, cy = self._get_float(self.shape_entries, "cx"), self._get_float(self.shape_entries, "cy")
                rx, ry = self._get_float(self.shape_entries, "rx"), self._get_float(self.shape_entries, "ry")
                if rx <= 0 or ry <= 0:
                    raise ValueError("Radii must be positive.")
                shape = Shape("Ellipse", cx=cx, cy=cy, rx=rx, ry=ry)
            else:
                return
        except ValueError as exc:
            messagebox.showerror("Invalid Input", f"Please enter valid numbers.\nDetails: {exc}")
            return

        # Store fresh shape and clear previous shadow / undo stack
        self.current_shape = shape
        self.original_shape = copy.deepcopy(shape)
        self.previous_shape = None
        self.history.clear()
        self.last_matrix = np.eye(3)
        self.matrix_label.config(text=self._format_matrix(self.last_matrix))

        self._update_transform_availability()
        self.redraw_canvas()

    def apply_transformation(self):
        """Build the 3x3 homogeneous matrix M for the chosen operation and apply it."""
        if self.current_shape is None:
            messagebox.showinfo("No Shape", "Please draw a shape first.")
            return

        op = self.transform_var.get()
        params = {}

        try:
            if op == "Translation":
                tx = self._get_float(self.transform_entries, "tx")
                ty = self._get_float(self.transform_entries, "ty")
                matrix = mat_translate(tx, ty)

            elif op == "Scaling":
                sx = self._get_float(self.transform_entries, "sx")
                sy = self._get_float(self.transform_entries, "sy")
                if sx == 0 or sy == 0:
                    raise ValueError("Scale factors cannot be zero.")
                F = self._get_fixed_point()
                matrix = mat_scale(sx, sy, F)
                params = {"sx": sx, "sy": sy}

            elif op == "Rotation":
                angle = self._get_float(self.transform_entries, "angle")
                F = self._get_fixed_point()
                matrix = mat_rotate(angle, F)

            elif op == "Reflection":
                axis = self.reflect_axis_var.get()
                line_val = self._get_float(self.reflect_entries, "c") if axis in ("Line y = c", "Line x = c") else 0.0
                matrix = mat_reflect(axis, line_val)
                params = {"axis": axis}

            elif op == "Shearing":
                shx = self._get_float(self.transform_entries, "shx")
                shy = self._get_float(self.transform_entries, "shy")
                F = self._get_fixed_point()
                matrix = mat_shear(shx, shy, F)
            else:
                return
        except ValueError as exc:
            messagebox.showerror("Invalid Input", f"Please enter valid transformation values.\nDetails: {exc}")
            return

        # Save a snapshot of the current shape for Undo and Shadow rendering
        self.history.append(copy.deepcopy(self.current_shape))
        self.previous_shape = copy.deepcopy(self.current_shape)

        # Apply the 3x3 matrix M to the shape
        self.current_shape.apply_matrix(matrix, op, params)
        self.last_matrix = matrix
        self.matrix_label.config(text=self._format_matrix(self.last_matrix))

        self._update_transform_availability()
        self.redraw_canvas()

    def undo_transform(self):
        """Pop the last shape state from the history stack."""
        if not self.history:
            messagebox.showinfo("Undo", "No previous transformation to undo.")
            return
        self.current_shape = self.history.pop()
        self.previous_shape = copy.deepcopy(self.history[-1]) if self.history else None
        self._update_transform_availability()
        self.redraw_canvas()

    def reset_shape(self):
        """Restore the shape to its original coordinates before any transformations."""
        if self.original_shape is None:
            return
        self.current_shape = copy.deepcopy(self.original_shape)
        self.previous_shape = None
        self.history.clear()
        self.last_matrix = np.eye(3)
        self.matrix_label.config(text=self._format_matrix(self.last_matrix))
        self._update_transform_availability()
        self.redraw_canvas()

    # ==========================================================================
    # 4. FRAMEBUFFER RENDERING & VISUAL GUIDES
    # ==========================================================================

    def _draw_transform_guides(self):
        """
        Draw green helper overlays matching the lecture slides:
        - Green dashed line for active Reflection axes (including y = c and x = c)
        - Green square marker F(a, b) for active Fixed Points
        """
        op = self.transform_var.get()
        limit = self.fb.half

        # Guide 1: Reflection axis line or origin marker
        if op == "Reflection":
            axis = self.reflect_axis_var.get()
            if axis == "X-axis":
                self.ax.axhline(0, color="#16A34A", linestyle="--", linewidth=1.4)
                self.ax.text(-limit + 8, 6, "X-axis", color="#16A34A", fontsize=8, weight="bold")
            elif axis == "Y-axis":
                self.ax.axvline(0, color="#16A34A", linestyle="--", linewidth=1.4)
                self.ax.text(6, limit - 16, "Y-axis", color="#16A34A", fontsize=8, weight="bold")
            elif axis == "Origin":
                self.ax.plot(0, 0, marker="s", color="#16A34A", markersize=6)
                self.ax.text(6, -14, "O(0, 0)", color="#16A34A", fontsize=8, weight="bold")
            elif axis == "Line y = x":
                self.ax.plot([-limit, limit], [-limit, limit], color="#16A34A", linestyle="--", linewidth=1.3)
                self.ax.text(limit - 52, limit - 18, "y = x", color="#16A34A", fontsize=8, weight="bold")
            elif axis == "Line y = -x":
                self.ax.plot([-limit, limit], [limit, -limit], color="#16A34A", linestyle="--", linewidth=1.3)
                self.ax.text(limit - 58, -limit + 10, "y = -x", color="#16A34A", fontsize=8, weight="bold")
            elif axis == "Line y = c":
                try:
                    c = self._get_float(self.reflect_entries, "c")
                    self.ax.axhline(c, color="#16A34A", linestyle="--", linewidth=1.4)
                    self.ax.text(-limit + 8, c + 6, f"y = {c:g}", color="#16A34A", fontsize=8, weight="bold")
                except (ValueError, KeyError):
                    pass
            elif axis == "Line x = c":
                try:
                    c = self._get_float(self.reflect_entries, "c")
                    self.ax.axvline(c, color="#16A34A", linestyle="--", linewidth=1.4)
                    self.ax.text(c + 6, limit - 16, f"x = {c:g}", color="#16A34A", fontsize=8, weight="bold")
                except (ValueError, KeyError):
                    pass

        # Guide 2: Fixed point marker F(a, b) for Scaling, Rotation, and Shearing
        elif op in ("Scaling", "Rotation", "Shearing"):
            try:
                fx, fy = self._get_fixed_point()
                self.ax.plot(fx, fy, marker="s", color="#16A34A", markersize=6)
                label = "O(0, 0)" if (fx == 0 and fy == 0) else f"F({fx:g}, {fy:g})"
                self.ax.text(fx + 6, fy - 14, label, color="#16A34A", fontsize=8, weight="bold")
            except (ValueError, KeyError):
                pass

    def redraw_canvas(self):
        """Clear the FrameBuffer, rasterize shadow + active shape, and refresh Matplotlib."""
        self.fb.clear()

        outline_rgb = hex_to_rgb(self.outline_hex)
        fill1_rgb = hex_to_rgb(self.fill1_hex)
        fill2_rgb = hex_to_rgb(self.fill2_hex)
        fill_mode = self.fill_mode_var.get()
        grad_dir = self.grad_dir_var.get()

        # Pass 1: Draw the previous position as a translucent shadow (alpha = 0.22)
        if self.show_shadow_var.get() and self.previous_shape is not None:
            self.previous_shape.render(
                self.fb, outline_rgb, fill_mode, fill1_rgb, fill2_rgb, grad_dir, alpha=0.22
            )

        # Pass 2: Draw the current shape on top at full opacity (alpha = 1.0)
        if self.current_shape is not None:
            self.current_shape.render(
                self.fb, outline_rgb, fill_mode, fill1_rgb, fill2_rgb, grad_dir, alpha=1.0
            )
            self.status_label.config(text=self.current_shape.summary())

        # Display the raw NumPy pixel grid in Matplotlib (origin='lower' keeps +Y pointing up)
        self.ax.clear()
        self.ax.imshow(
            self.fb.grid,
            origin="lower",
            extent=[-self.fb.half, self.fb.half, -self.fb.half, self.fb.half],
            interpolation="nearest",
        )

        # Draw subtle Cartesian axes and grid lines
        self.ax.axhline(0, color="#64748B", linewidth=0.9, linestyle="--")
        self.ax.axvline(0, color="#64748B", linewidth=0.9, linestyle="--")

        # Overlay green fixed-point marker or reflection axis guide
        self._draw_transform_guides()

        self.ax.set_xlim(-self.fb.half, self.fb.half)
        self.ax.set_ylim(-self.fb.half, self.fb.half)
        self.ax.set_xticks(range(-200, 201, 50))
        self.ax.set_yticks(range(-200, 201, 50))
        self.ax.set_xlabel("X")
        self.ax.set_ylabel("Y")
        self.ax.set_title("2D Rasterized Framebuffer (-200 to +200)")
        self.ax.grid(True, alpha=0.25)

        self.canvas.draw_idle()

    @staticmethod
    def _format_matrix(m):
        """Format a 3x3 NumPy matrix cleanly for the sidebar display."""
        lines = []
        for row in m:
            # Clean tiny floating-point noise like -0.00 so the matrix reads neatly
            vals = [0.0 if abs(v) < 1e-9 else v for v in row]
            lines.append(f"[ {vals[0]:7.2f}  {vals[1]:7.2f}  {vals[2]:7.2f} ]")
        return "\n".join(lines)