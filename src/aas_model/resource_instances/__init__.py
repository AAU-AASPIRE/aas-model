"""Concrete resource factories; every call returns a newly authored instance."""

from .software import orchestrator, production_planner
from .modules import (
    capping_module, loading_module, inspection_module,
    unloading_module, rejecting_module, stoppering_module,
)
from .systems import aau_filling_line, planar_table
from .transport import (
    planar_shuttle_1, planar_shuttle_2, planar_shuttle_3, planar_shuttle_4, planar_shuttle_5, planar_shuttle_6,
)


from aas_model.resource_instances.nests import good_nest, input_nest, reject_bin
from aas_model.resource_instances.operators import operator_1

RESOURCE_FACTORIES = {
    "stopperingModule": stoppering_module,
    "cappingModule": capping_module,
    "loadingModule": loading_module,
    "unloadingModule": unloading_module,
    "rejectingModule": rejecting_module,
    "inspectionModule": inspection_module,
    "PlanarShuttle1": planar_shuttle_1,
    "PlanarShuttle2": planar_shuttle_2,
    "PlanarShuttle3": planar_shuttle_3,
    "PlanarShuttle4": planar_shuttle_4,
    "PlanarShuttle5": planar_shuttle_5,
    "PlanarShuttle6": planar_shuttle_6,
    "PlanarTable": planar_table,
    "orchestrator": orchestrator,
    "productionPlanner": production_planner,
    "AAUFillingLine": aau_filling_line,
    "inputNest": input_nest,
    "goodNest": good_nest,
    "rejectBin": reject_bin,
    "Operator1": operator_1,
}

__all__ = [
    "stoppering_module", "capping_module", "loading_module",
    "unloading_module", "rejecting_module", "inspection_module", "planar_shuttle_1", "planar_shuttle_2",
    "planar_shuttle_3", "planar_shuttle_4", "planar_shuttle_5", "planar_shuttle_6", "planar_table", "orchestrator", "production_planner",
    "aau_filling_line", "input_nest", "good_nest", "reject_bin", "operator_1", "RESOURCE_FACTORIES",
]
