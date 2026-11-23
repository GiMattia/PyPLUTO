"""
Restyling the zoomed map
========================

The copied map keeps the colormap and the scale of the original unless
told otherwise. ``cmap``, ``cscale``, ``vmin`` and ``vmax`` restyle the
copy alone: here a logarithmic scale brings out the bottom of the bowl,
while the parent keeps its own look. The colorbar of each inset, given
with ``cpos``, shows the scale of its copy.
"""

import numpy as np

import pyPLUTO

# A bowl on a square grid: 0.01 at the center, 2.01 in the corners
x1 = np.linspace(-1.0, 1.0, 64)
x2 = np.linspace(-1.0, 1.0, 64)
bowl = x1[:, None] ** 2 + x2[None, :] ** 2 + 0.01

Image = pyPLUTO.Image(figsize=[11, 5])
Image.create_axes(ncol=2)

# The copy drawn as the map, with its colorbar on the right
Image.display(
    bowl, x1=x1, x2=x2, ax=0, title="the map's style", xtitle="x", ytitle="y"
)
Image.zoom(
    ax=0,
    xrange=[-0.2, 0.2],
    yrange=[-0.2, 0.2],
    left=0.6,
    bottom=0.62,
    width=0.28,
    height=0.3,
    cpos="right",
)

# The copy restyled, with its colorbar at the bottom; the parent unchanged
Image.display(
    bowl, x1=x1, x2=x2, ax=1, title="cmap, cscale, vmin, vmax", xtitle="x"
)
Image.zoom(
    ax=1,
    xrange=[-0.2, 0.2],
    yrange=[-0.2, 0.2],
    left=0.62,
    bottom=0.68,
    width=0.33,
    height=0.28,
    cmap="magma",
    cscale="log",
    vmin=0.01,
    vmax=0.1,
    cpos="bottom",
    cticks=[0.01, 0.1],
)
