"""The Skills submodel (ARSO) as every resource of the lab uses it: a skill under a name of its own, its commands and
their Operations.

The classes of ARSO's Skills are generated (``submodel_templates.arso.skills``). Declared here is what they leave
open: ``ModuleSkill``, a skill under a class name of its own (an element is read back as the class its dump names), and
``command_skill``, a skill of one command (Start) that a device carries out on one action of its interface: a station's
PackML commands (Occupy, Release, Halt) and its process skill (Loading, Filling, ...).

A command's Operation is delegated to the DMP (its ``invocationDelegation`` qualifier, filled in when the AAS is built,
``invocation_authoring``); its variables are what the device's action takes and answers. Its ``InterfaceReference``
names that action; the AIMC mapping that has the Operation as its Source binds the call to it.
"""

from __future__ import annotations

from typing import Dict, Optional, TypeAlias

from aas_pydantic import ModelReference, Property, SubmodelElementCollection
from aas_pydantic.aas_model import AasIdString

from aas_pydantic import Key

from aas_model.constants import BASE_URL, SKILL_CONDITIONS, SKILL_TIMEOUT
from aas_model.submodel_templates.arso import skills as arso
from aas_model.submodel_templates.execution import (
    ExecutionDuration_t, InvariantTerms_t, PostTerms_t, PreTerms_t, Subjects_t, TermFormula_t, TermValue_t,
)

SKILL = f"{BASE_URL}/skill"                 # a skill's commands and kinds (iec61499-mgmt-py, commands.ttl)
SKILL_TYPE = f"{BASE_URL}/skills"           # what a skill does (skills.ttl)

# The kinds of skill, as a supplemental semantic id: one the device carries out as a whole (Primitive), one whose
# steps run others (Composite), and the device's own commands (ModuleControl: Occupy, Release, Halt, ...).
PRIMITIVE = f"{SKILL}/Primitive"
COMPOSITE = f"{SKILL}/Composite"
MODULE_CONTROL = f"{SKILL}/ModuleControl"


class ExpectedDuration(Property):
    """How long the skill is expected to take, in seconds: an expression over its parameters (ST arithmetic, ``Volume
    / FlowRate + 6.6``) or a number, as its module's spec gives it (modgen.timing). An agent evaluates it for the
    values a step asks for, so a station quotes its own time; where a step's time is not known (a sensor ends it)
    the qualifier Complete is false, and what the module measures has to say."""
    id_short: AasIdString = "ExpectedDuration"
    semantic_id: str = f"{SKILL}/ExpectedDuration"
    value_type: str = "xs:string"

ExpectedDuration_t: TypeAlias = ExpectedDuration  # a field may share the class's id_short


class SkillTimeout(SubmodelElementCollection):
    """The longest a primitive its Postcondition ends may run, in seconds, before the program aborts it with the error Timeout
    (ARSO 0.15): a ``Value``, or a ``Formula`` over the Start Operation's inputs, in the form of a Duration."""
    id_short: str = "Timeout"
    semantic_id: str = SKILL_TIMEOUT
    description: str = "The longest the skill may run, in seconds, before it fails with Timeout."
    Value: Optional[TermValue_t] = None
    Formula: Optional[TermFormula_t] = None

SkillTimeout_t: TypeAlias = SkillTimeout  # a field may share the class's id_short


class SkillConditions(SubmodelElementCollection):
    """What has to hold when a primitive starts (``Pre``), all the while it runs (``Invariant``) and when it has succeeded
    (``Post``: a sensor ends it), as the execution model's term trees (ARSO 0.16). Item 0 of ``Subjects`` is the resource whose
    skill it is (its own AAS); a Fluent reads a variable of that resource's Knowledge (observed from its signal), an operand is a
    Value, a ValueReference to an input of the Start Operation or a Formula over them. The device contract the resource's program
    checks (D21), in the notation of the capability the primitive realizes; no planner reads it."""
    id_short: str = "Conditions"
    semantic_id: str = SKILL_CONDITIONS
    description: str = "What holds when the skill starts, all the while it runs and when it has succeeded."
    Subjects: Optional[Subjects_t] = None           # item 0: SelfSubject, the resource whose skill it is
    Pre: Optional[PreTerms_t] = None
    Invariant: Optional[InvariantTerms_t] = None
    Post: Optional[PostTerms_t] = None

SkillConditions_t: TypeAlias = SkillConditions  # a field may share the class's id_short


def skill_subject(skills: str, skill: str, index: int = 0) -> ModelReference:
    """Item ``index`` of the Subjects of the Conditions of the skill ``skill`` in the Skills submodel ``skills`` (its id): what a
    Fluent of those Conditions names as its Subject (0: the resource itself)."""
    return ModelReference(key=(Key(type_="Submodel", value=skills), Key(type_="SubmodelElementCollection", value=skill),
                               Key(type_="SubmodelElementCollection", value="Conditions"),
                               Key(type_="SubmodelElementList", value="Subjects"), Key(type_="ReferenceElement", value=str(index))))


class ModuleSkill(arso.Skill):
    """A skill as its commands (Start, Stop, Abort, Reset), each with the interface action that calls
    it, its Operation and, for a composite, its steps; how long it is expected to take (``ExpectedDuration``, the lab's, beside
    ARSO's). A primitive states its Conditions as term trees (ARSO 0.16) and how it ends (ARSO 0.15): its Post and the
    longest that may take (``Timeout``), or the time it runs (``Duration``, the execution model's: a Value in seconds or a Formula
    over its Start Operation's inputs)."""
    ExpectedDuration: Optional[ExpectedDuration_t] = None
    Conditions: Optional[SkillConditions_t] = None
    Duration: Optional[ExecutionDuration_t] = None
    Timeout: Optional[SkillTimeout_t] = None


class ModuleSkills(arso.Skills):
    """The Skills submodel: the skills and the errors they report."""
    Skill: Dict[str, ModuleSkill] = {}
    Errors: arso.Errors = arso.Errors()


def command_skill(name: str, kind: str, action: ModelReference, operation: arso.SkillOperation) -> ModuleSkill:
    """A skill of one command, Start: the device's action ``action`` (an AID action) carries it out, called through
    ``operation`` (named Start here, its variables the action's). ``kind`` is PRIMITIVE, COMPOSITE or
    MODULE_CONTROL; what the skill does is ``SKILL_TYPE/<name>``."""
    operation.id_short = "Start"
    operation.semantic_id = f"{SKILL}/Start"
    return ModuleSkill(
        supplemental_semantic_ids=[kind],
        SemanticId=arso.SemanticId(value=f"{SKILL_TYPE}/{name}"),
        Start=arso.Start(semantic_id=f"{SKILL}/Start", InterfaceReference=arso.InterfaceReference(value=action),
                         SkillOperation={"Start": operation}),
    )


ModuleSkill.model_rebuild()
ModuleSkills.model_rebuild()
