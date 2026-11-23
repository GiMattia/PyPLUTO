"""
What the inset shows
====================

Without ``var`` the inset copies everything drawn on its axis, in the
order it was drawn: here a map, its contour lines and a curve on top.
"""

import numpy as np

import pyPLUTO

# A bowl on a square grid: 0 at the center, 2 in the corners
x1 = np.linspace(-1.0, 1.0, 64)
x2 = np.linspace(-1.0, 1.0, 64)
bowl = x1[:, None] ** 2 + x2[None, :] ** 2

# A circle of radius 0.6, between two contour lines
theta = np.linspace(0.0, 2.0 * np.pi, 200)

Image = pyPLUTO.Image()
Image.display(bowl, x1=x1, x2=x2, xtitle="x", ytitle="y")
Image.contour(bowl, x1=x1, x2=x2, levels=[0.25, 0.5, 0.75], c="w")
Image.plot(0.6 * np.cos(theta), 0.6 * np.sin(theta), c="r")

# Everything above is copied into the inset
Image.zoom(
    xrange=[0.3, 0.7],
    yrange=[0.3, 0.7],
    left=0.08,
    bottom=0.08,
    width=0.4,
    height=0.4,
)
