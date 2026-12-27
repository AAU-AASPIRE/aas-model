"""
How the line was brought back for an order (plan D88): the submodel ``Recoveries`` of the Order AAS, one record each time.

    Recoveries                      only the order manager writes it
    └── Records                     SML of Recovery, oldest first
        └── Recovery
            ├── RecoveryId          its IRI (<order>/recoveries/<n>); a deviation it put right names it (Closure/ClosedWith)
            ├── RequestedAt         when a person asked for it: from then on the order begins no unit
            ├── Units               SML of RecoveredUnit: each unit that did not end and is on the line: Unit, Task, HeldBy (what
            │                       it is on or in, as a person confirmed it; none: it is no longer on the line)
            ├── LeftOut             SML: the resources to be left as they are, and those nothing brings back
            ├── InPlace             whether units are taken off where they stand
            ├── Parts               SML of RecoveryPart, in the order they are run: Process (its plan; none where only what a failed
            │                       task still held was let go), Unit (the one it takes off the line, where it is about one), Steps, Result
            ├── PlannedAt, ApprovedAt, StartedAt, EndedAt
            ├── Result              Waiting (for the units that can still end), Asked (where the units are), Planning, Planned,
            │                       Impossible, Running, Succeeded, Failed, Declined
            └── Reasons             SML: why it is impossible, or failed, or has to be approved again

One recovery brings the whole line back to where an order starts from: every unit that did not end off it, every resource with
the values its Knowledge starts with (Initial), but what is set up between orders (``lab:setUp``). A person approves it once; its
parts are tasks of their own, for a task is about one unit at most. Where the order has units not begun yet, it goes on after it.
"""

from __future__ import annotations

from typing import ClassVar, List, Optional, TypeAlias

from aas_pydantic import Property, ReferenceElement, Submodel, SubmodelElementCollection, SubmodelElementList

from aas_model.constants import RECOVERY, SM_RECOVERIES
from aas_model.submodel_templates.aid.elements import StringList

RECOVERY_RESULTS = ("Waiting", "Asked", "Planning", "Planned", "Impossible", "Running", "Succeeded", "Failed", "Declined")
PART_RESULTS = ("Planned", "Running", "Succeeded", "Failed", "NotNeeded")


def _sid(name: str) -> str:
    return f"{RECOVERY}/{name}/1/0"


class RecoveryId(Property):
    id_short: str = "RecoveryId"
    semantic_id: str = _sid("RecoveryId")
    description: str = "Its IRI: the order's, with /recoveries/ and its number."
    value_type: str = "xs:anyURI"


class RecoveryRequestedAt(Property):
    id_short: str = "RequestedAt"
    semantic_id: str = _sid("RequestedAt")
    description: str = "When a person asked for it."
    value_type: str = "xs:dateTime"


class RecoveredUnitIri(Property):
    id_short: str = "Unit"
    semantic_id: str = _sid("RecoveredUnitIri")
    description: str = "The unit (its IRI)."
    value_type: str = "xs:anyURI"


class RecoveredUnitTask(Property):
    id_short: str = "Task"
    semantic_id: str = _sid("RecoveredUnitTask")
    description: str = "The task that made it (its IRI)."
    value_type: str = "xs:anyURI"


class RecoveredUnitHeldBy(ReferenceElement):
    id_short: str = "HeldBy"
    semantic_id: str = _sid("RecoveredUnitHeldBy")
    description: str = "What it is on or in (its AAS), as a person confirmed it; none where it is no longer on the line."


class RecoveredUnit(SubmodelElementCollection):
    """A unit that did not end, and where it is."""
    semantic_id: str = _sid("RecoveredUnit")
    Unit: RecoveredUnitIri = RecoveredUnitIri()
    Task: Optional[RecoveredUnitTask] = None
    HeldBy: Optional[RecoveredUnitHeldBy] = None


class RecoveryUnits(SubmodelElementList):
    id_short: str = "Units"
    semantic_id: str = _sid("Units")
    description: str = "The units that did not end, each where a person confirmed it to be."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("RecoveredUnit")
    order_relevant: bool = True
    item_type: ClassVar = RecoveredUnit
    value: List[RecoveredUnit] = []


class RecoveryLeftOut(StringList):
    id_short: str = "LeftOut"
    semantic_id: str = _sid("LeftOut")
    description: str = "The resources (their AAS ids) left as they are: a person wanted it so, or nothing brings them back."
    type_value_list_element: str = "Property"
    value_type_list_element: str = "xs:string"


class LineRecoveryInPlace(Property):
    id_short: str = "InPlace"
    semantic_id: str = _sid("InPlace")
    description: str = "Whether units are taken off where they stand, not at the service point: only where a person asks for it."
    value_type: str = "xs:boolean"
    value: str = "false"


class PartProcess(ReferenceElement):
    id_short: str = "Process"
    semantic_id: str = _sid("PartProcess")
    description: str = "The Process AAS planned for it; none where only what a failed task still held was let go."


class PartUnit(Property):
    id_short: str = "Unit"
    semantic_id: str = _sid("PartUnit")
    description: str = "The unit it takes off the line (its IRI); none where it is about none."
    value_type: str = "xs:anyURI"


class PartSteps(StringList):
    id_short: str = "Steps"
    semantic_id: str = _sid("PartSteps")
    description: str = "What the plan does, in order, as the person who approved it saw it."
    type_value_list_element: str = "Property"
    value_type_list_element: str = "xs:string"


class PartResult(Property):
    id_short: str = "Result"
    semantic_id: str = _sid("PartResult")
    description: str = "How it stands: " + ", ".join(PART_RESULTS) + "."
    value: str = "Planned"


class RecoveryPart(SubmodelElementCollection):
    """One task of the recovery: about one unit, or about the resources that have none."""
    semantic_id: str = _sid("Part")
    Process: Optional[PartProcess] = None
    Unit: Optional[PartUnit] = None
    Steps: PartSteps = PartSteps()
    Result: PartResult = PartResult()


class RecoveryParts(SubmodelElementList):
    id_short: str = "Parts"
    semantic_id: str = _sid("Parts")
    description: str = "Its tasks, in the order they are run; one approval for all of them."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("Part")
    order_relevant: bool = True
    item_type: ClassVar = RecoveryPart
    value: List[RecoveryPart] = []


class LineRecoveryPlannedAt(Property):
    id_short: str = "PlannedAt"
    semantic_id: str = _sid("PlannedAt")
    description: str = "When it was planned."
    value_type: str = "xs:dateTime"


class LineRecoveryApprovedAt(Property):
    id_short: str = "ApprovedAt"
    semantic_id: str = _sid("ApprovedAt")
    description: str = "When a person approved it."
    value_type: str = "xs:dateTime"


class LineRecoveryStartedAt(Property):
    id_short: str = "StartedAt"
    semantic_id: str = _sid("StartedAt")
    description: str = "When the executor was given its first part."
    value_type: str = "xs:dateTime"


class LineRecoveryEndedAt(Property):
    id_short: str = "EndedAt"
    semantic_id: str = _sid("EndedAt")
    description: str = "When its last part ended."
    value_type: str = "xs:dateTime"


class LineRecoveryResult(Property):
    id_short: str = "Result"
    semantic_id: str = _sid("Result")
    description: str = "How it stands: " + ", ".join(RECOVERY_RESULTS) + "."
    value: str = "Asked"


class LineRecoveryReasons(StringList):
    id_short: str = "Reasons"
    semantic_id: str = _sid("Reasons")
    description: str = "Why it is impossible, failed, or has to be approved again."
    type_value_list_element: str = "Property"
    value_type_list_element: str = "xs:string"


RecoveryId_t: TypeAlias = RecoveryId


class Recovery(SubmodelElementCollection):
    """The line brought back once: asked for, the units confirmed, planned, approved, run."""
    semantic_id: str = _sid("Recovery")
    RecoveryId: RecoveryId_t = RecoveryId()
    RequestedAt: Optional[RecoveryRequestedAt] = None
    Units: RecoveryUnits = RecoveryUnits()
    LeftOut: Optional[RecoveryLeftOut] = None
    InPlace: LineRecoveryInPlace = LineRecoveryInPlace()
    Parts: RecoveryParts = RecoveryParts()
    PlannedAt: Optional[LineRecoveryPlannedAt] = None
    ApprovedAt: Optional[LineRecoveryApprovedAt] = None
    StartedAt: Optional[LineRecoveryStartedAt] = None
    EndedAt: Optional[LineRecoveryEndedAt] = None
    Result: LineRecoveryResult = LineRecoveryResult()
    Reasons: Optional[LineRecoveryReasons] = None


class RecoveryRecords(SubmodelElementList):
    id_short: str = "Records"
    semantic_id: str = _sid("Records")
    description: str = "How the line was brought back for this order, each time, the oldest first."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("Recovery")
    order_relevant: bool = True
    item_type: ClassVar = Recovery
    value: List[Recovery] = []


class Recoveries(Submodel):
    id_short: str = "Recoveries"
    semantic_id: str = SM_RECOVERIES
    description: str = "How the line was brought back for this order after something failed; only the order manager writes it (plan D88)."
    Records: RecoveryRecords = RecoveryRecords()


__all__ = [n for n in dir() if n.startswith(("Recover", "Part", "LineRecovery"))] + ["RECOVERY_RESULTS", "PART_RESULTS"]
