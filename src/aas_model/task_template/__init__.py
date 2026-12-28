"""The task AAS (D64 (4), 4.18): work on the line that makes no unit, stated as a goal over resources.

A task names its resources as fixed subjects of its Goal (each item of Subjects a reference to the resource's AAS) and
what is to hold of them at the end. The planner plans it as it plans a unit's work, from the store's state; the
controller runs the plan as a task that admits no unit. ``readiness_task`` is the first: resources brought to Execute
and Production after a restart (the line's Clear, Reset and Start, D64 (4)).
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import ClassVar, Iterable, Mapping, Optional, Tuple

from aas_pydantic import AAS, Key, ModelReference

from aas_model.constants import LAB, TASK_ASSET_TYPE
from aas_model.resource_template.references import coordinate_ref
from aas_model.submodel_templates.batch import Goal, GoalCondition
from aas_model.submodel_templates.execution import (
    ExecutionSubject, Not, Subjects, TermValue, UnitSubject, condition, individual,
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


# In which order a resource's values are brought back: empty before it returns to production, its mode while it does not run,
# running, and then what it changes only while it runs (whether it is set down). For a planner that reaches the goals in turn.
IN_TURN = (f"{LAB}Occupancy", f"{LAB}UnitMode", f"{LAB}PackMLState")


def recovery_task(task_id: str, id_short: str, restored: Mapping[str, Iterable[tuple[str, str, str]]],
                  unit_on: Optional[str] = None) -> Task:
    """The task that brings the line back to where it starts from, or a part of it (D66 (5), D88). The goal: every resource of
    ``restored`` (its AAS) with the values it starts with, those of them that it does not have now: (property, value, its xs:
    type). ``unit_on``: the resource a unit is still on, or in: the unit, the goal's subject 0 (the executor is told which
    one), rejected and no longer there."""
    resources = list(dict.fromkeys([*([unit_on] if unit_on else []), *restored]))
    goal = Key(type_="Submodel", value=f"{task_id}/submodels/Goal")
    first = 1 if unit_on else 0

    def subject(i: int) -> ModelReference:
        return ModelReference(key=(goal, Key(type_="SubmodelElementList", value="Subjects"),
                                   Key(type_="ReferenceElement", value=str(i))))
    name = lambda r: r.rsplit("/", 1)[-1]                                                            # noqa: E731
    turn = lambda v: IN_TURN.index(v[0]) if v[0] in IN_TURN else len(IN_TURN)                        # noqa: E731
    terms = []
    if unit_on:
        terms += [condition(f"{LAB}Rejected", subject(0), "eq", TermValue(value="true", value_type="xs:boolean"),
                            description="Unit rejected"),
                  Not(description=f"Unit no longer on {name(unit_on)}", term={"Term_00": condition(
                      f"{LAB}HeldBy", subject(0), "eq", subject(1), description=f"Unit on {name(unit_on)}")})]
    for i, r in enumerate(resources, first):
        terms += [condition(prop, subject(i), "eq", individual(value) if kind == "xs:anyURI" else TermValue(value=value, value_type=kind),
                            description=f"{name(r)}: {name(prop)} {name(value)}")
                  for prop, value, kind in sorted(restored.get(r, ()), key=turn)]
    return Task(
        id_short=id_short, id=task_id, display_name={"en": "Bring the line back"},
        goal=Goal(
            description="What it is about as the line starts from: a unit that failed off the line, the resources with their first values.",
            Subjects=Subjects(value=[
                *([UnitSubject(display_name={"en": "The failed unit"})] if unit_on else []),
                *(ExecutionSubject(display_name={"en": name(r)},
                                   value=ModelReference(key=(Key(type_="AssetAdministrationShell", value=r),)))
                  for r in resources)]),
            Condition=GoalCondition(term={f"Term_{i:02d}": t for i, t in enumerate(terms)}),
        ),
    )


@dataclass(frozen=True)
class Hold:
    """What a module is to hold: at least ``amount`` of the part ``material`` (its AAS), of any lot but ``not_lot`` (the AAS of
    one that may not be used)."""
    material: str
    amount: float
    not_lot: Optional[str] = None


def changeover_task(task_id: str, id_short: str, line: str, places: Mapping[str, str], holds: Mapping[str, Hold],
                    taken: Mapping[str, float] = MappingProxyType({})) -> Task:
    """The task that makes the line ready for an order (D85). The goal: every module of ``places`` (its AAS -> the coordinate of
    the line's AAS, ``Place_W2`` or ``Storage``) there, every module of ``holds`` loaded with what the order takes of it, and
    in the nest of every module of ``taken`` no more places taken than that, so that what the order makes fits in.
    What leaves the line comes first, then what comes onto it, then the materials and the nests: a planner that reaches the goals one after
    another then clears the line before it builds it up again."""
    from aas_model.resource_template.resources import STORAGE
    shell = lambda aas: ModelReference(key=(Key(type_="AssetAdministrationShell", value=aas),))      # noqa: E731
    name = lambda r: r.rsplit("/", 1)[-1]                                                            # noqa: E731
    goal = Key(type_="Submodel", value=f"{task_id}/submodels/Goal")
    placed = sorted(places.items(), key=lambda p: (p[1] != STORAGE, p[1], p[0]))
    subjects: dict[Tuple[str, str], ExecutionSubject] = {}

    def subject(kind: str, what: str) -> ModelReference:
        if (kind, what) not in subjects:
            subjects[kind, what] = ExecutionSubject(display_name={"en": name(what)}, value=coordinate_ref(what, line)
                                                    if kind == "place" else shell(what))
        return ModelReference(key=(goal, Key(type_="SubmodelElementList", value="Subjects"),
                                   Key(type_="ReferenceElement", value=str(list(subjects).index((kind, what))))))
    terms = [condition(f"{LAB}InstalledAt", subject("aas", module), "eq", subject("place", place),
                       description=f"{name(module)} " + ("in storage" if place == STORAGE else f"at {place.removeprefix('Place_')}"))
             for module, place in placed]
    for module, hold in sorted(holds.items()):
        at = subject("aas", module)
        if hold.not_lot:
            terms.append(condition(f"{LAB}MaterialLot", at, "neq", subject("aas", hold.not_lot),
                                   description=f"{name(module)} without {name(hold.not_lot)}"))
        terms += [condition(f"{LAB}Material", at, "eq", subject("aas", hold.material),
                            description=f"{name(module)} loaded with {name(hold.material)}"),
                  condition(f"{LAB}MaterialAmount", at, "geq", TermValue(value=str(float(hold.amount)), value_type="xs:double"),
                            description=f"{name(module)} holds {hold.amount:g} or more")]
    terms += [condition(f"{LAB}PlacesTaken", subject("aas", module), "leq", TermValue(value=str(float(most)), value_type="xs:double"),
                        description=f"{name(module)}: {most:g} places taken or fewer") for module, most in sorted(taken.items())]
    return Task(
        id_short=id_short, id=task_id, display_name={"en": "Make the line ready for the order"},
        goal=Goal(
            description="Every module where the order needs it, or in storage, and loaded with what the order takes of it.",
            Subjects=Subjects(value=list(subjects.values())),
            Condition=GoalCondition(term={f"Term_{i:02d}": t for i, t in enumerate(terms)}),
        ),
    )


__all__ = ["READY_STATE", "Hold", "Task", "changeover_task", "readiness_task", "recovery_task"]
