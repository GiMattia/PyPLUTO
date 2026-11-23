"""Test of the zoom.py file.

ZoomManager places an inset in an axis and fills it with what the axis
shows, seen closer. Every line and collection of the parent -- maps, curves,
points, contour lines, streamlines, grids -- is copied, in the order it was
drawn: the geometry is rebuilt for each kind, the style is taken over whole,
and only what belongs to the parent is pointed at the inset, its data
transform and its clipping. With var, only var is drawn: another 2D
quantity in place of the map, on its grid.

The inset is placed by a start and a size in each direction, in units of
its parent: from 0.6, spanning 0.15, unless told otherwise; an end given
wins over the size. It is an axis of the image like any other, so it can
be drawn on afterwards.
"""

import warnings
from collections.abc import Callable
from typing import Literal

import numpy as np
import numpy.testing as npt
import pytest
from matplotlib.axes import Axes
from matplotlib.collections import LineCollection, PathCollection, QuadMesh
from matplotlib.inset import InsetIndicator
from matplotlib.lines import Line2D
from matplotlib.projections.polar import PolarAxes

import pyPLUTO as pp
from pyPLUTO.imagekwargs import CheckRangeKwargs, ZoomKwargs
from pyPLUTO.utils.pperrors import PyPLUTODataError
from pyPLUTO.utils.ppwarnings import (
    PyPLUTOBehaviorWarning,
    PyPLUTOConflictWarning,
    PyPLUTOOptionWarning,
)

x = np.linspace(0, 1, 101)
y = np.linspace(1, 10, 101)
z = np.logspace(0, 1, 101)

# A bowl-shaped map on a 20 x 20 grid, and a second quantity on the same
# grid for the inset of another variable.
coord = np.linspace(-1.0, 1.0, 20)
x2d, y2d = np.meshgrid(coord, coord, indexing="ij")
bowl = x2d**2 + y2d**2
saddle = x2d * y2d

# A map on a 20 x 10 grid, whose two directions cannot be mixed up.
short = np.linspace(-1.0, 1.0, 10)
field = np.outer(coord, short)

# The central window the zooms look at.
WINDOW: CheckRangeKwargs = {"xrange": [-0.5, 0.5], "yrange": [-0.5, 0.5]}

# Where an inset goes when not told otherwise, in units of its parent
LEFT, BOTTOM = 0.6, 0.6
WIDTH, HEIGHT = 0.15, 0.15

# The color scales with a parameter set by tresh: the name, the norm that
# draws it, the parameter of the norm, and a value for it inside the range
# of the saddle, from -1 to 1.
SCALE_PARAMETERS = [
    ("symlog", "SymLogNorm", "linthresh", 0.1),
    ("twoslope", "TwoSlopeNorm", "vcenter", 0.2),
    ("power", "PowerNorm", "gamma", 0.5),
    ("asinh", "AsinhNorm", "linear_width", 0.3),
]
SCALE_IDS = ["symlog", "twoslope", "power", "asinh"]


def axis_of(image: pp.Image, nax: int = 0) -> Axes:
    """Return an axis of an image, checked to be one."""
    axis = image.ax[nax]
    assert isinstance(axis, Axes)
    return axis


def inset_box(image: pp.Image, axins: Axes) -> tuple[float, ...]:
    """Return where an inset is, in units of its parent: x, y, w, h."""
    parent = axis_of(image).get_position().bounds
    inset = axins.get_position().bounds
    return (
        (inset[0] - parent[0]) / parent[2],
        (inset[1] - parent[1]) / parent[3],
        inset[2] / parent[2],
        inset[3] / parent[3],
    )


def first_map(axis: Axes) -> QuadMesh:
    """Return the first map drawn on an axis."""
    meshes = [c for c in axis.collections if isinstance(c, QuadMesh)]
    assert len(meshes) >= 1
    return meshes[0]


def zoom_marks(axis: Axes) -> list[InsetIndicator]:
    """Return the marks of the regions zoomed into on an axis."""
    return [c for c in axis.get_children() if isinstance(c, InsetIndicator)]


# ---- Where the inset goes ----
def test_default_zoom() -> None:
    """Zoom with no position and check where the inset lands.

    It starts at 0.6 of its parent in both directions and spans 0.15, and
    it holds a copy of every line of the parent. Another box means the
    defaults changed; other lines mean a curve is lost or altered.
    """
    image = pp.Image(text=False)
    ax = image.create_axes(left=0.2, right=0.8, top=0.85, bottom=0.05)
    image.plot(x, y, ax=ax)
    image.plot(x, z, ax=ax)

    axins = image.zoom()

    assert len(image.ax) == 2
    npt.assert_allclose(inset_box(image, axins), (LEFT, BOTTOM, WIDTH, HEIGHT))
    line1, line2 = axins.get_lines()
    npt.assert_array_equal(line1.get_xdata(), x)
    npt.assert_array_equal(line1.get_ydata(), y)
    npt.assert_array_equal(line2.get_xdata(), x)
    npt.assert_array_equal(line2.get_ydata(), z)


def test_custom_loc() -> None:
    """Give a start and a size in each direction.

    The inset starts where asked and spans the sizes given. Another box
    means a keyword is read for the wrong direction or ignored.
    """
    left, bottom, width, height = 0.2, 0.1, 0.4, 0.3
    image = pp.Image(text=False)
    image.create_axes(left=0.2, right=0.8, top=0.85, bottom=0.05)
    image.plot(x, y)

    axins = image.zoom(left=left, bottom=bottom, height=height, width=width)

    npt.assert_allclose(inset_box(image, axins), (left, bottom, width, height))


def test_an_inset_position_lays_out_no_new_axes() -> None:
    """Zoom with left and bottom, and check only the inset is added.

    For a drawing method these keywords lay out new axes; for zoom they place
    the inset, so the parent is the axis already drawn on. More axes mean
    the keywords were taken as a layout.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom(left=0.2, bottom=0.1, height=0.3, width=0.4)

    assert image.ax == [image.ax[0], axins]


def test_custom_pos() -> None:
    """Give the four edges at once, as [left, right, bottom, top].

    The inset spans the edges given. Another box means the four values
    are read in another order.
    """
    left, right, bottom, top = 0.25, 0.6, 0.15, 0.4
    image = pp.Image(text=False)
    image.create_axes(left=0.2, right=0.8, top=0.85, bottom=0.05)
    image.plot(x, y)

    axins = image.zoom(pos=[left, right, bottom, top])

    npt.assert_allclose(
        inset_box(image, axins), (left, bottom, right - left, top - bottom)
    )


@pytest.mark.parametrize(
    ("keywords", "box", "warning"),
    [
        # bottom = top - height
        (
            {"top": 0.9, "height": 0.2},
            (LEFT, 0.9 - 0.2, WIDTH, 0.2),
            "bottom is set",
        ),
        # left = right - width
        (
            {"right": 0.9, "width": 0.2},
            (0.9 - 0.2, BOTTOM, 0.2, HEIGHT),
            "left is set",
        ),
    ],
    ids=["top-height", "right-width"],
)
def test_an_end_wins_over_a_size(
    keywords: ZoomKwargs, box: tuple[float, ...], warning: str
) -> None:
    """Give an end and a size in the same direction.

    The box is over-determined, and the end wins, as documented: the inset
    ends where it was asked to, and its start is taken back from the two.
    A box that keeps the start and moves the end means the size won,
    against the rule and the warning.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    with pytest.warns(PyPLUTOConflictWarning, match=warning):
        axins = image.zoom(**keywords)

    npt.assert_allclose(inset_box(image, axins), box)


def test_an_end_alone_moves_the_start() -> None:
    """Give only a top: the inset keeps its size and ends there.

    The end wins, so the start follows it. A taller inset means the
    default start was kept and the inset stretched to the top; with a top
    below 0.6 that height is negative, which matplotlib refuses.
    """
    top = 0.5
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom(top=top)

    npt.assert_allclose(
        inset_box(image, axins), (LEFT, top - HEIGHT, WIDTH, HEIGHT)
    )


def test_a_start_and_an_end_set_the_size() -> None:
    """Give a bottom and a top: the inset spans the two.

    Another box means the default height wins over the two edges.
    """
    bottom, top = 0.2, 0.9
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom(bottom=bottom, top=top)

    npt.assert_allclose(
        inset_box(image, axins), (LEFT, bottom, WIDTH, top - bottom)
    )


def test_a_start_at_zero() -> None:
    """Put the inset in the corner, at 0: zero is a position, not a gap.

    An inset at the default start means 0 is taken as no value given.
    """
    left, bottom = 0.0, 0.0
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom(left=left, bottom=bottom)

    npt.assert_allclose(
        inset_box(image, axins), (left, bottom, WIDTH, HEIGHT), atol=1e-12
    )


def test_a_left_and_a_right_set_the_width() -> None:
    """Give a left and a right: the inset spans the two.

    Another box means the default width wins over the two edges.
    """
    left, right = 0.0, 0.5
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom(left=left, right=right)

    npt.assert_allclose(
        inset_box(image, axins),
        (left, BOTTOM, right - left, HEIGHT),
        atol=1e-12,
    )


def test_a_right_alone_moves_the_left() -> None:
    """Give only a right: the inset keeps its width and ends there.

    A box that keeps the default left means the end does not win; here
    its width would be negative.
    """
    right = 0.3
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom(right=right)

    npt.assert_allclose(
        inset_box(image, axins), (right - WIDTH, BOTTOM, WIDTH, HEIGHT)
    )


# ---- The axis of the inset ----
def test_axes_properties() -> None:
    """Give the inset a title, labels and ticks of its own.

    The ticks of an inset are off by default, since it is small; the ones
    given are drawn. A missing text means a keyword does not reach the
    inset; x ticks drawn mean the default is lost.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom(
        title="Inset zoom", xtitle="x", ytitle="y", yticks=[0, 0.2, 1.0]
    )

    assert axins.get_title() == "Inset zoom"
    assert axins.get_xlabel() == "x"
    assert axins.get_ylabel() == "y"
    assert len(axins.get_xticks()) == 0
    npt.assert_array_equal(axins.get_yticks(), [0, 0.2, 1.0])


def test_x_ticks_for_the_inset() -> None:
    """Give the inset x ticks, which are off by default, and read them.

    Other x ticks mean they do not reach the inset; y ticks drawn mean the
    default is lost for the direction not given.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom(xticks=[0.2, 0.4])

    npt.assert_array_equal(axins.get_xticks(), [0.2, 0.4])
    assert len(axins.get_yticks()) == 0


def test_range() -> None:
    """Give the window of the inset and check it is the one drawn.

    Another window means the range is ignored or taken from the parent.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom(xrange=[0.2, 0.5], yrange=[0.3, 0.7])

    npt.assert_allclose(axins.get_xlim(), (0.2, 0.5))
    npt.assert_allclose(axins.get_ylim(), (0.3, 0.7))


def test_without_a_range_the_window_is_the_parent() -> None:
    """Zoom with no range: the inset shows the window of its parent.

    Another window means the inset is framed on its own, not on the parent.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom()

    npt.assert_allclose(axins.get_xlim(), axis_of(image).get_xlim())
    npt.assert_allclose(axins.get_ylim(), axis_of(image).get_ylim())


def test_the_parent_is_left_as_it_was() -> None:
    """Zoom into a window and check the parent's own frame is unchanged.

    A changed frame means the range of the inset was set on the parent.
    """
    image = pp.Image(text=False)
    image.plot(x, y)
    before = (axis_of(image).get_xlim(), axis_of(image).get_ylim())

    image.zoom(xrange=[0.2, 0.5], yrange=[2.0, 3.0])

    npt.assert_allclose(axis_of(image).get_xlim(), before[0])
    npt.assert_allclose(axis_of(image).get_ylim(), before[1])


def test_the_inset_is_an_axis_of_the_image() -> None:
    """Zoom, then draw on the inset through its index.

    The inset is registered like any axis, so it can be filled later: the
    zoom returns it, and it is ax[1]. Another axis at ax[1], or a single
    curve, means the inset is not registered with the image.
    """
    image = pp.Image(text=False)
    image.plot(x, y)
    axins = image.zoom()

    image.plot(x, z, ax=1)

    assert axins is image.ax[1]
    assert len(axins.get_lines()) == 2


def test_the_parent_stays_the_last_considered_axis() -> None:
    """Zoom on a map, then ask for a colorbar without saying where.

    An inset is a detail of its panel, so what follows without ax goes on
    the panel: the bar describes the parent's map. A bar for another map
    means the inset became the last considered axis and the bar was cut
    from it.
    """
    image = pp.Image(text=False)
    mesh = image.display(bowl, x1=coord, x2=coord)
    image.zoom(**WINDOW)

    cbar = image.colorbar()

    assert image.lastax is image.ax[0]
    assert cbar.mappable is mesh


def test_the_inset_shows_no_axis_index() -> None:
    """Zoom on an image that labels its axes with their index.

    An axis gets its index written on it when created, and the drawing
    methods hide it. A visible text in the inset means the copy leaves the
    index shown, a number in the middle of the zoomed map.
    """
    image = pp.Image()
    image.display(bowl, x1=coord, x2=coord)

    axins = image.zoom(**WINDOW)

    assert not [t for t in axins.texts if t.get_visible() and t.get_text()]


def test_the_inset_is_numbered_by_its_place() -> None:
    """Zoom and read the index the inset is labeled with.

    Every axis is labeled with its place in image.ax when it is added, and
    the inset is ax[1]. A wrong number means the inset was labeled after
    joining the axes, one past its place.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom()

    assert axins is image.ax[1]
    assert [t.get_text() for t in axins.texts] == ["1"]


def test_axalpha_fades_the_inset_and_not_the_parent() -> None:
    """Zoom with axalpha and check the inset and what it copies are faded.

    The copies are made after the inset is set up, so they must be faded
    afterwards; the inset has no ticks by default, which the fading has to
    survive. The parent keeps its own opacity. An opaque copy means the
    fading ran before the copy; a faded parent means axalpha reached it.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom(axalpha=0.3, **WINDOW)

    assert image.axalpha == [None, 0.3]
    assert axins.patch.get_alpha() == 0.3
    assert axins.lines[0].get_alpha() == 0.3
    assert axis_of(image).lines[0].get_alpha() is None


def test_a_projected_inset() -> None:
    """Zoom with a projection, which the inset takes.

    The inset is drawn with the projection asked for. Another kind of axis
    means proj does not reach the inset.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom(proj="polar")

    assert isinstance(axins, PolarAxes)


# ---- The tight layout ----
def test_a_zoom_keeps_the_tight_layout() -> None:
    """Zoom into a map with a colorbar, and check the layout stays tight.

    An inset lays out fine, so the figure keeps its tight layout and a
    later label still gets its room. A layout switched off means a zoom
    without a bar of its own still turns it off for the whole figure.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord, cpos="right")

    image.zoom(**WINDOW)

    assert image.state.tight is True


def test_an_inset_colorbar_switches_the_layout_off() -> None:
    """Give the inset a colorbar of its own.

    Its axis is one tight_layout cannot handle, and every later layout
    would warn, so the layout is switched off -- and nothing warns. A
    warning, or a layout left on, means tight_layout still runs over the
    bar of the inset.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord, cpos="right")

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        image.zoom(cpos="bottom", **WINDOW)
        image.plot(coord, coord, ax=0)

    assert image.state.tight is False


def test_a_colorbar_for_var_switches_the_layout_off() -> None:
    """Give another quantity in the inset a colorbar of its own.

    Its bar is an axis tight_layout cannot handle, as for a copied map, so
    the layout is switched off. A layout left on means the bar of var is
    drawn while the figure still lays itself out tight.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord)

    image.zoom(var=saddle, cpos="bottom", **WINDOW)

    assert image.state.tight is False


def test_a_colorbar_without_a_map_warns() -> None:
    """Ask for an inset colorbar on an axis with only a curve.

    There is no map to give a bar to, so none is drawn, a warning says so,
    and the layout stays tight. A layout switched off means it was turned
    off for a bar that never came.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    with pytest.warns(PyPLUTOBehaviorWarning, match="no colorbar"):
        image.zoom(cpos="right")

    # The inset is a child of its parent: only a bar adds a figure axis
    assert image.state.tight is True
    assert len(image.fig.axes) == 1


# ---- What is copied ----
@pytest.mark.parametrize(
    ("draw", "kinds"),
    [
        (lambda i: i.scatter(coord, coord, c=coord), [PathCollection]),
        (
            lambda i: i.contour(bowl, x1=coord, x2=coord),
            [PathCollection],
        ),
        (
            lambda i: i.streamplot(-y2d, x2d, x1=coord, x2=coord),
            [LineCollection],
        ),
        (
            lambda i: i.showgrid(x1=coord, x2=coord),
            [LineCollection, LineCollection],
        ),
    ],
    ids=["scatter", "contour", "streamplot", "grid"],
)
def test_every_kind_of_drawing_is_zoomed(
    draw: Callable[[pp.Image], object], kinds: list[type]
) -> None:
    """Zoom into each kind of drawing that is not a map or a curve.

    Each is copied into the inset as a collection of its kind. An error,
    or other collections, means that kind is not rebuilt by the copy.
    """
    image = pp.Image(text=False)
    draw(image)

    axins = image.zoom(**WINDOW)

    assert [type(c) for c in axins.collections] == kinds


def test_what_is_drawn_over_a_map_is_kept() -> None:
    """Zoom into a map with contour lines and a curve over it.

    The overlay is what makes most zooms worth drawing. A missing
    collection or line means only the map is copied and the overlay is
    lost.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord)
    image.contour(bowl, x1=coord, x2=coord, c="k")
    image.plot(coord, coord, c="r")

    axins = image.zoom(**WINDOW)

    # The map and the contour lines are collections; the curve is a line
    assert [type(c) for c in axins.collections] == [QuadMesh, PathCollection]
    assert len(axins.get_lines()) == 1


@pytest.mark.parametrize(
    "shading",
    ["auto", "nearest", "gouraud"],
    ids=["auto", "nearest", "gouraud"],
)
def test_the_copied_map_is_the_map(
    shading: Literal["auto", "nearest", "gouraud"],
) -> None:
    """Zoom into a map and compare the copy with the original.

    The values, the grid and the colors are the same: the copy is rebuilt
    from the map itself, not recomputed from the data by display. A
    difference means the copy was not rebuilt from the map itself.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord, shading=shading)
    original = first_map(axis_of(image))

    copy = first_map(image.zoom(**WINDOW))

    npt.assert_allclose(
        np.asarray(copy.get_array()), np.asarray(original.get_array())
    )
    npt.assert_allclose(
        np.asarray(copy.get_coordinates()),
        np.asarray(original.get_coordinates()),
    )
    assert copy.get_cmap().name == original.get_cmap().name
    assert copy.get_clim() == original.get_clim()


def test_zoom_on_display() -> None:
    """Zoom into a map at a given place and window.

    The inset holds one map, framed on the window asked for. More
    collections mean something else was copied; another frame means the
    window is ignored.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord)

    axins = image.zoom(pos=[0.6, 0.9, 0.6, 0.9], **WINDOW)

    assert len(axins.collections) == 1
    npt.assert_allclose(axins.get_xlim(), (-0.5, 0.5))
    npt.assert_allclose(axins.get_ylim(), (-0.5, 0.5))


def test_zoom_on_display_keeps_cmap() -> None:
    """Check the inset keeps the colormap of the map it zooms into.

    Another colormap means the copy is drawn with a default instead.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord, cmap="magma")

    axins = image.zoom(**WINDOW)

    assert first_map(axins).get_cmap().name == "magma"


def test_a_log_map_keeps_its_scale() -> None:
    """Zoom into a map on a logarithmic scale.

    Another norm means the copy loses the scale of the map.
    """
    image = pp.Image(text=False)
    image.display(bowl + 0.1, x1=coord, x2=coord, cscale="log")

    axins = image.zoom(**WINDOW)

    assert type(first_map(axins).norm).__name__ == "LogNorm"


def test_the_copied_map_is_drawn_like_the_original() -> None:
    """Check the antialiasing and the rasterizing of the copy.

    A map is drawn without antialiasing and rasterized, while a mesh built
    from scratch has antialiasing on, which paints the edge of every cell
    as a faint line: the copy takes both from the original. A mesh keeps
    that flag apart from the one get_antialiased reports, and has no public
    accessor for it, so it is read from the instance. A difference means
    the copy is drawn with the defaults of a new mesh.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord)
    original = first_map(axis_of(image))

    copy = first_map(image.zoom(**WINDOW))

    assert vars(copy)["_antialiased"] == vars(original)["_antialiased"]
    assert copy.get_rasterized() == original.get_rasterized()


def test_the_copies_are_clipped_to_the_inset() -> None:
    """Check every copy is clipped to the inset, not to its parent.

    A copy clipped to the parent would paint the whole window it covers
    around the inset, over the parent's own drawing.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord)
    image.plot(coord, coord)

    axins = image.zoom(**WINDOW)

    for artist in [*axins.collections, *axins.lines]:
        box = artist.get_clip_box()
        assert box is not None
        npt.assert_allclose(box.bounds, axins.bbox.bounds)


def test_scatter_markers_keep_their_size() -> None:
    """Zoom into a scatter and check its markers.

    Their size is in points, so it stays: only their positions go through
    the data of the inset. Placing the markers themselves in data units
    would scale them with the zoom.
    """
    image = pp.Image(text=False)
    image.scatter(coord, coord, c=coord)
    original = axis_of(image).collections[0]
    assert isinstance(original, PathCollection)

    axins = image.zoom(**WINDOW)

    copy = axins.collections[0]
    assert isinstance(copy, PathCollection)
    npt.assert_allclose(copy.get_sizes(), original.get_sizes())
    assert copy.get_transform() is not axins.transData
    npt.assert_allclose(
        np.asarray(copy.get_offsets()), np.asarray(original.get_offsets())
    )


def test_line_styles_are_copied() -> None:
    """Zoom into two styled curves, and check the palette is not used up.

    The copies take their style from the originals, so drawing them does
    not advance the palette of the inset either. Another style means a
    property is not copied; a palette moved on means the copies took their
    colors from it.
    """
    image = pp.Image(text=False)
    image.plot(x, y)
    image.plot(x, z, ls="--", marker="o", lw=2.5)
    originals = axis_of(image).get_lines()

    axins = image.zoom()

    for original, copy in zip(originals, axins.get_lines(), strict=True):
        assert isinstance(copy, Line2D)
        assert copy.get_color() == original.get_color()
        assert copy.get_linestyle() == original.get_linestyle()
        assert copy.get_marker() == original.get_marker()
        assert copy.get_linewidth() == original.get_linewidth()
    assert image.nline[1] == 0


def test_an_unknown_kind_is_left_out() -> None:
    """Zoom into an axis with a band drawn by matplotlib directly.

    A kind of artist the copy does not know how to rebuild is skipped,
    rather than raising or being copied wrongly; the curve beside it is
    still copied.
    """
    image = pp.Image(text=False)
    image.plot(x, y)
    axis_of(image).fill_between(x, y, z)

    axins = image.zoom()

    assert list(axins.collections) == []
    assert len(axins.get_lines()) == 1


def test_zoom_on_empty_axis() -> None:
    """Zoom into an empty axis: an empty inset, rather than an error."""
    image = pp.Image(text=False)
    image.create_axes()

    axins = image.zoom(xrange=[0.0, 1.0], yrange=[0.0, 1.0])

    assert axins.get_lines() == []
    assert list(axins.collections) == []


# ---- Restyling the map ----
def test_the_map_keywords_restyle_the_copy() -> None:
    """Give a colormap and limits without var.

    They restyle the map of the inset only: the parent keeps its own.
    Another style in the inset means a keyword is ignored; a changed parent
    means the restyle reached the original.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord)
    parent = first_map(axis_of(image))
    before = (parent.get_cmap().name, parent.get_clim())

    copy = first_map(image.zoom(cmap="magma", vmin=0.2, vmax=0.8, **WINDOW))

    assert copy.get_cmap().name == "magma"
    npt.assert_allclose(copy.get_clim(), (0.2, 0.8))
    assert (parent.get_cmap().name, parent.get_clim()) == before


def test_a_new_scale_for_the_copy() -> None:
    """Give a logarithmic scale to the inset of a linear map.

    Another norm means the copy keeps the scale of the map.
    """
    image = pp.Image(text=False)
    image.display(bowl + 0.1, x1=coord, x2=coord)

    copy = first_map(image.zoom(cscale="log", **WINDOW))

    assert type(copy.norm).__name__ == "LogNorm"


def test_a_colorbar_for_the_copy() -> None:
    """Give the copied map a colorbar of its own.

    The figure holds the parent and the bar: the inset is a child of its
    parent. Another count means the bar is missing or doubled.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord)

    image.zoom(cpos="bottom", **WINDOW)

    assert len(image.fig.axes) == 2


@pytest.mark.parametrize(
    ("cscale", "norm", "parameter", "value"), SCALE_PARAMETERS, ids=SCALE_IDS
)
def test_tresh_sets_the_parameter_of_each_scale(
    cscale: str, norm: str, parameter: str, value: float
) -> None:
    """Restyle a copied map to each scale with a parameter, giving tresh.

    tresh is the parameter of the scale, whatever it is called: the copy
    is drawn with that scale and holds the value given. A wrong norm or
    value means a scale is rebuilt without its parameter.
    """
    image = pp.Image(text=False)
    image.display(saddle, x1=coord, x2=coord)

    copy = first_map(image.zoom(cscale=cscale, tresh=value, **WINDOW))

    assert type(copy.norm).__name__ == norm
    assert getattr(copy.norm, parameter) == pytest.approx(value)


@pytest.mark.parametrize(
    ("cscale", "norm", "parameter", "value"), SCALE_PARAMETERS, ids=SCALE_IDS
)
def test_a_restyled_copy_keeps_the_parameter_of_its_map(
    cscale: str, norm: str, parameter: str, value: float
) -> None:
    """Zoom into a map with a parameter, giving only new limits.

    The scale stays the map's, and so does its parameter: only the limits
    change. A different value means the parameter was recomputed from the
    new limits instead of taken from the map.
    """
    image = pp.Image(text=False)
    image.display(saddle, x1=coord, x2=coord, cscale=cscale, tresh=value)

    copy = first_map(image.zoom(vmin=-0.8, vmax=0.8, **WINDOW))

    assert type(copy.norm).__name__ == norm
    assert getattr(copy.norm, parameter) == pytest.approx(value)
    npt.assert_allclose(copy.get_clim(), (-0.8, 0.8))


def test_an_unknown_colormap_warns_once() -> None:
    """Give the copied map a colormap that does not exist.

    The copy falls back to plasma with one warning. More than one means
    the colormap is looked up again along the way.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord)

    with pytest.warns(PyPLUTOOptionWarning) as record:
        axins = image.zoom(cmap="nocmap", **WINDOW)

    assert len([w for w in record if "nocmap" in str(w.message)]) == 1
    assert first_map(axins).get_cmap().name == "plasma"


# ---- Another quantity ----
def test_var_takes_the_place_of_the_map() -> None:
    """Zoom with another quantity, over a map with contours and a curve.

    The inset draws the new quantity, with a scale and a colormap of its
    own, on the grid of the map, and nothing else of the parent is copied.
    Other values or another grid mean var is drawn wrong; more artists
    mean the parent was copied as well.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord)
    image.contour(bowl, x1=coord, x2=coord, c="k")
    image.plot(coord, coord, c="r")

    axins = image.zoom(var=saddle, cmap="RdBu_r", vmin=-1.0, vmax=1.0, **WINDOW)

    mesh = first_map(axins)
    npt.assert_allclose(np.asarray(mesh.get_array()), saddle.T)
    npt.assert_allclose(
        np.asarray(mesh.get_coordinates()),
        np.asarray(first_map(axis_of(image)).get_coordinates()),
    )
    assert mesh.get_cmap().name == "RdBu_r"
    npt.assert_allclose(mesh.get_clim(), (-1.0, 1.0))
    assert [type(c) for c in axins.collections] == [QuadMesh]
    assert axins.get_lines() == []


def test_var_with_a_colorbar_of_its_own() -> None:
    """Zoom with another quantity and a colorbar for it.

    The figure holds the parent, its bar and the bar of var. Another count
    means the bar of var is missing or doubled.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord, cpos="right")

    image.zoom(var=saddle, cpos="bottom", **WINDOW)

    assert len(image.fig.axes) == 3


def test_var_on_a_gouraud_map() -> None:
    """Zoom with another quantity into a gouraud map.

    A gouraud map has a vertex on each border, holding the value of its
    cell, so the inset reaches the edges of the domain; the new quantity
    is given the same border and lies on exactly the same grid. Another
    grid, or values off by a cell, mean var is not given the border.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord, shading="gouraud")

    mesh = first_map(image.zoom(var=saddle))

    npt.assert_allclose(
        np.asarray(mesh.get_coordinates()),
        np.asarray(first_map(axis_of(image)).get_coordinates()),
    )
    npt.assert_allclose(np.asarray(mesh.get_array())[1:-1, 1:-1], saddle.T)


def test_var_needs_a_grid() -> None:
    """Zoom with another quantity into an axis with no map on it.

    With no grid given and none to take, an error says so. Another error
    means display is left to fail on a missing grid.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    with pytest.raises(PyPLUTODataError, match="needs a grid"):
        image.zoom(var=saddle)


@pytest.mark.parametrize(
    "zoom",
    [
        lambda i: i.zoom(var=saddle, x1=coord),
        lambda i: i.zoom(var=saddle, x2=coord),
    ],
    ids=["x1", "x2"],
)
def test_half_a_grid_is_refused(zoom: Callable[[pp.Image], Axes]) -> None:
    """Give only one of x1 and x2 with another quantity.

    The other would be completed from the grid of the map, which has
    another shape. Another error means display is left to fail on the
    mixed grid.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord)

    with pytest.raises(PyPLUTODataError, match="must be given together"):
        zoom(image)


def test_var_on_a_grid_given() -> None:
    """Give the grid of the quantity explicitly, over an axis of curves.

    Only the quantity is drawn in the inset: the curves are not copied.
    An error means the grid given is ignored and one is sought on the axis;
    a line means the curves were copied.
    """
    image = pp.Image(text=False)
    image.plot(coord, coord)

    axins = image.zoom(var=saddle, x1=coord, x2=coord)

    assert [type(c) for c in axins.collections] == [QuadMesh]
    assert axins.get_lines() == []


@pytest.mark.parametrize(
    "shading", ["auto", "gouraud"], ids=["flat", "gouraud"]
)
def test_var_of_another_shape_is_refused(
    shading: Literal["auto", "gouraud"],
) -> None:
    """Zoom with another quantity one row short of the map.

    On the grid of the map var needs a value for each cell, on a flat map
    as on a gouraud one with its border. No error, or another one, means
    the shape is left for matplotlib to trip on.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord, shading=shading)

    with pytest.raises(PyPLUTODataError, match="var must be"):
        image.zoom(var=saddle[:-1])


def test_a_transposed_var_on_the_map() -> None:
    """Zoom into a 20 x 10 map with a quantity given as var[y, x].

    With transpose it is drawn on the grid of the map; without, its shape
    is the map's turned round and it is refused. A refusal with transpose
    means the check ignores it; none without means there is no check.
    """
    image = pp.Image(text=False)
    image.display(field, x1=coord, x2=short)

    mesh = first_map(image.zoom(var=field.T, transpose=True))

    npt.assert_allclose(np.asarray(mesh.get_array()), field.T)
    with pytest.raises(PyPLUTODataError, match="var must be"):
        image.zoom(var=field.T)


@pytest.mark.parametrize(
    ("shading", "given", "drawn", "conflicts"),
    [
        ("gouraud", "flat", "gouraud", 1),
        ("auto", "gouraud", "flat", 1),
        ("gouraud", "auto", "gouraud", 0),
    ],
    ids=["flat-on-gouraud", "gouraud-on-flat", "auto-on-gouraud"],
)
def test_var_takes_the_shading_of_the_map(
    shading: Literal["auto", "gouraud"],
    given: Literal["flat", "gouraud", "auto"],
    drawn: str,
    conflicts: int,
) -> None:
    """Zoom with another quantity and a shading, on the grid of the map.

    Only the shading of the map can draw var on its grid, so it is the one
    used: another one given is replaced with a warning, while auto asks for
    the right one and gets it silently. A different shading drawn means var
    is drawn on a grid that does not fit it; a wrong count of warnings
    means the user is told too much or nothing.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord, shading=shading)

    with warnings.catch_warnings(record=True) as record:
        warnings.simplefilter("always")
        mesh = first_map(image.zoom(var=saddle, shading=given))

    assert vars(mesh)["_shading"] == drawn
    warned = [w for w in record if w.category is PyPLUTOConflictWarning]
    assert len(warned) == conflicts


def test_a_grid_given_keeps_the_shading_given() -> None:
    """Zoom with another quantity on a grid of its own, drawn gouraud.

    A grid given is var's own, so the shading of the map does not apply:
    var is drawn gouraud over a flat map, with no warning. A flat drawing
    or a warning means the map's shading was imposed on a grid it has
    nothing to do with.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord)

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        axins = image.zoom(var=saddle, x1=coord, x2=coord, shading="gouraud")

    assert vars(first_map(axins))["_shading"] == "gouraud"


# ---- The zoom lines ----
def test_the_zoom_is_indicated() -> None:
    """Check the region zoomed is marked on the parent, in the zoom color.

    The frame of the inset takes the same color, so the two read as one.
    Another color, on the mark or the frame, means zoomcolor reaches only
    one of them.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom(zoomcolor="r")

    (mark,) = zoom_marks(axis_of(image))
    assert mark.rectangle.get_edgecolor()[:3] == (1.0, 0.0, 0.0)
    assert axins.spines["top"].get_edgecolor() == (1.0, 0.0, 0.0, 1.0)


def test_the_zoom_lines_can_be_left_out() -> None:
    """Zoom without marking the region on the parent.

    A mark on the parent means zoomlines is ignored.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    image.zoom(zoomlines=False)

    assert zoom_marks(axis_of(image)) == []


def test_without_zoomcolor_the_frame_keeps_its_color() -> None:
    """Zoom without a zoom color, and check the lines and the frame.

    The zoom lines are black, and the frame of the inset keeps the color
    of the style, the same as its parent's. A frame of another color means
    the inset is recolored when nothing asked for it.
    """
    image = pp.Image(text=False)
    image.plot(x, y)

    axins = image.zoom()

    (mark,) = zoom_marks(axis_of(image))
    assert mark.rectangle.get_edgecolor()[:3] == (0.0, 0.0, 0.0)
    parent = axis_of(image).spines["top"].get_edgecolor()
    assert axins.spines["top"].get_edgecolor() == parent
