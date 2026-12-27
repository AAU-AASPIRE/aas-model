"""
The deviations of an order (plan D66, 4.18): what went wrong while it was made, one record per task that failed.

    Deviations                    only the order manager writes it, from what the executor recorded
    └── Records                   SML of Deviation, oldest first
        └── Deviation
            ├── DeviationId       its IRI (<task IRI>/deviation), the subject of its facts in the state store
            ├── State             Open, Approved (its recovery, by a person), Closed (vocabulary 0.31)
            ├── RaisedAt          when the task failed (xs:dateTime)
            ├── Task              the task that failed (its IRI, D50): the trace id of its evidence (Variables/Log, 17.10)
            ├── Unit              the unit it was making; none for a task that makes none (a readiness task)
            ├── Concerns          SML: what is left in question: the unit, the resources
            ├── Closure           how it was closed: At, and either ClosedWith (the recovery of the line that put it right, D88:
            │                     the order's Recoveries) or Reason (a person closed it without one, with StillOpen: what
            │                     they were told was not in order)
            ├── Recovery          in an order from before D88: how this one was put right, on its own: Process, InPlace, Steps,
            │                     PlannedAt, ApprovedAt, StartedAt, EndedAt, Result (ClosedWith then: another deviation whose
            │                     recovery put it right too)
            └── Cause             the step that failed: Node, Capability, Resource, and as they are known Check (the
                                  condition that did not hold), CallStatus, Error, Message, Invocation

The state store holds what conditions and goals ask of a deviation (``lab:DeviationState``, ``lab:Concerns``); this is
the record of it, kept with the order as its trace is. The evidence itself stays in the trace: the Task selects its
spans, the Node (and the Invocation) the step among them.
"""

from __future__ import annotations

from typing import ClassVar, List, Optional, TypeAlias

from aas_pydantic import Property, ReferenceElement, Submodel, SubmodelElementCollection, SubmodelElementList

from aas_model.constants import DEVIATION, LAB, SM_DEVIATIONS
from aas_model.submodel_templates.aid.elements import StringList

DEVIATION_STATES = ("Open", "Approved", "Closed")


def _sid(name: str) -> str:
    return f"{DEVIATION}/{name}/1/0"


class DeviationId(Property):
    id_short: str = "DeviationId"
    semantic_id: str = _sid("DeviationId")
    description: str = "The deviation's IRI: its task's, with /deviation; the subject of its facts in the state store."
    value_type: str = "xs:anyURI"

DeviationId_t: TypeAlias = DeviationId


class DeviationState(Property):
    id_short: str = "State"
    semantic_id: str = _sid("State")
    supplemental_semantic_ids: List[str] = [f"{LAB}DeviationState"]
    description: str = "Where it stands: " + ", ".join(DEVIATION_STATES) + "."
    value: str = "Open"


class DeviationRaisedAt(Property):
    id_short: str = "RaisedAt"
    semantic_id: str = _sid("RaisedAt")
    description: str = "When the task failed."
    value_type: str = "xs:dateTime"


class DeviationTask(Property):
    id_short: str = "Task"
    semantic_id: str = _sid("Task")
    description: str = "The IRI of the task that failed (D50): what its trace, the evidence, is kept under."
    value_type: str = "xs:anyURI"


class DeviationUnit(Property):
    id_short: str = "Unit"
    semantic_id: str = _sid("Unit")
    description: str = "The IRI of the unit the task was making; none for a task that makes none."
    value_type: str = "xs:anyURI"


class DeviationConcerns(StringList):
    id_short: str = "Concerns"
    semantic_id: str = _sid("Concerns")
    supplemental_semantic_ids: List[str] = [f"{LAB}Concerns"]
    description: str = "What it leaves in question: the unit (its IRI) and the resources (their AAS ids)."
    type_value_list_element: str = "Property"
    value_type_list_element: str = "xs:string"

DeviationConcerns_t: TypeAlias = DeviationConcerns


class CauseNode(Property):
    id_short: str = "Node"
    semantic_id: str = _sid("Node")
    description: str = "The step that failed, as the trace names it (exec_node's node)."


class CauseCapability(Property):
    id_short: str = "Capability"
    semantic_id: str = _sid("Capability")
    description: str = "The capability the step ran: its container's path in the resource's AAS."


class CauseResource(ReferenceElement):
    id_short: str = "Resource"
    semantic_id: str = _sid("Resource")
    description: str = "The resource the step ran on (its AAS)."


class CauseCheck(Property):
    id_short: str = "Check"
    semantic_id: str = _sid("Check")
    description: str = "The kind of the condition that did not hold (Pre, Post, Await, ...): the trace has what the store held."


class CauseCallStatus(Property):
    id_short: str = "CallStatus"
    semantic_id: str = _sid("CallStatus")
    description: str = "How the step's call ended (SkillFailed, PreconditionFailed, TimedOut, ...)."


class CauseError(Property):
    id_short: str = "Error"
    semantic_id: str = _sid("Error")
    description: str = "The error the skill named."


class CauseMessage(Property):
    id_short: str = "Message"
    semantic_id: str = _sid("Message")
    description: str = "What the executor said of the failure."


class CauseInvocation(Property):
    id_short: str = "Invocation"
    semantic_id: str = _sid("Invocation")
    description: str = "The IRI of the step's call, in the executor's journal and its trace."
    value_type: str = "xs:anyURI"


class DeviationCause(SubmodelElementCollection):
    """The step the task failed in, as far as the executor knows it."""
    id_short: str = "Cause"
    semantic_id: str = _sid("Cause")
    Node: Optional[CauseNode] = None
    Capability: Optional[CauseCapability] = None
    Resource: Optional[CauseResource] = None
    Check: Optional[CauseCheck] = None
    CallStatus: Optional[CauseCallStatus] = None
    Error: Optional[CauseError] = None
    Message: Optional[CauseMessage] = None
    Invocation: Optional[CauseInvocation] = None


class RecoveryProcess(ReferenceElement):
    id_short: str = "Process"
    semantic_id: str = _sid("RecoveryProcess")
    description: str = "The Process AAS planned for it; none where nothing was left to put right."


class RecoveryInPlace(Property):
    id_short: str = "InPlace"
    semantic_id: str = _sid("RecoveryInPlace")
    description: str = "Whether the unit is removed where the carrier stands, not at the service point."
    value_type: str = "xs:boolean"
    value: str = "false"


class RecoverySteps(StringList):
    id_short: str = "Steps"
    semantic_id: str = _sid("RecoverySteps")
    description: str = "What the plan does, in order, as the person who approved it saw it: <resource>: <capability>."
    type_value_list_element: str = "Property"
    value_type_list_element: str = "xs:string"


class RecoveryPlannedAt(Property):
    id_short: str = "PlannedAt"
    semantic_id: str = _sid("RecoveryPlannedAt")
    description: str = "When it was planned."
    value_type: str = "xs:dateTime"


class RecoveryApprovedAt(Property):
    id_short: str = "ApprovedAt"
    semantic_id: str = _sid("RecoveryApprovedAt")
    description: str = "When a person approved it."
    value_type: str = "xs:dateTime"


class RecoveryStartedAt(Property):
    id_short: str = "StartedAt"
    semantic_id: str = _sid("RecoveryStartedAt")
    description: str = "When the executor was given it."
    value_type: str = "xs:dateTime"


class RecoveryEndedAt(Property):
    id_short: str = "EndedAt"
    semantic_id: str = _sid("RecoveryEndedAt")
    description: str = "When it ended."
    value_type: str = "xs:dateTime"


class RecoveryResult(Property):
    id_short: str = "Result"
    semantic_id: str = _sid("RecoveryResult")
    description: str = "How it stands: Planned, Declined, Running, Succeeded or Failed."
    value: str = "Planned"


class DeviationRecovery(SubmodelElementCollection):
    """The recovery of this one deviation (D66 (5)), as orders from before D88 have it: since then the whole line is brought back at
    once, and the order keeps that in its Recoveries."""
    id_short: str = "Recovery"
    semantic_id: str = _sid("Recovery")
    Process: Optional[RecoveryProcess] = None
    InPlace: RecoveryInPlace = RecoveryInPlace()
    Steps: RecoverySteps = RecoverySteps()
    PlannedAt: Optional[RecoveryPlannedAt] = None
    ApprovedAt: Optional[RecoveryApprovedAt] = None
    StartedAt: Optional[RecoveryStartedAt] = None
    EndedAt: Optional[RecoveryEndedAt] = None
    Result: RecoveryResult = RecoveryResult()


class ClosureAt(Property):
    id_short: str = "At"
    semantic_id: str = _sid("ClosureAt")
    description: str = "When it was closed."
    value_type: str = "xs:dateTime"


class ClosureReason(Property):
    id_short: str = "Reason"
    semantic_id: str = _sid("ClosureReason")
    description: str = "Why a person closed it without a recovery, in their words."


class ClosureStillOpen(StringList):
    id_short: str = "StillOpen"
    semantic_id: str = _sid("ClosureStillOpen")
    description: str = "What the state still showed not in order when a person closed it, as they were told; none if nothing."
    type_value_list_element: str = "Property"
    value_type_list_element: str = "xs:string"


class ClosedWith(Property):
    id_short: str = "ClosedWith"
    semantic_id: str = _sid("ClosedWith")
    description: str = "What put it right: the IRI of the line's recovery (Recoveries, D88); in a record from before, of the deviation whose recovery did."
    value_type: str = "xs:anyURI"


ClosedWith_t: TypeAlias = ClosedWith


class DeviationClosure(SubmodelElementCollection):
    """How it was closed, where not by a recovery of its own."""
    id_short: str = "Closure"
    semantic_id: str = _sid("Closure")
    At: ClosureAt = ClosureAt()
    Reason: Optional[ClosureReason] = None
    StillOpen: Optional[ClosureStillOpen] = None
    ClosedWith: Optional[ClosedWith_t] = None


class Deviation(SubmodelElementCollection):
    """One deviation: a task of the order that failed."""
    semantic_id: str = _sid("Deviation")
    supplemental_semantic_ids: List[str] = [f"{LAB}Deviation"]
    DeviationId: DeviationId_t = DeviationId()
    State: DeviationState = DeviationState()
    RaisedAt: DeviationRaisedAt = DeviationRaisedAt()
    Task: DeviationTask = DeviationTask()
    Unit: Optional[DeviationUnit] = None
    Concerns: DeviationConcerns_t = DeviationConcerns()
    Recovery: Optional[DeviationRecovery] = None
    Closure: Optional[DeviationClosure] = None
    Cause: Optional[DeviationCause] = None


class DeviationRecords(SubmodelElementList):
    id_short: str = "Records"
    semantic_id: str = _sid("Records")
    description: str = "The order's deviations, oldest first."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("Deviation")
    order_relevant: bool = True
    item_type: ClassVar = Deviation
    value: List[Deviation] = []


class Deviations(Submodel):
    id_short: str = "Deviations"
    semantic_id: str = SM_DEVIATIONS
    description: str = ("What went wrong while the order was made, one record per task that failed, with where its evidence "
                        "is in the order's trace (plan D66); only the order manager writes it.")
    Records: DeviationRecords = DeviationRecords()
