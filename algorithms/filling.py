"""
From-scratch Scan-Line Filling Algorithms (IT311 Chapter 5):
- Flat Convex Polygon Fill (3-pass edge table + DDA)
- Gouraud Shading (linear color interpolation along edges and scan lines)
"""

import math
import sys

# Framebuffer covers Cartesian y in [-200, +200] -> 401 scan lines total
Y_OFFSET = 200
MAXENTRIES = Y_OFFSET * 2 + 1
MAXINT = sys.maxsize


def _clamp_color(color):
    """Keep interpolated RGB channels inside [0.0, 1.0] to prevent float drift."""
    return tuple(max(0.0, min(1.0, c)) for c in color)


# ==============================================================================
# PART 2: FLAT CONVEX POLYGON FILL
# ==============================================================================

def init_entries():
    """Pass 1: Create the scan-line table initialized to [MAXINT, -MAXINT]."""
    return [[MAXINT, -MAXINT] for _ in range(MAXENTRIES)]


def scan_edge(v1, v2, table):
    """Pass 2: Walk one edge with DDA in y and update xmin / xmax in the table."""
    v1 = (int(round(v1[0])), int(round(v1[1])))
    v2 = (int(round(v2[0])), int(round(v2[1])))

    if v1[1] == v2[1]:          # horizontal edge -> skip
        return
    if v1[1] > v2[1]:           # v1 = lower-y end
        v1, v2 = v2, v1

    minv = (v2[0] - v1[0]) / (v2[1] - v1[1])  # 1 / m
    x = float(v1[0])
    y = v1[1]

    while y < v2[1]:
        row = y + Y_OFFSET      # map Cartesian y to table index [0, MAXENTRIES)
        if 0 <= row < MAXENTRIES:
            if x < table[row][0]:
                table[row][0] = int(math.ceil(x))
            if x > table[row][1]:
                table[row][1] = int(math.floor(x))
        y += 1
        x += minv


def draw_scan_lines(table, color, set_pixel, alpha=1.0):
    """Pass 3: Fill horizontal runs from xmin to xmax on every active scan line."""
    for row in range(MAXENTRIES):
        xmin, xmax = table[row]
        if xmin < xmax:
            y = row - Y_OFFSET
            for x in range(xmin, xmax + 1):
                set_pixel(x, y, color, alpha=alpha)


def convex_fill(polygon, color, set_pixel, alpha=1.0):
    """Fill a convex polygon with one constant color (flat shading)."""
    table = init_entries()      # [MAXINT, -MAXINT]
    v1 = polygon[-1]
    for v2 in polygon:          # every edge v1-v2
        scan_edge(v1, v2, table)
        v1 = v2
    draw_scan_lines(table, color, set_pixel, alpha=alpha)


# ==============================================================================
# PART 3: GOURAUD SHADING (TWO LINEAR INTERPOLATIONS)
# ==============================================================================

def init_entries_gouraud():
    """Create the Gouraud table: each row stores [xmin, xmax, cmin, cmax]."""
    return [[MAXINT, -MAXINT, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)] for _ in range(MAXENTRIES)]


def scan_edge_gouraud(v1, v2, table):
    """
    Walk one colored edge v = (x, y, color) with DDA in y.
    Interpolates both x (using minv) and color (using cslope) to fill cmin / cmax.
    """
    v1 = (int(round(v1[0])), int(round(v1[1])), v1[2])
    v2 = (int(round(v2[0])), int(round(v2[1])), v2[2])

    if v1[1] == v2[1]:          # horizontal edge -> skip
        return
    if v1[1] > v2[1]:           # v1 = lower-y end
        v1, v2 = v2, v1

    idy = 1.0 / (v2[1] - v1[1])
    minv = (v2[0] - v1[0]) * idy
    cslope = tuple((v2[2][k] - v1[2][k]) * idy for k in range(3))

    x, y, color = float(v1[0]), v1[1], v1[2]

    while y < v2[1]:
        row = y + Y_OFFSET
        if 0 <= row < MAXENTRIES:
            if x < table[row][0]:
                table[row][0] = int(math.ceil(x))
                table[row][2] = color   # cmin
            if x > table[row][1]:
                table[row][1] = int(math.floor(x))
                table[row][3] = color   # cmax
        y += 1
        x += minv
        color = tuple(color[k] + cslope[k] for k in range(3))


def draw_scan_lines_gouraud(table, set_pixel, alpha=1.0):
    """Interpolate color linearly across each scan line from cmin to cmax."""
    for row in range(MAXENTRIES):
        xmin, xmax, cmin, cmax = table[row]
        if xmin < xmax:
            y = row - Y_OFFSET
            idx = 1.0 / (xmax - xmin)
            cslope = tuple((cmax[k] - cmin[k]) * idx for k in range(3))
            color = cmin
            for x in range(xmin, xmax + 1):
                set_pixel(x, y, _clamp_color(color), alpha=alpha)
                color = tuple(color[k] + cslope[k] for k in range(3))


def convex_shade(polygon, set_pixel, alpha=1.0):
    """Fill a convex polygon using Gouraud shading; each vertex is (x, y, color)."""
    table = init_entries_gouraud()
    v1 = polygon[-1]
    for v2 in polygon:          # every edge v1-v2
        scan_edge_gouraud(v1, v2, table)
        v1 = v2
    draw_scan_lines_gouraud(table, set_pixel, alpha=alpha)


# ==============================================================================
# WRAPPERS FOR THE SHAPE ENGINE (POLYGONS + CIRCLES / ELLIPSES)
# ==============================================================================

def _lerp_color(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(c1[k] + (c2[k] - c1[k]) * t for k in range(3))


def scanline_fill_polygon(plot_pixel, vertices, color1, color2=None, direction="Vertical", alpha=1.0):
    """Dispatch polygon filling to Flat Convex Fill or Gouraud Shading."""
    if len(vertices) < 3:
        return

    # Flat shading (one constant color)
    if color2 is None or color1 == color2:
        convex_fill(vertices, color1, plot_pixel, alpha=alpha)
        return

    # 2-color gradient via Gouraud shading: assign each vertex its color, then shade
    pts = [(int(round(v[0])), int(round(v[1]))) for v in vertices]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    width = max(1, x_max - x_min)
    height = max(1, y_max - y_min)

    colored_polygon = []
    for x, y in pts:
        t = (y - y_min) / height if direction == "Vertical" else (x - x_min) / width
        colored_polygon.append((x, y, _lerp_color(color1, color2, t)))

    convex_shade(colored_polygon, plot_pixel, alpha=alpha)


def scanline_fill_curve(plot_pixel, boundary_pixels, color1, color2=None, direction="Vertical", alpha=1.0):
    """Fill Circle / Ellipse using the same scan-line table and draw passes."""
    if not boundary_pixels:
        return

    # Flat shading using the exact same table + draw_scan_lines pass
    if color2 is None or color1 == color2:
        table = init_entries()
        for x, y in boundary_pixels:
            row = y + Y_OFFSET
            if 0 <= row < MAXENTRIES:
                if x < table[row][0]:
                    table[row][0] = x
                if x > table[row][1]:
                    table[row][1] = x
        draw_scan_lines(table, color1, plot_pixel, alpha=alpha)
        return

    # 2-color gradient using the Gouraud table + draw_scan_lines_gouraud pass
    xs = [p[0] for p in boundary_pixels]
    ys = [p[1] for p in boundary_pixels]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    width = max(1, x_max - x_min)
    height = max(1, y_max - y_min)

    table = init_entries_gouraud()
    for x, y in boundary_pixels:
        row = y + Y_OFFSET
        if 0 <= row < MAXENTRIES:
            t = (y - y_min) / height if direction == "Vertical" else (x - x_min) / width
            c = _lerp_color(color1, color2, t)
            if x < table[row][0]:
                table[row][0] = x
                table[row][2] = c   # cmin
            if x > table[row][1]:
                table[row][1] = x
                table[row][3] = c   # cmax

    draw_scan_lines_gouraud(table, plot_pixel, alpha=alpha)