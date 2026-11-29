"""2D Homogeneous Transformation Matrices (3x3)."""

import math
import numpy as np


def mat_translate(tx, ty):
    return np.array([
        [1.0, 0.0, tx],
        [0.0, 1.0, ty],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)


def mat_scale(sx, sy, pivot=(0.0, 0.0)):
    px, py = pivot
    scale = np.array([
        [sx,  0.0, 0.0],
        [0.0, sy,  0.0],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)
    return mat_translate(px, py) @ scale @ mat_translate(-px, -py)


def mat_rotate(angle_deg, pivot=(0.0, 0.0)):
    px, py = pivot
    rad = math.radians(angle_deg)
    c, s = math.cos(rad), math.sin(rad)
    rot = np.array([
        [c,  -s,  0.0],
        [s,   c,  0.0],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)
    return mat_translate(px, py) @ rot @ mat_translate(-px, -py)


def mat_reflect(axis):
    matrices = {
        "X-axis":      [[ 1.0,  0.0, 0.0], [ 0.0, -1.0, 0.0], [0.0, 0.0, 1.0]],
        "Y-axis":      [[-1.0,  0.0, 0.0], [ 0.0,  1.0, 0.0], [0.0, 0.0, 1.0]],
        "Origin":      [[-1.0,  0.0, 0.0], [ 0.0, -1.0, 0.0], [0.0, 0.0, 1.0]],
        "Line y = x":  [[ 0.0,  1.0, 0.0], [ 1.0,  0.0, 0.0], [0.0, 0.0, 1.0]],
        "Line y = -x": [[ 0.0, -1.0, 0.0], [-1.0,  0.0, 0.0], [0.0, 0.0, 1.0]],
    }
    return np.array(matrices[axis], dtype=np.float64)


def mat_shear(shx, shy, pivot=(0.0, 0.0)):
    px, py = pivot
    shear = np.array([
        [1.0, shx, 0.0],
        [shy, 1.0, 0.0],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)
    return mat_translate(px, py) @ shear @ mat_translate(-px, -py)


def transform_point(matrix, x, y):
    """Apply a 3x3 homogeneous matrix to a 2D point (x, y)."""
    vec = matrix @ np.array([x, y, 1.0], dtype=np.float64)
    return (float(vec[0]), float(vec[1]))