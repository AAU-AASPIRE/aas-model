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
from aas_model.submodel_templates.execution import ExecutionSubject, Subjects, condition, individual


class Task(AAS):
    """AAS of one task on the line that makes no unit: its goal over the resources it is about."""
    model_config = {"extra": "forbid"}
    ASSET_KIND: ClassVar[str] = "Instance"
    asset_type: str = TASK_ASSET_TYPE
    goal: Optional[Goal] = None


# What a resource brought back into production is to be in (D64): running, the state a plan of types assumes of it.
READY_STATE = f"{LAB}PackMLExecute"


def readiness_task(task_id: str, id_short: str, resources: Iterable[str]) -> Task:
    """The task that brings ``resources`` (AAS ids) to Execute: the goal, for each, its PackML state Execute. Its mode
    is left as it is: a resource in Maintenance is brought up in Maintenance (D64 (7): it returns to Production only once
    its deviation is approved)."""
    resources = list(resources)
    goal = Key(type_="Submodel", value=f"{task_id}/submodels/Goal")

    def subject(i: int) -> ModelReference:
        return ModelReference(key=(goal, Key(type_="SubmodelElementList", value="Subjects"),
                                   Key(type_="ReferenceElement", value=str(i))))
    return Task(
        id_short=id_short, id=task_id, display_name={"en": "Bring the line's resources up"},
        goal=Goal(
            description="Every resource named running (PackML Execute).",
            Subjects=Subjects(value=[
                ExecutionSubject(display_name={"en": r.rsplit("/", 1)[-1]},
                                 value=ModelReference(key=(Key(type_="AssetAdministrationShell", value=r),)))
                for r in resources]),
            Condition=GoalCondition(term={
                f"Term_{i:02d}": condition(f"{LAB}PackMLState", subject(i), "eq", individual(READY_STATE),
                                           description=f"{r.rsplit('/', 1)[-1]} running")
                for i, r in enumerate(resources)}),
        ),
    )


__all__ = ["READY_STATE", "Task", "readiness_task"]
