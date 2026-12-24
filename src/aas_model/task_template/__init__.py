"""The task AAS (D64 (4), 4.18): work on the line that makes no unit, stated as a goal over resources.

A task names its resources as fixed subjects of its Goal (each item of Subjects a reference to the resource's AAS) and
what is to hold of them at the end. The planner plans it as it plans a unit's work, from the store's state; the
controller runs the plan as a task that admits no unit. ``readiness_task`` is the first: resources brought to Execute
and Production after a restart (the line's Clear, Reset and Start, D64 (4)).
"""
from __future__ import annotations

from typing import ClassVar, Iterable, Optional

from aas_pydantic import AAS, Key, ModelReference

from aas_model.constants import LAB, TASK_ASSET_TYPE
from aas_model.submodel_templates.batch import Goal, GoalCondition
from aas_model.submodel_templates.execution import (
    ExecutionSubject, Subjects, TermValue, UnitSubject, condition, individual,
)


class Task(AAS):
    """AAS of one task on the line that makes no unit: its goal over the resources it is about."""
    model_config = {"extra": "forbid"}
    ASSET_KIND: ClassVar[str] = "Instance"
    asset_type: str = TASK_ASSET_TYPE
    goal: Optional[Goal] = None


# What a resource brought back into production is to be in (D64): running, the state a plan of types assumes of it.
READY_STATE = f"{LAB}PackMLExecute"


def readiness_task(task_id: str, id_short: str, resources: Iterable[str],
                   assumed: Iterable[tuple[str, str, str, str]] = ()) -> Task:
    """The task that brings ``resources`` (AAS ids) to Execute: the goal, for each, its PackML state Execute. Its mode
    is left as it is: a resource in Maintenance is brought up in Maintenance (D64 (7): it returns to Production only once
    its deviation is approved). ``assumed``: what else of them has to be as an order's plan assumes it (D81: a shuttle
    levitated): (resource, property, value, its xs: type), the resource one of ``resources``."""
    resources = list(resources)
    assumed = list(assumed)
    goal = Key(type_="Submodel", value=f"{task_id}/submodels/Goal")

    def subject(i: int) -> ModelReference:
        return ModelReference(key=(goal, Key(type_="SubmodelElementList", value="Subjects"),
                                   Key(type_="ReferenceElement", value=str(i))))
    return Task(
        id_short=id_short, id=task_id, display_name={"en": "Bring the line's resources up"},
        goal=Goal(
            description="Every resource named running (PackML Execute)" + (", and as a plan assumes it." if assumed else "."),
            Subjects=Subjects(value=[
                ExecutionSubject(display_name={"en": r.rsplit("/", 1)[-1]},
                                 value=ModelReference(key=(Key(type_="AssetAdministrationShell", value=r),)))
                for r in resources]),
            Condition=GoalCondition(term={
                f"Term_{i:02d}": condition(f"{LAB}PackMLState", subject(i), "eq", individual(READY_STATE),
                                           description=f"{r.rsplit('/', 1)[-1]} running")
                for i, r in enumerate(resources)} | {
                f"Term_{i:02d}": condition(prop, subject(resources.index(r)), "eq", TermValue(value=value, value_type=kind),
                                           description=f"{r.rsplit('/', 1)[-1]}: {prop.rsplit('/', 1)[-1]} {value}")
                for i, (r, prop, value, kind) in enumerate(assumed, len(resources))}),
        ),
    )


def recovery_task(task_id: str, id_short: str, resources: Iterable[str], unit_on: Optional[str] = None) -> Task:
    """The task that puts right what a deviation leaves in question (D66 (5)). The goal, for each of ``resources`` (AAS
    ids): running, in Production. ``unit_on``: the carrier the failed unit is still on: the unit, the goal's subject 0 (the
    executor is told which one), rejected and off the line, the carrier empty."""
    resources = list(dict.fromkeys([*([unit_on] if unit_on else []), *resources]))
    goal = Key(type_="Submodel", value=f"{task_id}/submodels/Goal")
    first = 1 if unit_on else 0

    def subject(i: int) -> ModelReference:
        return ModelReference(key=(goal, Key(type_="SubmodelElementList", value="Subjects"),
                                   Key(type_="ReferenceElement", value=str(i))))
    name = lambda r: r.rsplit("/", 1)[-1]                                                            # noqa: E731
    terms = []
    if unit_on:
        terms += [condition(f"{LAB}Rejected", subject(0), "eq", TermValue(value="true", value_type="xs:boolean"),
                            description="Unit rejected"),
                  condition(f"{LAB}Occupancy", subject(1), "eq", TermValue(value="0", value_type="xs:double"),
                            description=f"{name(unit_on)} empty")]
    for i, r in enumerate(resources, first):
        terms += [condition(f"{LAB}PackMLState", subject(i), "eq", individual(READY_STATE), description=f"{name(r)} running"),
                  condition(f"{LAB}UnitMode", subject(i), "eq", individual(f"{LAB}ProductionMode"),
                            description=f"{name(r)} in Production")]
    return Task(
        id_short=id_short, id=task_id, display_name={"en": "Recover from a deviation"},
        goal=Goal(
            description="What the deviation concerns back in order: the unit off the line, the resources in production.",
            Subjects=Subjects(value=[
                *([UnitSubject(display_name={"en": "The failed unit"})] if unit_on else []),
                *(ExecutionSubject(display_name={"en": name(r)},
                                   value=ModelReference(key=(Key(type_="AssetAdministrationShell", value=r),)))
                  for r in resources)]),
            Condition=GoalCondition(term={f"Term_{i:02d}": t for i, t in enumerate(terms)}),
        ),
    )


__all__ = ["READY_STATE", "Task", "readiness_task", "recovery_task"]
