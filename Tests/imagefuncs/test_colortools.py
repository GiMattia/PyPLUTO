"""Test of the colortools.py file.

ColorToolsManager holds the color helpers the drawing managers share:
`set_cscale` builds the norm of a color scale and `find_cmap` finds a colormap
by name. A fault here surfaces far from this file, as a map drawn with the
wrong scale or a colormap silently replaced.

The colormap lookup is the part that reaches outside the package. It searches
the optional packages in `CMAP_PROVIDERS`, of which a machine may have all,
some or none, so the tests never search the real ones: they install fake
provider modules and point `CMAP_PROVIDERS` at those. The one test that uses
the real table asserts only the fallback, which holds either way.
"""

import sys
from types import ModuleType

import matplotlib
import matplotlib.colors as mcol
import pytest

import pyPLUTO as pp
from pyPLUTO.imagefuncs import colortools
from pyPLUTO.imagefuncs.colortools import ColorToolsManager
from pyPLUTO.utils.ppwarnings import PyPLUTOOptionWarning

# Hand-written expectations. Each color scale name maps to the matplotlib
# normalization it must produce, and to the attribute that carries the
# threshold: the four scales that use it read it as a different quantity, and
# a scale wired to the wrong normalization would still return a Normalize.
CSCALES: dict[str, tuple[type[mcol.Normalize], str | None]] = {
    "linear": (mcol.Normalize, None),
    "log": (mcol.LogNorm, None),
    "symlog": (mcol.SymLogNorm, "linthresh"),
    "twoslope": (mcol.TwoSlopeNorm, "vcenter"),
    "2slope": (mcol.TwoSlopeNorm, "vcenter"),
    "power": (mcol.PowerNorm, "gamma"),
    "asinh": (mcol.AsinhNorm, "linear_width"),
}


def quiet_image() -> pp.Image:
    """Build a quiet image, the starting point of nearly every test here.

    text=False keeps the creation line out of the captured log: the managers
    are what is under test, not the greeting.
    """
    return pp.Image(text=False)


def manager_and_image() -> tuple[ColorToolsManager, pp.Image]:
    """Build an image and a manager reading the same state.

    The manager an Image already holds would do just as well; building one
    explicitly is what the other imagefuncs managers do, and it keeps the
    tests honest about which object they are calling.
    """
    image = quiet_image()
    return ColorToolsManager(image.state), image


def fake_module(name: str, **attributes: object) -> ModuleType:
    """Build a module object carrying the given attributes.

    Used both for a fake package and for the attribute a package keeps its
    colormaps on, which is a module of its own in cmocean and seaborn.
    """
    fake = ModuleType(name)
    for attribute, value in attributes.items():
        setattr(fake, attribute, value)
    return fake


def fake_provider(
    monkeypatch: pytest.MonkeyPatch,
    module: str,
    **attributes: object,
) -> ModuleType:
    """Install a fake colormap package for the duration of one test.

    A module put into sys.modules is what `importlib.import_module` finds, so
    find_cmap imports it without anything being installed. monkeypatch removes
    it again when the test ends.

    The tests that use this also repoint CMAP_PROVIDERS at their fakes, so no
    result depends on which real colormap packages the machine has.
    """
    fake = fake_module(module, **attributes)
    monkeypatch.setitem(sys.modules, module, fake)
    return fake


def red_blue_cmap(name: str) -> mcol.ListedColormap:
    """Build a two-color colormap, red first, so reversal is visible.

    Reversing it puts blue at 0.0, which is what the reversal tests assert on:
    a colormap returned unreversed cannot pass by having the right name alone.
    """
    return mcol.ListedColormap(["red", "blue"], name=name)


# ---- Color scales ----
@pytest.mark.parametrize(("cscale", "expected"), CSCALES.items())
def test_set_cscale_returns_the_matching_norm(
    cscale: str, expected: tuple[type[mcol.Normalize], str | None]
) -> None:
    """Ask for one color scale and check the normalization it returns.

    Each scale draws the same data differently, so a scale wired to the wrong
    normalization is a wrong plot with no error. Where the scale uses the
    threshold, the value is checked too: symlog, twoslope, power and asinh
    each read the same argument as a different quantity, and passing it to the
    wrong parameter would go unnoticed by a type check.
    """
    norm_type, threshold_attr = expected
    manager, _ = manager_and_image()
    vmin = 0.1 if cscale == "log" else -1.0

    norm = manager.set_cscale(cscale, vmin, 1.0, 0.5)

    assert isinstance(norm, norm_type)
    if threshold_attr is not None:
        assert getattr(norm, threshold_attr) == 0.5


def test_set_cscale_unknown_scale_warns_and_falls_back() -> None:
    """Ask for a scale nothing defines and check it warns and draws linearly.

    A misspelled scale must not raise in the middle of a plot, so the plot is
    still drawn; without the warning the typo would go unnoticed and the
    figure would silently use the wrong scale.
    """
    manager, _ = manager_and_image()
    with pytest.warns(PyPLUTOOptionWarning, match="'nosuchscale' not found"):
        norm = manager.set_cscale("nosuchscale", 0.0, 1.0, 0.5)

    assert isinstance(norm, mcol.Normalize)


@pytest.mark.parametrize("cscale", ["linear", "lin", "norm", None])
def test_set_cscale_linear_is_silent(
    cscale: str, recwarn: pytest.WarningsRecorder
) -> None:
    """Ask for the linear scale by any of its names and expect no warning.

    All of these mean the linear scale on purpose, so none may be reported as
    unknown. `norm` is what the managers pass when the user set nothing, so
    warning on it would fire on every plot.
    """
    manager, _ = manager_and_image()
    assert isinstance(manager.set_cscale(cscale, 0.0, 1.0, 0.5), mcol.Normalize)
    assert [str(w.message) for w in recwarn] == []


def test_set_cscale_keeps_the_limits() -> None:
    """Check the limits given are the limits of the returned normalization.

    The scale decides the shape of the mapping, but the two ends are the
    user's: a normalization that lost them would rescale every plot.
    """
    manager, _ = manager_and_image()
    norm = manager.set_cscale("linear", 0.0, 2.0, 0.5)
    assert (norm.vmin, norm.vmax) == (0.0, 2.0)


def test_the_table_of_the_scales_is_the_expected_one() -> None:
    """Compare CSCALES of colortools, entry by entry, with the table here.

    set_cscale builds every norm from it and zoom reads it back from a map,
    so a scale missing there is drawn and restyled as linear, and a scale
    added there without an expectation here goes untested. The other names
    of a scale are left out, since they are not entries of CSCALES.
    """
    expected = {
        name: entry
        for name, entry in CSCALES.items()
        if name not in colortools.CSCALE_ALIASES
    }
    assert expected == colortools.CSCALES


# ---- Colormaps ----
def test_find_cmap_none_is_returned_unchanged() -> None:
    """Pass None and get None back.

    Four of the five callers pass the user's `cmap` keyword straight through,
    which is None when they did not set one. Turning that into a colormap here
    would override matplotlib's own default for every one of them.
    """
    manager, _ = manager_and_image()
    assert manager.find_cmap(None) is None


def test_find_cmap_colormap_is_returned_unchanged() -> None:
    """Pass a colormap object and get the same object back.

    A user who built a colormap themselves, or passed `plt.get_cmap(...)`,
    must get exactly it: `is`, not merely one of the same name.
    """
    manager, _ = manager_and_image()
    cmap = red_blue_cmap("handmade")
    assert manager.find_cmap(cmap) is cmap


def test_find_cmap_matplotlib_name() -> None:
    """Look up a matplotlib colormap by name.

    The ordinary case, and the one that must cost nothing: it is answered
    before any optional package is imported.
    """
    manager, _ = manager_and_image()
    found = manager.find_cmap("viridis")
    assert found is not None
    assert found.name == "viridis"


def test_find_cmap_matplotlib_reversed_name() -> None:
    """Look up a reversed matplotlib colormap by name.

    matplotlib registers its own reversed colormaps, so `viridis_r` is found
    whole and never reversed by hand here.
    """
    manager, _ = manager_and_image()
    found = manager.find_cmap("viridis_r")
    assert found is not None
    assert found.name == "viridis_r"


def test_find_cmap_from_a_provider_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Find a colormap that only a provider package has.

    The point of the provider list: a name matplotlib does not know is looked
    for in the optional packages rather than being replaced by plasma.
    """
    cmap = red_blue_cmap("fakemap")
    fake_provider(monkeypatch, "fakepkg", fakemap=cmap)
    monkeypatch.setattr(colortools, "CMAP_PROVIDERS", {"fakepkg": ""})

    manager, _ = manager_and_image()
    assert manager.find_cmap("fakemap") is cmap


def test_find_cmap_from_a_provider_attribute(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Find a colormap kept on an attribute of the package, not on the module.

    The packages disagree about where their colormaps live -- pastamarkers
    keeps them on `salsa`, seaborn on `cm` -- which is what the value in
    CMAP_PROVIDERS says. A lookup that ignored it would find nothing in either.
    """
    cmap = red_blue_cmap("fakemap")
    holder = fake_module("fakepkg.cm", fakemap=cmap)
    fake_provider(monkeypatch, "fakepkg", cm=holder)
    monkeypatch.setattr(colortools, "CMAP_PROVIDERS", {"fakepkg": "cm"})

    manager, _ = manager_and_image()
    assert manager.find_cmap("fakemap") is cmap


def test_find_cmap_reverses_a_provider_colormap(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Ask for `_r` from a package that ships no reversed colormaps.

    pastamarkers is such a package, and this is the path that reverses the
    base colormap here instead. Checking the color at 0.0 rather than the
    name: a reversal that returned the original would keep a plausible name.
    """
    fake_provider(monkeypatch, "fakepkg", fakemap=red_blue_cmap("fakemap"))
    monkeypatch.setattr(colortools, "CMAP_PROVIDERS", {"fakepkg": ""})

    manager, _ = manager_and_image()
    found = manager.find_cmap("fakemap_r")

    assert found is not None
    assert found.name == "fakemap_r"
    assert found(0.0) == mcol.to_rgba("blue")


def test_find_cmap_prefers_the_provider_own_reversed_colormap(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Ask for `_r` from a package that ships its own reversed colormap.

    The name is looked for as written before anything is reversed here, so a
    package that took care to ship a reversed version is not second-guessed.
    Their colors may differ: a hand reversal only flips the list.
    """
    shipped = red_blue_cmap("fakemap_r")
    fake_provider(
        monkeypatch,
        "fakepkg",
        fakemap=red_blue_cmap("fakemap"),
        fakemap_r=shipped,
    )
    monkeypatch.setattr(colortools, "CMAP_PROVIDERS", {"fakepkg": ""})

    manager, _ = manager_and_image()
    assert manager.find_cmap("fakemap_r") is shipped


def test_find_cmap_from_a_provider_that_registers_with_matplotlib(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Find a colormap a package registers with matplotlib when imported.

    cblind works this way: it exposes no colormap attributes at all, and its
    names exist only once the import has registered them. Looking only at the
    module attributes would find nothing.

    The fake registers on import, as cblind does, and unregisters afterwards
    so matplotlib's registry is left as it was found.
    """
    cmap = red_blue_cmap("fakeregistered")
    matplotlib.colormaps.register(cmap)
    monkeypatch.setattr(colortools, "CMAP_PROVIDERS", {"fakepkg": ""})
    fake_provider(monkeypatch, "fakepkg")

    manager, _ = manager_and_image()
    try:
        found = manager.find_cmap("fakeregistered")
        assert found is not None
        assert found.name == "fakeregistered"
    finally:
        matplotlib.colormaps.unregister("fakeregistered")


def test_find_cmap_takes_the_first_provider_that_has_the_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Give two packages the same colormap name and check which one wins.

    The order of CMAP_PROVIDERS is the documented tie-break, so this pins it:
    without an order, the same script would draw differently depending on
    which packages happen to be installed.
    """
    first, second = red_blue_cmap("first"), red_blue_cmap("second")
    fake_provider(monkeypatch, "fakepkg1", shared=first)
    fake_provider(monkeypatch, "fakepkg2", shared=second)
    monkeypatch.setattr(
        colortools, "CMAP_PROVIDERS", {"fakepkg1": "", "fakepkg2": ""}
    )

    manager, _ = manager_and_image()
    assert manager.find_cmap("shared") is first


def test_find_cmap_skips_a_provider_that_is_not_installed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """List a package nobody has before one that has the name.

    Every provider is optional: the failed import of the first is skipped,
    and the second answers. A failure means an ImportError in the middle of
    a plot, or a search that stops at the first missing package.
    """
    cmap = red_blue_cmap("fakemap")
    fake_provider(monkeypatch, "fakepkg", fakemap=cmap)
    monkeypatch.setattr(
        colortools,
        "CMAP_PROVIDERS",
        {"pypluto_absent_provider": "", "fakepkg": ""},
    )

    manager, _ = manager_and_image()
    assert manager.find_cmap("fakemap") is cmap


def test_find_cmap_skips_a_provider_without_the_expected_attribute(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Point an installed package at an attribute it does not have.

    The package has the colormap, but on the module, not where its entry in
    CMAP_PROVIDERS says: the entry is a guess about someone else's package
    and can go out of date. Nothing is found there, so the name falls back
    to plasma with a warning. A failure means an AttributeError in the
    middle of a plot, or a lookup that ignores the entry and searches the
    whole package.
    """
    fake_provider(monkeypatch, "fakepkg", fakemap=red_blue_cmap("fakemap"))
    monkeypatch.setattr(colortools, "CMAP_PROVIDERS", {"fakepkg": "nosuchattr"})

    manager, _ = manager_and_image()
    with pytest.warns(PyPLUTOOptionWarning, match="not found"):
        found = manager.find_cmap("fakemap")

    assert found is not None
    assert found.name == "plasma"


def test_find_cmap_ignores_an_attribute_that_is_not_a_colormap(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Ask for a name that exists in the package but is not a colormap.

    Every attribute answers to getattr, and pastamarkers keeps its colormaps
    on a named tuple, so `find_cmap("count")` used to return its `count`
    method and hand it to matplotlib as a colormap. The result must be the
    plasma fallback, as for any other name the package does not have.
    """
    fake_provider(monkeypatch, "fakepkg", count=len)
    monkeypatch.setattr(colortools, "CMAP_PROVIDERS", {"fakepkg": ""})

    manager, _ = manager_and_image()
    with pytest.warns(PyPLUTOOptionWarning, match="not found"):
        found = manager.find_cmap("count")

    assert found is not None
    assert found.name == "plasma"


def test_find_cmap_unknown_name_warns_and_falls_back() -> None:
    """Ask for a name nothing has, against the real provider list.

    The one test that uses the packages actually installed, so it asserts only
    what holds either way: a warning naming the colormap, and a usable
    colormap back, because a typo must not stop a plot from being drawn.
    """
    manager, _ = manager_and_image()
    with pytest.warns(PyPLUTOOptionWarning, match="'nosuchcmap' not found"):
        found = manager.find_cmap("nosuchcmap")

    assert found is not None
    assert found.name == "plasma"
