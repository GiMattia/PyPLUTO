"""Image class. It plots the data.

The plotting facade, and the largest in the package: it builds the state,
builds sixteen managers on it, and hands every public call to one of them.
`pyPLUTO/template.py` describes the pattern.

Reading this file is therefore mostly reading the __init__ docstring, which is
the user-facing documentation of every keyword, and the three pieces that are
not delegation: the constructor, the two attribute hooks, and the `__str__`
that describes the class to a user at the prompt.

One method is not a facade at all. `oplotbox` calls the AMR module function
directly rather than a manager, which is why the tests list it separately.
"""

from __future__ import annotations

from typing import Any, NoReturn, Unpack

import numpy as np
from matplotlib.axes import Axes
from matplotlib.collections import LineCollection, PathCollection, QuadMesh
from matplotlib.colorbar import Colorbar
from matplotlib.contour import QuadContourSet
from matplotlib.lines import Line2D
from numpy.typing import ArrayLike

from pyPLUTO.amr import oplotbox
from pyPLUTO.imagefuncs.colorbar import ColorbarManager
from pyPLUTO.imagefuncs.colortools import ColorToolsManager
from pyPLUTO.imagefuncs.contour import ContourManager
from pyPLUTO.imagefuncs.create_axes import CreateAxesManager
from pyPLUTO.imagefuncs.display import DisplayManager
from pyPLUTO.imagefuncs.figure import FigureManager
from pyPLUTO.imagefuncs.gridplot import GridPlotManager
from pyPLUTO.imagefuncs.imagetools import ImageToolsManager
from pyPLUTO.imagefuncs.interactive import InteractiveManager
from pyPLUTO.imagefuncs.legend import LegendManager
from pyPLUTO.imagefuncs.plot import PlotManager
from pyPLUTO.imagefuncs.range import RangeManager
from pyPLUTO.imagefuncs.scatter import ScatterManager
from pyPLUTO.imagefuncs.set_axis import AxisManager
from pyPLUTO.imagefuncs.streamplot import StreamplotManager
from pyPLUTO.imagefuncs.ticks import TicksManager
from pyPLUTO.imagefuncs.volengine import MPLVolumeRenderer
from pyPLUTO.imagefuncs.volume import VolumeManager
from pyPLUTO.imagefuncs.zoom import ZoomManager
from pyPLUTO.imagekwargs import (
    ColorbarKwargs,
    ContourKwargs,
    CreateAxesKwargs,
    DisplayKwargs,
    FigureKwargs,
    LegendKwargs,
    PlotKwargs,
    ScatterKwargs,
    SetAxisKwargs,
    ShowGridKwargs,
    StreamplotKwargs,
    TextKwargs,
    VolumeKwargs,
    ZoomKwargs,
)
from pyPLUTO.imagemixin import ImageMixin
from pyPLUTO.imagestate import ImageState
from pyPLUTO.load import Load
from pyPLUTO.utils.inspector import track_kwargs
from pyPLUTO.utils.pperrors import PyPLUTOAttributeError, PyPLUTOCopyError
from pyPLUTO.utils.pplogging import PPLog
from pyPLUTO.utils.resolver import AttrResolver
from pyPLUTO.utils.settings import TextValue, check_text


class Image(ImageMixin):
    """Description of the Image class.

    The Image class is a facade for the different managers that handle the
    various aspects of plotting, such as creating axes, displaying data, adding
    legends, text, fieldlines, colorbars, and more. It provides a unified
    interface for creating and managing plots in a figure. The attributes are
    handled through the `ImageState` class, which is a dataclass that stores the
    state of the image, such as the figure, axes, and other properties. The
    `Image` class uses a mediator pattern to manage the interactions between the
    different managers and the state.

    """

    @track_kwargs
    def __init__(
        self,
        text: TextValue = None,
        _check: bool = True,
        **kwargs: Unpack[FigureKwargs],
    ) -> None:
        """Initialize the Image class.

        It creates a new figure and sets the LaTeX conditions, as well as the
        matplotlib style. Every Image is associated to a figure object and only
        one in order to avoid confusion between images and figures. If you want
        to create multiple figures, you have to create multiple Image objects.

        Parameters
        ----------
        - close: bool, default True
            Deprecated, use 'replace'. It warns and is read as 'replace'.
        - fig: Figure | None, default None
            The figure instance. If not None, the figure is used (only
            if we need to associate an Image to an existing figure).
        - figsize: list[float], default varies
            Sets the figure size. The default is [6*sqrt(ncol), 5*sqrt(nrow)],
            computed from the number of rows and columns (or [8,5] for a single
            plot).
        - fontsize: float, default 17.0
            Sets the fontsize for all the axis components.
        - fontweight: str, default 'normal'
            The font weight for all the axis components.
        - LaTeX: bool | str, default True
            The LaTeX option. If True is selected, the default LaTeX font
            is used. If 'pgf' is selected, the pgf backend is used to save pdf
            figures with minimal file size. If XeLaTeX is not installed and the
            'pgf' option is selected, the LaTeX option True is used as backup
            strategy.
        - numcolors: int, default 10
            The number of colors in the colorscheme. The default number is 10,
            but the full list contains 24 colors (+ black or white).
        - nwin: int, default 1
            The window number.
        - replace: bool, default varies
            If True, the figure in that window is closed and a new one takes
            its place. If False, that figure is inherited, keeping whatever
            was drawn on it. The default is to replace, unless a figure is
            given with 'fig', which is then the one used.
        - style: str, default 'default'
            The style of the figure. Possible values are: 'seaborn', 'ggplot',
            'fivethirtyeight', 'bmh', 'grayscale', 'dark_background', 'classic',
            etc.
        - suptitle: str, default None
            Creates a figure title over all the subplots.
        - suptitlesize: str | int, default 'large'
            The figure title size.
        - tight: bool, default True
            Enables/disables tight layout options for the figure. In case of a
            highly customized plot (e.g. ratios or space between rows and
            columns) the option is set by default to False since that option
            would not be available for standard matplotlib functions.
        - text: bool | "default" | "verbose" | None, default None
            What this object prints. None follows the package (pp.configure);
            False shows only the warnings, "default" the ordinary
            information, True or "verbose" also the debug details.
        - withblack: bool, default False
            If True, the black color is used as first color.
        - withwhite: bool, default False
            If True, the white color is used as first color.

        Returns
        -------
        - None

        Examples
        --------
        - Example #1: create an empty image

            >>> import pyPLUTO as pp
            >>> I = pp.Image()

        - Example #2: create an image with the pgf backend

            >>> import pyPLUTO as pp
            >>> I = pp.Image(LaTeX="pgf")

        - Example #3: create an image with the LaTeX option True

            >>> import pyPLUTO as pp
            >>> I = pp.Image(LaTeX=True)

        - Example #4: create an image with fixed size

            >>> import pyPLUTO as pp
            >>> I = pp.Image(figsize=[5, 5])

        - Example #5: create an image with a title

            >>> import pyPLUTO as pp
            >>> I = pp.Image(suptitle="Title")

        """
        # The state comes first and everything else is built on it. Note it is
        # assigned through the name "state", which __setattr__ below treats as
        # the one exception to its forwarding: without that, this line would
        # try to store the state inside a state that does not exist yet.
        self.state = ImageState()
        self.state.classlog = check_text(text)

        # Built apart from the others, and first, because it is the one that
        # creates the figure: it reads the keywords given here, while the rest
        # only need the state it leaves behind.
        self.FigureManager = FigureManager(self.state, **kwargs)

        # Initialize managers. Each is given the same state object, which is
        # how a figure drawn by one is seen by all the others.
        self.AxisManager = AxisManager(self.state)
        self.ColorbarManager = ColorbarManager(self.state)
        self.ColorToolsManager = ColorToolsManager(self.state)
        self.ContourManager = ContourManager(self.state)
        self.CreateAxesManager = CreateAxesManager(self.state)
        self.DisplayManager = DisplayManager(self.state)
        self.ImageToolsManager = ImageToolsManager(self.state)
        self.InteractiveManager = InteractiveManager(self.state)
        self.LegendManager = LegendManager(self.state)
        self.PlotManager = PlotManager(self.state)
        self.RangeManager = RangeManager(self.state)
        self.ScatterManager = ScatterManager(self.state)
        self.StreamplotManager = StreamplotManager(self.state)
        self.TicksManager = TicksManager(self.state)
        self.VolumeManager = VolumeManager(self.state)
        self.GridPlotManager = GridPlotManager(self.state)
        self.ZoomManager = ZoomManager(self.state)

        PPLog.info("Image class created at nwin %s", self.nwin)

    def __repr__(self) -> str:
        """Return the repr of the Image class."""
        return f"Image(nwin={self.nwin!r}, figsize={self.figsize!r})"

    def __str__(self) -> str:
        """Print the Image class.

        What a user sees from `print(I)`: the methods and attributes they may
        use, each with a line of description. It is written by hand, so it can
        go stale silently -- it once advertised `tg` for `tight` and a
        `fontweight` that was never stored, and omitted three real methods.
        The tests in test_image.py check both directions against the class.
        """
        return r"""
        Image class.
        It plots the data.

        Image properties:
        - Figure size        (figsize)
        - Window number      (nwin)
        - Number of subplots (nrow0 x ncol0)
        - Global fontsize    (fontsize)

        Public methods available:

        - animate
            Animates an interactive plot, optionally saving it as a GIF.
        - create_axes
            Adds a set of [nrow,ncol] subplots to the figure.
        - colorbar
            Places a colorbar in a subplot or next to a subplot.
        - contour
            Plots a contour plot in a subplot.
        - display
            Plots a 2D quantity in a subplot.
        - interactive
            Creates an interactive plot with a slider to change the data.
        - legend
            Places one legend in a subplot.
        - set_axis
            Changes the parameter of a specific subplot.
        - showgrid
            Draws the grid lines of a mesh in a subplot.
        - plot
            Plots one line in a subplot.
        - savefig
            Saves the figure in a file.
        - scatter
            Plots a scatter plot in a subplot.
        - streamplot
            Plots a stream plot in a subplot.
        - text
            Places the text in the figure or in a subplot.
        - volume
            Renders a 3D quantity as a volume in a subplot.
        - zoom
            Creates an inset zoom region of a subplot.

        Public attributes available:

        - ax:
            The list of relevant axes in the figure.
        - fig
            The figure associated to the image.
        - fontsize
            The fontsize in the figure.
        - fontweight
            The fontweight in the figure.
        - nwin
            The window number.
        - tight
            The tight layout of the figure.

        Please do not use 'private' methods and attributes if not absolutely
        necessary.
        """

    def __getattr__(self, name: str) -> object:
        """Get the attribute of the Image class.

        Called only for names Python could not find the usual way, so the
        fields with a property on ImageMixin never reach here.

        It goes through AttrResolver for symmetry with Load and LoadPart,
        although an Image holds no memory-mapped data of its own: the
        resolver passes anything that is not lazy straight back.

        `state` itself and the special names are refused at once: before
        __init__ has run, as on an object copy or pickle builds, there is no
        state to read them from, and reading it would call __getattr__ again,
        forever.
        """
        if name == "state" or name.startswith("__"):
            raise PyPLUTOAttributeError(name)
        val = getattr(self.state, name)
        return AttrResolver.resolve(self.state, name, val)

    def __setattr__(self, name: str, value: object) -> None:
        """Set the attribute of the Image class.

        Every assignment is forwarded to the state, so what a user sets on
        the Image is stored in the one place the sixteen managers read from.

        Two exceptions, both in the first line: the state itself, which has to
        live on the Image, and anything assigned before the state exists,
        which is what makes the first line of __init__ possible.
        """
        if name == "state" or not hasattr(self, "state"):
            return super().__setattr__(name, value)
        return setattr(self.state, name, value)

    def __getstate__(self) -> NoReturn:
        """Refuse to be copied or pickled, with a way out.

        copy, deepcopy and pickle all ask for the state through this method.
        A copy sharing the state would draw on the same figure, and a
        matplotlib figure does not copy cleanly, with its canvas and its
        place in pyplot; so none is made.
        """
        raise PyPLUTOCopyError(
            "An Image cannot be copied or pickled: build a new Image instead."
        )

    def animate(
        self,
        gifname: str | None = None,
        frames: int | None = None,
        interval: int = 500,
        updateslider: bool = True,
        script_relative: bool = False,
    ) -> None:
        """Animate method."""
        return self.InteractiveManager.animate(
            gifname=gifname,
            frames=frames,
            interval=interval,
            updateslider=updateslider,
            script_relative=script_relative,
        )

    animate.__doc__ = InteractiveManager.animate.__doc__

    def colorbar(
        self,
        pcm: QuadMesh
        | PathCollection
        | LineCollection
        | QuadContourSet
        | None = None,
        axs: Axes | int | None = None,
        cax: Axes | int | None = None,
        _check: bool = True,
        **kwargs: Unpack[ColorbarKwargs],
    ) -> Colorbar:
        """Colorbar method."""
        return self.ColorbarManager.colorbar(
            pcm=pcm,
            axs=axs,
            cax=cax,
            _check=_check,
            **kwargs,
        )

    colorbar.__doc__ = ColorbarManager.colorbar.__doc__

    def contour(
        self,
        var: ArrayLike,
        ax: Axes | list[Axes] | int | None = None,
        _check: bool = True,
        **kwargs: Unpack[ContourKwargs],
    ) -> QuadContourSet:
        """Contour method."""
        return self.ContourManager.contour(var, ax, _check=_check, **kwargs)

    contour.__doc__ = ContourManager.contour.__doc__

    def create_axes(
        self,
        _check: bool = True,
        **kwargs: Unpack[CreateAxesKwargs],
    ) -> Axes | list[Axes]:
        """Creation of a set of axes using add_subplot from matplotlib."""
        return self.CreateAxesManager.create_axes(_check=_check, **kwargs)

    create_axes.__doc__ = CreateAxesManager.create_axes.__doc__

    def display(
        self,
        var: ArrayLike,
        ax: Axes | list[Axes] | int | None = None,
        _check: bool = True,
        **kwargs: Unpack[DisplayKwargs],
    ) -> QuadMesh:
        """Display method."""
        return self.DisplayManager.display(var, ax=ax, _check=_check, **kwargs)

    display.__doc__ = DisplayManager.display.__doc__

    def interactive(
        self,
        varx: dict[int, np.ndarray] | np.ndarray,
        vary: dict[int, np.ndarray] | None = None,
        limfix: bool = True,
        labslider: list[str | float] | None = None,
        ax: Axes | list[Axes] | int | None = None,
        _check: bool = True,
        **kwargs: Unpack[DisplayKwargs],
    ) -> None:
        """Interactive method."""
        return self.InteractiveManager.interactive(
            varx=varx,
            vary=vary,
            limfix=limfix,
            labslider=labslider,
            ax=ax,
            _check=_check,
            **kwargs,
        )

    interactive.__doc__ = InteractiveManager.interactive.__doc__

    def legend(
        self,
        ax: Axes | int | None = None,
        fromplot: bool = False,
        _check: bool = True,
        **kwargs: Unpack[LegendKwargs],
    ) -> None:
        """Legend method."""
        return self.LegendManager.legend(
            ax=ax,
            fromplot=fromplot,
            _check=_check,
            **kwargs,
        )

    legend.__doc__ = LegendManager.legend.__doc__

    def plot(
        self,
        x: ArrayLike,
        y: ArrayLike | None = None,
        ax: Axes | list[Axes] | int | None = None,
        _check: bool = True,
        **kwargs: Unpack[PlotKwargs],
    ) -> list[Line2D]:
        """Plot method."""
        return self.PlotManager.plot(x, y, ax, _check=_check, **kwargs)

    plot.__doc__ = PlotManager.plot.__doc__

    def savefig(
        self,
        filename: str = "img.png",
        bbox: str | None = "tight",
        dpi: int = 300,
        script_relative: bool = False,
    ) -> None:
        """Savefig method."""
        return self.ImageToolsManager.savefig(
            filename=filename,
            bbox=bbox,
            dpi=dpi,
            script_relative=script_relative,
        )

    savefig.__doc__ = ImageToolsManager.savefig.__doc__

    def scatter(
        self,
        x: np.ndarray | list[float],
        y: np.ndarray | list[float],
        ax: Axes | list[Axes] | int | None = None,
        _check: bool = True,
        **kwargs: Unpack[ScatterKwargs],
    ) -> PathCollection:
        """Scatter method."""
        return self.ScatterManager.scatter(x, y, ax, _check=_check, **kwargs)

    scatter.__doc__ = ScatterManager.scatter.__doc__

    def set_axis(
        self,
        ax: Axes | list[Axes] | int | None = None,
        _check: bool = True,
        **kwargs: Unpack[SetAxisKwargs],
    ) -> None:
        """Set axis method."""
        return self.AxisManager.set_axis(ax=ax, _check=_check, **kwargs)

    set_axis.__doc__ = AxisManager.set_axis.__doc__

    def showgrid(
        self,
        x1: ArrayLike | None = None,
        x2: ArrayLike | None = None,
        data: Load | None = None,
        ax: Axes | list[Axes] | int | None = None,
        _check: bool = True,
        **kwargs: Unpack[ShowGridKwargs],
    ) -> tuple[LineCollection, LineCollection]:
        """Showgrid method."""
        return self.GridPlotManager.showgrid(
            x1=x1, x2=x2, data=data, ax=ax, _check=_check, **kwargs
        )

    showgrid.__doc__ = GridPlotManager.showgrid.__doc__

    def streamplot(
        self,
        var1: ArrayLike,
        var2: ArrayLike,
        ax: Axes | list[Axes] | int | None = None,
        _check: bool = True,
        **kwargs: Unpack[StreamplotKwargs],
    ) -> LineCollection:
        """Streamplot method."""
        return self.StreamplotManager.streamplot(
            var1,
            var2,
            ax,
            _check=_check,
            **kwargs,
        )

    streamplot.__doc__ = StreamplotManager.streamplot.__doc__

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
        """Text method."""
        return self.ImageToolsManager.text(
            text=text,
            x=x,
            y=y,
            ax=ax,
            c=c,
            _check=_check,
            **kwargs,
        )

    text.__doc__ = ImageToolsManager.text.__doc__

    def volume(
        self,
        var: np.ndarray,
        ax: Axes | int | None = None,
        _check: bool = True,
        **kwargs: Unpack[VolumeKwargs],
    ) -> MPLVolumeRenderer:
        """Volume method."""
        return self.VolumeManager.volume(
            var,
            ax,
            _check=_check,
            **kwargs,
        )

    volume.__doc__ = VolumeManager.volume.__doc__

    def zoom(
        self,
        ax: Axes | list[Axes] | int | None = None,
        _check: bool = True,
        **kwargs: Unpack[ZoomKwargs],
    ) -> Axes:
        """Zoom method."""
        return self.ZoomManager.zoom(ax=ax, _check=_check, **kwargs)

    zoom.__doc__ = ZoomManager.zoom.__doc__

    @track_kwargs
    def oplotbox(
        self,
        *args: Any,  # noqa: ANN401
        _check: bool = True,
        **kwargs: object,
    ) -> None:
        """Plot a box in the figure (AMR, WIP)."""
        oplotbox(self, *args, _check=False, **kwargs)
