"""Module to create axes in the image class."""

from __future__ import annotations

import copy
from collections.abc import Sequence
from typing import Unpack

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes

from pyPLUTO.imagekwargs import CreateAxesKwargs
from pyPLUTO.imagemixin import ImageMixin
from pyPLUTO.imagestate import ImageState
from pyPLUTO.utils.inspector import track_kwargs
from pyPLUTO.utils.pperrors import PyPLUTOAxisError
from pyPLUTO.utils.ppwarnings import (
    PPWarn,
    PyPLUTOConflictWarning,
    PyPLUTODeprecationWarning,
    PyPLUTOOptionWarning,
)


class CreateAxesManager(ImageMixin):
    """Class to manage the creation of axes in the image.

    This class provides methods to create axes in the image class. It allows
    for customization of the axes' position, spacing, projection, and other
    properties.
    """

    def __init__(self, state: ImageState) -> None:
        """Initialize the CreateAxesManager class."""
        self.state: ImageState = state

    @track_kwargs
    def create_axes(
        self,
        _check: bool = True,
        **kwargs: Unpack[CreateAxesKwargs],
    ) -> Axes | list[Axes]:
        """Creation of a set of axes using add_subplot from matplotlib.

        If additional parameters (like the figure limits or the spacing)
        are given, the plots are located using set_position.
        The spacing and the ratio between the plots can be given by hand.
        In case only few custom options are given, the code computes the rest
        (but gives a small warning); in case no custom option is given, the axes
        are located through the standard methods of matplotlib.

        If more axes are created in the figure, the list of all axes is
        returned, otherwise the single axis is returned.

        Parameters
        ----------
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
        - Axes | list[Axes]

        Examples
        --------
        - Example #1: create a simple grid of 2 columns and 2 rows on a new
          figure

            >>> import pyPLUTO as pp
            >>> I = pp.Image()
            >>> ax = I.create_axes(ncol=2, nrow=2)

        - Example #2: create a grid of 2 columns with the first one having half
          the width of the second one

            >>> import pyPLUTO as pp
            >>> I = pp.Image()
            >>> ax = I.create_axes(ncol=2, wratio=[0.5, 1])

        - Example #3: create a grid of 2 rows with a lot of blank space between
          them

            >>> import pyPLUTO as pp
            >>> I = pp.Image()
            >>> ax = I.create_axes(nrow=2, hspace=[0.5])

        - Example #4: create a 2x2 grid with a fifth image on the right side

            >>> import pyPLUTO as pp
            >>> I = pp.Image()
            >>> ax = I.create_axes(ncol=2, nrow=2, right=0.7)
            >>> ax = I.create_axes(left=0.75)

        """
        # Change fontsize if requested, in matplotlib and in the state, which
        # the legend, the text box and the labels read theirs from
        if "fontsize" in kwargs:
            plt.rcParams.update({"font.size": kwargs["fontsize"]})
            self.state.fontsize = kwargs["fontsize"]

        nrow = kwargs.get("nrow", 1)
        ncol = kwargs.get("ncol", 1)

        # The keywords of a layout placed by hand
        layout = {
            "left",
            "right",
            "top",
            "bottom",
            "hspace",
            "wspace",
            "hratio",
            "wratio",
        }
        custom_plot = bool(layout & kwargs.keys())

        # A layout placed by hand cannot also be a tight one: the layout wins
        if custom_plot:
            if kwargs.get("tight") is True:
                warn = "A custom layout cannot be tight: tight is set to False."
                PPWarn.warn(warn, PyPLUTOConflictWarning)
            hspace, hratio = self.check_rowcol(
                kwargs.get("hratio", [1.0]),
                kwargs.get("hspace", []),
                nrow,
                "rows",
            )
            wspace, wratio = self.check_rowcol(
                kwargs.get("wratio", [1.0]),
                kwargs.get("wspace", []),
                ncol,
                "cols",
            )
            # Columns run from left to right, rows from top to bottom
            wplot = self.spans(
                kwargs.get("left", 0.125),
                kwargs.get("right", 0.9),
                wspace,
                wratio,
            )
            hplot = self.spans(
                kwargs.get("top", 0.9),
                kwargs.get("bottom", 0.1),
                hspace,
                hratio,
            )
            kwargs["tight"] = False
        else:
            wplot, hplot = None, None

        # A size given is marked as chosen, so later calls keep it rather
        # than computing one from their rows and columns
        if figsize := kwargs.get("figsize"):
            self.state.fig.set_size_inches(figsize[0], figsize[1])
            self.state.figsize = figsize
            self.state.set_size = True
        elif not (custom_plot or self.state.set_size):
            size = [float(6 * np.sqrt(ncol)), float(5 * np.sqrt(nrow))]
            self.state.fig.set_size_inches(size[0], size[1])
            self.state.figsize = size

        # Set the projection if requested
        proj = kwargs.get("proj")

        new: list[Axes] = []
        for i in range(ncol * nrow):
            self.add_ax(
                axis := self.state.fig.add_subplot(
                    nrow + self.state.nrow0,
                    ncol + self.state.ncol0,
                    i + 1,
                    projection=proj,
                ),
                len(self.state.ax),
            )
            self.state.ax.append(axis)
            new.append(axis)

            # Compute row and column
            row = int(i / ncol)
            col = int(i % ncol)

            # Set position if custom axes
            if wplot is not None and hplot is not None:
                self.state.ax[-1].set_position(
                    pos=(
                        wplot[col][0],
                        hplot[row][0],
                        wplot[col][1],
                        hplot[row][1],
                    ),
                )

        # The last axis created is the last considered one
        self.state.lastax = new[-1]

        # The axes share once they all exist, so an index, a row or a column
        # can point at any of them, made in this call or before it
        self.warn_old_share(kwargs)
        sharex = kwargs.get("sharex", kwargs.get("sharexaxes"))
        sharey = kwargs.get("sharey", kwargs.get("shareyaxes"))
        for i, axis in enumerate(new):
            for share, join in ((sharex, axis.sharex), (sharey, axis.sharey)):
                target = self.find_share_target(i, share, (new, ncol))
                if target is not None and target is not axis:
                    join(target)

        # Updates rows and columns
        self.state.nrow0 = self.state.nrow0 + nrow
        self.state.ncol0 = self.state.ncol0 + ncol

        # Set figure title if requested
        if (suptitle := kwargs.get("suptitle")) is not None:
            self.state.fig.suptitle(suptitle)

        # Tight layout (depending on the subplot creation)
        self.state.tight = kwargs.get("tight", self.state.tight)
        self.state.fig.set_layout_engine(
            None if not self.state.tight else "tight",
        )

        ret_ax = self.state.ax[0] if len(self.state.ax) == 1 else self.state.ax

        # if not isinstance(ret_ax, list | Axes):
        #    raise TypeError("The returned axis is neither a list nor an Axes.")

        return ret_ax

    def spans(
        self,
        start: float,
        end: float,
        spaces: list[float],
        ratios: list[float],
    ) -> list[list[float]]:
        """Divide the stretch from start to end among the rows or columns.

        The stretch, less the spaces between them, is split by the ratios.
        Columns go from left to right and rows from top to bottom, so each
        one is given by its lower side and its size, in either direction:
        [left, width] for a column, [bottom, height] for a row.

        Parameters
        ----------
        - end (not optional): float
            Where the last row or column ends: right, or bottom.
        - ratios (not optional): list[float]
            The ratio of each row or column, one more than the spaces.
        - spaces (not optional): list[float]
            The space between two rows or columns.
        - start (not optional): float
            Where the first row or column starts: left, or top.

        Returns
        -------
        - list[list[float]]
            The [lower side, size] of every row or column, in order.

        Examples
        --------
        - Example #1: two columns between 0.1 and 0.9, the first twice as wide

            >>> self.spans(0.1, 0.9, [0.2], [2.0, 1.0])
            [[0.1, 0.4], [0.7, 0.2]]

        - Example #2: two equal rows between 0.9 and 0.1, from the top

            >>> self.spans(0.9, 0.1, [0.2], [1.0, 1.0])
            [[0.6, 0.3], [0.1, 0.3]]

        """
        step = 1.0 if end > start else -1.0
        free = abs(end - start) - sum(spaces)
        total = sum(ratios)
        sides = []
        position = start
        for ratio, space in zip(ratios, [*spaces, 0.0], strict=True):
            size = free * ratio / total
            sides.append([position if step > 0 else position - size, size])
            position += step * (size + space)
        return sides

    def check_rowcol(
        self,
        ratio: Sequence[float] | float,
        space: Sequence[float] | float,
        length: int,
        func: str,
    ) -> tuple[list[float], list[float]]:
        """Check the ratios and spaces of the rows or of the columns.

        A sequence is a value per row or column, a number is one ratio, or
        the same space between every row or column. What is missing is
        filled with a ratio of 1.0 and a space of 0.1; what is left over is
        dropped, with a warning.

        Parameters
        ----------
        - func (not optional): str
            Which of the two is checked: 'rows' or 'cols'.
        - length (not optional): int
            The number of rows or columns.
        - ratio (not optional): Sequence[float] | float
            The ratios of the rows or columns.
        - space (not optional): Sequence[float] | float
            The spaces between the rows or columns.

        Returns
        -------
        - tuple[list[float], list[float]]
            The length - 1 spaces and the length ratios.

        Examples
        --------
        - Example #1: three rows, given in full

            >>> self.check_rowcol([1, 2, 3], [0.1, 0.2], 3, "rows")

        - Example #2: three rows, the same space between them

            >>> self.check_rowcol([], 0.1, 3, "rows")

        - Example #3: two columns, the first twice as wide

            >>> self.check_rowcol(2.0, (), 2, "cols")

        """
        rat = {"rows": "hratio", "cols": "wratio"}
        spc = {"rows": "hspace", "cols": "wspace"}

        # A number is one ratio, or the same space between every row or column
        ratios = list(ratio) if isinstance(ratio, Sequence) else [float(ratio)]
        spaces = (
            list(space)
            if isinstance(space, Sequence)
            else [float(space)] * (length - 1)
        )

        # Fill the lists with the default values
        ratios += [1.0] * (length - len(ratios))
        spaces += [0.1] * (length - len(spaces) - 1)

        # Check if the lists have the correct length
        if len(ratios) != length:
            warn = f"WARNING! {rat[func]} has wrong length!"
            PPWarn.warn(warn, PyPLUTOOptionWarning)
        if len(spaces) + 1 != length:
            warn = f"WARNING! {spc[func]} has wrong length!"
            PPWarn.warn(warn, PyPLUTOOptionWarning)

        return spaces[: length - 1], ratios[:length]

    def add_ax(self, ax: Axes, i: int) -> None:
        """Add the axhes properties to the class info variables.

        The corresponding axis is appended to the list of axes.

        Parameters
        ----------
        - ax (not optional): ax
            The axis to be added.
        - i (not optional): int
            The index of the axis in the list.

        Returns
        -------
        - None

        Examples
        --------
        - Example #1: Add the axis to the class info variables

            >>> _add_ax(ax, i)

        """
        ax_pars = {
            #      "ax": ax,
            "axalpha": None,
            "legpos": None,
            "legpar": [self.state.fontsize, 1, 2, 0.8, 0.8],
            "minorticks": {"x": "on", "y": "on"},
            "nline": 0,
            "ntext": None,
            "setax": 0,
            "setay": 0,
            "shade": "auto",
            "ticks": {"x": (True, True), "y": (True, True)},
            "tickspar": 0,
            "xscale": "linear",
            "yscale": "linear",
            "vlims": [],
        }

        # Append the axis to the list of axes
        for attr, default in ax_pars.items():
            getattr(self.state, attr).append(copy.copy(default))

        # Position the axis index in the middle of the axis
        ax.annotate(str(i), (0.47, 0.47), xycoords="axes fraction")

    def find_share_target(
        self,
        i: int,
        share: bool | int | str | Axes | None,
        grid: tuple[list[Axes], int] | None = None,
    ) -> Axes | None:
        """Find the axis an axis shares its x- or y-axis with.

        The same values serve create_axes and set_axis, and grid tells which
        of the two is asking. create_axes passes the axes it made and their
        number of columns: they are laid out row by row, so the i-th of them
        sits in row i // ncol and column i % ncol, and True or 'all' share
        with the first of them, 'row' and 'col' with the first of the same
        row or column, as in matplotlib's subplots. set_axis passes no grid,
        since an axis that exists may come from any create_axes call: i is
        then its index in the image, True or 'all' share with the first axis
        of the image, and 'row' and 'col' are refused. An index points at any
        axis of the image and an Axes is itself the target. False and None
        share nothing, and are tested first: False is an int, and would be
        read as the index 0.

        Parameters
        ----------
        - grid: tuple[list[Axes], int] | None, default None
            The axes a create_axes call made, in order, and their number of
            columns; None for an axis that already exists.
        - i (not optional): int
            The position of the axis among the new ones, or its index in
            the image without a grid.
        - share (not optional): bool | int | str | Axes | None
            The sharing asked for, sharex or sharey.

        Returns
        -------
        - Axes | None
            The axis to share with, or None to share nothing.

        Examples
        --------
        - Example #1: the third axis of a two-column grid, sharing by column

            >>> self.find_share_target(2, "col", (new, 2))  # new[0]

        - Example #2: an existing axis, sharing with the first of the image

            >>> self.find_share_target(3, True)  # self.state.ax[0]

        """
        if share is None or share is False:
            return None
        if share is True or share == "all":
            return self.state.ax[0] if grid is None else grid[0][0]
        if share in ("row", "col"):
            if grid is None:
                text = f"Sharing by {share!r} needs the axes created "
                text += "together: give it to create_axes, or share with "
                text += "an axis index or an Axes."
                raise PyPLUTOAxisError(text)
            new, ncol = grid
            return new[i // ncol * ncol] if share == "row" else new[i % ncol]
        if isinstance(share, str):
            text = f"Unknown sharing {share!r}: use True, 'row', 'col', "
            text += "an axis index or an Axes."
            raise PyPLUTOAxisError(text)
        if isinstance(share, int):
            return self.state.ax[share]
        return share

    def warn_old_share(self, kwargs: CreateAxesKwargs) -> None:
        """Warn about the old names of sharex and sharey.

        sharexaxes and shareyaxes are what create_axes called them before
        the two keywords were one everywhere; they still work, read by the
        callers after the new names, so the new name wins when both are
        given.

        Parameters
        ----------
        - kwargs (not optional): CreateAxesKwargs
            The keywords of the call.

        Returns
        -------
        - None

        Examples
        --------
        - Example #1: a call that still uses the old name

            >>> self.warn_old_share({"sharexaxes": True})

        """
        for old, new in (("sharexaxes", "sharex"), ("shareyaxes", "sharey")):
            if old in kwargs:
                warn = f"'{old}' argument is deprecated. Use '{new}' instead."
                PPWarn.warn(warn, PyPLUTODeprecationWarning)
