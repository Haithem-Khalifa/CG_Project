"""
Engine package: handles display, pixel storage, shape state, and the user interface.
All core computer graphics math lives separately inside the `algorithms` package.
"""

from .framebuffer import FrameBuffer
from .shapes import Shape
from .gui import CGProjectApp