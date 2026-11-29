# Interactive 2D Multi-Shape Rasterizer & Transformer

An interactive desktop application built in Python for our **Computer Graphics** course. Instead of relying on built-in graphics library functions to draw shapes, this program implements classic **2D rasterization, scan-line filling, and 3×3 matrix transformation algorithms from scratch**, plotting shapes pixel by pixel onto a Cartesian coordinate grid (`-200` to `+200`).

---

## 🚀 How to Download and Run (Windows)

You don't need any prior Python experience to run this project. Just follow these four steps on Windows:

### Step 1: Install Python
1. Go to the official Python website: [https://www.python.org/downloads/](https://www.python.org/downloads/)
2. Click the big yellow **Download Python** button and run the installer.
3. **Important:** On the first screen of the installer, make sure to check the box at the bottom that says **"Add python.exe to PATH"**, then click **Install Now**.
   *(Note: The GUI library `tkinter` is automatically included with the standard Windows Python installer—no extra setup needed!)*

### Step 2: Download This Project
Choose **either** of the two methods below:

* **Option A — Download as a ZIP (Easiest):**
  1. Click the green **`<> Code`** button at the top of this GitHub page.
  2. Click **Download ZIP**.
  3. Right-click the downloaded `.zip` file and choose **Extract All...** to unzip it into a folder.

* **Option B — Using Git (if you have Git installed):**
  ```cmd
  git clone https://github.com/Haithem-Khalifa/CG_Project
  cd CG_Project
  ```

### Step 3: Install the Required Libraries
This project only needs two external Python libraries: **`numpy`** (for matrix math and storing the pixel grid) and **`matplotlib`** (for displaying the grid on screen).

1. Open the extracted project folder in File Explorer.
2. Click the address bar at the top of the folder window, type **`cmd`**, and press **Enter** (this opens Command Prompt directly inside the project folder).
3. Run the following command to install both libraries:
   ```cmd
   pip install numpy matplotlib
   ```

### Step 4: Run the Program
In the same Command Prompt window, type:
```cmd
python main.py
```
The application window will open immediately with a default shape ready to explore!

---

## 💡 What This Project Does

The program lets a user pick a 2D geometric shape, enter its defining coordinates (such as three points for a triangle, or a center and radius for a circle), customize its fill colors, and apply 2D geometric transformations to see how the shape moves, stretches, flips, rotates, or slants in real time.

To make every change easy to see and verify, the app also includes:
* **Previous-Position Shadow:** Keeps a faint translucent "ghost" of where the shape was right before your last transformation so you can visually compare before and after.
* **Live 3×3 Transformation Matrix:** Displays the exact homogeneous matrix $M$ used for the last operation.
* **Visual Guides:** Draws green markers for fixed pivot points $F(a, b)$ and green dashed lines for reflection axes.
* **Undo & Reset:** Step backward through transformations or jump back to the original shape anytime.

---

## 📂 Project Structure

The project is split into two folders so the core Computer Graphics algorithms stay clean and separate from the display code:

```text
├── main.py                      # Starts the application
├── algorithms/                  # ⭐ Core Computer Graphics algorithms (from scratch)
│   ├── rasterization.py         # Midpoint Line, Midpoint Circle, Midpoint Ellipse
│   ├── filling.py               # Scan-Line Convex Fill & Gouraud Gradient Shading
│   └── transformations.py       # 3x3 Homogeneous Transformation Matrices
└── engine/                      # Support layer (pixel grid display & Tkinter interface)
```

---

## 🧠 Algorithms Implemented (`algorithms/`)

Everything drawn on the grid is calculated pixel-by-pixel by our own implementations inside the `algorithms/` folder:

### 1. Shape Drawing (Rasterization) — `algorithms/rasterization.py`
* **Midpoint (Bresenham) Line Algorithm:** Draws straight polygon edges using purely integer addition and a decision variable (`d`) instead of slow floating-point division. Supports all slopes (gentle, steep, horizontal, vertical) and all directions.
* **Midpoint Circle Algorithm:** Computes pixels for just one-eighth (1 octant) of a circle using the integer decision variable `d = 1 - R`, then mirrors those pixels using **8-way symmetry** to complete the full circle.
* **Midpoint Ellipse Algorithm:** Splits the first quadrant into two regions where the curve's slope equals `-1` (`Region 1` where $b^2 x < a^2 y$, and `Region 2` where $b^2 x \ge a^2 y$). Uses pure integer decision variables (`D1` and `D2`) and **4-way symmetry** to complete the ellipse.

### 2. Color Filling — `algorithms/filling.py`
* **Flat Convex Scan-Line Fill (Solid Color):** Scans the shape row by row from bottom to top. It walks each edge using a DDA step (`1/m`) to record the leftmost (`xmin`) and rightmost (`xmax`) crossings on every horizontal scan line, then fills all interior pixels between them with one solid color.
* **Gouraud Shading (2-Color Gradient):** Extends the scan-line table to store colors (`cmin`, `cmax`) at the left and right edges of every row, smoothly blending from Color 1 to Color 2 either vertically or horizontally across every interior pixel.
* **Curve Scan-Line Fill:** Uses the same scan-line table approach on the boundary pixels generated by the Midpoint Circle and Ellipse algorithms to fill curves smoothly with either a solid color or a 2-color gradient.

### 3. 2D Geometric Transformations — `algorithms/transformations.py`
Every transformation is computed using standard **3×3 homogeneous matrices** ($P' = M \cdot P$):
* **Translation:** Shifts a shape horizontally by $T_x$ and vertically by $T_y$.
* **Scaling:** Resizes a shape by $(S_x, S_y)$ — supports both uniform ($S_x = S_y$) and non-uniform ($S_x \neq S_y$) scaling.
* **Rotation:** Rotates a shape by an angle $\theta$ (positive = counterclockwise, negative = clockwise).
* **Reflection:** Mirrors a shape across the **X-axis**, **Y-axis**, **Origin**, diagonal lines **$y = x$** and **$y = -x$**, or any custom horizontal/vertical line **$y = c$** / **$x = c$**.
* **Shearing:** Slants a shape horizontally ($Sh_x$), vertically ($Sh_y$), or both while keeping parallel lines parallel.
* **Fixed Point Support:** Scaling, Rotation, and Shearing can be performed around the **Origin $(0, 0)$**, the **Shape Center**, or any **Custom Fixed Point $F(a, b)$** using the composite matrix $M = T(a, b) \cdot Op \cdot T(-a, -b)$.

---

## 📊 Shapes, Algorithms & Supported Operations

### Algorithms Used per Shape

| Shape | User Inputs | Outline Algorithm | Fill Algorithm |
| :--- | :--- | :--- | :--- |
| **Triangle** | 3 Points: $A, B, C$ | Midpoint (Bresenham) Line | Scan-Line Fill (Flat & Gouraud) |
| **Rectangle** | 2 Opposite Corners | Midpoint (Bresenham) Line | Scan-Line Fill (Flat & Gouraud) |
| **Square** | 1 Corner + Side Length | Midpoint (Bresenham) Line | Scan-Line Fill (Flat & Gouraud) |
| **Circle** | Center $(c_x, c_y)$ + Radius $R$ | Midpoint Circle (8-way symmetry) | Scan-Line Span Fill (Flat & Gradient) |
| **Ellipse** | Center $(c_x, c_y)$ + Radii $(a, b)$ | Midpoint Ellipse (Region 1 & 2, 4-way symmetry) | Scan-Line Span Fill (Flat & Gradient) |

### Available & Unavailable Operations per Shape

| Shape | Solid / Gradient Fill | Translation | Scaling | Reflection | Rotation | Shearing |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Triangle** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Rectangle** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Square** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Circle** | ✅ | ✅ | ✅ * | ✅ | ❌ | ❌ |
| **Ellipse** | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |

> **\* Note on Scaling a Circle:** If you scale a Circle with different X and Y scale factors ($S_x \neq S_y$), it automatically upgrades into an **Ellipse** and switches to the Midpoint Ellipse algorithm!

### Why Are Rotation and Shearing Disabled for Circles and Ellipses?
The classic **Midpoint Circle** and **Midpoint Ellipse** algorithms are specifically designed for curves aligned with the X and Y axes.
* **Translation**, **Scaling**, and all **Reflections** (including swapping radii $a$ and $b$ on $y = \pm x$) keep the curve axis-aligned, so the shape can be re-drawn cleanly with the exact Midpoint algorithms.
* **Rotation** and **Shearing** tilt an ellipse diagonally off the axes, which the standard Midpoint Ellipse algorithm cannot represent natively without converting the curve into a rough polygon or introducing pixel gaps. Because the focus of this project is keeping the rasterization algorithms mathematically faithful and artifact-free, Rotation and Shearing are intentionally disabled for Circles and Ellipses and clearly noted in the interface.