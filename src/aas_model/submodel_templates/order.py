"""
The order's submodels (plan D56, 4.16 gap 1): what is asked, and where the order stands.

    OrderInformation          what the order asks, written when it is created and not changed after
    ├── OrderNumber           the business's number for it
    ├── Line                  optional: the production line to make it on (its AAS)
    ├── DueDate               optional: by when (xs:dateTime)
    ├── Priority              optional: a higher one first (xs:int, 0 the default)
    ├── Instances             optional: how many units at once (xs:int, 0: the backend's choice)
    ├── Configuration         optional: the line configuration it is made on (its AAS, D85; none: the one the line has then)
    ├── OrderGoal             optional: when the order is done and fulfilled (4.16 gap 6): Target (AllUnitsEnded, the
    │                         default: every unit ended, delivered or rejected, D51 (6); GoodUnits: as many delivered as
    │                         the Quantity, more started for the rejects), MaxRejectRate, Objective (the scheduler's)
    └── OrderLines            SML: one OrderLine per product type
        └── OrderLine         ProductType (its AAS), Quantity, optionally the Process AAS it runs (pinned, with its
                              RecipeRevision; else the order manager plans one, D56 (1)) and its Sampling (D56 (3))
    OrderStatus               where the order stands; only the order manager writes it (D56 (1))
    ├── State                 Created, Planning, Checked, Scheduled, Released, Running, Finished; Refused, Aborted, Held;
    │                         behind other orders: Queued, and ChangingOver while the line is made ready for it (D85);
    │                         Interrupted: nothing of it runs and units are still to be made: the line is brought back
    │                         (``submodel_templates.recoveries``), then it goes on, Running (D88)
    ├── Position              while it is queued: its place in the queue, 1 the next to run
    ├── Progress              Admitted, Running, Finished, Failed, and of the finished Delivered and Rejected
    ├── Outcome               once ended: Fulfilled or NotFulfilled against the OrderGoal (the Reasons say why not)
    ├── Late                  once ended: whether it ended after its DueDate
    ├── Reasons               SML: why it was refused or stopped
    ├── Warnings              SML: what the checks found that does not stop it
    └── History               SML of Entry: State, At (xs:dateTime), Note
    ControlRecipe             the order's tasks, one per unit (ISA-88's control recipe; 4.16 gaps 4 and 9): written when
    │                         the order is scheduled, filled in as its tasks run
    ├── Process               the Process AAS the tasks instantiate (its master recipe), RecipeRevision
    └── Tasks                 SML of Task: Index (the unit's place in its order line, from 0), OrderLine (from 0),
                              Sampled, Status, and once known Task (its IRI, D50), Unit (the unit's IRI, D35),
                              SourceSlot, Bindings (role → instance, D53 (5)), PlannedStart and PlannedEnd (the schedule)

    Changeover                what is done to the line before it (D85): ``submodel_templates.changeover``

    Recoveries                how the line was brought back for it after something failed (D88): ``submodel_templates.recoveries``

    Eligibility               who can make it (plan D76): written when the order is checked, by the one matcher
    ├── Steps                 SML of StepEligibility: per product step and resource offering its capability: Step (the
    │                         step's NodeId), Required (the capability's meaning), Resource, Capability (idShort path), Eligible, Reasons (why not)
    └── Roles                 SML of RoleEligibility: per role of the Process AAS: Role, Instances (the scheduler's choice)

An order names no nests: the modules own theirs, and a unit starts in the supply nest that holds the material its
product's bill of material names (D57). The unit's goal is generated from the product's steps (D51 (3)); an order may
still carry a hand-written Goal (the batch's, ``submodel_templates.batch.Goal``). Units are not listed: each task mints
the IRI of the unit it makes (D35).
"""

from __future__ import annotations

from typing import ClassVar, List, Optional, TypeAlias

from aas_pydantic import Property, ReferenceElement, Submodel, SubmodelElementCollection, SubmodelElementList

from aas_model.constants import ORDER, SM_CONTROL_RECIPE, SM_ELIGIBILITY, SM_ORDER_INFORMATION, SM_ORDER_STATUS
from aas_model.submodel_templates.aid.elements import StringList


def _sid(name: str) -> str:
    return f"{ORDER}/{name}/1/0"


STATES = ("Created", "Planning", "Checked", "Scheduled", "Queued", "ChangingOver", "Released", "Running", "Finished", "Refused",
          "Aborted", "Held", "Interrupted")
SAMPLING_KINDS = ("All", "Every", "Rate")
SAMPLING_METHODS = ("Systematic", "Random")
TASK_STATES = ("Scheduled", "Released", "Running", "Delivered", "Rejected", "Finished", "Failed", "Aborted")
GOAL_TARGETS = ("AllUnitsEnded", "GoodUnits")
OBJECTIVES = ("Makespan", "Tardiness")
OUTCOMES = ("Fulfilled", "NotFulfilled")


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


class OrderConfiguration(ReferenceElement):
    id_short: str = "Configuration"
    semantic_id: str = _sid("Configuration")
    description: str = "The line configuration the order is made on (its AAS); left out: the one the line has when its turn comes."


class OrderController(Property):
    id_short: str = "Controller"
    semantic_id: str = _sid("Controller")
    description: str = "Who runs the order: bt (bt-controller, the behaviour trees) or mas (the agents); left out: bt."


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


class GoalTarget(Property):
    id_short: str = "Target"
    semantic_id: str = _sid("GoalTarget")
    description: str = ("When the order is done: AllUnitsEnded (every unit it started ended, delivered or rejected; D51 (6)) "
                        "or GoodUnits (as many units delivered as the Quantity; more are started for the rejected ones).")
    value: str = "AllUnitsEnded"


class GoalMaxRejectRate(Property):
    id_short: str = "MaxRejectRate"
    semantic_id: str = _sid("GoalMaxRejectRate")
    description: str = "The share of rejected units, from 0 to 1, above which the order is not fulfilled."
    value_type: str = "xs:double"


class GoalObjective(Property):
    id_short: str = "Objective"
    semantic_id: str = _sid("GoalObjective")
    description: str = "What the scheduler minimizes for the order: Makespan or Tardiness (against its DueDate)."


class OrderGoal(SubmodelElementCollection):
    """When the order is done and when it is fulfilled (4.16 gap 6): the order's level, above each unit's goal (the
    product's steps, then delivered, or rejected; D57). The order manager judges it; the scheduler reads its Objective."""
    id_short: str = "OrderGoal"
    semantic_id: str = _sid("OrderGoal")
    Target: GoalTarget = GoalTarget()
    MaxRejectRate: Optional[GoalMaxRejectRate] = None
    Objective: Optional[GoalObjective] = None

OrderGoal_t: TypeAlias = OrderGoal


class OrderInformation(Submodel):
    id_short: str = "OrderInformation"
    semantic_id: str = SM_ORDER_INFORMATION
    description: str = "What the order asks: what to make and how many, on which line, by when; it names no nests (D57)."
    OrderNumber: OrderNumber_t = OrderNumber()
    Line: Optional[OrderProductionLine] = None
    DueDate: Optional[OrderDueDate] = None
    Priority: Optional[OrderPriority] = None
    Instances: Optional[OrderInstances] = None
    Configuration: Optional[OrderConfiguration] = None
    Controller: Optional[OrderController] = None
    OrderGoal: Optional[OrderGoal_t] = None
    OrderLines: OrderLines_t = OrderLines()


# ── OrderStatus ──────────────────────────────────────────────────────────────

class OrderState(Property):
    id_short: str = "State"
    semantic_id: str = _sid("State")
    description: str = "Where the order stands: " + ", ".join(STATES) + "."
    value: str = "Created"

OrderState_t: TypeAlias = OrderState


class OrderPosition(Property):
    id_short: str = "Position"
    semantic_id: str = _sid("Position")
    description: str = "While the order is queued: its place in the queue, 1 the next to run."
    value_type: str = "xs:int"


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


class ProgressDelivered(Property):
    id_short: str = "Delivered"
    semantic_id: str = _sid("ProgressDelivered")
    description: str = "Finished units delivered (lab:Delivered, D57)."
    value_type: str = "xs:int"


class ProgressRejected(Property):
    id_short: str = "Rejected"
    semantic_id: str = _sid("ProgressRejected")
    description: str = "Finished units rejected (lab:Rejected)."
    value_type: str = "xs:int"


class OrderProgress(SubmodelElementCollection):
    id_short: str = "Progress"
    semantic_id: str = _sid("Progress")
    description: str = "The order's units so far."
    Admitted: Optional[ProgressAdmitted] = None
    Running: Optional[ProgressRunning] = None
    Finished: Optional[ProgressFinished] = None
    Failed: Optional[ProgressFailed] = None
    Delivered: Optional[ProgressDelivered] = None
    Rejected: Optional[ProgressRejected] = None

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


class OrderOutcome(Property):
    id_short: str = "Outcome"
    semantic_id: str = _sid("Outcome")
    description: str = "Once the order ended: " + " or ".join(OUTCOMES) + " against its OrderGoal; the Reasons say why not."


class OrderLate(Property):
    id_short: str = "Late"
    semantic_id: str = _sid("Late")
    description: str = "Once the order ended: whether it ended after its DueDate."
    value_type: str = "xs:boolean"


class OrderStatus(Submodel):
    id_short: str = "OrderStatus"
    semantic_id: str = SM_ORDER_STATUS
    description: str = "Where the order stands; only the order manager writes it (plan D56 (1))."
    State: OrderState_t = OrderState()
    Position: Optional[OrderPosition] = None
    Progress: OrderProgress_t = OrderProgress()
    Outcome: Optional[OrderOutcome] = None
    Late: Optional[OrderLate] = None
    Reasons: Optional[OrderReasons] = None
    Warnings: Optional[OrderWarnings] = None
    History: Optional[OrderHistory] = None


# ── ControlRecipe ────────────────────────────────────────────────────────────

class RecipeProcess(ReferenceElement):
    id_short: str = "Process"
    semantic_id: str = _sid("RecipeProcess")
    description: str = "The Process AAS the tasks instantiate: the master recipe (its precedence graph, D54)."


class ControlRecipeRevision(Property):
    id_short: str = "RecipeRevision"
    semantic_id: str = _sid("RecipeRevision")
    description: str = "The revision of that Process AAS."


class TaskIndex(Property):
    id_short: str = "Index"
    semantic_id: str = _sid("TaskIndex")
    description: str = "The unit's place in its order line, from 0: what sampling counts and a trace names it by."
    value_type: str = "xs:int"


class TaskOrderLine(Property):
    id_short: str = "OrderLine"
    semantic_id: str = _sid("TaskOrderLine")
    description: str = "The order line the unit is of, from 0."
    value_type: str = "xs:int"


class TaskSampled(Property):
    id_short: str = "Sampled"
    semantic_id: str = _sid("TaskSampled")
    supplemental_semantic_ids: List[str] = ["https://smartproductionlab.aau.dk/semantics/Sampled"]
    description: str = "Whether the unit is sampled (its line's Sampling and its Index, D56 (3)): the unit's Sampled fact."
    value_type: str = "xs:boolean"


class TaskStatus(Property):
    id_short: str = "Status"
    semantic_id: str = _sid("TaskStatus")
    description: str = "Where the task stands: " + ", ".join(TASK_STATES) + "."
    value: str = "Scheduled"


class TaskIri(Property):
    id_short: str = "Task"
    semantic_id: str = _sid("TaskIri")
    description: str = "The task's IRI (D50): the Session its calls carry, what its trace is kept under."
    value_type: str = "xs:anyURI"


class TaskUnit(Property):
    id_short: str = "Unit"
    semantic_id: str = _sid("TaskUnit")
    description: str = "The IRI of the unit the task makes (urn:uuid:<uuid>, D35)."
    value_type: str = "xs:anyURI"


class TaskSourceSlot(Property):
    id_short: str = "SourceSlot"
    semantic_id: str = _sid("TaskSourceSlot")
    description: str = "The slot of the supply nest the unit is taken from (the scheduler's, D51 (5))."
    value_type: str = "xs:int"


class BindingRole(ReferenceElement):
    id_short: str = "Role"
    semantic_id: str = _sid("BindingRole")
    description: str = "A role of the Process AAS's process structure."


class BindingInstance(ReferenceElement):
    id_short: str = "Instance"
    semantic_id: str = _sid("BindingInstance")
    description: str = "The resource AAS that fills the role for this task."


class TaskBinding(SubmodelElementCollection):
    """A role of the process filled by an instance for this task (D53 (5))."""
    semantic_id: str = _sid("TaskBinding")
    Role: BindingRole = BindingRole()
    Instance: BindingInstance = BindingInstance()


class TaskBindings(SubmodelElementList):
    id_short: str = "Bindings"
    semantic_id: str = _sid("TaskBindings")
    description: str = "Which instance fills each role for this task; a role left out the executor fills."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("TaskBinding")
    order_relevant: bool = False
    item_type: ClassVar = TaskBinding
    value: List[TaskBinding] = []


class TaskPlannedStart(Property):
    id_short: str = "PlannedStart"
    semantic_id: str = _sid("TaskPlannedStart")
    description: str = "When the schedule starts the task."
    value_type: str = "xs:dateTime"


class TaskPlannedEnd(Property):
    id_short: str = "PlannedEnd"
    semantic_id: str = _sid("TaskPlannedEnd")
    description: str = "When the schedule has the task end."
    value_type: str = "xs:dateTime"


class RecipeTask(SubmodelElementCollection):
    """One task of the order: one unit of one order line."""
    semantic_id: str = _sid("Task")
    Index: TaskIndex = TaskIndex()
    OrderLine: TaskOrderLine = TaskOrderLine(value="0")
    Sampled: TaskSampled = TaskSampled(value="false")
    Status: TaskStatus = TaskStatus()
    Task: Optional[TaskIri] = None
    Unit: Optional[TaskUnit] = None
    SourceSlot: Optional[TaskSourceSlot] = None
    Bindings: Optional[TaskBindings] = None
    PlannedStart: Optional[TaskPlannedStart] = None
    PlannedEnd: Optional[TaskPlannedEnd] = None


class RecipeTasks(SubmodelElementList):
    id_short: str = "Tasks"
    semantic_id: str = _sid("Tasks")
    description: str = "The order's tasks, by order line and index."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("Task")
    order_relevant: bool = True
    item_type: ClassVar = RecipeTask
    value: List[RecipeTask] = []


class ControlRecipe(Submodel):
    id_short: str = "ControlRecipe"
    semantic_id: str = SM_CONTROL_RECIPE
    description: str = ("The order's tasks, one per unit (ISA-88's control recipe): written when the order is scheduled, "
                        "filled in as they run.")
    Process: Optional[RecipeProcess] = None
    RecipeRevision: Optional[ControlRecipeRevision] = None
    Tasks: RecipeTasks = RecipeTasks()


# ── Eligibility (plan D76) ───────────────────────────────────────────────────

class EligibilityStep(Property):
    id_short: str = "Step"
    semantic_id: str = _sid("Eligibility/Step")
    description: str = "The product's step: its NodeId in the Production Sequence."


class EligibilityRequired(Property):
    id_short: str = "Required"
    semantic_id: str = _sid("Eligibility/Required")
    description: str = "The capability the step requires: its meaning."


class EligibilityResource(ReferenceElement):
    id_short: str = "Resource"
    semantic_id: str = _sid("Eligibility/Resource")
    description: str = "The resource that offers the step's capability (its AAS)."


class EligibilityCapability(Property):
    id_short: str = "Capability"
    semantic_id: str = _sid("Eligibility/Capability")
    description: str = "The offered capability: its idShort path in the resource's Capability Description."


class Eligible(Property):
    id_short: str = "Eligible"
    semantic_id: str = _sid("Eligibility/Eligible")
    value_type: str = "xs:boolean"
    description: str = "Whether it meets every property the product requires of the step."


class EligibilityReasons(StringList):
    id_short: str = "Reasons"
    semantic_id: str = _sid("Eligibility/Reasons")
    description: str = "Why it does not: each required property that is not met, or that the resource does not state."
    type_value_list_element: str = "Property"
    value_type_list_element: str = "xs:string"


class StepEligibility(SubmodelElementCollection):
    semantic_id: str = _sid("StepEligibility")
    Step: EligibilityStep
    Required: EligibilityRequired
    Resource: EligibilityResource
    Capability: EligibilityCapability
    Eligible: Eligible
    Reasons: Optional[EligibilityReasons] = None


class EligibilitySteps(SubmodelElementList):
    id_short: str = "Steps"
    semantic_id: str = _sid("Eligibility/Steps")
    description: str = "Per product step, each resource that offers its capability and whether it can carry the step out."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("StepEligibility")
    order_relevant: bool = False
    item_type: ClassVar = StepEligibility
    value: List[StepEligibility] = []


class EligibilityRole(Property):
    id_short: str = "Role"
    semantic_id: str = _sid("Eligibility/Role")
    description: str = "The role's name in the Process AAS's process structure."


class EligibilityInstance(ReferenceElement):
    semantic_id: str = _sid("Eligibility/Instance")


class EligibilityInstances(SubmodelElementList):
    id_short: str = "Instances"
    semantic_id: str = _sid("Eligibility/Instances")
    description: str = "The instances that may fill the role; which one does, and when, is the scheduler's."
    type_value_list_element: str = "ReferenceElement"
    semantic_id_list_element: str = _sid("Eligibility/Instance")
    order_relevant: bool = False
    item_type: ClassVar = EligibilityInstance
    value: List[EligibilityInstance] = []


class RoleEligibility(SubmodelElementCollection):
    semantic_id: str = _sid("RoleEligibility")
    Role: EligibilityRole
    Instances: EligibilityInstances


class EligibilityRoles(SubmodelElementList):
    id_short: str = "Roles"
    semantic_id: str = _sid("Eligibility/Roles")
    description: str = "Per role of the order's Process AAS, the instances that may fill it."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("RoleEligibility")
    order_relevant: bool = False
    item_type: ClassVar = RoleEligibility
    value: List[RoleEligibility] = []


class Eligibility(Submodel):
    id_short: str = "Eligibility"
    semantic_id: str = SM_ELIGIBILITY
    description: str = ("Who can make the order (plan D76): what the matcher found when it was checked. The Process AAS names "
                        "roles only; the scheduler chooses among the instances given here.")
    Steps: EligibilitySteps = EligibilitySteps()
    Roles: EligibilityRoles = EligibilityRoles()
