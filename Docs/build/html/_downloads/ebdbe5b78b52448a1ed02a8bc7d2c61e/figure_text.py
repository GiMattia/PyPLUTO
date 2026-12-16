"""
A text on the figure
====================

With ``xycoords="figure"`` the position is a fraction of the whole figure,
and the text goes on the figure itself, not on an axis: no ``ax`` is needed,
and no axis is created or chosen. Here it is one label under two panels with
the same horizontal axis.
"""

import numpy as np

import pyPLUTO

# Two waves over one period
t = np.linspace(0.0, 1.0, 200)

Image = pyPLUTO.Image(figsize=[11, 5])
Image.create_axes(ncol=2, bottom=0.2)
Image.plot(t, np.sin(2.0 * np.pi * t), ax=0, title="sine")
Image.plot(t, np.cos(2.0 * np.pi * t), ax=1, title="cosine")

# One label for both panels, at the bottom center of the figure
Image.text(
    "time, in units of the period",
    x=0.5,
    y=0.04,
    xycoords="figure",
    horalign="center",
)
