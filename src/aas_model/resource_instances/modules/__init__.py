"""The line's modules. The filling module is as ARSO describes the lab's (``Module``, ``Component``), with what its
capabilities need and change; the others work without components of their own."""

from .capping_module import capping_module
from .filling_module import filling_linear_axis, filling_module, filling_pump, filling_scale
from .inspection_module import inspection_module
from .loading_module import loading_module
from .rejecting_module import rejecting_module
from .stoppering_module import stoppering_module
from .unloading_module import unloading_module

# The filling module's AAS and the AASs of its components, built together.
MODULE_FACTORIES = {
    "fillingModule": filling_module,
    "fillingLinearAxis": filling_linear_axis,
    "fillingPump": filling_pump,
    "fillingScale": filling_scale,
}

__all__ = [
    "capping_module", "filling_module", "filling_linear_axis", "filling_pump", "filling_scale", "inspection_module",
    "loading_module", "rejecting_module", "stoppering_module", "unloading_module", "MODULE_FACTORIES",
]
