"""
The zoom lines
==============

The region the inset shows is marked on its axis and joined to the inset by
two lines. ``zoomcolor`` colors the mark, the lines and the frame of the
inset; ``zoomlines=False`` leaves the mark and the lines out.
"""

import numpy as np

import pyPLUTO

# A sine over one period
x = np.linspace(0.0, 2.0 * np.pi, 400)
y = np.sin(x)

Image = pyPLUTO.Image(figsize=[11, 5])
Image.create_axes(ncol=2)

# Red zoom lines, and a red frame
Image.plot(x, y, ax=0, title="zoomcolor='r'", xtitle="x", ytitle="y")
Image.zoom(
    ax=0,
    xrange=[1.2, 1.9],
    yrange=[0.9, 1.02],
    left=0.55,
    bottom=0.6,
    width=0.4,
    height=0.33,
    zoomcolor="r",
)

# No zoom lines, and an inset with ticks of its own
Image.plot(x, y, ax=1, title="zoomlines=False", xtitle="x")
Image.zoom(
    ax=1,
    xrange=[1.2, 1.9],
    yrange=[0.9, 1.02],
    left=0.55,
    bottom=0.6,
    width=0.4,
    height=0.33,
    zoomlines=False,
    xticks=[1.4, 1.7],
    yticks=[0.95, 1.0],
)
