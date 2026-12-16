"""
Size, color and box
===================

``textsize`` sets the size of the text, by default the fontsize of the
figure, and ``c`` its color, by default black. ``bbox`` draws a box around
it, from a dictionary of matplotlib's box properties: on a dark map, a light
color or a box keeps the text readable.
"""

import numpy as np

import pyPLUTO

# A bowl on a square grid: 0 at the center, 2 in the corners
x1 = np.linspace(-1.0, 1.0, 64)
x2 = np.linspace(-1.0, 1.0, 64)
bowl = x1[:, None] ** 2 + x2[None, :] ** 2

Image = pyPLUTO.Image(figsize=[7, 6])
Image.display(bowl, x1=x1, x2=x2, xtitle="x", ytitle="y")

# Four texts down the left side of the map
Image.text("default", x=0.1, y=0.8)
Image.text("textsize=26", x=0.1, y=0.6, textsize=26)
Image.text("c='w'", x=0.1, y=0.4, c="w")
Image.text(
    "bbox, round and white",
    x=0.1,
    y=0.2,
    bbox={"boxstyle": "round", "facecolor": "w"},
)
