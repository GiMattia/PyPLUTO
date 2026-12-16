"""Module providing image tools for saving figures and adding text."""

from __future__ import annotations

import inspect
from collections.abc import Sequence
from pathlib import Path
from typing import Unpack

from matplotlib.axes import Axes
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
    PyPLUTOConflictWarning,
    PyPLUTODeprecationWarning,
)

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
    """Image tools: saving, writing text, and the axis a drawing goes on."""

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
            working directory. If the script cannot be found, the image is
            saved in the working directory, with a warning.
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
            # The calling script is the first frame outside the package
            package = Path(__file__).parents[1]
            frame = inspect.currentframe()
            while frame is not None and Path(
                frame.f_code.co_filename
            ).is_relative_to(package):
                frame = frame.f_back
            if frame is None:
                warn = (
                    "script_relative: the calling script was not found, so "
                    "the image is saved in the working directory."
                )
                PPWarn.warn(warn, PyPLUTOBehaviorWarning)
            else:
                caller = Path(frame.f_code.co_filename).resolve()
                out_path = caller.parent / out_path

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
            axis will be used. Ignored, with a warning, when xycoords is
            'figure'.
        - bbox: dict | None, default None
            The properties of the box drawn around the text, as matplotlib's
            bbox (e.g. {'boxstyle': 'round', 'facecolor': 'w'}). None draws
            no box.
        - bottom: float, default varies
            The bottom limit of the axis / axes set. For the figure layout it
            is the space from the bottom border to the plot (default 0.1).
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
            the space from the left border to the plot (default 0.125).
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
            the space from the right border to the plot (default 0.9).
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
            the space from the top border to the plot (default 0.9).
        - veralign: str, default 'baseline'
            The vertical alignment. Possible values are 'baseline', 'bottom',
            'center', 'center_baseline', 'top'.
        - x: float, default 0.85
            The horizontal starting position of the text box, in the units
            xycoords sets (by default a fraction of the axis).
        - wratio: [float], default [1.0]
            Ratio between the columns of the plot. The default is that every
            plot column has the same width.
        - wspace: [float], default []
            The space between plot columns (in figure units). If not enough or
            too many spaces are considered, the program will remove the excess
            and fill the lacks with [0.1].
        - xycoords: {'fraction','data','figure'}, default 'fraction'
            The coordinate system used. 'fraction' sets the position as a
            fraction of the axis (inside the axis lie values between 0 and 1),
            'data' sets the position in units of the x/y coordinate system,
            and 'figure' sets the position as a fraction of the figure, with
            the text on the figure and no axis involved. 'points' is
            deprecated, use 'data'.
        - y: float, default 0.85
            The vertical starting position of the text box, in the units
            xycoords sets (by default a fraction of the axis).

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

        - Example #5: Insert text inside the last axis with a data position

            >>> I.text("text", x=0.5, y=0.5, xycoords="data")

        """
        # Set the 'xycoords' keyword
        xycoord = kwargs.get("xycoords", "fraction")
        if xycoord not in {"fraction", "data", "points", "figure"}:
            error = (
                f"Unknown xycoords {xycoord!r}: use 'fraction', 'data' or "
                "'figure'."
            )
            raise PyPLUTOOptionError(error)
        if xycoord == "points":
            warn = (
                "xycoords='points' is deprecated. Use xycoords='data' instead."
            )
            PPWarn.warn(warn, PyPLUTODeprecationWarning)
            xycoord = "data"

        # A text in figure coordinates goes on the figure, with no axis
        if xycoord == "figure":
            if ax is not None:
                warn = (
                    "ax is ignored with xycoords='figure': the text goes on "
                    "the figure."
                )
                PPWarn.warn(warn, PyPLUTOConflictWarning)
            target, transform, alpha = (
                self.state.fig,
                self.state.fig.transFigure,
                None,
            )
        else:
            # Find figure and number of the axis. _check=False because this is a
            # nested call: with it left out, assign_ax would restart the
            # keyword tracking, report the keywords this method consumes as
            # unused, and clear the record before text itself could check
            # anything.
            ax, nax = self.assign_ax(ax, _check=False, **kwargs)

            # Dictionary with the possible 'xycoords' values
            coordinates = {
                "fraction": ax.transAxes,
                "data": ax.transData,
            }

            # If the text is inside a specific axis, hide the text of the
            # create_axes function
            self.hide_text(nax, ax.texts)
            target, transform, alpha = (
                ax,
                coordinates[xycoord],
                self.state.axalpha[nax],
            )

        # Insert the text
        target.text(
            x,
            y,
            text,
            c=c,
            transform=transform,
            fontsize=kwargs.get("textsize", self.state.fontsize),
            horizontalalignment=kwargs.get("horalign", "left"),
            verticalalignment=kwargs.get("veralign", "baseline"),
            bbox=kwargs.get("bbox"),
            alpha=alpha,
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
            is the space from the bottom border to the plot (default 0.1).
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
            the space from the left border to the plot (default 0.125).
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
            the space from the right border to the plot (default 0.9).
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
            the space from the top border to the plot (default 0.9).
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

            >>> self.assign_ax(ax, **kwargs)

        - Example #2: Set the axes of the figure (no axis selected)

            >>> self.assign_ax(None, **kwargs)

        - Example #3: Set the axes of the figure (axis is a list)

            >>> self.assign_ax([ax], **kwargs)

        """
        # Check if the axis is None and no axis is present, or a layout is
        # given: the axes asked for are created, a grid if ncol or nrow say so
        if ax is None and (not self.state.ax or LAYOUT & kwargs.keys()):
            if self.state.ax:
                warn = (
                    f"Layout keywords {sorted(LAYOUT & kwargs.keys())} given "
                    "without ax: new axes are created, as by create_axes, and "
                    "the drawing goes on the last."
                )
                PPWarn.warn(warn, PyPLUTOBehaviorWarning)
            self.CreateAxesManager.create_axes(_check=False, **kwargs)

        # Check if the axis is None and select the last considered one
        if ax is None:
            ax = self.state.lastax

        # Check if the axis is a list and select the first element; an empty
        # list falls through to the check below
        elif isinstance(ax, list) and ax and isinstance(ax[0], Axes):
            warn = "ax is a list: the drawing goes on its first axis."
            PPWarn.warn(warn, PyPLUTOBehaviorWarning)
            ax = ax[0]

        # Check if the axis is an int, and select the corresponding axis from
        # the list of axes, counted from the end if negative
        elif isinstance(ax, int):
            nmax = len(self.state.ax)
            if not -nmax <= ax < nmax:
                text = (
                    f"The provided axis is not valid: the image has {nmax} "
                    f"axes, so there is no axis {ax}."
                )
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

        # An axis of the figure the image did not make (a colorbar's) is refused
        if ax not in self.state.ax:
            text = "The provided axis is not an axis of the image."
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
        - txts (not optional): Sequence[Text] | None
            The text of the selected set of axes.

        Returns
        -------
        - None

        Examples
        --------
        - Example #1: Hide the text of the selected set of axes

            >>> self.hide_text(nax, txts)

        """
        # Check if the text has already been removed
        if self.state.ntext[nax] is None and txts is not None:
            for txt in txts:
                txt.set_visible(False)

            # Set the text as removed
            self.state.ntext[nax] = 1

        # End of the function
