"""
Where the inset goes
====================

The inset is placed in units of its axis. Without a position it starts at
0.6 in both directions and spans 0.15. ``left``, ``bottom``, ``width`` and
``height`` place it piece by piece, ``pos`` gives its four sides at once as
[left, right, bottom, top], and an end given alone, here ``top``, moves the
start and keeps the size.
"""

import numpy as np

import pyPLUTO

# A bowl on a square grid: 0 at the center, 2 in the corners
x1 = np.linspace(-1.0, 1.0, 64)
x2 = np.linspace(-1.0, 1.0, 64)
bowl = x1[:, None] ** 2 + x2[None, :] ** 2

Image = pyPLUTO.Image(figsize=[11, 10])
Image.create_axes(ncol=2, nrow=2)

# The same map four times
titles = ["default", "left, bottom, width, height", "pos", "top alone"]
for nax, title in enumerate(titles):
    Image.display(
        bowl, x1=x1, x2=x2, ax=nax, title=title, xtitle="x", ytitle="y"
    )

# The same corner of the map, zoomed into from four places
Image.zoom(ax=0, xrange=[-0.9, -0.5], yrange=[0.5, 0.9])
Image.zoom(
    ax=1,
    xrange=[-0.9, -0.5],
    yrange=[0.5, 0.9],
    left=0.1,
    bottom=0.1,
    width=0.3,
    height=0.3,
)
Image.zoom(
    ax=2, xrange=[-0.9, -0.5], yrange=[0.5, 0.9], pos=[0.55, 0.9, 0.1, 0.45]
)
Image.zoom(ax=3, xrange=[-0.9, -0.5], yrange=[0.5, 0.9], top=0.4)
