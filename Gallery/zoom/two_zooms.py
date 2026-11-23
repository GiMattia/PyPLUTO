"""
Two zooms of one axis
=====================

The axis zoomed into stays the last considered axis, so a second ``zoom``
without ``ax`` zooms into it again, not into the first inset. Each inset is
an axis of the image, numbered after the axes before it, so it can be drawn
on afterwards: here a dashed line at the top of the wave, in the first
inset.
"""

import numpy as np

import pyPLUTO

# A sine over one period
x = np.linspace(0.0, 2.0 * np.pi, 400)
y = np.sin(x)

Image = pyPLUTO.Image()
Image.plot(x, y, xtitle="x", ytitle="y")

# The top and the bottom of the wave, both zoomed from the same axis
Image.zoom(
    xrange=[1.2, 1.9],
    yrange=[0.9, 1.02],
    left=0.55,
    bottom=0.6,
    width=0.4,
    height=0.33,
)
Image.zoom(
    xrange=[4.4, 5.1],
    yrange=[-1.02, -0.9],
    left=0.05,
    bottom=0.07,
    width=0.4,
    height=0.33,
)

# The first inset is ax=1: a dashed line at the top of the wave
Image.plot(x, np.ones_like(x), ax=1, c="r", ls="--")
