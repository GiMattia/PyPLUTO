"""Test of the imagetools.py file.

ImageToolsManager is the helper most image managers are built on: they hold
one, and every plotting call starts by asking `assign_ax` which axis to draw
on. So a fault here surfaces far from this file, as a plot drawn
on the wrong axis, and these tests are the only ones that check its pieces
directly.

Most tests build a real Image, because what is being checked is a real figure:
which axis was picked, what was drawn on it, what was written to disk.
"""

import inspect
import sys
import warnings
from pathlib import Path
from typing import Literal

import numpy as np
import pytest

import pyPLUTO as pp
from pyPLUTO.imagefuncs.imagetools import ImageToolsManager
from pyPLUTO.utils.pperrors import PyPLUTOAxisError, PyPLUTOOptionError
from pyPLUTO.utils.ppwarnings import (
    PyPLUTOBehaviorWarning,
    PyPLUTOConflictWarning,
    PyPLUTODeprecationWarning,
    PyPLUTOKeywordWarning,
)


def quiet_image() -> pp.Image:
    """Build a quiet image, the starting point of nearly every test here.

    text=False keeps the creation line out of the captured log: the managers
    are what is under test, not the greeting.
    """
    return pp.Image(text=False)


def manager_and_image() -> tuple[ImageToolsManager, pp.Image]:
    """Build an image and a manager reading the same state.

    The manager an Image already holds would do just as well; building one
    explicitly is what the other imagefuncs managers do, and it keeps the
    tests honest about which object they are calling.
    """
    image = quiet_image()
    return ImageToolsManager(image.state), image


# ---- Axis assignment ----
def test_assign_ax_creates_the_first_axis() -> None:
    """Ask for an axis on an empty figure and check one is created.

    This is what makes `I.plot(x, y)` work on a new Image without the user
    creating axes first.
    """
    manager, image = manager_and_image()
    ax, nax = manager.assign_ax(None, _check=False)
    assert nax == 0
    assert ax is image.ax[0]


def test_assign_ax_by_index() -> None:
    """Select an axis by its number and check both what and where it is.

    The index is what a user passes as `ax=1`, and it is also what the return
    value's second half reports, so the two are checked against each other.
    """
    image = quiet_image()
    image.create_axes(ncol=2)
    manager = ImageToolsManager(image.state)

    ax, nax = manager.assign_ax(1, _check=False)

    assert nax == 1
    assert ax is image.ax[1]


def test_assign_ax_none_takes_the_last_considered_axis() -> None:
    """Select the first of two axes, then leave the axis out.

    A user who drew on an axis expects the next call without one to land
    there. The first of two is selected, so the answer cannot coincide with
    the last axis created, which create_axes leaves as the last considered.
    """
    image = quiet_image()
    image.create_axes(ncol=2)
    manager = ImageToolsManager(image.state)
    manager.assign_ax(0, _check=False)

    ax, nax = manager.assign_ax(None, _check=False)

    assert nax == 0
    assert ax is image.ax[0]


def test_assign_ax_none_ignores_an_axis_the_image_never_made() -> None:
    """Leave the axis out after an axis is added to the figure directly.

    matplotlib's current axis is figure-wide, so anything drawn on the figure
    can become it -- here an axis added directly. The last considered axis is
    one the Image made, so the plot stays inside the layout it built.
    """
    image = quiet_image()
    image.create_axes(ncol=2)
    assert image.fig is not None
    image.fig.add_axes((0.1, 0.1, 0.2, 0.2))
    manager = ImageToolsManager(image.state)

    ax, nax = manager.assign_ax(None, _check=False)

    assert nax == 1
    assert ax is image.ax[1]


def test_assign_ax_takes_the_first_of_a_list() -> None:
    """Pass a list of axes and check the first is used, with a warning.

    create_axes returns a list, so this is what a user gets by passing its
    result straight back in. The warning says the drawing goes on the first
    axis only, since the other axes of the list are left out.
    """
    image = quiet_image()
    image.create_axes(ncol=2)
    manager = ImageToolsManager(image.state)

    with pytest.warns(PyPLUTOBehaviorWarning, match="ax is a list"):
        ax, nax = manager.assign_ax(list(image.ax), _check=False)

    assert nax == 0
    assert ax is image.ax[0]


def test_assign_ax_rejects_an_axis_of_another_figure() -> None:
    """Pass an axis belonging to a different Image and expect a refusal.

    Drawing on it would silently fill a figure the user is not looking at,
    which is worse than an error naming the mistake.
    """
    first, second = quiet_image(), quiet_image()
    other_ax = second.create_axes()
    manager = ImageToolsManager(first.state)

    with pytest.raises(PyPLUTOAxisError, match="does not belong"):
        manager.assign_ax(other_ax, _check=False)


def test_assign_ax_rejects_an_axis_the_image_did_not_make() -> None:
    """Pass an axis of the figure that the image did not make.

    A colorbar's axis is one: it is on the figure, so the figure check lets
    it through, but it has no number among the image axes. It used to fail
    on the lookup with a bare ValueError, naming neither the axis nor the
    image.
    """
    image = quiet_image()
    image.create_axes()
    foreign = image.fig.add_axes((0.1, 0.1, 0.2, 0.2))
    manager = ImageToolsManager(image.state)

    with pytest.raises(PyPLUTOAxisError, match="not an axis of the image"):
        manager.assign_ax(foreign, _check=False)


def test_assign_ax_rejects_something_that_is_not_an_axis() -> None:
    """Pass a string and expect a refusal.

    The keyword is typed, but nothing stops a plain call, and every later line
    assumes a real axis.
    """
    manager, _ = manager_and_image()
    with pytest.raises(PyPLUTOAxisError, match="not valid"):
        manager.assign_ax("nosuchaxis", _check=False)  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]


def test_assign_ax_rejects_an_index_out_of_range() -> None:
    """Ask for an axis number the figure does not have.

    The same refusal as for anything else that is not an axis, naming how
    many axes there are; the list lookup used to raise a bare IndexError.
    """
    image = pp.Image(text=False)
    image.create_axes()
    manager = ImageToolsManager(image.state)

    with pytest.raises(
        PyPLUTOAxisError, match="not valid: the image has 1 axes"
    ):
        manager.assign_ax(5, _check=False)


def test_assign_ax_rejects_an_empty_list() -> None:
    """Pass an empty list of axes.

    A list stands for its first axis, and an empty one has none: it is
    refused like any other value that is not an axis, rather than failing
    on the lookup of its first element.
    """
    manager, _ = manager_and_image()

    with pytest.raises(PyPLUTOAxisError, match="not valid"):
        manager.assign_ax([], _check=False)


def test_a_plot_on_an_empty_figure_creates_the_grid_asked_for() -> None:
    """Plot with ncol=2 on a figure with no axes yet.

    The grid is created whole, and the line goes on its last axis, as after
    create_axes; ncol and nrow used to be overwritten with 1, so one axis
    came out and nothing said the keywords had been ignored.
    """
    image = pp.Image(text=False)

    image.plot([0.0, 1.0], [0.0, 1.0], ncol=2)

    assert len(image.ax) == 2
    assert len(image.ax[0].lines) == 0
    assert len(image.ax[1].lines) == 1


def test_a_layout_on_an_empty_figure_does_not_warn() -> None:
    """Plot with a layout on a figure with no axes yet, and expect no warning.

    Creating the axes is the normal path of a first drawing, so the layout
    keywords say nothing unexpected there.
    """
    image = pp.Image(text=False)

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        image.plot([0.0, 1.0], [0.0, 1.0], left=0.6, ncol=2)

    assert len(image.ax) == 2


def test_a_layout_on_a_figure_with_axes_creates_new_ones() -> None:
    """Plot with a layout on a figure that already has axes.

    The layout keywords create new axes, as create_axes does, the line goes
    on the last of them, and a warning naming the keywords says so, since a
    second call with the same keywords adds axes again.
    """
    image = pp.Image(text=False)
    image.create_axes(right=0.5, nrow=2)

    with pytest.warns(
        PyPLUTOBehaviorWarning,
        match=r"\['left', 'ncol'\] given without ax: new axes are created",
    ):
        image.plot([0.0, 1.0], [0.0, 1.0], left=0.6, ncol=2)

    assert len(image.ax) == 4
    assert [len(axis.lines) for axis in image.ax] == [0, 0, 0, 1]


def test_a_layout_with_an_axis_creates_nothing() -> None:
    """Plot on a given axis with a layout keyword, and expect no new axes.

    The axis is chosen, so there is nothing to lay out: the keyword is left
    unused and reported as such.
    """
    image = pp.Image(text=False)
    image.create_axes(ncol=2)

    with pytest.warns(PyPLUTOKeywordWarning, match="Unused kwargs"):
        image.plot([0.0, 1.0], [0.0, 1.0], ax=0, ncol=2)

    assert len(image.ax) == 2


def test_the_last_considered_axis_is_the_last_drawn_on() -> None:
    """Draw on the second panel, then on the first, and ask for a colorbar.

    Every docstring promises that without `ax` "the last considered axis" is
    used. It used to be matplotlib's current axis, the last one created, so
    the colorbar landed beside the second panel and described its map.
    """
    grid = np.linspace(-1.0, 1.0, 10)
    bowl = np.add.outer(grid**2, grid**2)
    image = pp.Image(text=False)
    image.create_axes(ncol=2)
    image.display(bowl, ax=1)
    mesh = image.display(bowl * 2.0, ax=0)

    cbar = image.colorbar()

    assert cbar.mappable is mesh


# ---- Hidden text ----
def test_hide_text_hides_the_axis_label() -> None:
    """Hide the label create_axes writes, and check it is marked as hidden.

    Each axis is created carrying its own number as a text, which every plot
    then hides. The flag is what stops it being hidden twice.
    """
    image = quiet_image()
    image.create_axes()
    manager = ImageToolsManager(image.state)
    texts = image.ax[0].texts

    manager.hide_text(0, texts)

    assert image.state.ntext[0] == 1
    assert all(not text.get_visible() for text in texts)


def test_hide_text_does_nothing_twice() -> None:
    """Hide the label of an axis already marked as hidden.

    A user's own text goes into the same list, so hiding again once the label
    is gone would make their text disappear instead.
    """
    image = quiet_image()
    image.create_axes()
    manager = ImageToolsManager(image.state)
    image.state.ntext[0] = 1
    own_text = image.ax[0].text(0.5, 0.5, "mine")

    manager.hide_text(0, image.ax[0].texts)

    assert own_text.get_visible()


def test_hide_text_accepts_no_texts() -> None:
    """Call it with no texts at all and check nothing happens.

    An axis may hold none, and the flag must stay untouched so the real label
    is still hidden the first time one appears.
    """
    image = quiet_image()
    image.create_axes()
    manager = ImageToolsManager(image.state)
    image.state.ntext[0] = None

    manager.hide_text(0, None)

    assert image.state.ntext[0] is None


# ---- Text ----
def test_text_is_added_to_the_axis() -> None:
    """Write a text and find it on the axis.

    The plain case: what the user asked for is on the plot.
    """
    image = quiet_image()
    image.plot([0, 1], [0, 1])
    image.text(text="hello", x=0.5, y=0.5)
    assert any(text.get_text() == "hello" for text in image.ax[0].texts)


def test_text_uses_the_given_style() -> None:
    """Write a text with a color, a size and an alignment, and read them back.

    Each of these is a separate keyword read out of **kwargs, so one of them
    dropped would leave the text drawn in the default style, which is easy to
    miss in a figure.
    """
    image = quiet_image()
    image.plot([0, 1], [0, 1])

    image.text(
        text="styled",
        x=0.5,
        y=0.5,
        c="r",
        textsize=20,
        horalign="center",
        veralign="top",
    )

    written = next(t for t in image.ax[0].texts if t.get_text() == "styled")
    assert written.get_color() == "r"
    assert written.get_fontsize() == 20
    assert written.get_horizontalalignment() == "center"
    assert written.get_verticalalignment() == "top"


@pytest.mark.parametrize("xycoords", ["fraction", "data"])
def test_text_in_axis_coordinates_hides_the_axis_label(
    xycoords: Literal["fraction", "data"],
) -> None:
    """Write a text inside the axis and check the axis label is hidden.

    Both coordinate systems place the text in the axis, so both hide the
    number create_axes wrote there; the text below, placed on the figure,
    is the one case that does not.
    """
    image = quiet_image()
    image.create_axes()
    image.text(text="inside", x=0.5, y=0.5, xycoords=xycoords)
    assert image.state.ntext[0] == 1


def test_text_in_figure_coordinates_keeps_the_axis_label() -> None:
    """Write a text on the figure and check it is there, label left alone.

    A text placed on the figure is not in any axis, so it belongs to the
    figure itself, and hiding an axis label because of it would remove a
    label the user can still see.
    """
    image = quiet_image()
    image.create_axes()
    image.text(text="outside", x=0.5, y=0.5, xycoords="figure")
    assert [t.get_text() for t in image.fig.texts] == ["outside"]
    assert all(t.get_text() != "outside" for t in image.ax[0].texts)
    assert image.state.ntext[0] is None


def test_text_in_data_coordinates_follows_the_data() -> None:
    """Write a text with xycoords='data' and check it is placed by the data.

    The position is then in the units of the axes, so the text moves with
    the data when the limits change; a text placed as a fraction of the
    axis would stay where it is.
    """
    image = quiet_image()
    image.create_axes()
    image.text(text="here", x=0.5, y=0.5, xycoords="data")
    written = next(t for t in image.ax[0].texts if t.get_text() == "here")
    assert written.get_transform() is image.ax[0].transData


def test_points_is_deprecated_and_works_as_data() -> None:
    """Write a text with xycoords='points' and expect a deprecation warning.

    'points' places the text by the data under a misleading name: it still
    does, so scripts keep working, and the warning names 'data'.
    """
    image = quiet_image()
    image.create_axes()
    with pytest.warns(
        PyPLUTODeprecationWarning, match="Use xycoords='data' instead"
    ):
        image.text(text="here", x=0.5, y=0.5, xycoords="points")
    written = next(t for t in image.ax[0].texts if t.get_text() == "here")
    assert written.get_transform() is image.ax[0].transData


def test_a_figure_text_creates_no_axis() -> None:
    """Write a text in figure coordinates on an image with no axes yet.

    A title for the whole figure needs no axis, so none is created. It used
    to go through the axis choice like any drawing, which created an axis
    carrying its number, and left that number visible.
    """
    image = quiet_image()
    image.text(text="title", x=0.5, y=0.95, xycoords="figure")
    assert image.ax == []
    assert [t.get_text() for t in image.fig.texts] == ["title"]


def test_a_figure_text_ignores_ax_with_a_warning() -> None:
    """Write a figure text with ax given, and check the axis is not touched.

    The text goes on the figure whatever ax says, so a warning reports the
    conflict, and the last considered axis stays the one drawn on before.
    """
    image = quiet_image()
    image.create_axes(ncol=2)
    image.plot([0, 1], [0, 1], ax=0)
    with pytest.warns(PyPLUTOConflictWarning, match="ax is ignored"):
        image.text(text="title", x=0.5, y=0.95, ax=1, xycoords="figure")
    assert [t.get_text() for t in image.fig.texts] == ["title"]
    assert image.state.lastax is image.ax[0]


def test_an_unknown_coordinate_system_is_refused() -> None:
    """Give xycoords a value that is not one of the three.

    It used to reach the lookup and raise a bare KeyError, naming neither
    the keyword nor the choices; matplotlib's own spelling 'figure
    fraction', which the docstring once showed, is the typical case.
    """
    image = quiet_image()
    image.create_axes()

    with pytest.raises(
        PyPLUTOOptionError, match="Unknown xycoords 'figure fraction'"
    ):
        image.text(text="hi", x=0.5, y=0.5, xycoords="figure fraction")  # pyright: ignore[reportArgumentType] # ty: ignore[invalid-argument-type]


def test_an_unknown_coordinate_system_creates_no_axis() -> None:
    """Give xycoords a wrong value on an image with no axes yet.

    The value is checked first, so the refusal leaves the image as it was;
    the axis used to be created before the check, and stayed behind.
    """
    image = quiet_image()

    with pytest.raises(
        PyPLUTOOptionError, match="use 'fraction', 'data' or 'figure'"
    ):
        image.text(text="hi", x=0.5, y=0.5, xycoords="figure fraction")  # pyright: ignore[reportArgumentType] # ty: ignore[invalid-argument-type]

    assert image.ax == []


def test_text_does_not_warn_about_its_own_keywords(
    recwarn: pytest.WarningsRecorder,
) -> None:
    """Write a text with its documented keywords and expect no warning.

    Regression test. `text` called `assign_ax` without marking it as a nested
    call, so the inner call restarted the keyword tracking and reported every
    keyword `text` itself consumes: `I.text("hi", textsize=20)` warned about
    `textsize`, which its own docstring documents.

    recwarn collects whatever is warned rather than requiring a warning, which
    is what lets a test assert that nothing was said.
    """
    image = quiet_image()
    image.plot([0, 1], [0, 1])

    image.text(text="hello", x=0.5, y=0.5, textsize=20, horalign="center")

    assert [str(warning.message) for warning in recwarn] == []


def test_text_warns_about_an_unknown_keyword() -> None:
    """Write a text with a misspelled keyword and check the warning names it.

    The other half of the regression: silencing the spurious warnings must not
    silence the real one. The message has to name `text`, since the same bug
    reported the user's keyword against `assign_ax`, which they never called.
    """
    image = quiet_image()
    image.plot([0, 1], [0, 1])

    with pytest.warns(
        PyPLUTOKeywordWarning, match=r"Unused kwargs: \{'nosuchkeyword'\}"
    ):
        image.text(text="hello", x=0.5, y=0.5, nosuchkeyword=1)  # pyright: ignore[reportCallIssue]


def test_a_text_on_a_faded_panel_takes_its_axalpha() -> None:
    """Fade the panel, then write a text on it, and check its opacity.

    A text inside an axis belongs to the panel, so it fades with it; a
    failure means a text left opaque on a faded panel, standing out from
    everything around it.
    """
    image = pp.Image(text=False)
    image.create_axes()
    image.set_axis(axalpha=0.3)

    image.text(text="hello", x=0.5, y=0.5)

    texts = [t for t in image.ax[0].texts if t.get_text() == "hello"]
    assert [t.get_alpha() for t in texts] == [0.3]


# ---- Saving ----
def test_savefig_writes_the_file(tmp_path: Path) -> None:
    """Save a figure and check the file is there.

    The end of most sessions, and the only method here whose result lives
    outside the process.
    """
    image = quiet_image()
    image.plot([0, 1], [0, 1])
    out = tmp_path / "figure.png"

    image.savefig(str(out))

    assert out.exists()


def test_savefig_passes_the_options_to_matplotlib(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Save with a different box and resolution and check both are forwarded.

    Neither can be read back from the file without decoding it, so the
    figure's own savefig records what it was given. A dropped dpi would only
    show as a blurry figure much later.
    """
    image = quiet_image()
    image.plot([0, 1], [0, 1])
    assert image.fig is not None
    calls: list[dict[str, object]] = []
    monkeypatch.setattr(image.fig, "savefig", lambda *a, **kw: calls.append(kw))

    image.savefig(str(tmp_path / "figure.png"), bbox=None, dpi=72)

    assert calls == [{"bbox_inches": None, "dpi": 72}]


def test_savefig_script_relative_saves_next_to_the_caller(
    tmp_path: Path,
) -> None:
    """Save with script_relative and check the file lands beside the caller.

    The option is for scripts run from elsewhere: the figure belongs next to
    the script, not in whatever directory the user happened to be in. The
    path is found by walking the call stack to the first frame outside the
    package, which is why this goes through a real module written into
    tmp_path.
    """
    script = tmp_path / "plotting_script.py"
    script.write_text(
        "import pyPLUTO as pp\n\n\n"
        "def draw() -> None:\n"
        "    image = pp.Image(text=False)\n"
        "    image.plot([0, 1], [0, 1])\n"
        "    image.savefig('relative.png', script_relative=True)\n"
    )
    sys.path.insert(0, str(tmp_path))
    try:
        module = __import__("plotting_script")
        module.draw()
    finally:
        sys.path.remove(str(tmp_path))
        sys.modules.pop("plotting_script", None)

    assert (tmp_path / "relative.png").exists()


def test_savefig_script_relative_through_the_manager(tmp_path: Path) -> None:
    """Save with script_relative from the manager itself, not from Image.

    The script is found as the first frame outside the package, however
    many calls lie in between. It used to be a fixed two frames up, right
    only through Image.savefig: called on the manager, the file landed
    beside whatever called the script.
    """
    script = tmp_path / "manager_script.py"
    script.write_text(
        "import pyPLUTO as pp\n"
        "from pyPLUTO.imagefuncs.imagetools import ImageToolsManager\n\n\n"
        "def draw() -> None:\n"
        "    image = pp.Image(text=False)\n"
        "    image.plot([0, 1], [0, 1])\n"
        "    manager = ImageToolsManager(image.state)\n"
        "    manager.savefig('relative.png', script_relative=True)\n"
    )
    sys.path.insert(0, str(tmp_path))
    try:
        module = __import__("manager_script")
        module.draw()
    finally:
        sys.path.remove(str(tmp_path))
        sys.modules.pop("manager_script", None)

    assert (tmp_path / "relative.png").exists()


def test_savefig_without_the_script_saves_in_the_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Save with script_relative where no call stack can be read.

    Some Pythons give no frames, and then the calling script cannot be
    found: the figure is saved in the working directory, and a warning
    says so, since the user asked for another place.
    """
    monkeypatch.setattr(inspect, "currentframe", lambda: None)
    monkeypatch.chdir(tmp_path)
    image = quiet_image()
    image.plot([0, 1], [0, 1])

    with pytest.warns(
        PyPLUTOBehaviorWarning, match="calling script was not found"
    ):
        image.savefig("fallback.png", script_relative=True)

    assert (tmp_path / "fallback.png").exists()
