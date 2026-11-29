"""Shape model that dispatches drawing and transformations to the algorithms package."""

import math
from algorithms import (
    bresenham_line,
    midpoint_circle,
    midpoint_ellipse,
    scanline_fill_polygon,
    scanline_fill_curve,
    transform_point,
)


class Shape:
    """
    Represents any of the 5 supported shapes:
    - Polygons (Triangle, Rectangle, Square): stored as list of (x, y) vertices
    - Circle / Ellipse: stored as center (cx, cy) and radii (rx, ry)
    """

    def __init__(self, kind, vertices=None, cx=0.0, cy=0.0, rx=0.0, ry=0.0):
        self.kind = kind
        self.vertices = vertices if vertices is not None else []
        self.cx = float(cx)
        self.cy = float(cy)
        self.rx = float(rx)
        self.ry = float(ry)

    @property
    def is_curve(self):
        return self.kind in ("Circle", "Ellipse")

    def center(self):
        if self.is_curve:
            return (self.cx, self.cy)
        xs = [v[0] for v in self.vertices]
        ys = [v[1] for v in self.vertices]
        return (sum(xs) / len(xs), sum(ys) / len(ys))

    def apply_matrix(self, matrix, transform_type, params):
        if not self.is_curve:
            self.vertices = [transform_point(matrix, x, y) for x, y in self.vertices]
            return

        # Curve shapes: exact Midpoint-compatible transformations
        self.cx, self.cy = transform_point(matrix, self.cx, self.cy)

        if transform_type == "Scaling":
            sx, sy = abs(params["sx"]), abs(params["sy"])
            self.rx *= sx
            self.ry *= sy
            if self.kind == "Circle" and not math.isclose(self.rx, self.ry, rel_tol=1e-6):
                self.kind = "Ellipse"

        elif transform_type == "Reflection":
            if params["axis"] in ("Line y = x", "Line y = -x"):
                self.rx, self.ry = self.ry, self.rx

    def render(self, fb, outline_rgb, fill_mode, fill_rgb1, fill_rgb2, grad_dir, alpha=1.0):
        c2 = fill_rgb2 if fill_mode == "2-Color Gradient" else fill_rgb1

        if self.is_curve:
            if self.kind == "Circle":
                boundary = midpoint_circle(self.cx, self.cy, self.rx)
            else:
                boundary = midpoint_ellipse(self.cx, self.cy, self.rx, self.ry)

            if fill_mode != "No Fill":
                scanline_fill_curve(fb.plot_pixel, boundary, fill_rgb1, c2, grad_dir, alpha=alpha)

            for px, py in boundary:
                fb.plot_pixel(px, py, outline_rgb, alpha=alpha)
        else:
            if fill_mode != "No Fill":
                scanline_fill_polygon(fb.plot_pixel, self.vertices, fill_rgb1, c2, grad_dir, alpha=alpha)

            n = len(self.vertices)
            for i in range(n):
                x0, y0 = self.vertices[i]
                x1, y1 = self.vertices[(i + 1) % n]
                for px, py in bresenham_line(x0, y0, x1, y1):
                    fb.plot_pixel(px, py, outline_rgb, alpha=alpha)

    def summary(self):
        if self.kind == "Circle":
            return f"Circle | Center=({self.cx:.1f}, {self.cy:.1f}), r={self.rx:.1f} | Algo: Midpoint Circle + Scan-Line Fill"
        if self.kind == "Ellipse":
            return f"Ellipse | Center=({self.cx:.1f}, {self.cy:.1f}), rx={self.rx:.1f}, ry={self.ry:.1f} | Algo: Midpoint Ellipse + Scan-Line Fill"
        pts = ", ".join(f"({x:.1f}, {y:.1f})" for x, y in self.vertices)
        return f"{self.kind} | Vertices: {pts} | Algo: Bresenham Line + Scan-Line Fill"