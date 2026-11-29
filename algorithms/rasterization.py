"""From-scratch 2D rasterization algorithms (Bresenham & Midpoint)."""


def bresenham_line(x0, y0, x1, y1):
    """Bresenham's Line Algorithm supporting all 8 octants."""
    x0, y0 = int(round(x0)), int(round(y0))
    x1, y1 = int(round(x1)), int(round(y1))
    pixels = []

    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy

    while True:
        pixels.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy
    return pixels


def midpoint_circle(cx, cy, r):
    """Midpoint Circle Algorithm using 8-way symmetry."""
    cx, cy, r = int(round(cx)), int(round(cy)), int(round(abs(r)))
    if r == 0:
        return [(cx, cy)]

    pixels = []
    x, y = 0, r
    p = 1 - r

    while x <= y:
        pixels.extend([
            (cx + x, cy + y), (cx - x, cy + y),
            (cx + x, cy - y), (cx - x, cy - y),
            (cx + y, cy + x), (cx - y, cy + x),
            (cx + y, cy - x), (cx - y, cy - x),
        ])
        x += 1
        if p < 0:
            p += 2 * x + 1
        else:
            y -= 1
            p += 2 * (x - y) + 1
    return pixels


def midpoint_ellipse(cx, cy, rx, ry):
    """Midpoint Ellipse Algorithm (Region 1 and Region 2 with 4-way symmetry)."""
    cx, cy = int(round(cx)), int(round(cy))
    rx, ry = int(round(abs(rx))), int(round(abs(ry)))

    if rx == 0 and ry == 0:
        return [(cx, cy)]
    if rx == 0:
        return bresenham_line(cx, cy - ry, cx, cy + ry)
    if ry == 0:
        return bresenham_line(cx - rx, cy, cx + rx, cy)

    pixels = []
    rx2, ry2 = rx * rx, ry * ry
    two_rx2, two_ry2 = 2 * rx2, 2 * ry2

    def add_quadrants(px_off, py_off):
        pixels.extend([
            (cx + px_off, cy + py_off), (cx - px_off, cy + py_off),
            (cx + px_off, cy - py_off), (cx - px_off, cy - py_off),
        ])

    # Region 1: slope > -1
    x, y = 0, ry
    px = 0
    py = two_rx2 * y
    p1 = ry2 - (rx2 * ry) + (0.25 * rx2)

    while px < py:
        add_quadrants(x, y)
        x += 1
        px += two_ry2
        if p1 < 0:
            p1 += ry2 + px
        else:
            y -= 1
            py -= two_rx2
            p1 += ry2 + px - py

    # Region 2: slope <= -1
    p2 = (ry2 * (x + 0.5) ** 2) + (rx2 * (y - 1) ** 2) - (rx2 * ry2)
    while y >= 0:
        add_quadrants(x, y)
        y -= 1
        py -= two_rx2
        if p2 > 0:
            p2 += rx2 - py
        else:
            x += 1
            px += two_ry2
            p2 += rx2 - py + px

    return pixels