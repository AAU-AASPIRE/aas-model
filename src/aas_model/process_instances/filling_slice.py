"""The filling slice as a Process AAS: the graph of the execution model's section 17.7 for one vial of Vial2mL.

On a shuttle (an open binding: the shuttle the unit was admitted on, else the first free), to the filling module (occupied
while the shuttle moves, released after Filling), then by Filling's outcome to unloading or to rejection; the shuttle is
released once a station has taken the vial. Occupying and Releasing are leaves like any other (section 17.4). Rejecting
stands for any reaction to a vial out of tolerance; the example line has no such station yet, so its leaves name an AAS
that does not exist.
"""

from __future__ import annotations

from aas_pydantic import Key, ModelReference

from aas_model.constants import BASE_URL
from aas_model.open_time_instances import _required
from aas_model.process_template import Process
from aas_model.submodel_templates.process import bindings as b, process_information as pi, validation as v
from aas_model.submodel_templates.process_structure import (
    NodeRequiredCapability, ProcessEntryNode, ProcessNode, ProcessStructure, node_ref, precedes,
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

# Each leaf: its capability and display name, and what it is bound to (an AAS, the shuttles, or the leaf whose resource).
LEAVES = {
    "OccupyShuttle": (f"{LAB}Occupying", "Occupy a shuttle", SHUTTLES),
    "MoveToModule": (f"{LAB}Transporting", "MoveToPosition (to the module)", "OccupyShuttle"),
    "OccupyModule": (f"{LAB}Occupying", "Occupy the filling module", FILLING_MODULE),
    "Filling": (f"{LAB}Filling", "Filling", FILLING_MODULE),
    "ReleaseModule": (f"{LAB}Releasing", "Release the filling module", FILLING_MODULE),
    "MoveToUnloading": (f"{LAB}Transporting", "MoveToPosition (to unloading)", "OccupyShuttle"),
    "OccupyUnloading": (f"{LAB}Occupying", "Occupy the unloading station", UNLOADING_STATION),
    "Unloading": (f"{LAB}Unloading", "Unloading", UNLOADING_STATION),
    "ReleaseUnloading": (f"{LAB}Releasing", "Release the unloading station", UNLOADING_STATION),
    "MoveToRejection": (f"{LAB}Transporting", "MoveToPosition (to rejection)", "OccupyShuttle"),
    "OccupyRejection": (f"{LAB}Occupying", "Occupy the rejection station", REJECTION_STATION),
    "Rejecting": (f"{LAB}Rejecting", "Rejecting", REJECTION_STATION),
    "ReleaseRejection": (f"{LAB}Releasing", "Release the rejection station", REJECTION_STATION),
    "ReleaseShuttle": (f"{LAB}Releasing", "Release the shuttle", "OccupyShuttle"),
}
ORDER = [("OccupyShuttle", "MoveToModule"), ("MoveToModule", "Filling"), ("OccupyModule", "Filling"),
         ("Filling", "ReleaseModule"), ("Filling", "MoveToUnloading", "InTolerance"),
         ("MoveToUnloading", "OccupyUnloading"), ("OccupyUnloading", "Unloading"), ("Unloading", "ReleaseUnloading"),
         ("OccupyUnloading", "ReleaseShuttle"), ("Filling", "MoveToRejection", "OutOfTolerance"),
         ("MoveToRejection", "OccupyRejection"), ("OccupyRejection", "Rejecting"), ("Rejecting", "ReleaseRejection"),
         ("OccupyRejection", "ReleaseShuttle")]


def shell(aas_id: str) -> ModelReference:
    return ModelReference(key=(Key(type_="AssetAdministrationShell", value=aas_id),))


def leaf(meaning: str, **kwargs) -> ProcessNode:
    """A leaf that requires the capability ``meaning`` (a class of the lab's vocabulary)."""
    return ProcessNode(RequiredCapability=NodeRequiredCapability(Capability=_required(meaning).Capability), **kwargs)


def _edge(first: str, second: str, outcome: str = ""):
    return precedes((), first, second, when=f"{LAB}{outcome}" if outcome else None, leaf=(first,) if outcome else None)


def structure(aas_id: str = AAS_ID) -> ProcessStructure:
    return ProcessStructure(
        id=PROCESS_STRUCTURE_SUBMODEL_ID.replace("{aas_id}", aas_id),
        EntryNode=ProcessEntryNode(
            global_asset_id=f"{BASE_URL}/assets/Vial2mLFillingSlice", display_name={"en": "Fill a vial"},
            Node={name: leaf(meaning, display_name={"en": shown}) for name, (meaning, shown, _) in LEAVES.items()},
            Precedes={f"{e[0]}_{e[1]}": _edge(*e) for e in ORDER}))


def _binding(name: str, aas_id: str) -> b.ProcessStepBinding:
    sid = PROCESS_STRUCTURE_SUBMODEL_ID.replace("{aas_id}", aas_id)
    by = LEAVES[name][2]
    if isinstance(by, list):
        who = {"Candidates": b.Candidates(value=[b.CandidatesItem(value=shell(x)) for x in by])}
    elif by in LEAVES:
        who = {"Resource": b.Resource(value=node_ref(by, submodel_id=sid))}
    else:
        who = {"Resource": b.Resource(value=shell(by))}
    return b.ProcessStepBinding(NodeId=b.NodeId(value=name), Step=b.BoundStep(value=node_ref(name, submodel_id=sid)),
                                ExecutionMode=b.ExecutionMode(value="station"), **who)


def bindings(aas_id: str = AAS_ID) -> b.ProcessBindings:
    """Every leaf bound: the shuttle open among the line's, the moves and its Releasing to the shuttle OccupyShuttle took,
    the others to their station."""
    return b.ProcessBindings(id_short="Bindings", StepBinding={name: _binding(name, aas_id) for name in LEAVES})


def filling_slice() -> Process:
    return Process(
        id_short="Vial2mLFillingSliceAAS", id=AAS_ID, display_name={"en": "Fill a 2 mL vial (the filling slice)"},
        specific_asset_ids={"product": f"{BASE_URL}/assets/Vial2mL", "line": f"{BASE_URL}/assets/aauFillingLine"},
        process_information=pi.ProcessInformation(
            id_short="ProcessInformation", Product=pi.Product(value=shell(PRODUCT_ID)), Line=pi.Line(value=shell(LINE_ID)),
            Recipe=pi.Recipe(), RecipeRevision=pi.RecipeRevision(value="0"), Status=pi.Status(value="Draft")),
        bindings=bindings(), validation=v.Validation(id_short="Validation", Result=v.Result(value=""),
                                                     CheckedBy=v.CheckedBy(value="")),
        process_structure=structure())
