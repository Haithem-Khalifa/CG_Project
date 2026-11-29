"""
From-scratch 2D rasterization algorithms (IT311 Computer Graphics):
- Midpoint / Bresenham Line Algorithm (all slopes and directions)
- Bresenham (Midpoint) Circle Algorithm (integer version)
- Midpoint Ellipse Algorithm (Region 1 & Region 2, integer version)
"""


def bresenham_line(xs, ys, xe, ye):
    """
    Midpoint Line Drawing Algorithm (integer version).
    Uses |dx| and |dy| with step directions so the exact lecture formulas
    work for all slopes and line directions (all 8 octants).
    """
    xs, ys = int(round(xs)), int(round(ys))
    xe, ye = int(round(xe)), int(round(ye))

    # Magnitudes of delta x and delta y, plus direction of movement (+1 or -1)
    dx = abs(xe - xs)
    dy = abs(ye - ys)
    step_x = 1 if xe >= xs else -1
    step_y = 1 if ye >= ys else -1

    x, y = xs, ys
    pixels = [(x, y)]  # DrawPixel(x, y)

    # Case 1: |slope| <= 1  ->  drive on x
    if dx >= dy:
        # Initial d = dx - 2*dy (multiplied by 2 to avoid 1/2)
        d = dx - 2 * dy
        change1 = 2 * (dx - dy)  # Used when d < 0 (y moves)
        change2 = -2 * dy        # Used when d >= 0 (y stays)

        while x != xe:
            if d < 0:
                d = d + change1
                y = y + step_y
            else:
                d = d + change2
            x = x + step_x
            pixels.append((x, y))  # DrawPixel(x, y)

    # Case 2: |slope| > 1  ->  drive on y
    else:
        # Initial d = 2*dx - dy (multiplied by 2 to avoid 1/2)
        d = 2 * dx - dy
        change1 = 2 * (dx - dy)  # Used when d > 0 (x moves)
        change2 = 2 * dx         # Used when d <= 0 (x stays)

        while y != ye:
            if d > 0:
                d = d + change1
                x = x + step_x
            else:
                d = d + change2
            y = y + step_y
            pixels.append((x, y))  # DrawPixel(x, y)

    return pixels


def midpoint_circle(cx, cy, R):
    """
    Bresenham (Midpoint) Circle Algorithm (integer version).
    Computes the first octant from (0, R) and mirrors to all 8 octants.
    """
    cx, cy = int(round(cx)), int(round(cy))
    R = int(round(abs(R)))
    if R == 0:
        return [(cx, cy)]

    pixels = []
    x = 0
    y = R

    # Initial decision value: 5/4 - R -> drop 1/4 for pure integer math
    d = 1 - R

    while x <= y:
        # Plot all 8 symmetric points around center (cx, cy)
        pixels.extend([
            (cx + x, cy + y), (cx - x, cy + y),
            (cx + x, cy - y), (cx - x, cy - y),
            (cx + y, cy + x), (cx - y, cy + x),
            (cx + y, cy - x), (cx - y, cy - x),
        ])

        if d < 0:
            # Midpoint inside circle -> choose E (x + 1, y)
            d = d + 2 * x + 3
        else:
            # Midpoint outside/on circle -> choose SE (x + 1, y - 1)
            d = d + 2 * (x - y) + 5
            y = y - 1
        x = x + 1

    return pixels


def midpoint_ellipse(cx, cy, a, b):
    """
    Midpoint Ellipse Algorithm (integer version: D1 = 4*d1, D2 = 4*d2).
    a = horizontal radius (rx), b = vertical radius (ry).
    Splits the first quadrant at slope = -1 (where b^2 * x = a^2 * y)
    and mirrors to all 4 quadrants.
    """
    cx, cy = int(round(cx)), int(round(cy))
    a = int(round(abs(a)))
    b = int(round(abs(b)))

    # Handle degenerate cases cleanly
    if a == 0 and b == 0:
        return [(cx, cy)]
    if a == 0:
        return bresenham_line(cx, cy - b, cx, cy + b)
    if b == 0:
        return bresenham_line(cx - a, cy, cx + a, cy)

    pixels = []
    a2 = a * a
    b2 = b * b

    def draw_4_quadrants(px, py):
        pixels.extend([
            (cx + px, cy + py), (cx - px, cy + py),
            (cx + px, cy - py), (cx - px, cy - py),
        ])

    # ------------------------------------------------------------------
    # Region 1: slope > -1 (b^2 * x < a^2 * y) -> drive on x
    # ------------------------------------------------------------------
    x = 0
    y = b
    D1 = 4 * b2 - 4 * a2 * b + a2  # 4 * (b^2 - a^2*b + a^2/4)

    while b2 * x < a2 * y:
        draw_4_quadrants(x, y)

        if D1 < 0:
            # Choose E (x + 1, y)
            D1 = D1 + 4 * b2 * (2 * x + 3)
        else:
            # Choose SE (x + 1, y - 1)
            D1 = D1 + 4 * b2 * (2 * x + 3) + 4 * a2 * (2 - 2 * y)
            y = y - 1
        x = x + 1

    # ------------------------------------------------------------------
    # Region 2: slope <= -1 (b^2 * x >= a^2 * y) -> drive on y
    # ------------------------------------------------------------------
    x0, y0 = x, y  # Starting point from end of Region 1
    D2 = b2 * (2 * x0 + 1) ** 2 + 4 * a2 * (y0 - 1) ** 2 - 4 * a2 * b2

    while y >= 0:
        draw_4_quadrants(x, y)

        if D2 > 0:
            # Midpoint outside -> choose S (x, y - 1)
            D2 = D2 + 4 * a2 * (3 - 2 * y)
        else:
            # Midpoint inside/on -> choose SE (x + 1, y - 1)
            D2 = D2 + 4 * b2 * (2 * x + 2) + 4 * a2 * (3 - 2 * y)
            x = x + 1
        y = y - 1

    return pixels