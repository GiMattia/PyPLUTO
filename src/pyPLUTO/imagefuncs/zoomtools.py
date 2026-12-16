"""Module with the helpers of the zoom functionality in pyPLUTO."""

from __future__ import annotations

from typing import Literal

import numpy as np
from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.collections import (
    LineCollection,
    PathCollection,
    QuadMesh,
)
from matplotlib.contour import ContourSet
from matplotlib.lines import Line2D
from numpy.typing import ArrayLike

from pyPLUTO.imagefuncs.colortools import CSCALES, ColorToolsManager
from pyPLUTO.imagemixin import ImageMixin
from pyPLUTO.imagestate import ImageState
from pyPLUTO.utils.pperrors import PyPLUTODataError
from pyPLUTO.utils.ppwarnings import PPWarn, PyPLUTOConflictWarning


class ZoomToolsManager(ImageMixin):
    """Helpers of the zoom: inset placement, copies, grid and color scale."""

    def __init__(self, state: ImageState) -> None:
        """Initialize the ZoomToolsManager with the given state."""
        self.state = state
        self.ColorToolsManager = ColorToolsManager(state)

    def zoomcopy(
        self, ax: Axes, axins: Axes, skip: Artist | None
    ) -> list[QuadMesh]:
        """Copy every line and collection of the parent axis into the inset.

        Maps, curves, points, contour lines, streamlines and grids are copied,
        so the inset is exactly the parent, seen closer. skip, when given, is
        left out.

        Parameters
        ----------
        - ax (not optional): Axes
            The parent axis, whose artists are copied.
        - axins (not optional): Axes
            The inset axis, which is filled.
        - skip (not optional): Artist | None
            The artist not to copy, or None to copy everything.

        Returns
        -------
        - list[QuadMesh]
            The maps among the copies, for the map keywords to restyle.

        Examples
        --------
        - Example #1: copy an axis into an inset of it

            >>> self.zoomcopy(ax, axins, None)

        """
        copies = [
            self.copyartist(artist, axins)
            for artist in [*ax.collections, *ax.lines]
            if artist is not skip
        ]
        return [c for c in copies if isinstance(c, QuadMesh)]

    def copyartist(self, artist: Artist, axins: Axes) -> Artist | None:
        """Copy one line or collection of the parent axis into the inset.

        The geometry is rebuilt for each kind of artist, and everything else
        -- colors, widths, markers, colormap, color scale, the values of a
        map -- is taken over by update_from, so the copy is drawn exactly as
        the original. Two things of the original belong to the parent and
        are pointed at the inset instead: the transform, when it is the
        parent's data (a scatter keeps its marker transform, in points, and
        places its markers through the inset's data), and the clipping.
        Anything else -- texts, legends, the arrows of streamlines, which
        matplotlib draws as separate patches -- is not copied.

        Parameters
        ----------
        - artist (not optional): Artist
            The line or collection of the parent axis.
        - axins (not optional): Axes
            The inset axis.

        Returns
        -------
        - Artist | None
            The copy, already on the inset, or None if not copied.

        Examples
        --------
        - Example #1: copy the map of an axis

            >>> self.copyartist(ax.collections[0], axins)

        """
        if isinstance(artist, Line2D):
            # A plot
            new = Line2D(artist.get_xdata(), artist.get_ydata())
        elif isinstance(artist, QuadMesh):
            # A display: pcolormesh turns antialiasing off, a bare QuadMesh on
            new = QuadMesh(
                artist.get_coordinates(),
                antialiased=getattr(artist, "_antialiased", False),
                shading=getattr(artist, "_shading", "flat"),
            )
        elif isinstance(artist, ContourSet):
            # A contour
            new = PathCollection(artist.get_paths())
        elif isinstance(artist, LineCollection):
            # The lines of a streamplot
            new = LineCollection(artist.get_segments())
        elif isinstance(artist, PathCollection):
            # A scatter
            new = PathCollection(
                artist.get_paths(),
                sizes=artist.get_sizes(),
                offsets=artist.get_offsets(),
                offset_transform=axins.transData,
            )
        else:
            return None

        # The style is the original's; what pointed at the parent's data
        # now points at the inset's, and the copy is clipped to the inset
        new.update_from(artist)
        new.set_zorder(artist.get_zorder())
        new.set_rasterized(artist.get_rasterized())
        if artist.axes is not None and artist.get_transform() is (
            artist.axes.transData
        ):
            new.set_transform(axins.transData)
        if isinstance(new, Line2D):
            axins.add_line(new)
        else:
            axins.add_collection(new, autolim=False)
        new.set_clip_path(axins.patch)
        return new

    def zoomgrid(
        self,
        ax: Axes,
        var: ArrayLike,
        coords: tuple[np.ndarray | None, np.ndarray | None],
        transpose: bool,
    ) -> tuple[
        ArrayLike, np.ndarray, np.ndarray, Literal["flat", "gouraud"] | None
    ]:
        """Return var and the grid it is drawn on in the inset.

        A grid given, x1 and x2 together, is var's own: the border and the
        shading of the map have nothing to do with it. Otherwise var lies on
        the grid of the map of the parent. A gouraud map has a vertex on each
        border holding the value of its cell, so var is given the same
        border, as display does for a map, and is drawn gouraud too.

        Parameters
        ----------
        - ax (not optional): Axes
            The parent axis, whose map gives the grid when none is given.
        - var (not optional): ArrayLike
            The 2D quantity drawn in the inset.
        - coords (not optional): tuple[np.ndarray | None, np.ndarray | None]
            The x and y coordinates of var, x1 and x2, each one or None.
        - transpose (not optional): bool
            True if display transposes var before drawing it.

        Returns
        -------
        - tuple[ArrayLike, np.ndarray, np.ndarray, 'flat' | 'gouraud' | None]
            var, its x and y coordinates, and the shading the grid of the map
            needs, or None for a given grid, left to display.

        Examples
        --------
        - Example #1: a velocity on the grid of a map of the density

            >>> self.zoomgrid(ax, D.vx1, (None, None), False)

        """
        x1, x2 = coords
        # A grid is given whole or not at all: half of one would be completed
        # from the map's, which has another shape
        if (x1 is None) != (x2 is None):
            raise PyPLUTODataError("x1 and x2 must be given together.")
        if x1 is not None and x2 is not None:
            return var, x1, x2, None
        # The map of the parent, whose grid var lies on
        base = next(
            (c for c in ax.collections if isinstance(c, QuadMesh)), None
        )
        if base is None:
            text = "The zoom of var needs a grid: a map on the axis, or x1, x2."
            raise PyPLUTODataError(text)
        grid = np.asarray(base.get_coordinates())
        gouraud = getattr(base, "_shading", "flat") == "gouraud"
        # A value per cell: a vertex less on each side, two if gouraud
        border = 2 if gouraud else 1
        cells = (grid.shape[1] - border, grid.shape[0] - border)
        shape = cells[::-1] if transpose else cells
        if np.shape(var) != shape:
            text = f"var must be {shape}, as the map, not {np.shape(var)}."
            raise PyPLUTODataError(text)
        if gouraud:
            var = np.pad(np.asarray(var), 1, mode="edge")
            return var, grid[:, :, 0], grid[:, :, 1], "gouraud"
        return var, grid[:, :, 0], grid[:, :, 1], "flat"

    def zoomshading(
        self,
        needed: Literal["flat", "gouraud"] | None,
        given: Literal["flat", "nearest", "gouraud", "auto"] | None,
    ) -> Literal["flat", "nearest", "gouraud", "auto"] | None:
        """Return the shading var is drawn with in the inset.

        On the grid of the map only the shading of the map can draw var, so
        it replaces any other given one, with a warning. 'auto' asks for the
        right one and gets it without a warning. A grid given to zoom needs
        nothing: the given shading, or none, is left to display.

        Parameters
        ----------
        - needed (not optional): 'flat' | 'gouraud' | None
            The shading of the grid of the map, or None for a given grid.
        - given (not optional): 'flat' | 'nearest' | 'gouraud' | 'auto' | None
            The shading given to zoom, or None.

        Returns
        -------
        - 'flat' | 'nearest' | 'gouraud' | 'auto' | None
            The shading passed to display.

        Examples
        --------
        - Example #1: var on the grid of a gouraud map, drawn flat by request

            >>> self.zoomshading("gouraud", "flat")
            'gouraud'

        """
        if needed is None:
            return given
        # auto lets pyPLUTO choose, so only another shading conflicts
        if given not in (None, "auto", needed):
            warn = (
                f"var lies on the grid of a {needed} map: "
                f"shading is set to '{needed}'."
            )
            PPWarn.warn(warn, PyPLUTOConflictWarning)
        return needed

    def rescale(
        self,
        mesh: QuadMesh,
        cscale: str | None,
        lims: tuple[float | None, float | None],
        tresh: float | None,
    ) -> None:
        """Rebuild the color scale of a copied map with the keywords given.

        What is not given is the map's own: its scale, its limits, and the
        parameter of its scale (the threshold of symlog, the center of
        twoslope, the exponent of power, the linear width of asinh), kept
        while the scale stays the same. A scale changed without tresh gets
        1% of the largest limit, as display gives it.

        Parameters
        ----------
        - cscale (not optional): str | None
            The color scale given, or None.
        - lims (not optional): tuple[float | None, float | None]
            vmin and vmax as given, each one or None.
        - mesh (not optional): QuadMesh
            The copied map.
        - tresh (not optional): float | None
            The parameter of the scale given, or None.

        Returns
        -------
        - None

        Examples
        --------
        - Example #1: a copied map shown from 0.1 on

            >>> self.rescale(mesh, None, (0.1, None), None)

        """
        name, param = next(
            (
                (n, p)
                for n, (cls, p) in CSCALES.items()
                if type(mesh.norm) is cls
            ),
            ("linear", None),
        )
        scale = name if cscale is None else cscale
        vmin = mesh.get_clim()[0] if lims[0] is None else lims[0]
        vmax = mesh.get_clim()[1] if lims[1] is None else lims[1]
        if tresh is not None:
            value = tresh
        elif param is not None and scale == name:
            value = float(getattr(mesh.norm, param))
        else:
            value = max(abs(vmin), vmax) * 0.01
        mesh.set_norm(
            self.ColorToolsManager.set_cscale(scale, vmin, vmax, value)
        )

    def inset_bounds(
        self,
        pos: list[float] | None,
        x: tuple[float | None, float | None, float | None],
        y: tuple[float | None, float | None, float | None],
    ) -> tuple[float, float, float, float]:
        """Compute where the inset goes inside its parent, in its units.

        pos gives the four sides at once, as [left, right, bottom, top].
        Without it, each direction is placed by its start, size and end, as
        inset_span explains.

        Parameters
        ----------
        - pos (not optional): list[float] | None
            The four sides, or None.
        - x (not optional): tuple[float | None, float | None, float | None]
            left, width and right as given, each one or None.
        - y (not optional): tuple[float | None, float | None, float | None]
            bottom, height and top as given, each one or None.

        Returns
        -------
        - tuple[float, float, float, float]
            The left, bottom, width and height of the inset.

        Examples
        --------
        - Example #1: an inset from 0.1 to 0.4 of the parent, both ways

            >>> self.inset_bounds([0.1, 0.4, 0.1, 0.4], x, y)

        """
        if pos:
            left, right, bottom, top = pos
            return (left, bottom, right - left, top - bottom)
        left, width = self.inset_span(*x, ("left", "width", "right"))
        bottom, height = self.inset_span(*y, ("bottom", "height", "top"))
        return (left, bottom, width, height)

    def mark_inset(
        self, ax: Axes, axins: Axes, zoomcolor: str | None, zoomlines: bool
    ) -> None:
        """Mark the region the inset shows on the parent, and frame the inset.

        The zoom lines join the region to the inset, in zoomcolor or black.
        The frame of the inset takes zoomcolor only when it is given, and
        otherwise keeps the color of the style.

        Parameters
        ----------
        - ax (not optional): Axes
            The parent axis.
        - axins (not optional): Axes
            The inset axis.
        - zoomcolor (not optional): str | None
            The color of the zoom lines and of the frame, or None.
        - zoomlines (not optional): bool
            Whether to draw the zoom lines.

        Returns
        -------
        - None

        Examples
        --------
        - Example #1: red zoom lines and frame

            >>> self.mark_inset(ax, axins, "r", True)

        """
        if zoomlines is True:
            color = "k" if zoomcolor is None else zoomcolor
            ax.indicate_inset_zoom(axins, edgecolor=color)
        if zoomcolor is not None:
            for spine in axins.spines.values():
                spine.set_color(zoomcolor)

    def inset_span(
        self,
        start: float | None,
        size: float | None,
        end: float | None,
        names: tuple[str, str, str],
    ) -> tuple[float, float]:
        """Return the start and the size of the inset in one direction.

        The inset starts at 0.6 of its parent and spans 0.15 unless told
        otherwise. An end given wins: with a size as well the span is
        over-determined, and the start is taken back from the two with a
        warning; with a start it sets the size; alone it moves the start,
        keeping the default size.

        Parameters
        ----------
        - end (not optional): float | None
            The end of the inset, right or top, or None if not given.
        - names (not optional): tuple[str, str, str]
            The names of start, size and end, for the warning:
            ("left", "width", "right") or ("bottom", "height", "top").
        - size (not optional): float | None
            The size of the inset, width or height, or None if not given.
        - start (not optional): float | None
            The start of the inset, left or bottom, or None if not given.

        Returns
        -------
        - tuple[float, float]
            The start and the size, in units of the parent.

        Examples
        --------
        - Example #1: an inset ending at 0.9 of its parent

            >>> self.inset_span(None, None, 0.9, ("left", "width", "right"))
            (0.75, 0.15)

        """
        if end is None:
            return (0.6 if start is None else start), (
                0.15 if size is None else size
            )
        if size is not None:
            first, length, last = names
            warn = (
                f"Both {last} and {length} are specified: {first} is set to "
                f"{last} - {length}."
            )
            PPWarn.warn(warn, PyPLUTOConflictWarning)
            return end - size, size
        if start is not None:
            return start, end - start
        return end - 0.15, 0.15
