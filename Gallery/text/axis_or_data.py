"""
Fraction of the axis or data units
==================================

By default ``x`` and ``y`` are fractions of the axis, from 0 to 1 across it;
with ``xycoords="data"`` they are in the units of the data. Here the same
curve on two panels, the second with a wider ``xrange``: the text in
fractions stays in the same corner, the text in data units follows the peak.
"""

import numpy as np

import pyPLUTO

# A Gaussian with its peak at x = 0
x = np.linspace(-2.0, 6.0, 400)
y = np.exp(-(x**2))

Image = pyPLUTO.Image(figsize=[11, 5])
Image.create_axes(ncol=2)

xranges = [[-2.0, 2.0], [-2.0, 6.0]]
for nax, xrange in enumerate(xranges):
    Image.plot(
        x,
        y,
        ax=nax,
        xrange=xrange,
        yrange=[0.0, 1.3],
        title=f"xrange {xrange}",
        xtitle="x",
    )

    # In fractions of the axis: the upper right corner
    Image.text("fraction (0.95, 0.9)", x=0.95, y=0.9, ax=nax, horalign="right")

    # In data units: just over the peak
    Image.text(
        "data (0, 1.05)",
        x=0.0,
        y=1.05,
        ax=nax,
        xycoords="data",
        horalign="center",
    )
