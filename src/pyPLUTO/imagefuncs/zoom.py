"""Module to manage the zoom functionality in pyPLUTO."""

from __future__ import annotations

from typing import Unpack

from matplotlib.axes import Axes

from pyPLUTO.imagefuncs.colorbar import ColorbarManager
from pyPLUTO.imagefuncs.colortools import ColorToolsManager
from pyPLUTO.imagefuncs.create_axes import CreateAxesManager
from pyPLUTO.imagefuncs.display import DisplayManager
from pyPLUTO.imagefuncs.imagetools import ImageToolsManager
from pyPLUTO.imagefuncs.range import RangeManager
from pyPLUTO.imagefuncs.set_axis import AxisManager
from pyPLUTO.imagefuncs.zoomtools import ZoomToolsManager
from pyPLUTO.imagekwargs import ZoomKwargs
from pyPLUTO.imagemixin import ImageMixin
from pyPLUTO.imagestate import ImageState
from pyPLUTO.utils.inspector import track_kwargs
from pyPLUTO.utils.ppwarnings import PPWarn, PyPLUTOBehaviorWarning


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
        self.ColorToolsManager = ColorToolsManager(state)
        self.CreateAxesManager = CreateAxesManager(state)
        self.DisplayManager = DisplayManager(state)
        self.ImageToolsManager = ImageToolsManager(state)
        self.RangeManager = RangeManager(state)
        self.ZoomToolsManager = ZoomToolsManager(state)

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
        bounds = self.ZoomToolsManager.inset_bounds(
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
            kwargs["var"], kwargs["x1"], kwargs["x2"], shading = (
                self.ZoomToolsManager.zoomgrid(
                    ax,
                    kwargs["var"],
                    (kwargs.get("x1"), kwargs.get("x2")),
                    kwargs.get("transpose", False),
                )
            )
            kwargs["shading"] = self.ZoomToolsManager.zoomshading(
                shading, kwargs.get("shading")
            )
            # The bar of an inset breaks tight_layout, now and later
            if kwargs.get("cpos") is not None:
                self.state.tight = False
            self.DisplayManager.display(ax=axins, _check=False, **kwargs)
        else:
            meshes = self.ZoomToolsManager.zoomcopy(ax, axins, None)

            # The map keywords restyle the copied maps
            cmap = self.ColorToolsManager.find_cmap(kwargs.get("cmap"))
            if cmap is not None:
                for mesh in meshes:
                    mesh.set_cmap(cmap)
            if kwargs.keys() & {"cscale", "vmin", "vmax", "tresh"}:
                for mesh in meshes:
                    self.ZoomToolsManager.rescale(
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
        self.ZoomToolsManager.mark_inset(
            ax, axins, kwargs.get("zoomcolor"), kwargs.get("zoomlines", True)
        )

        # An inset is a detail of its panel: the panel stays the last
        # considered axis
        self.state.lastax = ax

        return axins
