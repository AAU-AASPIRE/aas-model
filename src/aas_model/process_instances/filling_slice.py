"""The filling slice as a Process AAS: the graph of the execution model's section 17.7 for one vial of Vial2mL.

On a shuttle (an open claim: the shuttle the unit was admitted on), to the filling module (claimed around Filling
alone), then by Filling's outcome to unloading or to rejection. Rejecting stands for any reaction to a vial out of
tolerance; the example line has no such station yet, so its claim names an AAS that does not exist.
"""

from __future__ import annotations

from aas_pydantic import Key, ModelReference, ReferenceElement

from aas_model.constants import BASE_URL
from aas_model.open_time_instances import _required
from aas_model.process_template import Process
from aas_model.submodel_templates.process import bindings as b, process_information as pi, validation as v
from aas_model.submodel_templates.process_structure import (
    Claim, ClaimCandidates, ClaimResource, NodeRequiredCapability, ProcessEntryNode, ProcessNode, ProcessStructure,
    node_ref, precedes, PROCESS_STRUCTURE_SUBMODEL_ID,
)

LAB = "https://smartproductionlab.aau.dk/semantics/"
AAS_ID = f"{BASE_URL}/aas/Vial2mLFillingSliceAAS"
PRODUCT_ID = f"{BASE_URL}/aas/Vial2mLAAS"
LINE_ID = f"{BASE_URL}/aas/aauFillingLineAAS"
SHUTTLES = [f"{BASE_URL}/aas/planarTableShuttle{i}AAS" for i in (1, 2, 3)]
FILLING_MODULE = f"{BASE_URL}/aas/FillingModuleAAS"
UNLOADING_STATION = f"{BASE_URL}/aas/UnloadingStationAAS"
REJECTION_STATION = f"{BASE_URL}/aas/RejectionStationAAS"
SHUTTLE_SCOPE = ("ClaimShuttle",)


def shell(aas_id: str) -> ModelReference:
    return ModelReference(key=(Key(type_="AssetAdministrationShell", value=aas_id),))


def leaf(meaning: str, **kwargs) -> ProcessNode:
    """A leaf that requires the capability ``meaning`` (a class of the lab's vocabulary)."""
    return ProcessNode(RequiredCapability=NodeRequiredCapability(Capability=_required(meaning).Capability), **kwargs)


def claim(resource: str, body: dict, **kwargs) -> ProcessNode:
    return ProcessNode(Claim=Claim(Resource=ClaimResource(value=shell(resource))), Node=body, **kwargs)


def structure(aas_id: str = AAS_ID) -> ProcessStructure:
    s = SHUTTLE_SCOPE
    return ProcessStructure(
        id=PROCESS_STRUCTURE_SUBMODEL_ID.replace("{aas_id}", aas_id),
        EntryNode=ProcessEntryNode(
            global_asset_id=f"{BASE_URL}/assets/Vial2mLFillingSlice", display_name={"en": "Fill a vial"},
            Node={"ClaimShuttle": ProcessNode(
                display_name={"en": "Claim the shuttle"},
                Claim=Claim(Candidates=ClaimCandidates(value=[ReferenceElement(value=shell(i)) for i in SHUTTLES])),
                Node={
                    "MoveToModule": leaf(f"{LAB}Transporting", display_name={"en": "MoveToPosition (to the module)"}),
                    "ClaimModule": claim(FILLING_MODULE, {"Filling": leaf(f"{LAB}Filling")},
                                         display_name={"en": "Claim the filling module"}),
                    "MoveToUnloading": leaf(f"{LAB}Transporting", display_name={"en": "MoveToPosition (to unloading)"}),
                    "ClaimUnloading": claim(UNLOADING_STATION, {"Unloading": leaf(f"{LAB}Unloading")},
                                            display_name={"en": "Claim the unloading station"}),
                    "MoveToRejection": leaf(f"{LAB}Transporting", display_name={"en": "MoveToPosition (to rejection)"}),
                    "ClaimRejection": claim(REJECTION_STATION, {"Rejecting": leaf(f"{LAB}Rejecting")},
                                            display_name={"en": "Claim the rejection station"}),
                },
                Precedes={
                    "MoveToModule_ClaimModule": precedes(s, "MoveToModule", "ClaimModule"),
                    "ClaimModule_MoveToUnloading": precedes(s, "ClaimModule", "MoveToUnloading", when=f"{LAB}InTolerance",
                                                            leaf=(*s, "ClaimModule", "Filling")),
                    "ClaimModule_MoveToRejection": precedes(s, "ClaimModule", "MoveToRejection",
                                                            when=f"{LAB}OutOfTolerance", leaf=(*s, "ClaimModule", "Filling")),
                    "MoveToUnloading_ClaimUnloading": precedes(s, "MoveToUnloading", "ClaimUnloading"),
                    "MoveToRejection_ClaimRejection": precedes(s, "MoveToRejection", "ClaimRejection"),
                })}))


def _binding(path: tuple, resource: ModelReference, aas_id: str) -> b.ProcessStepBinding:
    sid = PROCESS_STRUCTURE_SUBMODEL_ID.replace("{aas_id}", aas_id)
    return b.ProcessStepBinding(NodeId=b.NodeId(value=path[-1]), Step=b.BoundStep(value=node_ref(*path, submodel_id=sid)),
                                Resource=b.Resource(value=resource), ExecutionMode=b.ExecutionMode(value="station"))


def bindings(aas_id: str = AAS_ID) -> b.ProcessBindings:
    """Every leaf bound: the moves to the shuttle's claim scope, the others to the resource their scope claims."""
    s = SHUTTLE_SCOPE
    sid = PROCESS_STRUCTURE_SUBMODEL_ID.replace("{aas_id}", aas_id)
    scope = node_ref(*s, submodel_id=sid)
    return b.ProcessBindings(id_short="Bindings", StepBinding={
        "MoveToModule": _binding((*s, "MoveToModule"), scope, aas_id),
        "Filling": _binding((*s, "ClaimModule", "Filling"), shell(FILLING_MODULE), aas_id),
        "MoveToUnloading": _binding((*s, "MoveToUnloading"), scope, aas_id),
        "Unloading": _binding((*s, "ClaimUnloading", "Unloading"), shell(UNLOADING_STATION), aas_id),
        "MoveToRejection": _binding((*s, "MoveToRejection"), scope, aas_id),
        "Rejecting": _binding((*s, "ClaimRejection", "Rejecting"), shell(REJECTION_STATION), aas_id),
    })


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
