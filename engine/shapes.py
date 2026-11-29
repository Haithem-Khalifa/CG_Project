"""
Shape data model.
Stores the geometric definition of a shape and connects it to the core
rasterization, filling, and transformation functions in `algorithms/`.
"""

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
    Unified model for all 5 supported shapes:
    - Polygons (Triangle, Rectangle, Square): stored as an ordered list of (x, y) vertices
    - Curves (Circle, Ellipse): stored by center (cx, cy) and radii (rx, ry)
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
        """Return True if the shape is drawn using Midpoint Circle or Midpoint Ellipse."""
        return self.kind in ("Circle", "Ellipse")

    def center(self):
        """Return the shape's geometric center (centroid for polygons, center for curves)."""
        if self.is_curve:
            return (self.cx, self.cy)
        xs = [v[0] for v in self.vertices]
        ys = [v[1] for v in self.vertices]
        return (sum(xs) / len(xs), sum(ys) / len(ys))

    def apply_matrix(self, matrix, transform_type, params):
        """
        Apply a 3x3 homogeneous transformation matrix to the shape's geometry.
        We transform the shape's defining points (never individual raster pixels)
        so re-rasterizing produces crisp, gap-free results.
        """
        # Polygons: multiply every corner vertex by the 3x3 matrix M
        if not self.is_curve:
            self.vertices = [transform_point(matrix, x, y) for x, y in self.vertices]
            return

        # Circles & Ellipses: transform center point (cx, cy) using the 3x3 matrix M
        self.cx, self.cy = transform_point(matrix, self.cx, self.cy)

        if transform_type == "Scaling":
            # Scale radii by |Sx| and |Sy|
            sx, sy = abs(params["sx"]), abs(params["sy"])
            self.rx *= sx
            self.ry *= sy

            # Non-uniform scaling turns a Circle into an Ellipse
            if self.kind == "Circle" and not math.isclose(self.rx, self.ry, rel_tol=1e-6):
                self.kind = "Ellipse"

        elif transform_type == "Reflection":
            # Reflecting across y = x or y = -x swaps horizontal and vertical axes
            # (Reflections across X-axis, Y-axis, Origin, y = c, or x = c keep rx, ry unchanged)
            if params["axis"] in ("Line y = x", "Line y = -x"):
                self.rx, self.ry = self.ry, self.rx

    def render(self, fb, outline_rgb, fill_mode, fill_rgb1, fill_rgb2, grad_dir, alpha=1.0):
        """
        Rasterize the shape into the given FrameBuffer using our from-scratch algorithms:
        1. Fill interior pixels first using Scan-Line Fill (flat or Gouraud gradient)
        2. Draw the outline on top using Bresenham Line or Midpoint Circle/Ellipse
        """
        c2 = fill_rgb2 if fill_mode == "2-Color Gradient" else fill_rgb1

        if self.is_curve:
            # Step 1: Compute boundary pixels using the Midpoint Circle or Ellipse algorithm
            if self.kind == "Circle":
                boundary = midpoint_circle(self.cx, self.cy, self.rx)
            else:
                boundary = midpoint_ellipse(self.cx, self.cy, self.rx, self.ry)

            # Step 2: Fill interior spans between left and right boundary pixels
            if fill_mode != "No Fill":
                scanline_fill_curve(fb.plot_pixel, boundary, fill_rgb1, c2, grad_dir, alpha=alpha)

            # Step 3: Plot boundary outline pixels on top of the fill
            for px, py in boundary:
                fb.plot_pixel(px, py, outline_rgb, alpha=alpha)
        else:
            # Step 1: Fill polygon interior using 3-pass Convex Scan-Line Fill / Gouraud Shading
            if fill_mode != "No Fill":
                scanline_fill_polygon(fb.plot_pixel, self.vertices, fill_rgb1, c2, grad_dir, alpha=alpha)

            # Step 2: Draw each polygon edge with Bresenham's / Midpoint Line algorithm
            n = len(self.vertices)
            for i in range(n):
                x0, y0 = self.vertices[i]
                x1, y1 = self.vertices[(i + 1) % n]
                for px, py in bresenham_line(x0, y0, x1, y1):
                    fb.plot_pixel(px, py, outline_rgb, alpha=alpha)

    def summary(self):
        """Return a one-line status bar summary showing coordinates and active algorithms."""
        if self.kind == "Circle":
            return (
                f"Circle | Center=({self.cx:.1f}, {self.cy:.1f}), R={self.rx:.1f} | "
                f"Algo: Midpoint Circle + Scan-Line Fill"
            )
        if self.kind == "Ellipse":
            return (
                f"Ellipse | Center=({self.cx:.1f}, {self.cy:.1f}), a={self.rx:.1f}, b={self.ry:.1f} | "
                f"Algo: Midpoint Ellipse + Scan-Line Fill"
            )
        pts = ", ".join(f"({x:.1f}, {y:.1f})" for x, y in self.vertices)
        return f"{self.kind} | Vertices: {pts} | Algo: Midpoint Line + Scan-Line Fill"