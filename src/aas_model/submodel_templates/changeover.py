"""
The order's changeover (plan D85): what is done to the line between the order before it and this one.

    Changeover                written by the order manager when the order is queued, and again when its turn comes
    ├── Configuration         optional: the line configuration it brings about (its AAS); none where the modules stay
    ├── Process               the Process AAS planned for it (as a recovery's); none where nothing is to be done
    ├── Steps                 SML: what the plan does, in order, as the person who approved it saw it
    ├── Holds                 SML of ModuleHolds: per module the order needs a material of: Module, Material, Amount (what it
    │                         is to hold at least when the order starts), Unit
    ├── Forecast              whether it was planned from what the line is expected to be like, orders still to run before it
    ├── PlannedAt, ApprovedAt, StartedAt, EndedAt
    ├── Result                NotNeeded, Planned, Impossible, Approved, Running, Succeeded or Failed
    └── Reasons               SML: why it cannot be done, or failed

It is planned as a recovery is (D66 (5)): a Task AAS with a goal over the modules, planned with what a person does for it
(``ChangeoverCapabilities``), run by the executor, a person asked first. The record stays with the order: what the line was
made ready with for this batch, by whom and when, is in its trace.
"""

from __future__ import annotations

from typing import ClassVar, List, Optional, TypeAlias

from aas_pydantic import Property, ReferenceElement, Submodel, SubmodelElementCollection, SubmodelElementList

from aas_model.constants import CHANGEOVER, SM_CHANGEOVER
from aas_model.submodel_templates.aid.elements import StringList

CHANGEOVER_RESULTS = ("NotNeeded", "Planned", "Impossible", "Approved", "Running", "Succeeded", "Failed")


def _sid(name: str) -> str:
    return f"{CHANGEOVER}/{name}/1/0"


class ChangeoverConfiguration(ReferenceElement):
    id_short: str = "Configuration"
    semantic_id: str = _sid("Configuration")
    description: str = "The line configuration it brings about (its AAS)."


class ChangeoverProcess(ReferenceElement):
    id_short: str = "Process"
    semantic_id: str = _sid("Process")
    description: str = "The Process AAS planned for it; none where nothing is to be done."


class ChangeoverSteps(StringList):
    id_short: str = "Steps"
    semantic_id: str = _sid("Steps")
    description: str = "What the plan does, in order, as the person who approved it saw it."
    type_value_list_element: str = "Property"
    value_type_list_element: str = "xs:string"


class HoldsModule(ReferenceElement):
    id_short: str = "Module"
    semantic_id: str = _sid("HoldsModule")


class HoldsMaterial(Property):
    id_short: str = "Material"
    semantic_id: str = _sid("HoldsMaterial")
    description: str = "The part (its asset id)."
    value_type: str = "xs:anyURI"


class HoldsAmount(Property):
    id_short: str = "Amount"
    semantic_id: str = _sid("HoldsAmount")
    description: str = "What the module is to hold at least when the order starts."
    value_type: str = "xs:double"


class HoldsUnit(Property):
    id_short: str = "Unit"
    semantic_id: str = _sid("HoldsUnit")


class ModuleHolds(SubmodelElementCollection):
    """What one module is to hold for the order."""
    semantic_id: str = _sid("ModuleHolds")
    Module: HoldsModule = HoldsModule()
    Material: HoldsMaterial = HoldsMaterial()
    Amount: HoldsAmount = HoldsAmount()
    Unit: HoldsUnit = HoldsUnit()


class ChangeoverHolds(SubmodelElementList):
    id_short: str = "Holds"
    semantic_id: str = _sid("Holds")
    description: str = "What the modules are to hold when the order starts."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("ModuleHolds")
    order_relevant: bool = True
    item_type: ClassVar = ModuleHolds
    value: List[ModuleHolds] = []


class ChangeoverForecast(Property):
    id_short: str = "Forecast"
    semantic_id: str = _sid("Forecast")
    description: str = "Whether it was planned from what the line is expected to be like, with orders still to run before it."
    value_type: str = "xs:boolean"
    value: str = "false"


class ChangeoverPlannedAt(Property):
    id_short: str = "PlannedAt"
    semantic_id: str = _sid("PlannedAt")
    description: str = "When it was planned."
    value_type: str = "xs:dateTime"


class ChangeoverApprovedAt(Property):
    id_short: str = "ApprovedAt"
    semantic_id: str = _sid("ApprovedAt")
    description: str = "When a person approved it."
    value_type: str = "xs:dateTime"


class ChangeoverStartedAt(Property):
    id_short: str = "StartedAt"
    semantic_id: str = _sid("StartedAt")
    description: str = "When the executor was given it."
    value_type: str = "xs:dateTime"


class ChangeoverEndedAt(Property):
    id_short: str = "EndedAt"
    semantic_id: str = _sid("EndedAt")
    description: str = "When it ended."
    value_type: str = "xs:dateTime"


class ChangeoverResult(Property):
    id_short: str = "Result"
    semantic_id: str = _sid("Result")
    description: str = "How it stands: " + ", ".join(CHANGEOVER_RESULTS) + "."
    value: str = "Planned"


class ChangeoverReasons(StringList):
    id_short: str = "Reasons"
    semantic_id: str = _sid("Reasons")
    description: str = "Why it cannot be done, or failed."
    type_value_list_element: str = "Property"
    value_type_list_element: str = "xs:string"


ChangeoverHolds_t: TypeAlias = ChangeoverHolds
ChangeoverForecast_t: TypeAlias = ChangeoverForecast
ChangeoverResult_t: TypeAlias = ChangeoverResult


class Changeover(Submodel):
    id_short: str = "Changeover"
    semantic_id: str = SM_CHANGEOVER
    description: str = "What is done to the line before the order; only the order manager writes it (plan D85)."
    Configuration: Optional[ChangeoverConfiguration] = None
    Process: Optional[ChangeoverProcess] = None
    Steps: Optional[ChangeoverSteps] = None
    Holds: ChangeoverHolds_t = ChangeoverHolds()
    Forecast: ChangeoverForecast_t = ChangeoverForecast()
    PlannedAt: Optional[ChangeoverPlannedAt] = None
    ApprovedAt: Optional[ChangeoverApprovedAt] = None
    StartedAt: Optional[ChangeoverStartedAt] = None
    EndedAt: Optional[ChangeoverEndedAt] = None
    Result: ChangeoverResult_t = ChangeoverResult()
    Reasons: Optional[ChangeoverReasons] = None


__all__ = [n for n in dir() if n.startswith(("Changeover", "Holds", "Module"))] + ["CHANGEOVER_RESULTS"]
