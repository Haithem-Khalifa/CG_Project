"""Tkinter + embedded Matplotlib user interface."""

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
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


class CGProjectApp:
    def __init__(self, root):
        self.root = root
        self.root.title("2D Computer Graphics Studio (Bresenham, Midpoint, Scan-Line)")
        self.root.geometry("1200x780")

        self.fb = FrameBuffer(half_size=200)
        self.current_shape = None
        self.original_shape = None
        self.previous_shape = None
        self.history = []
        self.last_matrix = np.eye(3)

        self.outline_hex = "#1E293B"
        self.fill1_hex = "#3B82F6"
        self.fill2_hex = "#EC4899"

        self.shape_var = tk.StringVar(value="Triangle")
        self.fill_mode_var = tk.StringVar(value="Solid Fill")
        self.grad_dir_var = tk.StringVar(value="Vertical")
        self.transform_var = tk.StringVar(value="Translation")
        self.pivot_var = tk.StringVar(value="Origin (0,0)")
        self.reflect_axis_var = tk.StringVar(value="X-axis")
        self.show_shadow_var = tk.BooleanVar(value=True)

        self.shape_entries = {}
        self.transform_entries = {}

        self._build_layout()
        self._build_shape_inputs()
        self._build_transform_inputs()
        self.draw_new_shape()

    def _build_layout(self):
        left_outer = ttk.Frame(self.root, width=360)
        left_outer.pack(side=tk.LEFT, fill=tk.Y, padx=6, pady=6)
        left_outer.pack_propagate(False)

        canvas_scroll = tk.Canvas(left_outer, highlightthickness=0)
        scrollbar = ttk.Scrollbar(left_outer, orient="vertical", command=canvas_scroll.yview)
        self.ctrl_frame = ttk.Frame(canvas_scroll)

        self.ctrl_frame.bind(
            "<Configure>",
            lambda e: canvas_scroll.configure(scrollregion=canvas_scroll.bbox("all")),
        )
        canvas_scroll.create_window((0, 0), window=self.ctrl_frame, anchor="nw", width=340)
        canvas_scroll.configure(yscrollcommand=scrollbar.set)

        canvas_scroll.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Mousewheel support (Windows/macOS + Linux Button-4/5)
        canvas_scroll.bind_all("<MouseWheel>", lambda e: canvas_scroll.yview_scroll(int(-1 * (e.delta / 120)), "units"))
        canvas_scroll.bind_all("<Button-4>", lambda e: canvas_scroll.yview_scroll(-1, "units"))
        canvas_scroll.bind_all("<Button-5>", lambda e: canvas_scroll.yview_scroll(1, "units"))

        # --- SECTION 1: SHAPE ---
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
            width=18,
        )
        shape_cb.pack(side=tk.RIGHT)
        shape_cb.bind("<<ComboboxSelected>>", lambda e: self._build_shape_inputs())

        self.shape_inputs_frame = ttk.Frame(sec_shape)
        self.shape_inputs_frame.pack(fill=tk.X, pady=4)
        ttk.Button(sec_shape, text="Draw Shape", command=self.draw_new_shape).pack(fill=tk.X, pady=(4, 0))

        # --- SECTION 2: COLORS & FILL ---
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
            width=18,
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
            width=18,
        )
        dir_cb.pack(side=tk.RIGHT)
        dir_cb.bind("<<ComboboxSelected>>", lambda e: self.redraw_canvas())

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

        # --- SECTION 3: TRANSFORMATIONS ---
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
            width=18,
        )
        self.trans_cb.pack(side=tk.RIGHT)
        self.trans_cb.bind("<<ComboboxSelected>>", lambda e: self._build_transform_inputs())

        self.trans_inputs_frame = ttk.Frame(sec_trans)
        self.trans_inputs_frame.pack(fill=tk.X, pady=4)

        self.curve_notice = ttk.Label(
            sec_trans, text="", foreground="#B91C1C", wraplength=310, font=("TkDefaultFont", 8)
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

        # --- SECTION 4: 3x3 HOMOGENEOUS MATRIX ---
        sec_mat = ttk.LabelFrame(self.ctrl_frame, text="4. Last 3x3 Transformation Matrix", padding=8)
        sec_mat.pack(fill=tk.X, pady=(0, 8))

        self.matrix_label = ttk.Label(
            sec_mat,
            text=self._format_matrix(self.last_matrix),
            font=("Monospace", 9),
            justify=tk.LEFT,
        )
        self.matrix_label.pack(anchor="w")

        # --- RIGHT PANEL: MATPLOTLIB CANVAS ---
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

    def _add_pair_row(self, parent, label_text, key1, def1, key2, def2, store):
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text=label_text, width=14).pack(side=tk.LEFT)
        e1 = ttk.Entry(row, width=8)
        e1.insert(0, str(def1))
        e1.pack(side=tk.LEFT, padx=3)
        e2 = ttk.Entry(row, width=8)
        e2.insert(0, str(def2))
        e2.pack(side=tk.LEFT, padx=3)
        store[key1] = e1
        store[key2] = e2

    def _add_single_row(self, parent, label_text, key, default_val, store):
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text=label_text, width=14).pack(side=tk.LEFT)
        e = ttk.Entry(row, width=18)
        e.insert(0, str(default_val))
        e.pack(side=tk.LEFT, padx=3)
        store[key] = e

    def _build_shape_inputs(self):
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
            self._add_single_row(self.shape_inputs_frame, "Radius (r):", "r", 55, self.shape_entries)
        elif kind == "Ellipse":
            self._add_pair_row(self.shape_inputs_frame, "Center (x, y):", "cx", 40, "cy", 40, self.shape_entries)
            self._add_pair_row(self.shape_inputs_frame, "Radii (rx, ry):", "rx", 75, "ry", 40, self.shape_entries)

    def _build_transform_inputs(self):
        for w in self.trans_inputs_frame.winfo_children():
            w.destroy()
        self.transform_entries.clear()

        op = self.transform_var.get()
        if op == "Translation":
            self._add_pair_row(self.trans_inputs_frame, "Shift (tx, ty):", "tx", -80, "ty", 30, self.transform_entries)
        elif op == "Scaling":
            self._add_pair_row(self.trans_inputs_frame, "Factor (sx, sy):", "sx", 1.3, "sy", 1.3, self.transform_entries)
            self._add_pivot_selector(self.trans_inputs_frame)
        elif op == "Rotation":
            self._add_single_row(self.trans_inputs_frame, "Angle (deg):", "angle", 45, self.transform_entries)
            self._add_pivot_selector(self.trans_inputs_frame)
        elif op == "Reflection":
            row = ttk.Frame(self.trans_inputs_frame)
            row.pack(fill=tk.X, pady=2)
            ttk.Label(row, text="Reflect Across:", width=14).pack(side=tk.LEFT)
            cb = ttk.Combobox(
                row,
                textvariable=self.reflect_axis_var,
                values=["X-axis", "Y-axis", "Origin", "Line y = x", "Line y = -x"],
                state="readonly",
                width=16,
            )
            cb.pack(side=tk.LEFT, padx=3)
            cb.bind("<<ComboboxSelected>>", lambda e: self.redraw_canvas())
        elif op == "Shearing":
            self._add_pair_row(self.trans_inputs_frame, "Shear (shx,shy):", "shx", 0.5, "shy", 0.0, self.transform_entries)
            self._add_pivot_selector(self.trans_inputs_frame)

        self._update_transform_availability()
        if self.current_shape is not None:
            self.redraw_canvas()

    def _add_pivot_selector(self, parent):
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="Pivot Point:", width=14).pack(side=tk.LEFT)
        ttk.Combobox(
            row,
            textvariable=self.pivot_var,
            values=["Origin (0,0)", "Shape Center"],
            state="readonly",
            width=16,
        ).pack(side=tk.LEFT, padx=3)

    def _update_transform_availability(self):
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

    def _pick_color(self, target):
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
        return float(entry_dict[key].get().strip())

    def draw_new_shape(self):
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

        self.current_shape = shape
        self.original_shape = copy.deepcopy(shape)
        self.previous_shape = None
        self.history.clear()
        self.last_matrix = np.eye(3)
        self.matrix_label.config(text=self._format_matrix(self.last_matrix))

        self._update_transform_availability()
        self.redraw_canvas()

    def apply_transformation(self):
        if self.current_shape is None:
            messagebox.showinfo("No Shape", "Please draw a shape first.")
            return

        op = self.transform_var.get()
        pivot = self.current_shape.center() if self.pivot_var.get() == "Shape Center" else (0.0, 0.0)
        params = {}

        try:
            if op == "Translation":
                matrix = mat_translate(
                    self._get_float(self.transform_entries, "tx"),
                    self._get_float(self.transform_entries, "ty"),
                )
            elif op == "Scaling":
                sx = self._get_float(self.transform_entries, "sx")
                sy = self._get_float(self.transform_entries, "sy")
                if sx == 0 or sy == 0:
                    raise ValueError("Scale factors cannot be zero.")
                matrix = mat_scale(sx, sy, pivot)
                params = {"sx": sx, "sy": sy}
            elif op == "Rotation":
                matrix = mat_rotate(self._get_float(self.transform_entries, "angle"), pivot)
            elif op == "Reflection":
                axis = self.reflect_axis_var.get()
                matrix = mat_reflect(axis)
                params = {"axis": axis}
            elif op == "Shearing":
                matrix = mat_shear(
                    self._get_float(self.transform_entries, "shx"),
                    self._get_float(self.transform_entries, "shy"),
                    pivot,
                )
            else:
                return
        except ValueError as exc:
            messagebox.showerror("Invalid Input", f"Please enter valid transformation values.\nDetails: {exc}")
            return

        self.history.append(copy.deepcopy(self.current_shape))
        self.previous_shape = copy.deepcopy(self.current_shape)

        self.current_shape.apply_matrix(matrix, op, params)
        self.last_matrix = matrix
        self.matrix_label.config(text=self._format_matrix(self.last_matrix))

        self._update_transform_availability()
        self.redraw_canvas()

    def undo_transform(self):
        if not self.history:
            messagebox.showinfo("Undo", "No previous transformation to undo.")
            return
        self.current_shape = self.history.pop()
        self.previous_shape = copy.deepcopy(self.history[-1]) if self.history else None
        self._update_transform_availability()
        self.redraw_canvas()

    def reset_shape(self):
        if self.original_shape is None:
            return
        self.current_shape = copy.deepcopy(self.original_shape)
        self.previous_shape = None
        self.history.clear()
        self.last_matrix = np.eye(3)
        self.matrix_label.config(text=self._format_matrix(self.last_matrix))
        self._update_transform_availability()
        self.redraw_canvas()

    def redraw_canvas(self):
        self.fb.clear()

        outline_rgb = hex_to_rgb(self.outline_hex)
        fill1_rgb = hex_to_rgb(self.fill1_hex)
        fill2_rgb = hex_to_rgb(self.fill2_hex)
        fill_mode = self.fill_mode_var.get()
        grad_dir = self.grad_dir_var.get()

        if self.show_shadow_var.get() and self.previous_shape is not None:
            self.previous_shape.render(
                self.fb, outline_rgb, fill_mode, fill1_rgb, fill2_rgb, grad_dir, alpha=0.22
            )

        if self.current_shape is not None:
            self.current_shape.render(
                self.fb, outline_rgb, fill_mode, fill1_rgb, fill2_rgb, grad_dir, alpha=1.0
            )
            self.status_label.config(text=self.current_shape.summary())

        self.ax.clear()
        self.ax.imshow(
            self.fb.grid,
            origin="lower",
            extent=[-self.fb.half, self.fb.half, -self.fb.half, self.fb.half],
            interpolation="nearest",
        )
        self.ax.axhline(0, color="#64748B", linewidth=0.9, linestyle="--")
        self.ax.axvline(0, color="#64748B", linewidth=0.9, linestyle="--")

        if self.transform_var.get() == "Reflection":
            axis = self.reflect_axis_var.get()
            if axis == "Line y = x":
                self.ax.plot([-self.fb.half, self.fb.half], [-self.fb.half, self.fb.half],
                             color="#94A3B8", linestyle=":", linewidth=1.0)
            elif axis == "Line y = -x":
                self.ax.plot([-self.fb.half, self.fb.half], [self.fb.half, -self.fb.half],
                             color="#94A3B8", linestyle=":", linewidth=1.0)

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
        lines = []
        for row in m:
            vals = [0.0 if abs(v) < 1e-9 else v for v in row]
            lines.append(f"[ {vals[0]:7.2f}  {vals[1]:7.2f}  {vals[2]:7.2f} ]")
        return "\n".join(lines)