"""Reference template for writing a PyPLUTO manager class.

This module is **not** part of the public API: it is not imported from
`pyPLUTO/__init__.py` and is never instantiated by real code. It exists
purely as a copy-pasteable reference for the architecture used throughout
`imagefuncs/`, `loadfuncs/` and `toolfuncs/` (see `CONTRIBUTING.md`,
section "Project Structure").

Everything below lives in a single file for readability, but in the real
codebase each numbered piece belongs in its **own** module, all shared by
every manager of a given top-level class (`Image`, `Load`, `LoadPart`):

1. State      -> `pyPLUTO/imagestate.py`   / `pyPLUTO/loadstate.py`
2. Kwargs     -> `pyPLUTO/imagekwargs.py`  / `pyPLUTO/loadkwargs.py`
3. Mixin      -> `pyPLUTO/imagemixin.py`   / `pyPLUTO/loadmixin.py`
4. Manager(s) -> `pyPLUTO/imagefuncs/<name>.py` (one file per manager, e.g.
   `imagefuncs/plot.py`, `imagefuncs/gridplot.py`, `imagefuncs/legend.py`)
5. Facade     -> the top-level class itself, e.g. `pyPLUTO/image.py`

A new manager therefore does NOT get its own state/mixin/kwargs module: it
imports the *existing* `ImageState`/`ImageMixin`/`imagekwargs` (or their
`Load` equivalents) from those shared files and only adds its own
`imagefuncs/<name>.py` (step 4) plus a couple of TypedDict/property entries
in the shared files (steps 1-3) and a couple of wrapper lines in the facade
(step 5).
"""

# Always import annotation for full typing
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TypedDict, Unpack

# Never use relative paths in the import
from pyPLUTO.utils.inspector import track_kwargs
from pyPLUTO.utils.pperrors import PyPLUTOOptionError
from pyPLUTO.utils.pplogging import PPLog
from pyPLUTO.utils.ppwarnings import (
    PPWarn,
    PyPLUTOBehaviorWarning,
    PyPLUTOKeywordWarning,
)
from pyPLUTO.utils.settings import TextValue

# ---------------------------------------------------------------------------
# 1. STATE - normally in its own file, e.g. `pyPLUTO/imagestate.py`.
#
# The single source of variables and attributes, shared BY REFERENCE across
# every manager and the top-level class: each manager's `__init__` receives this
# same instance, so mutating `self.state.foo` in one manager is immediately
# visible to every other manager and to the top-level class. Plain
# dataclass, no behavior - compare to the real `ImageState`/`LoadState`.
# ---------------------------------------------------------------------------


@dataclass
class ExampleState:
    """Class that stores the state of the Example top-level class.

    One comment line per field, above it, with a blank line between: the real
    state files are written this way, since a reader meets thirty of these at
    once and needs to know what each holds without leaving the file.

    The fields come in two kinds. One the user may choose gets an ordinary
    default. One that only the code can fill in gets
    `field(init=False, repr=False)` instead: it has no honest value before
    then, so reading it early raises AttributeError rather than returning
    something made up, `init=False` keeps it out of the constructor, and
    `repr=False` is what lets `repr()` of a fresh state work instead of
    raising on the first such field.

    A mutable default must use `default_factory`, or every instance would
    share one object -- this is a dataclass feature and not a behavior limited
    to the PyPLUTO package.
    """

    # What this example is called, a setting the user may choose
    label: str = ""

    # The values to be rescaled, a setting with a per-instance default
    values: list[float] = field(default_factory=list)

    # How much this object prints, the text it was built with
    classlog: TextValue = None

    # The factor last applied, which exists only once rescale has run
    last_factor: float = field(init=False, repr=False)


# ---------------------------------------------------------------------------
# 2. KWARGS - normally in its own file, e.g. `pyPLUTO/imagekwargs.py`.
#
# One TypedDict per method (or family of related methods), `total=False`
# since every key is optional. A key must NOT duplicate an explicit,
# positional parameter of the method it types (e.g. `factor` below is a
# named parameter of `rescale`, so it is absent here - only kwargs-only
# options belong in the TypedDict). In the real codebase these TypedDicts
# form an inheritance chain, e.g. `PlotKwargs` also carries every key
# accepted by the axis-setup/range/legend calls that `plot()` forwards
# kwargs to, so a method that calls another manager automatically accepts
# (and documents) that manager's keywords too.
# ---------------------------------------------------------------------------


class ExampleKwargs(TypedDict, total=False):
    """Keyword arguments accepted by `ExampleManager.rescale`."""

    label: str | None


# ---------------------------------------------------------------------------
# 3. MIXIN - normally in its own file, e.g. `pyPLUTO/imagemixin.py`.
#
# Property access to the state, inherited by BOTH the top-level class and
# every manager. Keeps `self.foo` ergonomic without duplicating storage:
# there is exactly one `ExampleMixin` in the real codebase (`ImageMixin`),
# not one per manager.
# ---------------------------------------------------------------------------


class ExampleMixin:
    """Mixin class exposing `ExampleState` fields as instance properties."""

    state: ExampleState

    @property
    def classlog(self) -> TextValue:
        """Get the classlog attribute of the example state."""
        return self.state.classlog

    @classlog.setter
    def classlog(self, value: TextValue) -> None:
        """Set the classlog attribute of the example state."""
        self.state.classlog = value

    @property
    def label(self) -> str:
        """Get the label attribute of the example state."""
        return self.state.label

    @label.setter
    def label(self, value: str) -> None:
        """Set the label attribute of the example state."""
        self.state.label = value

    @property
    def last_factor(self) -> float:
        """Get the last_factor attribute of the example state."""
        return self.state.last_factor

    @last_factor.setter
    def last_factor(self, value: float) -> None:
        """Set the last_factor attribute of the example state."""
        self.state.last_factor = value

    @property
    def values(self) -> list[float]:
        """Get the values attribute of the example state."""
        return self.state.values

    @values.setter
    def values(self, value: list[float]) -> None:
        """Set the values attribute of the example state."""
        self.state.values = value


# ---------------------------------------------------------------------------
# 4. MANAGER - THIS is the part that gets its own new file, e.g.
#    `pyPLUTO/imagefuncs/example.py`.
#
# Implements one cohesive group of operations. Constructed with the shared
# state (and, if it needs to call other managers internally, with instances
# of those managers too - see `PlotManager`, which owns `AxisManager`,
# `ImageToolsManager`, `LegendManager` and `RangeManager`).
# ---------------------------------------------------------------------------


class ExampleManager(ExampleMixin):
    """ExampleManager class.

    It provides the `rescale` method, which multiplies every value stored
    in the state by a constant factor. This docstring should explain what
    the manager is responsible for and which other managers it relies on,
    mirroring `PlotManager`/`GridPlotManager`/`LegendManager`.
    """

    def __init__(self, state: ExampleState) -> None:
        """Initialize the ExampleManager with the given state."""
        self.state = state

    @track_kwargs
    def rescale(
        self,
        factor: float = 1.0,
        _check: bool = True,
        **kwargs: Unpack[ExampleKwargs],
    ) -> list[float]:
        """Rescale every value stored in the state by `factor`.

        Longer description of what the method does, any side effects on
        `self.state`, and pointers to related methods, following the same
        structure as `PlotManager.plot` or `GridPlotManager.showgrid`.

        Parameters
        ----------
        - factor: float, default 1.0
            The multiplicative factor applied to every stored value.
        - label: str, default None
            If given, overwrites `self.state.label`.

        Returns
        -------
        - list[float]

        Examples
        --------
        - Example #1: rescale the stored values by a factor of 2

            >>> state = ExampleState(values=[1.0, 2.0, 3.0])
            >>> mgr = ExampleManager(state)
            >>> mgr.rescale(factor=2.0)
            [2.0, 4.0, 6.0]

        """
        # `track_kwargs` (above) scans this function's source for the keys it
        # reads; the outermost call (`_check=True`) warns about the others,
        # and a manager calling another passes `_check=False` (see below).
        #
        # The source is parsed but never run, so write every key as a literal:
        #
        #   kwargs["label"]      also kwargs.get/.pop/.setdefault("label")
        #   "label" in kwargs    also "label" not in kwargs
        #
        # A computed key (`kwargs[name]`) or a whole-mapping read
        # (`kwargs.items()`) is invisible, and the keyword is reported as
        # unused although it worked.
        if (label := kwargs.get("label")) is not None:
            self.state.label = label

        # Every error raised on purpose is a subclass of PyPLUTOError named
        # after what went wrong, which also derives from the closest built-in
        # (see utils/pperrors.py for the list). Users catch them all with one
        # except, and the settings color them and show them short. Never
        # raise a built-in or the base: a test in test_pperrors.py looks.
        if factor < 0:
            raise PyPLUTOOptionError(
                f"factor cannot be negative, and it is {factor}."
            )

        self.state.values = self.scaled(self.state.values, factor)

        # Every warning goes through PPWarn.warn, written as warnings.warn is,
        # which points it at the user's own line, however deep inside pyPLUTO
        # the call went. Its second argument is the category, named after what
        # went wrong (see utils/ppwarnings.py):
        #   PyPLUTOBehaviorWarning     something the user may not expect
        #   PyPLUTOConfigWarning       a setting from a file is ignored
        #   PyPLUTOConflictWarning     two keywords contradict, one wins
        #   PyPLUTODependencyWarning   an optional package is missing
        #   PyPLUTODeprecationWarning  a keyword or method being removed
        #   PyPLUTOKeywordWarning      a keyword the method never reads
        #   PyPLUTOOptionWarning       a value replaced or adjusted
        # All derive from PyPLUTOWarning, the one exported, which the
        # warnings setting acts on: pp.configure(warnings="ignore")
        # Never call warnings.warn: a test in test_ppwarnings.py looks for it.
        if factor == 0.0:
            PPWarn.warn(
                "A factor of 0 erases every value.", PyPLUTOBehaviorWarning
            )
            if "label" in kwargs:
                PPWarn.warn(
                    "label is set, but no value is left to label.",
                    PyPLUTOKeywordWarning,
                )

        # Every message goes through PPLog, which reads self.state.classlog of
        # the method calling it: None follows the package (pp.configure), any
        # other text decides for this object alone. Two kinds:
        #   PPLog.info   the ordinary information, shown by default
        #   PPLog.debug  the details, shown only with text=True or "verbose"
        # Never call print or a module logger directly.
        PPLog.info("Rescaled by %s", factor)
        PPLog.debug("New values: %s", self.state.values)

        # Filling in a field declared init=False: this is the only place such
        # a field may be set, and after this line reading it no longer raises.
        self.state.last_factor = factor

        # Two kinds of call between methods, one rule each:
        #   - a public method, one users call and track_kwargs tracks,
        #     calling another forwards kwargs whole with _check=False, so
        #     only the outermost call reports unused keywords:
        #         self.OtherManager.some_method(ax, _check=False, **kwargs)
        #   - a helper, which only the code calls, takes the values it uses
        #     as parameters, never kwargs, and at most four besides self
        #     (ruff's PLR0913); related values travel together as a tuple,
        #     as x and y in zoom's inset_bounds

        return self.state.values

        # End of the function

    def scaled(self, values: list[float], factor: float) -> list[float]:
        """Return the values multiplied by factor.

        A helper: only the code calls it, so it takes the values it uses
        as parameters, not the keywords of the call, and leaves the state
        to its caller.

        Parameters
        ----------
        - factor (not optional): float
            The multiplicative factor.
        - values (not optional): list[float]
            The values to multiply.

        Returns
        -------
        - list[float]
            The values multiplied by factor.

        Examples
        --------
        - Example #1: three values doubled

            >>> ExampleManager(ExampleState()).scaled([1.0, 2.0, 3.0], 2.0)
            [2.0, 4.0, 6.0]

        """
        return [v * factor for v in values]


# ---------------------------------------------------------------------------
# 5. FACADE - not a new file: a few lines added to the existing top-level
#    class, e.g. `pyPLUTO/image.py`. Shown here as a runnable `Example` class
#    so the pattern can be tested, but in the real codebase these few lines
#    are added to the existing top-level class. The facade method's own
#    docstring is a one-line placeholder; the last line below copies the
#    manager method's full docstring onto it (`rescale.__doc__ = ...`) so
#    that `help(Example().rescale)` / `Example().rescale?` show the complete
#    documentation to users calling it through the top-level class.
# ---------------------------------------------------------------------------


class Example(ExampleMixin):
    """Example class."""

    def __init__(self) -> None:
        self.state = ExampleState()
        self.ExManager = ExampleManager(self.state)

    def rescale(
        self,
        factor: float = 1.0,
        _check: bool = True,
        **kwargs: Unpack[ExampleKwargs],
    ) -> list[float]:
        """Rescale method."""
        return self.ExManager.rescale(factor=factor, _check=_check, **kwargs)

    rescale.__doc__ = ExampleManager.rescale.__doc__


# ---------------------------------------------------------------------------
# Updating the documentation: the Sphinx docs under `Docs/source/` do not
# pick up a new method automatically. For each new public method, add a
# `Docs/source/<method>.rst` page with an `.. automethod::` directive
# pointing at the MANAGER method (not the facade), e.g.:
#     .. automethod:: pyPLUTO.imagefuncs.example.ExampleManager.rescale
# (see `Docs/source/streamplot.rst` for a working example), then list
# `<method>` in the relevant `toctree` (e.g. `Docs/source/imageclass.rst`
# for `Image` methods, `Docs/source/loadclass.rst`/`toolsmethods.rst` for
# `Load`/tool methods). Rebuild locally with `make -C Docs html` to check
# the new page renders and is reachable from the toctree.
# ---------------------------------------------------------------------------
