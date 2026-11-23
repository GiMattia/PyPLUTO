"""Module to manage the zoom functionality in pyPLUTO."""

from __future__ import annotations

from typing import Literal, Unpack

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

from pyPLUTO.imagefuncs.colorbar import ColorbarManager
from pyPLUTO.imagefuncs.create_axes import CreateAxesManager
from pyPLUTO.imagefuncs.display import DisplayManager
from pyPLUTO.imagefuncs.imagetools import CSCALES, ImageToolsManager
from pyPLUTO.imagefuncs.range import RangeManager
from pyPLUTO.imagefuncs.set_axis import AxisManager
from pyPLUTO.imagekwargs import ZoomKwargs
from pyPLUTO.imagemixin import ImageMixin
from pyPLUTO.imagestate import ImageState
from pyPLUTO.utils.inspector import track_kwargs
from pyPLUTO.utils.pperrors import PyPLUTODataError
from pyPLUTO.utils.ppwarnings import (
    PPWarn,
    PyPLUTOBehaviorWarning,
    PyPLUTOConflictWarning,
)


class ZoomManager(ImageMixin):
    """Manager for the zoom functionality in pyPLUTO.

    This class provides methods to create inset zooms of existing plots or
    displays. It allows customization of the zoom axes, including position,
    size, and various display options.
    """

    def __init__(self, state: ImageState) -> None:
        """Initialize the ZoomManager with the given state."""
        self.state = state
        self.AxisManager = AxisManager(state)
        self.ColorbarManager = ColorbarManager(state)
        self.CreateAxesManager = CreateAxesManager(state)
        self.DisplayManager = DisplayManager(state)
        self.ImageToolsManager = ImageToolsManager(state)
        self.RangeManager = RangeManager(state)

    @track_kwargs
    def zoom(
        self,
        ax: Axes | list[Axes] | int | None = None,
        _check: bool = True,
        **kwargs: Unpack[ZoomKwargs],
    ) -> Axes:
        """Creation of an inset zoom of an already existent plot or display.

        The inset is an axis inside the parent, filled with what the parent
        shows, seen closer: every line and collection -- maps, curves, points,
        contour lines, streamlines, grids -- is copied, in the order it was
        drawn, and the region it shows is marked on the parent. Texts, legends
        and the arrows of streamlines are not copied. With var, only var is
        drawn, a 2D quantity on the grid of the map, with a colormap, a scale
        and a colorbar of its own; anything else can be drawn on the returned
        inset afterwards.

        The inset is placed in units of its parent: by pos, or by a start and
        a size in each direction, from 0.6 and spanning 0.15 unless told
        otherwise. An end given (right, top) wins over the rest: alone it
        moves the start, with a start it sets the size, and with a size as
        well the start is taken back from the two. The inset is an axis of
        the image like any other, so it can be drawn on afterwards through
        its index; the parent stays the last considered axis, so what follows
        without ax (a colorbar, a line) goes on the parent. An inset colorbar
        switches the tight layout of the figure off, since matplotlib cannot
        lay it out.

        Parameters
        ----------
        - alpha: float, default None
            Sets the opacity of the map that var draws in the inset, where 1.0
            is fully opaque and 0.0 is fully transparent. Without var the
            inset copies the opacity of what it shows.
        - aspect: 'auto' | 'equal' | float, default 'auto'
            Sets the aspect ratio of the plot. The 'auto' keyword is the
            default option. The 'equal' keyword sets the same scaling for x and
            y. A float fixes the ratio between the y-scale and the x-scale (1.0
            is the same as 'equal').
        - ax: ax object, default None
            The axis to customize. If None the current axis will be selected.
        - axalpha: float, default None
            Sets the opacity of the whole inset, where 1.0 is fully opaque and
            0.0 is fully transparent: background, spines, ticks, labels and
            everything shown in it. The parent axis keeps its own.
        - bottom: float, default 0.6
            The bottom of the inset, in units of the parent axis.
        - clabel: str, default None
            Sets the label of the colorbar.
        - cmap: str, default the map's
            The colormap of the map in the inset: it restyles the copy, or is
            the colormap of var. With var, the default is 'plasma'. Some
            useful colormaps are: plasma, magma, seismic. Please avoid
            colormaps like jet or rainbow, which are not perceptively uniform
            and not suited for people with vision deficiencies.
        - cpad: float, default 0.07
            The space between the inset and its colorbar, in inches.
        - cpos: {'top','bottom','left','right'}, default None
            Gives the map of the inset a colorbar on that side, and switches
            the tight layout of the figure off. If not defined, no colorbar is
            shown; with no map to zoom, none is drawn, with a warning.
        - cscale: str, default the map's
            The color scale of the map in the inset: 'linear', 'log',
            'symlog', 'twoslope', 'power' or 'asinh'. It restyles the copy,
            or is the scale of var. With var, the default is 'linear'.
        - cticks: {[float], None}, default None
            If enabled (and different from None), sets manually the ticks on
            the colorbar.
        - ctickslabels: str, default None
            If enabled, sets manually ticks labels on the colorbar.
        - extend: {'neither','both','min','max'}, default 'neither'
            The ends of the colorbar that get an extension, for the values
            beyond its limits.
        - extendrect: bool, default False
            If True, the colorbar extensions are rectangular instead of
            triangular.
        - fillmap: bool, default True
            For contour lines only: if True, the colorbar is continuous on
            their color scale, as for a map; if False, it is matplotlib's own,
            with a line at each level.
        - fontsize: float, default 17.0
            Sets the fontsize for all the axis components.
        - grid: bool | string, default False
            Enables/disables the grid on the plot. If True it enables both axes
            grids. If 'x' or 'y' it enables only the x- or y-axis grid.
        - height: float, default 0.15
            The height of the inset, in units of the parent axis.
        - labelsize: float, default fontsize
            Sets the labels fontsize (which is the same for both labels). The
            default value corresponds to the value of the keyword 'fontsize'.
        - left: float, default 0.6
            The left side of the inset, in units of the parent axis.
        - minorticks: str, default None
            If not None enables the minor ticks on the plot (for both grid
            axes).
        - pos: [float,float,float,float], default None
            The four sides of the inset, as [left, right, bottom, top], in
            units of the parent axis. If missing, the inset is placed by left,
            bottom, right, top, width and height.
        - proj: str, default None
            The projection of the inset (e.g. '3d', 'polar').
        - right: float, default left + width
            The right side of the inset, in units of the parent axis. It wins
            over width: alone it moves left, and with a width as well left is
            taken back from the two, with a warning.
        - shading: {'flat', 'nearest', 'auto', 'gouraud'}, default 'auto'
            With var only: the shading of var. A copied map keeps its own.
            On the grid of the map, var takes the shading of the map: another
            one given, except 'auto', is replaced, with a warning. With x1 and
            x2, the shading between the grid points. If not defined, the
            shading will be one between 'flat' and 'nearest' depending on the
            size of the x, y and z arrays. The 'flat' shading works only if,
            given a NxM z-array, the x- and y-arrays have sizes of,
            respectively, N+1 and M+1. All the other shadings require a N
            x-array and a M y-array.
        - sharex: bool | int | 'all' | 'row' | 'col' | Axes, default None
            Shares the x-axis: True or 'all' with the first axis (in
            create_axes, the first of those it makes), an index with that
            axis of the image, an Axes with that axis. 'row' and 'col' share
            within each row or column of the axes a create_axes call makes,
            and are refused for axes that already exist.
        - sharexaxes: bool | int | 'all' | 'row' | 'col' | Axes, default None
            Deprecated, use sharex.
        - sharey: bool | int | 'all' | 'row' | 'col' | Axes, default None
            Shares the y-axis, as sharex does.
        - shareyaxes: bool | int | 'all' | 'row' | 'col' | Axes, default None
            Deprecated, use sharey.
        - ticksdir: {'in', 'out'}, default 'in'
            Sets the ticks direction. The default option is 'in'.
        - tickssize: float | bool, default True
            Sets the ticks fontsize (which is the same for both grid axes). The
            default value corresponds to the value of the keyword 'fontsize'.
        - tight: bool, default True
            Enables/disables tight layout options for the figure. In case of a
            highly customized plot (e.g. ratios or space between rows and
            columns) the option is set by default to False since that option
            would not be available for standard matplotlib functions.
        - title: str, default None
            Places the title of the plot on top of it.
        - titlepad: float, default 8.0
            Sets the distance between the title and the top of the plot.
        - titlesize: float, default fontsize
            Sets the title fontsize. The default value corresponds to the value
            of the keyword 'fontsize'.
        - top: float, default bottom + height
            The top of the inset, in units of the parent axis. It wins over
            height: alone it moves bottom, and with a height as well bottom
            is taken back from the two, with a warning.
        - transpose: True/False, default False
            With var only: declares var as var[y, x] instead of var[x, y].
        - tresh: float, default the map's
            The parameter of the color scale in the inset: the linear range
            of symlog, the center of twoslope, the exponent of power, the
            linear width of asinh. A copy keeps the one of its map if the
            scale stays the same; otherwise, and for var, it is
            max(abs(vmin), vmax)*0.01.
        - var: np.ndarray, default None
            A 2D quantity, indexed as var[x, y], drawn alone in the inset in
            place of the map of the parent, on its grid unless x1 and x2 are
            given. On the grid of the map, var must have a value for each
            cell, or an error is raised.
        - vmax: float, default the map's
            The top of the color scale in the inset. With var, the default is
            the maximum of var.
        - vmin: float, default the map's
            The bottom of the color scale in the inset. With var, the default
            is the minimum of var.
        - width: float, default 0.15
            The width of the inset, in units of the parent axis.
        - x1: np.ndarray, default the grid of the map
            With var only, and together with x2: the x-coordinates of var.
        - x2: np.ndarray, default the grid of the map
            With var only, and together with x1: the y-coordinates of var.
        - xlabelpad: float, default 4.0
            The padding between the x-axis label and the axis.
        - xrange: [float, float], default the parent's
            The x-range the inset shows.
        - xscale: {'linear','log'}, default 'linear'
            If enabled (and different from 'Default'), sets automatically the
            scale on the x-axis. Data in log scale should be used with the
            keyword 'log', while data in linear scale should be used with the
            keyword 'linear'.
        - xticks: list[float] | None | bool, default True
            If enabled (and different from True), sets manually ticks on the
            x-axis. In order to completely remove the ticks the keyword should
            be used with None.
        - xtickslabels: str | list[str | float] | None | bool, default True
            If enabled (and different from True), sets manually the ticks
            labels on the x-axis. In order to completely remove the ticks the
            keyword should be used with None. Note that fixed tickslabels
            should always correspond to fixed ticks.
        - xtitle: str, default None
            Sets and places the label of the x-axis.
        - xtresh: float
            The threshold parameter for the x-axis symlog/asinh scale.
        - ylabelpad: float, default 4.0
            The padding between the y-axis label and the axis.
        - yrange: [float, float], default the parent's
            The y-range the inset shows.
        - yscale: {'linear','log'}, default 'linear'
            If enabled (and different from 'Default'), sets automatically the
            scale on the y-axis. Data in log scale should be used with the
            keyword 'log', while data in linear scale should be used with the
            keyword 'linear'.
        - yticks: list[float] | None | bool, default True
            If enabled (and different from True), sets manually ticks on the
            y-axis. In order to completely remove the ticks the keyword should
            be used with None.
        - ytickslabels: str | list[str | float] | None | bool, default True
            If enabled (and different from True), sets manually the ticks
            labels on the y-axis. In order to completely remove the ticks the
            keyword should be used with None. Note that fixed tickslabels
            should always correspond to fixed ticks.
        - ytitle: str, default None
            Sets and places the label of the y-axis.
        - ytresh: float
            The threshold parameter for the y-axis symlog/asinh scale.
        - zoomcolor: str, default 'k'
            The color of the zoom lines and, when given, of the frame of the
            inset.
        - zoomlines: bool, default True
            Keyword in order to add/remove the inset zoom lines. The default
            option is True.

        Returns
        -------
        - Axes

        Examples
        --------
        - Example #1: create a simple zoom of a 1d plot

            >>> import pyPLUTO as pp
            >>> I = pp.Image()
            >>> I.plot(x1, var)
            >>> I.zoom(pos=[0.1,0.2,0.1,0.3], xrange=[1, 10], yrange=[10, 20])

        - Example #2: create a simple zoom of a 2d plot

            >>> import pyPLUTO as pp
            >>> I = pp.Image()
            >>> I.display(var, x1=x1, x2=x2)
            >>> I.zoom(
            ...     left=0.8,
            ...     bottom=0.9,
            ...     height=0.2,
            ...     width=0.2,
            ...     xrange=[1, 10],
            ...     yrange=[10, 20],
            ... )

        - Example #3: create a zoom of a different quantity over a 2d plot

            >>> import pyPLUTO as pp
            >>> I = pp.Image()
            >>> I.display(var, x1=x1, x2=x2)
            >>> I.zoom(var=var2, xrange=[1, 10], yrange=[10, 20])

        """
        # Find the axis to zoom into: its keywords are not passed, since left,
        # right, top and bottom place the inset and must not lay out new axes
        ax, _ = self.ImageToolsManager.assign_ax(ax, _check=False)

        # Where the inset goes, in units of the parent, and its projection
        bounds = self.inset_bounds(
            kwargs.get("pos"),
            (kwargs.get("left"), kwargs.get("width"), kwargs.get("right")),
            (kwargs.get("bottom"), kwargs.get("height"), kwargs.get("top")),
        )
        axins = ax.inset_axes(bounds, projection=kwargs.get("proj"))
        kwargs.setdefault("fontsize", self.state.fontsize)
        kwargs.setdefault("titlesize", self.state.fontsize)

        # The inset is numbered before it joins the axes, as in create_axes
        self.CreateAxesManager.add_ax(axins, len(self.state.ax))
        self.state.ax.append(axins)

        # An inset has no ticks unless asked for
        kwargs.setdefault("xticks", None)
        kwargs.setdefault("yticks", None)

        self.AxisManager.set_axis(ax=axins, _check=False, **kwargs)
        self.ImageToolsManager.hide_text(
            self.state.ax.index(axins), axins.texts
        )

        # The inset shows var in place of the map, or a copy of the parent
        if "var" in kwargs:
            kwargs["var"], kwargs["x1"], kwargs["x2"], shading = self.zoomgrid(
                ax,
                kwargs["var"],
                (kwargs.get("x1"), kwargs.get("x2")),
                kwargs.get("transpose", False),
            )
            kwargs["shading"] = self.zoomshading(shading, kwargs.get("shading"))
            # The bar of an inset breaks tight_layout, now and later
            if kwargs.get("cpos") is not None:
                self.state.tight = False
            self.DisplayManager.display(ax=axins, _check=False, **kwargs)
        else:
            meshes = self.zoomcopy(ax, axins, None)

            # The map keywords restyle the copied maps
            cmap = self.ImageToolsManager.find_cmap(kwargs.get("cmap"))
            if cmap is not None:
                for mesh in meshes:
                    mesh.set_cmap(cmap)
            if kwargs.keys() & {"cscale", "vmin", "vmax", "tresh"}:
                for mesh in meshes:
                    self.rescale(
                        mesh,
                        kwargs.get("cscale"),
                        (kwargs.get("vmin"), kwargs.get("vmax")),
                        kwargs.get("tresh"),
                    )
            if kwargs.get("cpos") is not None and meshes:
                self.state.tight = False
                self.ColorbarManager.colorbar(meshes[0], _check=False, **kwargs)
            elif kwargs.get("cpos") is not None:
                warn = "The axis has no map to zoom: no colorbar is drawn."
                PPWarn.warn(warn, PyPLUTOBehaviorWarning)

        # The inset shows the window of the parent unless one is given, and
        # the copies, made after set_axis, take the inset's axalpha now
        nins = self.state.ax.index(axins)
        fix = self.RangeManager.fixrange
        if "xrange" not in kwargs:
            self.RangeManager.set_xrange(axins, nins, list(ax.get_xlim()), fix)
        if "yrange" not in kwargs:
            self.RangeManager.set_yrange(axins, nins, list(ax.get_ylim()), fix)
        if (axalpha := self.state.axalpha[nins]) is not None:
            self.AxisManager.set_axalpha(axins, nins, axalpha)

        # The zoom lines on the parent, and the frame of the inset
        self.mark_inset(
            ax, axins, kwargs.get("zoomcolor"), kwargs.get("zoomlines", True)
        )

        # An inset is a detail of its panel: the panel stays the last
        # considered axis
        self.state.lastax = ax

        return axins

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
            self.ImageToolsManager.set_cscale(scale, vmin, vmax, value)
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
