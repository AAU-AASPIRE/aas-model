"""Concrete resource factories; every call returns a newly authored instance."""

from .software import orchestrator, production_planner
from .stations import (
    capping_station, loading_station, inspection_station,
    unloading_station, rejecting_station, stoppering_station,
)
from .systems import aau_filling_line, planar_table
from .transport import (
    planar_shuttle_1, planar_shuttle_2, planar_shuttle_3, planar_shuttle_4, planar_shuttle_5, planar_shuttle_6,
)


from aas_model.resource_instances.nests import good_nest, input_nest, reject_bin
from aas_model.resource_instances.operators import operator_1

RESOURCE_FACTORIES = {
    "stopperingStation": stoppering_station,
    "cappingStation": capping_station,
    "loadingStation": loading_station,
    "unloadingStation": unloading_station,
    "rejectingStation": rejecting_station,
    "inspectionStation": inspection_station,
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
    "stoppering_station", "capping_station", "loading_station",
    "unloading_station", "rejecting_station", "inspection_station", "planar_shuttle_1", "planar_shuttle_2",
    "planar_shuttle_3", "planar_shuttle_4", "planar_shuttle_5", "planar_shuttle_6", "planar_table", "orchestrator", "production_planner",
    "aau_filling_line", "input_nest", "good_nest", "reject_bin", "operator_1", "RESOURCE_FACTORIES",
]
