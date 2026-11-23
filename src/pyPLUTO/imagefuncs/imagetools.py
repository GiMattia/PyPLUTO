"""Module providing image tools for saving figures and adding text."""

from __future__ import annotations

import importlib
import inspect
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Unpack

import matplotlib.colors as mcol
import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.colors import Normalize
from matplotlib.text import Text

from pyPLUTO.imagefuncs.create_axes import CreateAxesManager
from pyPLUTO.imagekwargs import CreateAxesKwargs, TextKwargs
from pyPLUTO.imagemixin import ImageMixin
from pyPLUTO.imagestate import ImageState
from pyPLUTO.utils.inspector import track_kwargs
from pyPLUTO.utils.pperrors import PyPLUTOAxisError, PyPLUTOOptionError
from pyPLUTO.utils.ppwarnings import (
    PPWarn,
    PyPLUTOBehaviorWarning,
    PyPLUTOOptionWarning,
)

# Optional packages searched when matplotlib does not know a colormap name,
# in order: the first one that has it wins. The value is the attribute holding
# the colormaps ("" when the package holds them itself), since the packages do
# not agree: pastamarkers.salsa.pomodoro, cmocean.cm.thermal, seaborn.cm.rocket.
# None of them is a dependency, so one that is not installed is skipped, and a
# user can add a package of their own to the dictionary.
CMAP_PROVIDERS: dict[str, str] = {
    "cblind": "",
    "pastamarkers": "salsa",
    "seaborn": "cm",
}

# Each color scale: the matplotlib norm that draws it, and the parameter of
# the norm that tresh sets, None when it has none
CSCALES: dict[str, tuple[Callable[..., Normalize], str | None]] = {
    "linear": (mcol.Normalize, None),
    "log": (mcol.LogNorm, None),
    "symlog": (mcol.SymLogNorm, "linthresh"),
    "twoslope": (mcol.TwoSlopeNorm, "vcenter"),
    "power": (mcol.PowerNorm, "gamma"),
    "asinh": (mcol.AsinhNorm, "linear_width"),
}

# The other names set_cscale accepts, and the scale each one is: "norm" and
# None are what the managers pass when the user set nothing
CSCALE_ALIASES: dict[str | None, str] = {
    "lin": "linear",
    "norm": "linear",
    None: "linear",
    "2slope": "twoslope",
}

# The keywords that lay out a grid of axes: given to a drawing method without
# an axis, they create new axes, as create_axes does
LAYOUT = {
    "bottom",
    "hratio",
    "hspace",
    "left",
    "ncol",
    "nrow",
    "right",
    "top",
    "wratio",
    "wspace",
}


class ImageToolsManager(ImageMixin):
    """ImageToolsManager class.

    It provides methods to save figures, add text.
    """

    def __init__(self, state: ImageState) -> None:
        """Initialize the ImageToolsManager with the given state."""
        self.state = state
        self.CreateAxesManager = CreateAxesManager(state)

    def savefig(
        self,
        filename: str = "img.png",
        bbox: str | None = "tight",
        dpi: int = 300,
        script_relative: bool = False,
    ) -> None:
        """Create a .png image file of the figure created with the Image class.

        Parameters
        ----------
        - bbox: {'tight', None}, default 'tight'
            Crops the white borders of the Image to create a more balanced image
            file.
        - filename: str, default 'img.png'
            The name of the saved image file.
        - script_relative: bool, default False
            If True, the image is saved in the same directory as the script
            calling this method. If False, the image is saved in the current
            working directory.
        - dpi: int, default 300
            The resolution of the saved image in dots per inch (DPI).

        Returns
        -------
        - None

        Examples
        --------
        - Example #1: save an empty image

            >>> import pyPLUTO as pp
            >>> I = pp.Image()
            >>> I.savefig("namefile.png")

        """
        out_path = Path(filename)

        if script_relative and not out_path.is_absolute():
            # Find the path of the script calling this method
            caller_file = Path(inspect.stack()[2].filename).resolve()
            base_dir = caller_file.parent
            out_path = base_dir / out_path

        self.state.fig.savefig(out_path, bbox_inches=bbox, dpi=dpi)

    @track_kwargs
    def text(
        self,
        text: str,
        x: float = 0.85,
        y: float = 0.85,
        ax: Axes | int | None = None,
        c: str = "k",
        _check: bool = True,
        **kwargs: Unpack[TextKwargs],
    ) -> None:
        """Insert a text box inside the figure created with Image class.

        Parameters
        ----------
        - ax: axis object, default None
            The axis where to insert the text box. If None, the last considered
            axis will be used.
        - bbox: str | None, default None
            The bounding box for the text.
        - bottom: float, default varies
            The bottom limit of the axis / axes set. For the figure layout it
            is the space from the bottom border to the plot (default 0.1); for
            an inset zoom it is the bottom position of the inset (default 0.6 +
            height).
        - c: str, default 'k'
            The text color.
        - figsize: list[float], default varies
            Sets the figure size. The default is [6*sqrt(ncol), 5*sqrt(nrow)],
            computed from the number of rows and columns (or [8,5] for a single
            plot).
        - fontsize: float, default 17.0
            Sets the fontsize for all the axis components.
        - horalign: str, default 'left'
            The horizontal alignment. Possible values are 'left', 'center',
            'right'.
        - hratio: [float], default [1.0]
            Ratio between the rows of the plot. The default is that every plot
            row has the same height.
        - hspace: [float], default []
            The space between plot rows (in figure units). If not enough or too
            many spaces are considered, the program will remove the excess and
            fill the lacks with [0.1].
        - left: float, default varies
            The left limit of the axis / axes set. For the figure layout it is
            the space from the left border to the plot (default 0.125); for an
            inset zoom it is the left position of the inset (default 0.6).
        - ncol: int, default 1
            The number of columns of subplots.
        - nrow: int, default 1
            The number of rows of subplots.
        - proj: str, default None
            Custom projection for the plot (e.g. 3D). Recommended only if
            needed. WARNING: pyPLUTO does not support 3D plotting for now, only
            3D axes. The 3D plot feature will be available in future releases.
        - right: float, default varies
            The right limit of the axis / axes set. For the figure layout it is
            the space from the right border to the plot (default 0.9); for an
            inset zoom it is the right position of the inset (default left +
            0.15).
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
        - suptitle: str, default None
            Creates a figure title over all the subplots.
        - text (not optional): str
            The text that will appear on the text box
        - textsize: float, default fontsize
            Sets the text fontsize. The default value corresponds to the value
            of the actual fontsize in the figure.
        - tight: bool, default True
            Enables/disables tight layout options for the figure. In case of a
            highly customized plot (e.g. ratios or space between rows and
            columns) the option is set by default to False since that option
            would not be available for standard matplotlib functions.
        - top: float, default varies
            The top limit of the axis / axes set. For the figure layout it is
            the space from the top border to the plot (default 0.9); for an
            inset zoom it is the top position of the inset (default bottom +
            height).
        - veralign: str, default 'baseline'
            The vertical alignment. Possible values are 'baseline', 'bottom',
            'center', 'center_baseline', 'top'.
        - x: float, default 0.85
            The horizontal starting position of the text box, in units of figure
            size.
        - wratio: [float], default [1.0]
            Ratio between the columns of the plot. The default is that every
            plot column has the same width.
        - wspace: [float], default []
            The space between plot columns (in figure units). If not enough or
            too many spaces are considered, the program will remove the excess
            and fill the lacks with [0.1].
        - xycoords: {'fraction','points','figure'}, default 'fraction'
            The coordinate system used. 'fraction' sets the position as a
            fraction of the axis (inside the axis lie values between 0 and 1),
            'points' sets the position in units of the x/y coordinate system,
            and 'figure' sets the position as a fraction of the figure.
        - y: float, default 0.85
            The vertical starting position of the text box, in units of figure
            size.

        Returns
        -------
        - None

        Examples
        --------
        - Example #1: Insert text inside a specific axis

            >>> I.text("text", x=0.5, y=0.5, ax=ax)

        - Example #2: Insert text inside the last axis

            >>> I.text("text", x=0.5, y=0.5)

        - Example #3: Insert text inside the last axis with a specific fontsize

            >>> I.text("text", x=0.5, y=0.5, textsize=20)

        - Example #4: Insert text inside the last axis with a specific fontsize
            and a specific color

            >>> I.text("text", x=0.5, y=0.5, textsize=20, c="r")

        - Example #5: Insert text inside the last axis with a points position

            >>> I.text("text", x=0.5, y=0.5, xycoords="points")

        """
        # Find figure and number of the axis. _check=False because this is a
        # nested call: with it left out, assign_ax would restart the keyword
        # tracking, report the keywords this method consumes as unused, and
        # clear the record before text itself could check anything.
        ax, nax = self.assign_ax(ax, _check=False, **kwargs)

        # Dictionary with the possible 'xycoords' values
        coordinates = {
            "fraction": ax.transAxes,
            "points": ax.transData,
            "figure": self.state.fig.transFigure,
        }

        # Set the 'xycoords' keyword
        xycoord = kwargs.get("xycoords", "fraction")
        if xycoord not in coordinates:
            error = f"Unknown xycoords {xycoord!r}: use 'fraction', 'points' "
            error += "or 'figure'."
            raise PyPLUTOOptionError(error)

        # If the text is inside a specific axis, hide the text of the
        # create_axes function
        if xycoord != "figure":
            self.hide_text(nax, ax.texts)

        # Set the 'xycoords' value
        coord = coordinates[xycoord]

        # Set the 'veralign' and 'horalign' values
        hortx = kwargs.get("horalign", "left")
        vertx = kwargs.get("veralign", "baseline")

        # Insert the text
        ax.text(
            x,
            y,
            text,
            c=c,
            transform=coord,
            fontsize=kwargs.get("textsize", self.state.fontsize),
            horizontalalignment=hortx,
            verticalalignment=vertx,
            bbox=kwargs.get("bbox"),
            alpha=self.state.axalpha[nax],
        )

    # End of the function

    @track_kwargs
    def assign_ax(
        self,
        ax: Axes | list[Axes] | int | None,
        _check: bool = True,
        **kwargs: Unpack[CreateAxesKwargs],
    ) -> tuple[Axes, int]:
        """Set the axes of the figure where the plot/feature should go.

         If no axis is selected, the last considered axis is used, after
         creating the axes asked for if the figure has none yet or if a
         layout keyword is given. The axis found becomes the last considered
         one.

        Parameters
        ----------
        - ax (not optional): ax | int | list[ax] | None
            The selected set of axes.
        - bottom: float, default varies
            The bottom limit of the axis / axes set. For the figure layout it
            is the space from the bottom border to the plot (default 0.1); for
            an inset zoom it is the bottom position of the inset (default 0.6 +
            height).
        - figsize: list[float], default varies
            Sets the figure size. The default is [6*sqrt(ncol), 5*sqrt(nrow)],
            computed from the number of rows and columns (or [8,5] for a single
            plot).
        - fontsize: float, default 17.0
            Sets the fontsize for all the axis components.
        - hratio: [float], default [1.0]
            Ratio between the rows of the plot. The default is that every plot
            row has the same height.
        - hspace: [float], default []
            The space between plot rows (in figure units). If not enough or too
            many spaces are considered, the program will remove the excess and
            fill the lacks with [0.1].
        - left: float, default varies
            The left limit of the axis / axes set. For the figure layout it is
            the space from the left border to the plot (default 0.125); for an
            inset zoom it is the left position of the inset (default 0.6).
        - ncol: int, default 1
            The number of columns of subplots.
        - nrow: int, default 1
            The number of rows of subplots.
        - proj: str, default None
            Custom projection for the plot (e.g. 3D). Recommended only if
            needed. WARNING: pyPLUTO does not support 3D plotting for now, only
            3D axes. The 3D plot feature will be available in future releases.
        - right: float, default varies
            The right limit of the axis / axes set. For the figure layout it is
            the space from the right border to the plot (default 0.9); for an
            inset zoom it is the right position of the inset (default left +
            0.15).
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
        - suptitle: str, default None
            Creates a figure title over all the subplots.
        - tight: bool, default True
            Enables/disables tight layout options for the figure. In case of a
            highly customized plot (e.g. ratios or space between rows and
            columns) the option is set by default to False since that option
            would not be available for standard matplotlib functions.
        - top: float, default varies
            The top limit of the axis / axes set. For the figure layout it is
            the space from the top border to the plot (default 0.9); for an
            inset zoom it is the top position of the inset (default bottom +
            height).
        - wratio: [float], default [1.0]
            Ratio between the columns of the plot. The default is that every
            plot column has the same width.
        - wspace: [float], default []
            The space between plot columns (in figure units). If not enough or
            too many spaces are considered, the program will remove the excess
            and fill the lacks with [0.1].

        Returns
        -------
        - tuple[Axes, int]

        Examples
        --------
        - Example #1: Set the axes of the figure

            >>> _assign_ax(ax, **kwargs)

        - Example #2: Set the axes of the figure (no axis selected)

            >>> _assign_ax(None, **kwargs)

        - Example #3: Set the axes of the figure (axis is a list)

            >>> _assign_ax([ax], **kwargs)

        """
        # Check if the axis is None and no axis is present, or a layout is
        # given: the axes asked for are created, a grid if ncol or nrow say so
        if ax is None and (not self.state.ax or LAYOUT & kwargs.keys()):
            if self.state.ax:
                warn = "Layout keywords given to a drawing method: new axes "
                warn += "are created, as by create_axes, and the drawing goes "
                warn += "on the last."
                PPWarn.warn(warn, PyPLUTOBehaviorWarning)
            self.CreateAxesManager.create_axes(_check=False, **kwargs)

        # Check if the axis is None and select the last considered one
        if ax is None:
            ax = self.state.lastax

        # Check if the axis is a list and select the first element; an empty
        # list falls through to the check below
        elif isinstance(ax, list) and ax and isinstance(ax[0], Axes):
            ax = ax[0]

        # Check if the axis is an int, and select the corresponding axis from
        # the list of axes, counted from the end if negative
        elif isinstance(ax, int):
            nmax = len(self.state.ax)
            if not -nmax <= ax < nmax:
                text = f"The provided axis is not valid: the image has {nmax} "
                text += f"axes, so there is no axis {ax}."
                raise PyPLUTOAxisError(text)
            ax = self.state.ax[ax]

        # If none of the previous cases is satisfied assert that ax is an axis
        if not isinstance(ax, Axes):
            raise PyPLUTOAxisError("The provided axis is not valid.")

        # Get the figure associated to the axes
        fig = ax.get_figure()

        # Check if the figure is the same as the one in the class
        if fig != self.state.fig:
            text = "The provided axis does not belong to the expected figure."
            raise PyPLUTOAxisError(text)

        # Find the number of the axes and return it
        nax = self.state.ax.index(ax)

        # Record the axis as the last considered one
        self.state.lastax = ax

        # Return the axis and its index
        return ax, nax

    def hide_text(self, nax: int, txts: Sequence[Text] | None) -> None:
        """Hide the text placed when an axis is created (the axis index).

        Parameters
        ----------
        - nax (not optional): int
            The number of the selected set of axes.
        - txts (not optional): str | None
            The text of the selected set of axes.

        Returns
        -------
        - None

        Examples
        --------
        - Example #1: Hide the text of the selected set of axes

            >>> _hide_text(nax, txts)

        """
        # Check if the text has already been removed
        if self.state.ntext[nax] is None and txts is not None:
            for txt in txts:
                txt.set_visible(False)

            # Set the text as removed
            self.state.ntext[nax] = 1

        # End of the function

    def set_cscale(
        self,
        cscale: str,
        vmin: float,
        vmax: float,
        tresh: float,
    ) -> Normalize:
        """Build the norm of a color scale, from vmin to vmax.

        The norm comes from CSCALES, with tresh on the parameter of the scale
        where it has one. A name of CSCALE_ALIASES is read as its scale; any
        other name warns and gives the linear scale.

        Parameters
        ----------
        - cscale (not optional): str
            The color scale: 'linear', 'log', 'symlog', 'twoslope', 'power'
            or 'asinh', or one of their other names ('lin', 'norm', '2slope').
        - tresh (not optional): float
            The parameter of the scale, where it has one: the end of the
            linear range of symlog, the center of twoslope, the exponent of
            power and the width of the linear range of asinh.
        - vmax (not optional): float
            The top of the color scale.
        - vmin (not optional): float
            The bottom of the color scale.

        Returns
        -------
        - Normalize
            The norm of the scale.

        Examples
        --------
        - Example #1: a linear scale between 0 and 1

            >>> self.set_cscale("linear", 0.0, 1.0, 0.01)

        - Example #2: a twoslope scale between -1 and 1, centered at 0.1

            >>> self.set_cscale("twoslope", -1.0, 1.0, 0.1)

        """
        name = CSCALE_ALIASES.get(cscale, cscale)
        if name not in CSCALES:
            warn = f"Colorscale '{cscale}' not found. Defaulting to 'linear'."
            PPWarn.warn(warn, PyPLUTOOptionWarning)
            name = "linear"

        # The parameter of the norm, under its own name, when it has one
        norm, param = CSCALES[name]
        extra = {} if param is None else {param: tresh}
        return norm(vmin=vmin, vmax=vmax, **extra)

    def find_cmap(
        self,
        name: str | mcol.Colormap | None,
    ) -> mcol.Colormap | None:
        """Find a colormap by name, in matplotlib or in a colormap package.

        A name matplotlib knows costs nothing but the lookup: the packages in
        CMAP_PROVIDERS are imported only once matplotlib has said no, in the
        order they are listed, and a package that is not installed is skipped.
        A name none of them has warns and falls back to 'plasma', so a typo
        never stops a plot from being drawn.

        A trailing '_r' means the reversed colormap. The name is looked for as
        written first, so a package shipping its own reversed version is
        preferred; otherwise the base name is reversed here.

        cmasher and cmocean are not searched because importing them warns;
        importing either in the script makes its 'cmr.'/'cmo.' names resolve
        through matplotlib.

        Parameters
        ----------
        - name (not optional): str | Colormap | None
            The name of the colormap. A Colormap or None is returned as it is,
            so a caller can pass a user's keyword straight through.

        Returns
        -------
        - Colormap | None

        Examples
        --------
        - Example #1: find a colormap by name

            >>> _find_cmap("viridis")

        - Example #2: find a reversed colormap by name

            >>> _find_cmap("viridis_r")

        - Example #3: find a colormap from an installed colormap package

            >>> _find_cmap("pomodoro")

        """
        # Already a colormap, or nothing at all: nothing to look up.
        if isinstance(name, mcol.Colormap) or name is None:
            return name

        # matplotlib first, which is every ordinary name and imports nothing.
        try:
            return plt.get_cmap(name)
        except ValueError:
            pass

        base = name[:-2] if name.endswith("_r") else name

        for module, attr in CMAP_PROVIDERS.items():
            try:
                provider = importlib.import_module(module)
            except ImportError:
                continue

            # The colormaps sit either on the module or on one attribute of
            # it, which is what the dictionary value says.
            holder = getattr(provider, attr, None) if attr else provider

            # The name as written first, then the base name reversed here.
            for candidate, reverse in ((name, False), (base, base != name)):
                cmap = getattr(holder, candidate, None)

                # Only a colormap will do: every attribute answers to getattr,
                # and pastamarkers.salsa is a named tuple, so find_cmap("count")
                # would otherwise return its count method. Packages such as
                # cblind expose none and register with matplotlib on import.
                if not isinstance(cmap, mcol.Colormap):
                    try:
                        cmap = plt.get_cmap(candidate)
                    except ValueError:
                        continue

                return cmap.reversed() if reverse else cmap

        warn = (
            f"Colormap '{name}' not found in matplotlib or in "
            f"{', '.join(CMAP_PROVIDERS)}. Defaulting to 'plasma'."
        )
        PPWarn.warn(warn, PyPLUTOOptionWarning)
        return plt.get_cmap("plasma")
