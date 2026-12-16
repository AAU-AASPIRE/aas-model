"""
The order's submodels (plan D56, 4.16 gap 1): what is asked, and where the order stands.

    OrderInformation          what the order asks, written when it is created and not changed after
    ├── OrderNumber           the business's number for it
    ├── Line                  optional: the production line to make it on (its AAS)
    ├── DueDate               optional: by when (xs:dateTime)
    ├── Priority              optional: a higher one first (xs:int, 0 the default)
    ├── Instances             optional: how many units at once (xs:int, 0: the backend's choice)
    └── OrderLines            SML: one OrderLine per product type
        └── OrderLine         ProductType (its AAS), Quantity, optionally the Process AAS it runs (pinned, with its
                              RecipeRevision; else the order manager plans one, D56 (1)) and its Sampling (D56 (3))
    OrderStatus               where the order stands; only the order manager writes it (D56 (1))
    ├── State                 Created, Planning, Checked, Scheduled, Released, Running, Finished; Refused, Aborted, Held
    ├── Progress              Admitted, Running, Finished, Failed: the units so far
    ├── Reasons               SML: why it was refused or stopped
    ├── Warnings              SML: what the checks found that does not stop it
    └── History               SML of Entry: State, At (xs:dateTime), Note

An order names no nests: the stations own theirs, and a unit starts in the supply nest that holds the material its
product's bill of material names (D57). The unit's goal is generated from the product's steps (D51 (3)); an order may
still carry a hand-written Goal (the batch's, ``submodel_templates.batch.Goal``). Units are not listed: each task mints
the IRI of the unit it makes (D35).
"""

from __future__ import annotations

from typing import ClassVar, List, Optional, TypeAlias

from aas_pydantic import Property, ReferenceElement, Submodel, SubmodelElementCollection, SubmodelElementList

from aas_model.constants import ORDER, SM_ORDER_INFORMATION, SM_ORDER_STATUS
from aas_model.submodel_templates.aid.elements import StringList


def _sid(name: str) -> str:
    return f"{ORDER}/{name}/1/0"


STATES = ("Created", "Planning", "Checked", "Scheduled", "Released", "Running", "Finished", "Refused", "Aborted", "Held")
SAMPLING_KINDS = ("All", "Every", "Rate")
SAMPLING_METHODS = ("Systematic", "Random")


# ── OrderInformation ─────────────────────────────────────────────────────────

class OrderNumber(Property):
    id_short: str = "OrderNumber"
    semantic_id: str = _sid("OrderNumber")
    description: str = "The business's number for the order."

OrderNumber_t: TypeAlias = OrderNumber


class OrderProductionLine(ReferenceElement):
    id_short: str = "Line"
    semantic_id: str = _sid("Line")
    description: str = "The production line to make the order on (its AAS)."


class OrderDueDate(Property):
    id_short: str = "DueDate"
    semantic_id: str = _sid("DueDate")
    description: str = "By when the order is to be finished."
    value_type: str = "xs:dateTime"


class OrderPriority(Property):
    id_short: str = "Priority"
    semantic_id: str = _sid("Priority")
    description: str = "Which order goes first: a higher priority first; 0 the default."
    value_type: str = "xs:int"


class OrderInstances(Property):
    id_short: str = "Instances"
    semantic_id: str = _sid("Instances")
    description: str = "How many units are made at once; 0: the backend's choice."
    value_type: str = "xs:int"


class OrderLineProductType(ReferenceElement):
    id_short: str = "ProductType"
    semantic_id: str = _sid("ProductType")
    description: str = "The product type AAS the line makes units of."

OrderLineProductType_t: TypeAlias = OrderLineProductType


class OrderLineQuantity(Property):
    id_short: str = "Quantity"
    semantic_id: str = _sid("Quantity")
    description: str = "How many units the line is to make."
    value_type: str = "xs:int"

OrderLineQuantity_t: TypeAlias = OrderLineQuantity


class OrderLineProcess(ReferenceElement):
    id_short: str = "Process"
    semantic_id: str = _sid("Process")
    description: str = ("The Process AAS the line runs: pinned when the order is created (an approved master recipe, gap 2), "
                        "else the one the order manager planned for it.")


class OrderLineRecipeRevision(Property):
    id_short: str = "RecipeRevision"
    semantic_id: str = _sid("RecipeRevision")
    description: str = "The revision of the Process AAS the line runs (its ProcessInformation's RecipeRevision)."


class SamplingKind(Property):
    id_short: str = "Kind"
    semantic_id: str = _sid("SamplingKind")
    description: str = "Which units are sampled: All, Every (every n-th, from Offset) or Rate (a share, by Method)."
    value: str = "All"


class SamplingEvery(Property):
    id_short: str = "Every"
    semantic_id: str = _sid("SamplingEvery")
    description: str = "Every n-th unit is sampled (Kind Every)."
    value_type: str = "xs:int"


class SamplingOffset(Property):
    id_short: str = "Offset"
    semantic_id: str = _sid("SamplingOffset")
    description: str = "The index of the first sampled unit, from 0 (Kind Every)."
    value_type: str = "xs:int"


class SamplingRate(Property):
    id_short: str = "Rate"
    semantic_id: str = _sid("SamplingRate")
    description: str = "The share of units sampled, from 0 to 1 (Kind Rate)."
    value_type: str = "xs:double"


class SamplingMethod(Property):
    id_short: str = "Method"
    semantic_id: str = _sid("SamplingMethod")
    description: str = "How a Rate picks units: Systematic (evenly spread) or Random (by Seed)."


class SamplingSeed(Property):
    id_short: str = "Seed"
    semantic_id: str = _sid("SamplingSeed")
    description: str = "The seed of a Random Rate, so the same units are picked again."
    value_type: str = "xs:int"


class Sampling(SubmodelElementCollection):
    """Which units of the line are sampled (plan D56 (3)): the order manager sets each unit's ``Sampled`` at release
    from it and the unit's index, and the product's goal says what a sampled unit must also pass."""
    id_short: str = "Sampling"
    semantic_id: str = _sid("Sampling")
    Kind: SamplingKind = SamplingKind()
    Every: Optional[SamplingEvery] = None
    Offset: Optional[SamplingOffset] = None
    Rate: Optional[SamplingRate] = None
    Method: Optional[SamplingMethod] = None
    Seed: Optional[SamplingSeed] = None

Sampling_t: TypeAlias = Sampling


class OrderLine(SubmodelElementCollection):
    """One product type and how many of it (D51's bill of products), with the process it runs and its sampling."""
    semantic_id: str = _sid("OrderLine")
    ProductType: OrderLineProductType_t = OrderLineProductType()
    Quantity: OrderLineQuantity_t = OrderLineQuantity()
    Process: Optional[OrderLineProcess] = None
    RecipeRevision: Optional[OrderLineRecipeRevision] = None
    Sampling: Sampling_t = Sampling()


class OrderLines(SubmodelElementList):
    id_short: str = "OrderLines"
    semantic_id: str = _sid("OrderLines")
    description: str = "The order's lines: one product type each, in order."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("OrderLine")
    order_relevant: bool = True
    item_type: ClassVar = OrderLine
    value: List[OrderLine] = []

OrderLines_t: TypeAlias = OrderLines


class OrderInformation(Submodel):
    id_short: str = "OrderInformation"
    semantic_id: str = SM_ORDER_INFORMATION
    description: str = "What the order asks: what to make and how many, on which line, by when; it names no nests (D57)."
    OrderNumber: OrderNumber_t = OrderNumber()
    Line: Optional[OrderProductionLine] = None
    DueDate: Optional[OrderDueDate] = None
    Priority: Optional[OrderPriority] = None
    Instances: Optional[OrderInstances] = None
    OrderLines: OrderLines_t = OrderLines()


# ── OrderStatus ──────────────────────────────────────────────────────────────

class OrderState(Property):
    id_short: str = "State"
    semantic_id: str = _sid("State")
    description: str = "Where the order stands: " + ", ".join(STATES) + "."
    value: str = "Created"

OrderState_t: TypeAlias = OrderState


class ProgressAdmitted(Property):
    id_short: str = "Admitted"
    semantic_id: str = _sid("ProgressAdmitted")
    description: str = "Units admitted so far."
    value_type: str = "xs:int"


class ProgressRunning(Property):
    id_short: str = "Running"
    semantic_id: str = _sid("ProgressRunning")
    description: str = "Units being made."
    value_type: str = "xs:int"


class ProgressFinished(Property):
    id_short: str = "Finished"
    semantic_id: str = _sid("ProgressFinished")
    description: str = "Units finished: delivered or rejected."
    value_type: str = "xs:int"


class ProgressFailed(Property):
    id_short: str = "Failed"
    semantic_id: str = _sid("ProgressFailed")
    description: str = "Units whose task failed."
    value_type: str = "xs:int"


class OrderProgress(SubmodelElementCollection):
    id_short: str = "Progress"
    semantic_id: str = _sid("Progress")
    description: str = "The order's units so far."
    Admitted: Optional[ProgressAdmitted] = None
    Running: Optional[ProgressRunning] = None
    Finished: Optional[ProgressFinished] = None
    Failed: Optional[ProgressFailed] = None

OrderProgress_t: TypeAlias = OrderProgress


class OrderReasons(StringList):
    id_short: str = "Reasons"
    semantic_id: str = _sid("Reasons")
    description: str = "Why the order was refused or stopped."
    type_value_list_element: str = "Property"
    value_type_list_element: str = "xs:string"


class OrderWarnings(StringList):
    id_short: str = "Warnings"
    semantic_id: str = _sid("Warnings")
    description: str = "What the checks found that does not stop the order."
    type_value_list_element: str = "Property"
    value_type_list_element: str = "xs:string"


class HistoryState(Property):
    id_short: str = "State"
    semantic_id: str = _sid("State")


class HistoryAt(Property):
    id_short: str = "At"
    semantic_id: str = _sid("At")
    value_type: str = "xs:dateTime"


class HistoryNote(Property):
    id_short: str = "Note"
    semantic_id: str = _sid("Note")


class HistoryEntry(SubmodelElementCollection):
    """The order moved to State At, with a Note."""
    semantic_id: str = _sid("HistoryEntry")
    State: HistoryState = HistoryState()
    At: HistoryAt = HistoryAt()
    Note: Optional[HistoryNote] = None


class OrderHistory(SubmodelElementList):
    id_short: str = "History"
    semantic_id: str = _sid("History")
    description: str = "The states the order went through, oldest first."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("HistoryEntry")
    order_relevant: bool = True
    item_type: ClassVar = HistoryEntry
    value: List[HistoryEntry] = []


class OrderStatus(Submodel):
    id_short: str = "OrderStatus"
    semantic_id: str = SM_ORDER_STATUS
    description: str = "Where the order stands; only the order manager writes it (plan D56 (1))."
    State: OrderState_t = OrderState()
    Progress: OrderProgress_t = OrderProgress()
    Reasons: Optional[OrderReasons] = None
    Warnings: Optional[OrderWarnings] = None
    History: Optional[OrderHistory] = None
