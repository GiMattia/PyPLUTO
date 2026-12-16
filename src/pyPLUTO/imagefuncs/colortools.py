"""Module with the color helpers of pyPLUTO: color scales and colormaps."""

from __future__ import annotations

import importlib
from collections.abc import Callable

import matplotlib.colors as mcol
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize

from pyPLUTO.imagemixin import ImageMixin
from pyPLUTO.imagestate import ImageState
from pyPLUTO.utils.ppwarnings import PPWarn, PyPLUTOOptionWarning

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


class ColorToolsManager(ImageMixin):
    """Color helpers: the norm of a color scale and the colormap of a name."""

    def __init__(self, state: ImageState) -> None:
        """Initialize the ColorToolsManager with the given state."""
        self.state = state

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

            >>> self.find_cmap("viridis")

        - Example #2: find a reversed colormap by name

            >>> self.find_cmap("viridis_r")

        - Example #3: find a colormap from an installed colormap package

            >>> self.find_cmap("pomodoro")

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
