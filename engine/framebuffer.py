"""NumPy pixel framebuffer with Cartesian coordinates and alpha blending."""

import numpy as np


class FrameBuffer:
    """Cartesian pixel grid covering [-half_size, +half_size] on X and Y."""

    def __init__(self, half_size=200):
        self.half = half_size
        self.size = half_size * 2 + 1
        self.grid = np.ones((self.size, self.size, 3), dtype=np.float32)

    def clear(self):
        self.grid.fill(1.0)  # White background

    def plot_pixel(self, x, y, color, alpha=1.0):
        col = int(round(x)) + self.half
        row = int(round(y)) + self.half
        if 0 <= row < self.size and 0 <= col < self.size:
            r, g, b = color
            if alpha >= 1.0:
                self.grid[row, col, 0] = r
                self.grid[row, col, 1] = g
                self.grid[row, col, 2] = b
            else:
                inv = 1.0 - alpha
                self.grid[row, col, 0] = alpha * r + inv * self.grid[row, col, 0]
                self.grid[row, col, 1] = alpha * g + inv * self.grid[row, col, 1]
                self.grid[row, col, 2] = alpha * b + inv * self.grid[row, col, 2]