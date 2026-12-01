"""
The batch's submodels (D10, D13, D35): what is made, how many, and the goal every unit is to reach.

A custom (non-IDTA) set of submodels, as the MES writes them::

    BatchInformation          ProductType (the product type AAS), Quantity (how many units)
    Goal
    ├── Subjects              SML, as a capability's: who the goal is about; a UnitSubject is the unit
    ├── Condition             terms, all of which are to hold at the end (an implicit And), as a ConditionSet's
    ├── Constraints           optional: trajectory constraints over the whole plan (Always, Sometime, AtMostOnce,
    │                         SometimeBefore, SometimeAfter, Within), PDDL3
    ├── Preferences           optional: soft goals, each a named SMC with condition terms and a Weight
    └── Metric                optional: Direction (minimize, maximize) and a Formula over total-time, total-cost,
                              the violation count of a preference, and state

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
    BATCH_PRODUCT_TYPE, BATCH_QUANTITY, GOAL_CONDITION, GOAL_CONSTRAINT_ALWAYS, GOAL_CONSTRAINT_AT_MOST_ONCE,
    GOAL_CONSTRAINT_CONDITION, GOAL_CONSTRAINT_SOMETIME, GOAL_CONSTRAINT_SOMETIME_AFTER,
    GOAL_CONSTRAINT_SOMETIME_BEFORE, GOAL_CONSTRAINT_TIME, GOAL_CONSTRAINT_TRIGGER, GOAL_CONSTRAINT_WITHIN,
    GOAL_CONSTRAINT_WITNESS, GOAL_CONSTRAINTS, GOAL_METRIC, GOAL_METRIC_DIRECTION, GOAL_PREFERENCE,
    GOAL_PREFERENCE_CONDITION, GOAL_PREFERENCE_WEIGHT, GOAL_PREFERENCES, SM_BATCH_INFORMATION, SM_GOAL,
    EXEC_ALWAYS, EXEC_AT_MOST_ONCE, EXEC_SOMETIME, EXEC_SOMETIME_AFTER, EXEC_SOMETIME_BEFORE, EXEC_WITHIN,
)
from aas_model.submodel_templates.execution import (
    ConditionTerm, FormulaArguments_t, Subjects, TermFormula_t, generate_display_names, name_operands, symbol_label,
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


class BatchInformation(Submodel):
    id_short: str = "BatchInformation"
    semantic_id: str = SM_BATCH_INFORMATION
    description: str = "What the batch makes and how many."
    ProductType: BatchProductType_t = BatchProductType()
    Quantity: BatchQuantity_t = BatchQuantity()


# ── Goal ─────────────────────────────────────────────────────────────────────

class GoalCondition(SubmodelElementCollection):
    id_short: str = "Condition"
    semantic_id: str = GOAL_CONDITION
    description: str = "What is to hold of every unit at the end: all of its terms."
    term: Dict[str, ConditionTerm] = {}

GoalCondition_t: TypeAlias = GoalCondition  # a field may share the class's id_short
Subjects_t: TypeAlias = Subjects  # the field shares the class's id_short


# ── Trajectory constraints (PDDL3), over the whole plan ──────────────────────

class ConstraintCondition(SubmodelElementCollection):
    id_short: str = "Condition"
    semantic_id: str = GOAL_CONSTRAINT_CONDITION
    description: str = "Condition terms (an implicit And) the constraint is about."
    term: Dict[str, ConditionTerm] = {}

ConstraintCondition_t: TypeAlias = ConstraintCondition  # a field may share the class's id_short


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
    """``Condition`` holds in every state of the plan (PDDL3 ``always``)."""
    semantic_id: str = GOAL_CONSTRAINT_ALWAYS
    supplemental_semantic_ids: List[str] = [EXEC_ALWAYS]
    Condition: ConstraintCondition_t = ConstraintCondition()


class SometimeConstraint(SubmodelElementCollection):
    """``Condition`` holds in at least one state of the plan (``sometime``)."""
    semantic_id: str = GOAL_CONSTRAINT_SOMETIME
    supplemental_semantic_ids: List[str] = [EXEC_SOMETIME]
    Condition: ConstraintCondition_t = ConstraintCondition()


class AtMostOnceConstraint(SubmodelElementCollection):
    """``Condition`` holds in at most one contiguous stretch of the plan: once false after being true, it stays so
    (``at-most-once``)."""
    semantic_id: str = GOAL_CONSTRAINT_AT_MOST_ONCE
    supplemental_semantic_ids: List[str] = [EXEC_AT_MOST_ONCE]
    Condition: ConstraintCondition_t = ConstraintCondition()


class SometimeBeforeConstraint(SubmodelElementCollection):
    """Whenever ``Trigger`` holds, ``Witness`` held in a state strictly before (``sometime-before``)."""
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
    """``Condition`` holds in some state at or before ``Time`` seconds from the start (``within``)."""
    semantic_id: str = GOAL_CONSTRAINT_WITHIN
    supplemental_semantic_ids: List[str] = [EXEC_WITHIN]
    Time: ConstraintTime_t = ConstraintTime()
    Condition: ConstraintCondition_t = ConstraintCondition()


Constraint = Union[AlwaysConstraint, SometimeConstraint, AtMostOnceConstraint, SometimeBeforeConstraint,
                   SometimeAfterConstraint, WithinConstraint]


class GoalConstraints(SubmodelElementCollection):
    """Hard constraints on the whole trajectory of the plan, beside the Condition that holds at its end. Each is
    an SMC whose semantic id is its kind; its display name is that kind's word (Always, Within, ...), generated, and what
    it states in words is its description."""
    id_short: str = "Constraints"
    semantic_id: str = GOAL_CONSTRAINTS
    description: str = "Constraints the whole plan must satisfy (PDDL3 trajectory constraints)."
    constraint: Dict[str, Constraint] = {}

GoalConstraints_t: TypeAlias = GoalConstraints  # a field may share the class's id_short


# ── Preferences (soft goals) ─────────────────────────────────────────────────

class PreferenceCondition(SubmodelElementCollection):
    id_short: str = "Condition"
    semantic_id: str = GOAL_PREFERENCE_CONDITION
    description: str = "Condition terms (an implicit And) that should hold at the end."
    term: Dict[str, ConditionTerm] = {}

PreferenceCondition_t: TypeAlias = PreferenceCondition  # a field may share the class's id_short


class PreferenceWeight(Property):
    """What violating the preference adds to a metric that counts its violations (non-negative)."""
    id_short: str = "Weight"
    semantic_id: str = GOAL_PREFERENCE_WEIGHT
    value_type: str = "xs:double"

PreferenceWeight_t: TypeAlias = PreferenceWeight  # a field may share the class's id_short


class Preference(SubmodelElementCollection):
    """A soft goal: a named SMC (its idShort is the name a Metric refers to it by). It is satisfied when
    ``Condition`` holds at the end; the plan may leave it violated, at ``Weight`` in the metric."""
    semantic_id: str = GOAL_PREFERENCE
    Condition: PreferenceCondition_t = PreferenceCondition()
    Weight: Optional[PreferenceWeight_t] = None


class GoalPreferences(SubmodelElementCollection):
    id_short: str = "Preferences"
    semantic_id: str = GOAL_PREFERENCES
    description: str = "Soft goals: what the plan should reach, at a cost in the metric where it does not."
    preference: Dict[str, Preference] = {}

GoalPreferences_t: TypeAlias = GoalPreferences  # a field may share the class's id_short


# ── Metric ───────────────────────────────────────────────────────────────────

class MetricDirection(Property):
    """``minimize`` or ``maximize``."""
    id_short: str = "Direction"
    semantic_id: str = GOAL_METRIC_DIRECTION
    value_type: str = "xs:string"
    FORM_CHOICES = ("minimize", "maximize")

MetricDirection_t: TypeAlias = MetricDirection  # a field may share the class's id_short


class GoalMetric(SubmodelElementCollection):
    """What a plan is judged by: ``Formula`` over its ``Arguments``, minimized or maximized. An Argument (``$0``, ``$1``, ... in the formula) stands for the makespan
    (an ExternalReference to ``METRIC_TOTAL_TIME``), the sum of the actions' Costs (``METRIC_TOTAL_COST``), the
    violation count of a preference (a ModelReference to the Preference), or a subject's property in the final state
    (a reference to an item of Subjects, with the property's meaning as supplemental semantic id)."""
    id_short: str = "Metric"
    semantic_id: str = GOAL_METRIC
    description: str = "What a plan is judged by."
    Direction: MetricDirection_t = MetricDirection()
    Formula: TermFormula_t
    Arguments: FormulaArguments_t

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
            for part in ("Condition", "Trigger", "Witness"):
                if getattr(constraint, part, None) is not None:
                    groups[("Constraints", id_short, part)] = getattr(constraint, part).term
        for id_short, preference in (self.Preferences.preference if self.Preferences else {}).items():
            groups[("Preferences", id_short, "Condition")] = preference.Condition.term
        generate_display_names(self.Subjects, groups)
        name_operands(self.Metric)
        return self


for _model in (GoalCondition, ConstraintCondition, ConstraintTrigger, ConstraintWitness, AlwaysConstraint,
               SometimeConstraint, AtMostOnceConstraint, SometimeBeforeConstraint, SometimeAfterConstraint,
               WithinConstraint, GoalConstraints, PreferenceCondition, Preference, GoalPreferences, GoalMetric, Goal):
    _model.model_rebuild()
