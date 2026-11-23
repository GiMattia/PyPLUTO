"""
Another quantity in the inset
=============================

With ``var`` the inset draws another quantity in place of the map, on the
grid of the map, and nothing else of the axis is copied. It takes its own
colormap, scale and colorbar, on the side given with ``cpos``: here the
inset shows the product of x and y over the bowl.
"""

import numpy as np

import pyPLUTO

# A bowl and a saddle on the same square grid
x1 = np.linspace(-1.0, 1.0, 64)
x2 = np.linspace(-1.0, 1.0, 64)
bowl = x1[:, None] ** 2 + x2[None, :] ** 2
saddle = x1[:, None] * x2[None, :]

Image = pyPLUTO.Image(figsize=[11, 5])
Image.create_axes(ncol=2)

# The saddle in place of the bowl, with its colorbar on the right
Image.display(
    bowl, x1=x1, x2=x2, ax=0, title="cpos='right'", xtitle="x", ytitle="y"
)
Image.zoom(
    ax=0,
    var=saddle,
    cmap="RdBu_r",
    vmin=-0.04,
    vmax=0.04,
    xrange=[-0.2, 0.2],
    yrange=[-0.2, 0.2],
    left=0.6,
    bottom=0.62,
    width=0.28,
    height=0.3,
    cpos="right",
    cticks=[-0.04, 0.0, 0.04],
)

# The same, with its colorbar at the bottom
Image.display(bowl, x1=x1, x2=x2, ax=1, title="cpos='bottom'", xtitle="x")
Image.zoom(
    ax=1,
    var=saddle,
    cmap="RdBu_r",
    vmin=-0.04,
    vmax=0.04,
    xrange=[-0.2, 0.2],
    yrange=[-0.2, 0.2],
    left=0.62,
    bottom=0.68,
    width=0.33,
    height=0.28,
    cpos="bottom",
    cticks=[-0.04, 0.0, 0.04],
)
