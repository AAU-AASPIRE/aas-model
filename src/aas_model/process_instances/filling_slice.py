"""The filling slice as a Process AAS: the graph of the execution model's section 17.7 for one vial of Vial2mL.

On a shuttle (the role Shuttle, any planar shuttle: the one the unit was admitted on, else the first free; D53), to the filling module (occupied
while the shuttle moves, released after Filling), then by Filling's outcome to unloading or to rejection; the shuttle is
released once a station has taken the vial off it (Unloading or Rejecting; Occupying moves nothing). Occupying and Releasing are leaves like any other (section 17.4). Rejecting
stands for any reaction to a vial out of tolerance; the example line has no such station yet, so its leaves name an AAS
that does not exist.
"""

from __future__ import annotations

from aas_pydantic import Key, ModelReference

from aas_model.constants import BASE_URL
from aas_model.open_time_instances import _required
from aas_model.process_template import Process
from aas_model.submodel_templates.process import process_information as pi, validation as v
from aas_model.submodel_templates.process_structure import (
    GraphProcess, NodeRequiredCapability, Processes, ProcessStructure, Roles, binding, precedes, precedes_set, role,
    PROCESS_STRUCTURE_SUBMODEL_ID,
)

LAB = "https://smartproductionlab.aau.dk/semantics/"
AAS_ID = f"{BASE_URL}/aas/Vial2mLFillingSliceAAS"
PRODUCT_ID = f"{BASE_URL}/aas/Vial2mLAAS"
LINE_ID = f"{BASE_URL}/aas/aauFillingLineAAS"
SHUTTLES = [f"{BASE_URL}/aas/planarTableShuttle{i}AAS" for i in (1, 2, 3)]
FILLING_MODULE = f"{BASE_URL}/aas/FillingModuleAAS"
UNLOADING_STATION = f"{BASE_URL}/aas/UnloadingStationAAS"
REJECTION_STATION = f"{BASE_URL}/aas/RejectionStationAAS"

TYPES = "https://smartproductionlab.aau.dk/aas/types/"
# The roles (D53): the resources the process needs, by type; the rejection station has no type yet, so it is the one AAS.
ROLES = {"Shuttle": (f"{TYPES}PlanarShuttle", ()), "FillingModule": (f"{TYPES}Module", ()),
         "UnloadingStation": (f"{TYPES}UnloadingStation", ()), "RejectionStation": (None, (REJECTION_STATION,))}

# Each leaf: its capability, display name and role.
LEAVES = {
    "OccupyShuttle": (f"{LAB}Occupying", "Occupy a shuttle", "Shuttle"),
    "MoveToModule": (f"{LAB}Transporting", "MoveToPosition (to the module)", "Shuttle"),
    "OccupyModule": (f"{LAB}Occupying", "Occupy the filling module", "FillingModule"),
    "Filling": (f"{LAB}Filling", "Filling", "FillingModule"),
    "ReleaseModule": (f"{LAB}Releasing", "Release the filling module", "FillingModule"),
    "MoveToUnloading": (f"{LAB}Transporting", "MoveToPosition (to unloading)", "Shuttle"),
    "OccupyUnloading": (f"{LAB}Occupying", "Occupy the unloading station", "UnloadingStation"),
    "Unloading": (f"{LAB}Unloading", "Unloading", "UnloadingStation"),
    "ReleaseUnloading": (f"{LAB}Releasing", "Release the unloading station", "UnloadingStation"),
    "MoveToRejection": (f"{LAB}Transporting", "MoveToPosition (to rejection)", "Shuttle"),
    "OccupyRejection": (f"{LAB}Occupying", "Occupy the rejection station", "RejectionStation"),
    "Rejecting": (f"{LAB}Rejecting", "Rejecting", "RejectionStation"),
    "ReleaseRejection": (f"{LAB}Releasing", "Release the rejection station", "RejectionStation"),
    "ReleaseShuttle": (f"{LAB}Releasing", "Release the shuttle", "Shuttle"),
}
ORDER = [("OccupyShuttle", "MoveToModule"), ("MoveToModule", "Filling"), ("OccupyModule", "Filling"),
         ("Filling", "ReleaseModule"), ("Filling", "MoveToUnloading", "InTolerance"),
         ("MoveToUnloading", "OccupyUnloading"), ("OccupyUnloading", "Unloading"), ("Unloading", "ReleaseUnloading"),
         ("Unloading", "ReleaseShuttle"), ("Filling", "MoveToRejection", "OutOfTolerance"),
         ("MoveToRejection", "OccupyRejection"), ("OccupyRejection", "Rejecting"), ("Rejecting", "ReleaseRejection"),
         ("Rejecting", "ReleaseShuttle")]


def shell(aas_id: str) -> ModelReference:
    return ModelReference(key=(Key(type_="AssetAdministrationShell", value=aas_id),))


def leaf(meaning: str, **kwargs) -> GraphProcess:
    """A process that requires the capability ``meaning`` (a class of the lab's vocabulary)."""
    return GraphProcess(RequiredCapability=NodeRequiredCapability(Capability=_required(meaning).Capability), **kwargs)


def _edge(first: str, second: str, outcome: str = "", submodel_id: str = PROCESS_STRUCTURE_SUBMODEL_ID):
    return precedes(first, second, when=f"{LAB}{outcome}" if outcome else None, submodel_id=submodel_id)


def structure(aas_id: str = AAS_ID) -> ProcessStructure:
    sid = PROCESS_STRUCTURE_SUBMODEL_ID.replace("{aas_id}", aas_id)
    return ProcessStructure(
        id=sid,
        Roles=Roles(Role={name: role(t, only, submodel_id=sid) for name, (t, only) in ROLES.items()}),
        Processes=Processes(Process={name: leaf(meaning, display_name={"en": shown}, Binding=binding(by, submodel_id=sid))
                                     for name, (meaning, shown, by) in LEAVES.items()}),
        Precedes=precedes_set({f"{e[0]}_{e[1]}": _edge(*e, submodel_id=sid) for e in ORDER}))


def filling_slice() -> Process:
    return Process(
        id_short="Vial2mLFillingSliceAAS", id=AAS_ID, display_name={"en": "Fill a 2 mL vial (the filling slice)"},
        specific_asset_ids={"product": f"{BASE_URL}/assets/Vial2mL", "line": f"{BASE_URL}/assets/aauFillingLine"},
        process_information=pi.ProcessInformation(
            id_short="ProcessInformation", Product=pi.Product(value=shell(PRODUCT_ID)), Line=pi.Line(value=shell(LINE_ID)),
            Recipe=pi.Recipe(), RecipeRevision=pi.RecipeRevision(value="0"), Status=pi.Status(value="Draft")),
        validation=v.Validation(id_short="Validation", Result=v.Result(value=""),
                                                     CheckedBy=v.CheckedBy(value="")),
        process_structure=structure())
