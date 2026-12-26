"""The filling slice as a Process AAS: the graph of the execution model's section 17.7 for one vial of Vial2mL.

On a shuttle (the role Shuttle, any planar shuttle: the one the unit was admitted on, else the first free; D53), to the filling module (occupied
while the shuttle moves, released once it has left again), then by Filling's outcome to unloading or to rejection; the shuttle is
released once a module has taken the vial off it (Unloading or Rejecting; Occupying moves nothing). Occupying and Releasing are leaves like any other (section 17.4). Rejecting
stands for any reaction to a vial out of tolerance; the example line has no such module yet, so its leaves name an AAS
that does not exist.
"""

from __future__ import annotations

from aas_pydantic import Key, ModelReference

from aas_model.constants import BASE_URL
from aas_model.required_capability import required_capability
from aas_model.process_template import Process
from aas_model.submodel_templates.process import process_information as pi, validation as v
from aas_model.submodel_templates.process_structure import (
    MAIN, GraphProcess, NodeRequiredCapability, Processes, ProcessStructure, ProcessStructures, Roles, binding, precedes,
    precedes_set, role, PROCESS_STRUCTURES_SUBMODEL_ID, START_TO_START,
)

LAB = "https://smartproductionlab.aau.dk/semantics/"
AAS_ID = f"{BASE_URL}/aas/Vial2mLFillingSlice"
PRODUCT_ID = f"{BASE_URL}/aas/Vial2mL"
LINE_ID = f"{BASE_URL}/aas/AAUFillingLine"
SHUTTLES = [f"{BASE_URL}/aas/PlanarShuttle{i}" for i in (1, 2, 3)]
FILLING_MODULE = f"{BASE_URL}/aas/FillingModule"
UNLOADING_MODULE = f"{BASE_URL}/aas/UnloadingModule"
REJECTION_MODULE = f"{BASE_URL}/aas/RejectionModule"

TYPES = "https://smartproductionlab.aau.dk/aas/types/"
# The roles (D53): the resources the process needs, by type; the rejection module has no type yet, so it is the one AAS.
ROLES = {"Shuttle": (f"{TYPES}PlanarShuttle", ()), "FillingModule": (f"{TYPES}Module", ()),
         "UnloadingModule": (f"{TYPES}UnloadingModule", ()), "RejectionModule": (None, (REJECTION_MODULE,))}

# Each leaf: its capability, display name and role.
LEAVES = {
    "OccupyShuttle": (f"{LAB}Occupying", "Occupy a shuttle", "Shuttle"),
    "MoveToModule": (f"{LAB}Transporting", "MoveToPosition (to the module)", "Shuttle"),
    "OccupyModule": (f"{LAB}Occupying", "Occupy the filling module", "FillingModule"),
    "Filling": (f"{LAB}Filling", "Filling", "FillingModule"),
    "ReleaseModule": (f"{LAB}Releasing", "Release the filling module", "FillingModule"),
    "MoveToUnloading": (f"{LAB}Transporting", "MoveToPosition (to unloading)", "Shuttle"),
    "OccupyUnloading": (f"{LAB}Occupying", "Occupy the unloading module", "UnloadingModule"),
    "Unloading": (f"{LAB}Unloading", "Unloading", "UnloadingModule"),
    "ReleaseUnloading": (f"{LAB}Releasing", "Release the unloading module", "UnloadingModule"),
    "MoveToRejection": (f"{LAB}Transporting", "MoveToPosition (to rejection)", "Shuttle"),
    "OccupyRejection": (f"{LAB}Occupying", "Occupy the rejection module", "RejectionModule"),
    "Rejecting": (f"{LAB}Rejecting", "Rejecting", "RejectionModule"),
    "ReleaseRejection": (f"{LAB}Releasing", "Release the rejection module", "RejectionModule"),
    "ReleaseShuttle": (f"{LAB}Releasing", "Release the shuttle", "Shuttle"),
}
ORDER = [("OccupyShuttle", "MoveToModule"), ("MoveToModule", "Filling"), ("OccupyModule", "Filling"),
         ("Filling", "MoveToUnloading", "InTolerance"),
         # The module is released once the shuttle has left it, by whichever way it goes (D86)
         ("MoveToUnloading", "ReleaseModule", START_TO_START), ("MoveToRejection", "ReleaseModule", START_TO_START),
         ("MoveToUnloading", "OccupyUnloading"), ("OccupyUnloading", "Unloading"), ("Unloading", "ReleaseUnloading"),
         ("Unloading", "ReleaseShuttle"), ("Filling", "MoveToRejection", "OutOfTolerance"),
         ("MoveToRejection", "OccupyRejection"), ("OccupyRejection", "Rejecting"), ("Rejecting", "ReleaseRejection"),
         ("Rejecting", "ReleaseShuttle")]


def shell(aas_id: str) -> ModelReference:
    return ModelReference(key=(Key(type_="AssetAdministrationShell", value=aas_id),))


def leaf(meaning: str, **kwargs) -> GraphProcess:
    """A process that requires the capability ``meaning`` (a class of the lab's vocabulary)."""
    return GraphProcess(RequiredCapability=NodeRequiredCapability(Capability=required_capability(meaning).Capability), **kwargs)


def _edge(first: str, second: str, how: str = "", submodel_id: str = PROCESS_STRUCTURES_SUBMODEL_ID):
    """``how``: the outcome of first that guards the edge, or START_TO_START."""
    if how == START_TO_START:
        return precedes(first, second, relation=how, submodel_id=submodel_id)
    return precedes(first, second, when=f"{LAB}{how}" if how else None, submodel_id=submodel_id)


def structures(aas_id: str = AAS_ID) -> ProcessStructures:
    sid = PROCESS_STRUCTURES_SUBMODEL_ID.replace("{aas_id}", aas_id)
    return ProcessStructures(id=sid, ProcessStructure={MAIN: ProcessStructure(
        Roles=Roles(Role={name: role(t, only, submodel_id=sid) for name, (t, only) in ROLES.items()}),
        Processes=Processes(Process={name: leaf(meaning, display_name={"en": shown}, Binding=binding(by, submodel_id=sid))
                                     for name, (meaning, shown, by) in LEAVES.items()}),
        Precedes=precedes_set({f"{e[0]}_{e[1]}": _edge(*e, submodel_id=sid) for e in ORDER}))})


def filling_slice() -> Process:
    return Process(
        id_short="Vial2mLFillingSlice", id=AAS_ID, display_name={"en": "Fill a 2 mL vial (the filling slice)"},
        specific_asset_ids={"product": PRODUCT_ID, "line": LINE_ID},
        process_information=pi.ProcessInformation(
            id_short="ProcessInformation", Product=pi.Product(value=shell(PRODUCT_ID)), Line=pi.Line(value=shell(LINE_ID)),
            Recipe=pi.Recipe(), RecipeRevision=pi.RecipeRevision(value="0"), Status=pi.Status(value="Draft")),
        validation=v.Validation(id_short="Validation", Result=v.Result(value=""),
                                                     CheckedBy=v.CheckedBy(value="")),
        process_structures=structures())
