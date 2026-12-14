"""Test of the zoom.py file.

ZoomManager places an inset in an axis and fills it with what the axis
shows, seen closer, or with var, another 2D quantity in place of the map.
The inset is an axis of the image like any other: it takes its own title,
ticks and range, and can be drawn on afterwards, while the parent stays
the last considered axis. The map keywords restyle the copied map, and a
colorbar for the inset switches the tight layout off. Where the inset goes
and how the parent is copied are the helpers in zoomtools.py, tested in
test_zoomtools.py.
"""

import warnings

import numpy as np
import numpy.testing as npt
import pytest
from matplotlib.axes import Axes
from matplotlib.collections import QuadMesh
from matplotlib.projections.polar import PolarAxes

import pyPLUTO as pp
from pyPLUTO.imagekwargs import CheckRangeKwargs
from pyPLUTO.utils.ppwarnings import (
    PyPLUTOBehaviorWarning,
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

# The central window the zooms look at.
WINDOW: CheckRangeKwargs = {"xrange": [-0.5, 0.5], "yrange": [-0.5, 0.5]}


def axis_of(image: pp.Image, nax: int = 0) -> Axes:
    """Return an axis of an image, checked to be one."""
    axis = image.ax[nax]
    assert isinstance(axis, Axes)
    return axis


def first_map(axis: Axes) -> QuadMesh:
    """Return the first map drawn on an axis."""
    meshes = [c for c in axis.collections if isinstance(c, QuadMesh)]
    assert len(meshes) >= 1
    return meshes[0]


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


def test_a_colorbar_for_the_copy() -> None:
    """Give the copied map a colorbar of its own.

    The figure holds the parent and the bar: the inset is a child of its
    parent. Another count means the bar is missing or doubled.
    """
    image = pp.Image(text=False)
    image.display(bowl, x1=coord, x2=coord)

    image.zoom(cpos="bottom", **WINDOW)

    assert len(image.fig.axes) == 2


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
