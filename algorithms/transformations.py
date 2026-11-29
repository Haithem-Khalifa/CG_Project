"""
2D Homogeneous Transformation Matrices (3x3):
- Translation: T(Tx, Ty)
- Scaling:     S(Sx, Sy)       about origin or fixed point F = (a, b)
- Rotation:    R(theta)        about origin or fixed point F = (a, b)
- Reflection:  Rx, Ry, Origin, Line y = x, Line y = -x, Line y = c, Line x = c
- Shearing:    Shx / Shy       about origin or fixed point F = (a, b)
"""

import math
import numpy as np


# ==============================================================================
# HELPER: TRANSFORMATION ABOUT A FIXED POINT F = (a, b)
# ==============================================================================

def about_fixed_point(op_matrix, F=(0.0, 0.0)):
    """
    Build composite matrix M = T(a, b) * Op * T(-a, -b) about fixed point F = (a, b).
    If F is the origin (0, 0), returns M = Op directly.
    """
    a, b = F
    if a == 0.0 and b == 0.0:
        return op_matrix

    # Step 1: Move F(a, b) to the origin, then apply the transformation
    step1 = op_matrix @ mat_translate(-a, -b)

    # Step 2: Move F back to (a, b)
    M = mat_translate(a, b) @ step1
    return M


# ==============================================================================
# 2. TRANSLATION
# ==============================================================================

def mat_translate(Tx, Ty):
    """
    Translation matrix T(Tx, Ty):
        x' = x + Tx
        y' = y + Ty
    """
    T = np.array([
        [1.0, 0.0, Tx],
        [0.0, 1.0, Ty],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)
    return T


# ==============================================================================
# 3. SCALING
# ==============================================================================

def mat_scale(Sx, Sy, F=(0.0, 0.0)):
    """
    Scaling matrix S(Sx, Sy) about origin or fixed point F = (a, b):
        x' = Sx * x
        y' = Sy * y
        M  = T(a, b) * S * T(-a, -b)
    """
    S = np.array([
        [Sx,  0.0, 0.0],
        [0.0, Sy,  0.0],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)
    return about_fixed_point(S, F)


# ==============================================================================
# 4. ROTATION
# ==============================================================================

def mat_rotate(theta_deg, F=(0.0, 0.0)):
    """
    Rotation matrix R(theta) about origin or fixed point F = (a, b):
        Positive angle = counterclockwise, negative = clockwise.
        x' = x * cos(theta) - y * sin(theta)
        y' = x * sin(theta) + y * cos(theta)
        M  = T(a, b) * R(theta) * T(-a, -b)
    """
    theta = math.radians(theta_deg)
    cos_t = math.cos(theta)
    sin_t = math.sin(theta)

    R = np.array([
        [cos_t, -sin_t, 0.0],
        [sin_t,  cos_t, 0.0],
        [0.0,    0.0,   1.0],
    ], dtype=np.float64)
    return about_fixed_point(R, F)


# ==============================================================================
# 5. REFLECTION
# ==============================================================================

def mat_reflect(axis, line_val=0.0):
    """
    Reflection matrices across standard axes or shifted horizontal/vertical lines:
        - X-axis:      x' =  x, y' = -y  (Rx)
        - Y-axis:      x' = -x, y' =  y  (Ry)
        - Origin:      x' = -x, y' = -y
        - Line y = x:  x' =  y, y' =  x
        - Line y = -x: x' = -y, y' = -x
        - Line y = c:  M = T(0, c) * Rx * T(0, -c)
        - Line x = c:  M = T(c, 0) * Ry * T(-c, 0)
    """
    Rx = np.array([
        [1.0,  0.0, 0.0],
        [0.0, -1.0, 0.0],
        [0.0,  0.0, 1.0],
    ], dtype=np.float64)

    Ry = np.array([
        [-1.0, 0.0, 0.0],
        [ 0.0, 1.0, 0.0],
        [ 0.0, 0.0, 1.0],
    ], dtype=np.float64)

    if axis == "X-axis":
        return Rx
    if axis == "Y-axis":
        return Ry
    if axis == "Origin":
        return np.array([
            [-1.0,  0.0, 0.0],
            [ 0.0, -1.0, 0.0],
            [ 0.0,  0.0, 1.0],
        ], dtype=np.float64)
    if axis == "Line y = x":
        return np.array([
            [0.0, 1.0, 0.0],
            [1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0],
        ], dtype=np.float64)
    if axis == "Line y = -x":
        return np.array([
            [ 0.0, -1.0, 0.0],
            [-1.0,  0.0, 0.0],
            [ 0.0,  0.0, 1.0],
        ], dtype=np.float64)
    if axis == "Line y = c":
        # Move line y = c to X-axis, reflect via Rx, move back
        return about_fixed_point(Rx, F=(0.0, line_val))
    if axis == "Line x = c":
        # Move line x = c to Y-axis, reflect via Ry, move back
        return about_fixed_point(Ry, F=(line_val, 0.0))

    raise ValueError(f"Unsupported reflection axis: {axis}")


# ==============================================================================
# 6. SHEARING
# ==============================================================================

def mat_shear(Shx, Shy, F=(0.0, 0.0)):
    """
    Shearing matrix Sh about origin or fixed point F = (a, b):
        X-shear (Shy = 0): x' = x + Shx * y,  y' = y
        Y-shear (Shx = 0): x' = x,            y' = y + Shy * x
        M = T(a, b) * Sh * T(-a, -b)
    """
    Sh = np.array([
        [1.0, Shx, 0.0],
        [Shy, 1.0, 0.0],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)
    return about_fixed_point(Sh, F)


# ==============================================================================
# APPLY MATRIX TO A POINT: P' = M * P
# ==============================================================================

def transform_point(M, x, y):
    """Apply a 3x3 homogeneous transformation matrix M to point P = [x, y, 1]^T."""
    P = np.array([x, y, 1.0], dtype=np.float64)
    P_prime = M @ P
    return (float(P_prime[0]), float(P_prime[1]))