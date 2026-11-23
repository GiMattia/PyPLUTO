"""
Zoom into a curve
=================

``zoom`` places an inset in the axis and copies the curve into it, seen
closer: here a small wiggle the whole curve barely shows. The inset has no
ticks unless asked for, as in the second panel.
"""

import numpy as np

import pyPLUTO

# A slow wave with a small, fast wiggle on top
x = np.linspace(0.0, 2.0 * np.pi, 4000)
y = np.sin(x) + 0.01 * np.sin(100.0 * x)

Image = pyPLUTO.Image(figsize=[11, 5])
Image.create_axes(ncol=2)

# An inset has no ticks by default
Image.plot(x, y, ax=0, title="no ticks, by default", xtitle="x", ytitle="y")
Image.zoom(
    ax=0,
    xrange=[1.35, 1.8],
    yrange=[0.97, 1.015],
    left=0.55,
    bottom=0.6,
    width=0.4,
    height=0.33,
)

# The same inset with ticks of its own
Image.plot(x, y, ax=1, title="xticks and yticks", xtitle="x")
Image.zoom(
    ax=1,
    xrange=[1.35, 1.8],
    yrange=[0.97, 1.015],
    left=0.55,
    bottom=0.6,
    width=0.4,
    height=0.33,
    xticks=[1.5, 1.7],
    yticks=[0.98, 1.0],
)
