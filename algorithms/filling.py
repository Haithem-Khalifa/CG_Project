"""From-scratch Scan-Line Filling algorithms (solid and 2-color gradient)."""

import math


def lerp_color(c1, c2, t):
    """Linearly interpolate between two RGB colors for t in [0, 1]."""
    t = max(0.0, min(1.0, t))
    return (
        c1[0] + (c2[0] - c1[0]) * t,
        c1[1] + (c2[1] - c1[1]) * t,
        c1[2] + (c2[2] - c1[2]) * t,
    )


def scanline_fill_polygon(plot_pixel, vertices, color1, color2=None, direction="Vertical", alpha=1.0):
    """
    Scan-Line Polygon Fill Algorithm.
    Uses half-open edge intervals [y_low, y_high) to avoid double-counting shared vertices.
    """
    if len(vertices) < 3:
        return
    if color2 is None:
        color2 = color1

    xs = [v[0] for v in vertices]
    ys = [v[1] for v in vertices]
    x_min, x_max = int(math.floor(min(xs))), int(math.ceil(max(xs)))
    y_min, y_max = int(math.floor(min(ys))), int(math.ceil(max(ys)))

    width = max(1, x_max - x_min)
    height = max(1, y_max - y_min)
    n = len(vertices)

    for y in range(y_min, y_max + 1):
        intersections = []
        for i in range(n):
            x1, y1 = vertices[i]
            x2, y2 = vertices[(i + 1) % n]
            if y1 == y2:
                continue  # Ignore horizontal edges

            y_low, y_high = (y1, y2) if y1 < y2 else (y2, y1)
            if y_low <= y < y_high:
                x_int = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
                intersections.append(x_int)

        intersections.sort()
        row_color = lerp_color(color1, color2, (y - y_min) / height)

        for i in range(0, len(intersections) - 1, 2):
            x_start = int(math.ceil(intersections[i]))
            x_end = int(math.floor(intersections[i + 1]))
            if direction == "Vertical" or color1 == color2:
                for x in range(x_start, x_end + 1):
                    plot_pixel(x, y, row_color, alpha=alpha)
            else:
                for x in range(x_start, x_end + 1):
                    col_color = lerp_color(color1, color2, (x - x_min) / width)
                    plot_pixel(x, y, col_color, alpha=alpha)


def scanline_fill_curve(plot_pixel, boundary_pixels, color1, color2=None, direction="Vertical", alpha=1.0):
    """Scan-Line Fill for axis-aligned Midpoint Circle and Ellipse boundaries."""
    if not boundary_pixels:
        return
    if color2 is None:
        color2 = color1

    row_spans = {}
    x_min = float("inf")
    x_max = float("-inf")

    for x, y in boundary_pixels:
        if x < x_min:
            x_min = x
        if x > x_max:
            x_max = x
        if y not in row_spans:
            row_spans[y] = [x, x]
        else:
            if x < row_spans[y][0]:
                row_spans[y][0] = x
            if x > row_spans[y][1]:
                row_spans[y][1] = x

    y_min = min(row_spans.keys())
    y_max = max(row_spans.keys())
    width = max(1, x_max - x_min)
    height = max(1, y_max - y_min)

    for y, (left_x, right_x) in row_spans.items():
        row_color = lerp_color(color1, color2, (y - y_min) / height)
        if direction == "Vertical" or color1 == color2:
            for x in range(left_x, right_x + 1):
                plot_pixel(x, y, row_color, alpha=alpha)
        else:
            for x in range(left_x, right_x + 1):
                col_color = lerp_color(color1, color2, (x - x_min) / width)
                plot_pixel(x, y, col_color, alpha=alpha)