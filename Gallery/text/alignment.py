"""
Alignment
=========

A text is placed by one point, (x, y), and ``horalign`` and ``veralign``
say which part of the text sits on it. Here the same text is written nine
times, each on the point marked by its dot: ``horalign`` changes along the
columns and ``veralign`` along the rows.
"""

import pyPLUTO

# Three positions in each direction, in fractions of the axis
columns = {"left": 0.2, "center": 0.5, "right": 0.8}
rows = {"baseline": 0.2, "center": 0.5, "top": 0.8}

Image = pyPLUTO.Image(figsize=[9, 6])

# The nine points, with the alignments as tick labels
x = [xc for xc in columns.values() for _ in rows]
y = [yr for _ in columns for yr in rows.values()]
Image.scatter(
    x,
    y,
    c="r",
    ms=40,
    xrange=[0.0, 1.0],
    yrange=[0.0, 1.0],
    xticks=list(columns.values()),
    xtickslabels=list(columns),
    yticks=list(rows.values()),
    ytickslabels=list(rows),
    xtitle="horalign",
    ytitle="veralign",
)

# The same text on each point, aligned as its column and row say
for horalign, xc in columns.items():
    for veralign, yr in rows.items():
        Image.text(
            "Text",
            x=xc,
            y=yr,
            horalign=horalign,
            veralign=veralign,
            textsize=24,
        )
