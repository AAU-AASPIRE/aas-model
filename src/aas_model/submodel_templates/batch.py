"""
The batch's submodels (D10, D13, D35): what is made, how many, and the goal every unit is to reach.

A custom (non-IDTA) set of submodels, as the MES writes them::

    BatchInformation          ProductType (the product type AAS), Quantity (how many units), and where the units come
                              from and go (D51 (1)): Source, GoodDestination, RejectDestination (tray AASs)
    Goal
    ├── Subjects              SML, as a capability's: who the goal is about; a UnitSubject is the unit
    ├── Condition             the goal's phase-like container (like Pre): terms, all of which are to hold at the end (an implicit And)
    ├── Constraints           optional: trajectory constraints over the whole plan, PDDL3: Always, Sometime and
    │                         AtMostOnce hold their terms directly (an implicit And); Within its Time beside its terms;
    │                         SometimeBefore and SometimeAfter a named Trigger and Witness
    ├── Preferences           optional: soft goals, each a named SMC holding its condition terms directly (no weight)
    └── Metric                optional: one Minimize or Maximize (an Objective SMC) wrapping its operand: a Formula over
                              total-time, total-cost, the violation count of a preference (a Preference reference),
                              and state, or one reference (total time alone)

Units are not listed: products are modelled at batch level only. A behaviour tree describes the flow of one unit
(D31); each of its instances mints the IRI of the unit it makes (``urn:uuid:<uuid>``, so that the uuid alone, which
the stations queue, names it) and admits it (D35): it writes the unit's initial state and its batch, until Quantity
units are admitted. The goal is stated once and holds for every unit: a subject
that stands for a unit (``UnitSubject``) is the one unit an instance makes. Batches are homogeneous. The goal's
values may be the product's (a ValueReference to its required FillVolume), so a batch of another product type
states the same goal with its own values.
"""

from __future__ import annotations

from typing import Dict, List, Optional, TypeAlias, Union

from aas_pydantic import Property, ReferenceElement, Submodel, SubmodelElementCollection
from pydantic import model_validator

from aas_model.constants import (
    BATCH_GOOD_DESTINATION, BATCH_PRODUCT_TYPE, BATCH_QUANTITY, BATCH_REJECT_DESTINATION, BATCH_SOURCE, GOAL_CONDITION, GOAL_CONSTRAINT_ALWAYS, GOAL_CONSTRAINT_AT_MOST_ONCE,
    GOAL_CONSTRAINT_SOMETIME, GOAL_CONSTRAINT_SOMETIME_AFTER,
    GOAL_CONSTRAINT_SOMETIME_BEFORE, GOAL_CONSTRAINT_TIME, GOAL_CONSTRAINT_TRIGGER, GOAL_CONSTRAINT_WITHIN,
    GOAL_CONSTRAINT_WITNESS, GOAL_CONSTRAINTS, GOAL_METRIC, GOAL_PREFERENCE,
    GOAL_PREFERENCES, METRIC_OBJECTIVE, SM_BATCH_INFORMATION, SM_GOAL,
    EXEC_ALWAYS, EXEC_AT_MOST_ONCE, EXEC_MAXIMIZE, EXEC_MINIMIZE, EXEC_SOMETIME, EXEC_SOMETIME_AFTER, EXEC_SOMETIME_BEFORE, EXEC_WITHIN,
)
from aas_model.submodel_templates.execution import (
    ConditionTerm, Subjects, TermFormula_t, TermValueReference_t, generate_display_names, name_operands,
    symbol_label,
)


# ── BatchInformation ─────────────────────────────────────────────────────────

class BatchProductType(ReferenceElement):
    id_short: str = "ProductType"
    semantic_id: str = BATCH_PRODUCT_TYPE
    description: str = "The product type AAS the batch makes units of."

BatchProductType_t: TypeAlias = BatchProductType  # a field may share the class's id_short


class BatchQuantity(Property):
    id_short: str = "Quantity"
    semantic_id: str = BATCH_QUANTITY
    description: str = "How many units the batch is to make."
    value_type: str = "xs:int"

BatchQuantity_t: TypeAlias = BatchQuantity  # a field may share the class's id_short


class BatchSource(ReferenceElement):
    id_short: str = "Source"
    semantic_id: str = BATCH_SOURCE
    description: str = "The tray the units start in (its AAS), at the station that loads them (plan D51 (1))."

BatchSource_t: TypeAlias = BatchSource  # a field may share the class's id_short


class BatchGoodDestination(ReferenceElement):
    id_short: str = "GoodDestination"
    semantic_id: str = BATCH_GOOD_DESTINATION
    description: str = "The tray a finished unit ends in (its AAS)."

BatchGoodDestination_t: TypeAlias = BatchGoodDestination  # a field may share the class's id_short


class BatchRejectDestination(ReferenceElement):
    id_short: str = "RejectDestination"
    semantic_id: str = BATCH_REJECT_DESTINATION
    description: str = "The tray a rejected unit ends in (its AAS)."

BatchRejectDestination_t: TypeAlias = BatchRejectDestination  # a field may share the class's id_short


class BatchInformation(Submodel):
    id_short: str = "BatchInformation"
    semantic_id: str = SM_BATCH_INFORMATION
    description: str = "What the batch makes, how many, and from where to where."
    ProductType: BatchProductType_t = BatchProductType()
    Quantity: BatchQuantity_t = BatchQuantity()
    Source: Optional[BatchSource_t] = None
    GoodDestination: Optional[BatchGoodDestination_t] = None
    RejectDestination: Optional[BatchRejectDestination_t] = None


# ── Goal ─────────────────────────────────────────────────────────────────────

class GoalCondition(SubmodelElementCollection):
    id_short: str = "Condition"
    semantic_id: str = GOAL_CONDITION
    description: str = "What is to hold of every unit at the end: all of its terms."
    term: Dict[str, ConditionTerm] = {}

GoalCondition_t: TypeAlias = GoalCondition  # a field may share the class's id_short
Subjects_t: TypeAlias = Subjects  # the field shares the class's id_short


# ── Trajectory constraints (PDDL3), over the whole plan ──────────────────────

class ConstraintTrigger(SubmodelElementCollection):
    id_short: str = "Trigger"
    semantic_id: str = GOAL_CONSTRAINT_TRIGGER
    description: str = "Condition terms: whenever they hold, the Witness is required."
    term: Dict[str, ConditionTerm] = {}

ConstraintTrigger_t: TypeAlias = ConstraintTrigger  # a field may share the class's id_short


class ConstraintWitness(SubmodelElementCollection):
    id_short: str = "Witness"
    semantic_id: str = GOAL_CONSTRAINT_WITNESS
    description: str = "Condition terms that must have held before the trigger (SometimeBefore), or hold then or later (SometimeAfter)."
    term: Dict[str, ConditionTerm] = {}

ConstraintWitness_t: TypeAlias = ConstraintWitness  # a field may share the class's id_short


class ConstraintTime(Property):
    """A number of seconds from the start of the plan (positive)."""
    id_short: str = "Time"
    semantic_id: str = GOAL_CONSTRAINT_TIME
    value_type: str = "xs:double"

ConstraintTime_t: TypeAlias = ConstraintTime  # a field may share the class's id_short


class AlwaysConstraint(SubmodelElementCollection):
    """Its terms (an implicit And, as a phase's) hold in every state of the plan (PDDL3 ``always``)."""
    semantic_id: str = GOAL_CONSTRAINT_ALWAYS
    supplemental_semantic_ids: List[str] = [EXEC_ALWAYS]
    term: Dict[str, ConditionTerm] = {}


class SometimeConstraint(SubmodelElementCollection):
    """Its terms hold in at least one state of the plan (``sometime``)."""
    semantic_id: str = GOAL_CONSTRAINT_SOMETIME
    supplemental_semantic_ids: List[str] = [EXEC_SOMETIME]
    term: Dict[str, ConditionTerm] = {}


class AtMostOnceConstraint(SubmodelElementCollection):
    """Its terms hold in at most one contiguous stretch of the plan: once false after being true, they stay so
    (``at-most-once``)."""
    semantic_id: str = GOAL_CONSTRAINT_AT_MOST_ONCE
    supplemental_semantic_ids: List[str] = [EXEC_AT_MOST_ONCE]
    term: Dict[str, ConditionTerm] = {}


class SometimeBeforeConstraint(SubmodelElementCollection):
    """Whenever ``Trigger`` holds, ``Witness`` held in a state strictly before (``sometime-before``): the two roles are named,
    as their order matters."""
    semantic_id: str = GOAL_CONSTRAINT_SOMETIME_BEFORE
    supplemental_semantic_ids: List[str] = [EXEC_SOMETIME_BEFORE]
    Trigger: ConstraintTrigger_t = ConstraintTrigger()
    Witness: ConstraintWitness_t = ConstraintWitness()


class SometimeAfterConstraint(SubmodelElementCollection):
    """Whenever ``Trigger`` holds, ``Witness`` holds in that state or a later one (``sometime-after``)."""
    semantic_id: str = GOAL_CONSTRAINT_SOMETIME_AFTER
    supplemental_semantic_ids: List[str] = [EXEC_SOMETIME_AFTER]
    Trigger: ConstraintTrigger_t = ConstraintTrigger()
    Witness: ConstraintWitness_t = ConstraintWitness()


class WithinConstraint(SubmodelElementCollection):
    """Its terms hold in some state at or before ``Time`` seconds from the start (``within``): the named ``Time`` beside the terms."""
    semantic_id: str = GOAL_CONSTRAINT_WITHIN
    supplemental_semantic_ids: List[str] = [EXEC_WITHIN]
    Time: ConstraintTime_t = ConstraintTime()
    term: Dict[str, ConditionTerm] = {}


Constraint = Union[AlwaysConstraint, SometimeConstraint, AtMostOnceConstraint, SometimeBeforeConstraint,
                   SometimeAfterConstraint, WithinConstraint]


class GoalConstraints(SubmodelElementCollection):
    """Hard constraints on the whole trajectory of the plan, beside the Condition that holds at its end. Each is
    an SMC whose semantic id is its kind; its display name is that kind's word (Always, Within, ...), generated, and what
    it states in words is its description. Always, Sometime and AtMostOnce hold their terms directly (an implicit And),
    Within its Time beside them, SometimeBefore and SometimeAfter a Trigger and a Witness."""
    id_short: str = "Constraints"
    semantic_id: str = GOAL_CONSTRAINTS
    description: str = "Constraints the whole plan must satisfy (PDDL3 trajectory constraints)."
    constraint: Dict[str, Constraint] = {}

GoalConstraints_t: TypeAlias = GoalConstraints  # a field may share the class's id_short


# ── Preferences (soft goals) ─────────────────────────────────────────────────

class Preference(SubmodelElementCollection):
    """A soft goal: a named SMC (its idShort is the name a Metric refers to it by) holding its condition terms directly (an
    implicit And). It is satisfied when they hold at the end; the plan may leave it violated. A Metric's Argument that
    references it stands for its violation count (the number of units violating it); the weights are in the metric's formula."""
    semantic_id: str = GOAL_PREFERENCE
    term: Dict[str, ConditionTerm] = {}


class GoalPreferences(SubmodelElementCollection):
    id_short: str = "Preferences"
    semantic_id: str = GOAL_PREFERENCES
    description: str = "Soft goals: what the plan should reach, at a cost in the metric where it does not."
    preference: Dict[str, Preference] = {}

GoalPreferences_t: TypeAlias = GoalPreferences  # a field may share the class's id_short


# ── Metric ───────────────────────────────────────────────────────────────────

class MetricObjective(SubmodelElementCollection):
    """What is asked of the operand, as a relation wraps its terms: its symbol (exec-metric) says whether the plan is the better
    the smaller or the larger the operand is. Its children are the operand: a ``Formula`` (its Text and Arguments), or one
    ``ValueReference`` (total time alone). Its display name is the symbol's word (Minimize, Maximize), generated."""
    semantic_id: str = METRIC_OBJECTIVE
    Formula: Optional[TermFormula_t] = None
    ValueReference: Optional[TermValueReference_t] = None

    @model_validator(mode="after")
    def one_operand(self):
        if (self.ValueReference is None) == (self.Formula is None):
            raise ValueError("an objective has a Formula or one ValueReference")
        return self


class MetricMinimize(MetricObjective):
    id_short: str = "Minimize"
    supplemental_semantic_ids: List[str] = [EXEC_MINIMIZE]

MetricMinimize_t: TypeAlias = MetricMinimize  # a field may share the class's id_short


class MetricMaximize(MetricObjective):
    id_short: str = "Maximize"
    supplemental_semantic_ids: List[str] = [EXEC_MAXIMIZE]

MetricMaximize_t: TypeAlias = MetricMaximize  # a field may share the class's id_short


class GoalMetric(SubmodelElementCollection):
    """What a plan is judged by: exactly one ``Minimize`` or ``Maximize`` (an Objective) wrapping the operand: a ``Formula`` over
    ``Arguments``, or a single ``ValueReference``. An Argument (``$0``, ``$1``, ... in the formula) stands for the makespan
    (an ExternalReference to ``METRIC_TOTAL_TIME``), the sum of the actions' Costs (``METRIC_TOTAL_COST``), the
    violation count of a preference (a ModelReference to the Preference: the number of units that violate it), or a subject's
    property in the final state (a reference to an item of Subjects, with the property's meaning as supplemental semantic id)."""
    id_short: str = "Metric"
    semantic_id: str = GOAL_METRIC
    description: str = "What a plan is judged by."
    Minimize: Optional[MetricMinimize_t] = None
    Maximize: Optional[MetricMaximize_t] = None

    @model_validator(mode="after")
    def one_objective(self):
        if (self.Minimize is None) == (self.Maximize is None):
            raise ValueError("a metric has exactly one of Minimize and Maximize")
        return self

    @property
    def objective(self) -> MetricObjective:
        return self.Minimize if self.Minimize is not None else self.Maximize

GoalMetric_t: TypeAlias = GoalMetric  # a field may share the class's id_short


class Goal(Submodel):
    id_short: str = "Goal"
    semantic_id: str = SM_GOAL
    description: str = "What every unit of the batch is to reach."
    Subjects: Subjects_t = Subjects()
    Condition: GoalCondition_t = GoalCondition()
    Constraints: Optional[GoalConstraints_t] = None
    Preferences: Optional[GoalPreferences_t] = None
    Metric: Optional[GoalMetric_t] = None

    @model_validator(mode="after")
    def generate_term_display_names(self):
        """The display name of every node is its own name, generated, never authored (docs/execution-model.md 5.9): a trajectory
        constraint's is its kind (Always, Within, ...), a preference keeps its author's name."""
        groups = {("Condition",): self.Condition.term}
        for id_short, constraint in (self.Constraints.constraint if self.Constraints else {}).items():
            constraint.display_name = {"en": symbol_label(constraint)}
            for part in ("Trigger", "Witness"):
                if getattr(constraint, part, None) is not None:
                    groups[("Constraints", id_short, part)] = getattr(constraint, part).term
            if hasattr(constraint, "term"):
                groups[("Constraints", id_short)] = constraint.term
        for id_short, preference in (self.Preferences.preference if self.Preferences else {}).items():
            groups[("Preferences", id_short)] = preference.term
        generate_display_names(self.Subjects, groups)
        if self.Metric is not None:
            objective = self.Metric.objective
            objective.display_name = {"en": symbol_label(objective)}
            name_operands(objective)
        return self


for _model in (GoalCondition, ConstraintTrigger, ConstraintWitness, AlwaysConstraint,
               SometimeConstraint, AtMostOnceConstraint, SometimeBeforeConstraint, SometimeAfterConstraint,
               WithinConstraint, GoalConstraints, Preference, GoalPreferences, MetricObjective, MetricMinimize, MetricMaximize,
               GoalMetric, Goal):
    _model.model_rebuild()
