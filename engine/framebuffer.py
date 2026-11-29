"""
Raw NumPy pixel framebuffer.
Acts like a virtual screen where our algorithms plot individual (x, y) pixels
in standard Cartesian coordinates before Matplotlib displays the final image.
"""

import numpy as np


class FrameBuffer:
    """
    Stores a 2D grid of RGB pixels covering Cartesian coordinates
    from -half_size to +half_size on both the X and Y axes.
    """

    def __init__(self, half_size=200):
        # Half-width of the coordinate system (default: -200 to +200 -> 401x401 pixels)
        self.half = half_size
        self.size = half_size * 2 + 1

        # 3D NumPy array: (rows=Y, cols=X, channels=RGB) with float values in [0.0, 1.0]
        self.grid = np.ones((self.size, self.size, 3), dtype=np.float32)

    def clear(self):
        """Reset every pixel in the framebuffer back to solid white (1.0, 1.0, 1.0)."""
        self.grid.fill(1.0)

    def plot_pixel(self, x, y, color, alpha=1.0):
        """
        Plot a single pixel at Cartesian coordinate (x, y).

        Parameters:
            x, y  : Cartesian coordinates centered at (0, 0)
            color : (r, g, b) tuple with values in [0.0, 1.0]
            alpha : Opacity in [0.0, 1.0] — values < 1.0 blend with the background
                    so we can draw the previous shape position as a faint shadow
        """
        # Shift Cartesian coordinates [-half, +half] into NumPy indices [0, size - 1]
        col = int(round(x)) + self.half
        row = int(round(y)) + self.half

        # Clip: ignore any pixel that falls outside the visible framebuffer bounds
        if 0 <= row < self.size and 0 <= col < self.size:
            r, g, b = color

            if alpha >= 1.0:
                # Fully opaque pixel: overwrite the framebuffer directly
                self.grid[row, col, 0] = r
                self.grid[row, col, 1] = g
                self.grid[row, col, 2] = b
            else:
                # Alpha blending: new_pixel = alpha * foreground + (1 - alpha) * background
                inv = 1.0 - alpha
                self.grid[row, col, 0] = alpha * r + inv * self.grid[row, col, 0]
                self.grid[row, col, 1] = alpha * g + inv * self.grid[row, col, 1]
                self.grid[row, col, 2] = alpha * b + inv * self.grid[row, col, 2]