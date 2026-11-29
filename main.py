"""Launch the 2D Computer Graphics Studio application."""

import tkinter as tk
from engine import CGProjectApp


def main():
    root = tk.Tk()
    CGProjectApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()