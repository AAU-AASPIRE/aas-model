#!/usr/bin/env python3
"""Write the shared execution fixtures' AAS (``<nn-name>/aas.json``) from aas-model's classes.

Each fixture is one small AAS environment (two where the fixture is about a relation between AASs: a batch and its
product type, a specialization and what it specializes), built from the same pydantic templates the example line uses
and serialized as AAS JSON with sorted keys, so that the same fixture is always the same file. ``expected.json``
beside it is written by hand: it is the canonical reading of section 15 of ``docs/execution-model.md``.
``tests/test_execution_fixtures.py`` fails when a checked-in ``aas.json`` is not what this script writes. Run from the
repository root::

    python tests/fixtures/execution/build.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Callable, ClassVar

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))

from aas_pydantic import Capability, ExternalReference, Key, ModelReference, Qualifier  # noqa: E402
from aas_pydantic import ReferenceElement as ReferenceElementShell  # noqa: E402
from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SinksItem, SourcesItem  # noqa: E402
from aas_pydantic.submodel_templates.capability_description import (  # noqa: E402
    BasicConstraint, CapabilityGeneralizedBy, ConstraintHasProperty, ConstraintPropertyRelations, ConstraintType,
    GeneralizedBySet, PropertyConditionalType, PropertyProperty, PropertyRange,
)
from basyx.aas import model  # noqa: E402
from basyx.aas.adapter.json import json_serialization  # noqa: E402

from aas_model import build_from_model  # noqa: E402
from aas_model.batch_template import Batch  # noqa: E402
from aas_model.constants import (  # noqa: E402
    BASE_URL, EXEC_ONE_OF, LAB, METRIC_TOTAL_COST, METRIC_TOTAL_TIME, PRODUCT_ASSET_TYPE, RESOURCE_TYPE, TYPE_AAS,
)
from aas_model.process_template import Process as ProcessAAS  # noqa: E402
from aas_model.resource_template.modules import ModuleSkill  # noqa: E402
from aas_model.resource_template.modules.asset import ArsoResource  # noqa: E402
from aas_model.submodel_templates import Aimc, AimcMappingConfiguration, AimcMappingConfigurations  # noqa: E402
from aas_model.submodel_templates import process_structure as ps  # noqa: E402
from aas_model.submodel_templates.arso import skills as s  # noqa: E402
from aas_model.submodel_templates.process import bindings as pb, process_information as ppi, validation as pv  # noqa: E402
from aas_model.submodel_templates.batch import (  # noqa: E402
    AlwaysConstraint, AtMostOnceConstraint, BatchInformation, BatchProductType, BatchQuantity,
    ConstraintTime, ConstraintTrigger, ConstraintWitness, Goal, GoalCondition, GoalConstraints, GoalMetric,
    GoalPreferences, MetricMaximize, MetricMinimize, Preference, SometimeAfterConstraint,
    SometimeBeforeConstraint, SometimeConstraint, WithinConstraint,
)
from aas_model.submodel_templates.capability_description import (  # noqa: E402
    AUXILIARY_CAPABILITIES, MODULE_CONTROL_CAPABILITIES, OFFERED_CAPABILITIES, BasicConstraintContainer,
    ModuleCapabilityContainer, ModuleCapabilityDescription, ModuleCapabilityRelations, ModuleCapabilitySet,
    ModuleConstraintSet, RealizedBySkill, StatedProperty, StatedPropertySet,
)
from aas_model.submodel_templates.control_component_instance import ParameterVariable  # noqa: E402
from aas_model.submodel_templates.coordinates import (  # noqa: E402
    CoordinateRelativeTo, CoordinateX, CoordinateY, CoordinateZ, Coordinates, RelativeCoordinate,
)
from aas_model.submodel_templates.execution import (  # noqa: E402
    And, Body, CarrierSubject, ConditionSet, DuringTerms, EffectBody, EffectForAll, EffectSet, EndTerms, ExecutionCost,
    ExecutionDuration, ExecutionSubject, Exists, ForAll, Fluent, FormulaOperand,
    InvariantTerms, Not, OneOfEffects, Or, Outcome, PlaceSubject, PostTerms, PreTerms, QuantifiedVariable,
    RequirementSubject, SelfSubject, StartTerms, StateRelation, Subjects, SubjectSet, TermFormula, TermValue, TermValueReference,
    SkillInvocation, OccupantSubject, OutcomeCondition, UnitSubject, When, WhenCondition, WhenThen, IndexedFormula, formula_fields, individual,
    SubjectElement, THIS_AAS, expected_outcome, type_element,
)
from aas_model.submodel_templates.execution import condition as exec_condition  # noqa: E402
from aas_model.submodel_templates.execution import effect as exec_effect, fluent as exec_fluent  # noqa: E402
from aas_model.submodel_templates.knowledge import (  # noqa: E402
    Derivation, DerivationHolds, DynamicsCondition, DynamicsEffects, Event, Events, Knowledge, Process, Processes,
    StateVariable, StateVariableCardinality, StateVariableInitial, StateVariableValueType,
)
from aas_model.submodel_templates.skills import ModuleSkills  # noqa: E402
from aas_model.submodel_templates.variables import MeasurementsGroup, Variables  # noqa: E402

FIXTURES_BASE = f"{BASE_URL}/aas/fixtures"
SKILL = f"{BASE_URL}/skill"
SKILL_TYPE = f"{BASE_URL}/skills"
SMC, SML, SM = "SubmodelElementCollection", "SubmodelElementList", "Submodel"
OFFERED, AUXILIARY, CONTROL = OFFERED_CAPABILITIES, AUXILIARY_CAPABILITIES, MODULE_CONTROL_CAPABILITIES
REQUIRED = "RequiredCapabilities"
IDTA_CAPABILITY = "https://admin-shell.io/idta/CapabilityDescription/Capability/1/0"


def lab(name: str) -> str:
    return f"{LAB}{name}"


CV, WEIGHED, HELD_BY, POSITION = lab("ContentVolume"), lab("Weighed"), lab("HeldBy"), lab("Position")
FILL_RESULT, FILL_WEIGHT, LOCATION, OCCUPIED_BY = lab("FillResult"), lab("FillWeight"), lab("Location"), lab("OccupiedBy")
STOPPERED, CAPPED, INSPECTED = lab("Stoppered"), lab("Capped"), lab("Inspected")
IN_TOLERANCE, OUT_OF_TOLERANCE = lab("InTolerance"), lab("OutOfTolerance")
SPOILED, OPEN_TIME, FREE = lab("Spoiled"), lab("OpenTime"), lab("Free")
CARRYING = "urn:fixture:Carrying"


# ── The AAS of a fixture ─────────────────────────────────────────────────────────────────────────────────────

class FixtureAAS(ArsoResource):
    """An AAS with only the submodels a fixture gives it."""
    asset_type: str = f"{RESOURCE_TYPE}/Fixture"


class FixtureProduct(FixtureAAS):
    """The AAS of a product type, with only the submodels a fixture gives it."""
    ASSET_KIND: ClassVar[str] = "Type"
    asset_type: str = PRODUCT_ASSET_TYPE


def aas_id(name: str, role: str = "") -> str:
    return f"{FIXTURES_BASE}/{name}" + (f"/{role}" if role else "")


def make_aas(identifier: str, cls=FixtureAAS, **submodels):
    """The AAS of the id: its idShort is the last segment of the fixture's name and role."""
    short = identifier[len(FIXTURES_BASE) + 1:].replace("/", "_").replace("-", "_")
    return cls(id_short=short, id=identifier, **submodels)


# ── References into an AAS ───────────────────────────────────────────────────────────────────────────────────

def sm_key(aas: str, submodel: str) -> Key:
    return Key(type_=SM, value=f"{aas}/submodels/{submodel}")


def smc(name: str) -> Key:
    return Key(type_=SMC, value=name)


def element(aas: str, submodel: str, path: str, leaf: str = "Property") -> ModelReference:
    """A reference to the element at the idShort ``path`` (collections down to the last, which is a ``leaf``)."""
    *inner, last = path.split("/")
    return ModelReference(key=(sm_key(aas, submodel), *(smc(p) for p in inner), Key(type_=leaf, value=last)))


def aas_ref(aas: str) -> ModelReference:
    return ModelReference(key=(Key(type_="AssetAdministrationShell", value=aas),))


def parameter(aas: str, skill: str, variable: str) -> ModelReference:
    """An input of the Start Operation of a skill (what a call sends)."""
    return ModelReference(key=(sm_key(aas, "Skills"), smc(skill), smc("Start"), Key(type_="Operation", value="Start"),
                               Key(type_="Property", value=variable)))


class Cap:
    """One capability of a fixture: where it is, how it is referenced, and its container once built."""

    def __init__(self, aas: str, name: str, meaning: str, set_: str = AUXILIARY):
        self.aas, self.name, self.meaning, self.set = aas, name, meaning, set_
        self.container: ModuleCapabilityContainer | None = None

    @property
    def key(self) -> tuple:
        return sm_key(self.aas, "CapabilityDescription"), smc(self.set), smc(self.name)

    def subject(self, index: int | str) -> ModelReference:
        """A subject by its index in Subjects, or by its name in the SubjectSet (D75)."""
        if isinstance(index, str):
            return ModelReference(key=(*self.key, smc("SubjectSet"), smc(index)))
        return ModelReference(key=(*self.key, smc("CapabilityRelations"), Key(type_=SML, value="Subjects"),
                                   Key(type_="ReferenceElement", value=str(index))))

    def prop(self, name: str, leaf: str = "Property") -> ModelReference:
        """The value of one of the capability's properties (``leaf`` Range for a range)."""
        return ModelReference(key=(*self.key, smc("PropertySet"), smc(name), Key(type_=leaf, value="Value")))

    def inside(self, path: str, leaf: str = "ReferenceElement") -> ModelReference:
        """An element of the CapabilityRelations (``ConditionSet/Pre/Term_00/Variable``)."""
        *inner, last = path.split("/")
        return ModelReference(key=(*self.key, smc("CapabilityRelations"), *(smc(p) for p in inner),
                                   Key(type_=leaf, value=last)))

    @property
    def capability_key(self) -> ModelReference:
        return ModelReference(key=(*self.key, Key(type_="Capability", value="Capability")))

    def build(self, subjects=(), *, pre=(), invariant=(), post=(), start=(), during=(), end=(), duration=None,
              properties=None, skill=None, general=None, call=None, constraints=None,
              relations=True, cost=None) -> "Cap":
        """The container: ``subjects`` (a list, or by name: the SubjectSet of D75) and the terms of each phase (lists), ``properties`` (name -> value, meaning),
        the ``skill`` that realizes it, the capability it is ``general``ized by."""
        conditions = ConditionSet(
            Pre=PreTerms(term=terms(pre)) if pre else None,
            Invariant=InvariantTerms(term=terms(invariant)) if invariant else None,
            Post=PostTerms(term=terms(post)) if post else None) if (pre or invariant or post) else None
        effects = EffectSet(
            Start=StartTerms(term=terms(start)) if start else None,
            During=DuringTerms(term=terms(during)) if during else None,
            End=EndTerms(term=terms(end)) if end else None) if (start or during or end) else None
        description = ModuleCapabilityRelations(
            CapabilityRealizedBy={"RealizedBy": RealizedBySkill(
                first=self.capability_key,
                second=ModelReference(key=(sm_key(self.aas, "Skills"), smc(skill))))} if skill else {},
            GeneralizedBySet={"GeneralizedBySet": GeneralizedBySet(CapabilityGeneralizedBy={
                "GeneralizedBy": CapabilityGeneralizedBy(first=self.capability_key, second=general.capability_key)})}
            if general else {},
            ConstraintSet=constraints or {}, Subjects=Subjects(value=list(subjects)) if subjects and not isinstance(subjects, dict) else None,
            ConditionSet=conditions, EffectSet=effects, Duration=duration, Cost=cost, SkillInvocation=call)
        self.container = ModuleCapabilityContainer(
            Capability=Capability(semantic_id=IDTA_CAPABILITY, supplemental_semantic_ids=[self.meaning]),
            SubjectSet=SubjectSet.of(**subjects) if isinstance(subjects, dict) else None,
            PropertySet={"PropertySet": StatedPropertySet(PropertyContainer={
                name: number_property(value, meaning) for name, (value, meaning) in properties.items()})}
            if properties else {},
            CapabilityRelations=description if relations else None)
        return self


def describe(*caps: Cap) -> ModuleCapabilityDescription:
    sets: dict[str, dict] = {}
    for cap in caps:
        sets.setdefault(cap.set, {})[cap.name] = cap.container
    return ModuleCapabilityDescription(id_short="CapabilityDescription", CapabilitySet={
        name: ModuleCapabilitySet(CapabilityContainer=containers) for name, containers in sets.items()})


def number_property(value, meaning: str) -> StatedProperty:
    """A number, or a Range where ``value`` is (min, max)."""
    if isinstance(value, tuple):
        return StatedProperty(PropertyRange={"Value": PropertyRange(
            min=repr(float(value[0])), max=repr(float(value[1])), value_type="xs:double", supplemental_semantic_ids=[meaning])})
    return StatedProperty(PropertyProperty={"Value": PropertyProperty(
        value=repr(float(value)), value_type="xs:double", supplemental_semantic_ids=[meaning])})


# ── Subjects ─────────────────────────────────────────────────────────────────────────────────────────────────

def _named(text: str | None) -> dict:
    return {"display_name": {"en": text}} if text else {}


def this(text: str | None = "This module") -> SelfSubject:
    return SelfSubject(**_named(text))


def fixed(reference: ModelReference, text: str | None) -> ExecutionSubject:
    return ExecutionSubject(value=reference, **_named(text))


def unit(text: str | None = "Unit") -> UnitSubject:
    """A unit of a liquid product (draft 10: it stands for the LiquidProduct type, which declares every state of a unit
    the fixtures' capabilities read)."""
    return UnitSubject.of_type("LiquidProduct", **_named(text))


liquid = unit


def occupant(text: str | None = "Task served") -> OccupantSubject:
    """The task occupying a resource (D50): it stands for lab:Task; the tree binds the task's IRI."""
    return OccupantSubject(**_named(text))


def of_unit(subject: ModelReference, name: str) -> SubjectElement:
    """An Argument reading a unit's state variable through its type (draft 10): Variables/Knowledge/<name> of
    LiquidProduct, its meaning lab:<name>."""
    return SubjectElement(subject, type_element("LiquidProduct", "Variables", "Knowledge", name), lab(name))


def of_own(aas: str, subject: ModelReference, name: str, meaning: str) -> SubjectElement:
    """An Argument reading a fixed subject's state variable, an element of its own AAS (Variables/Knowledge/<name>)."""
    return SubjectElement(subject, element(aas, "Variables", f"Knowledge/{name}", leaf=SMC), meaning)


def carrier(text: str) -> CarrierSubject:
    return CarrierSubject(**_named(text))


def place(text: str) -> PlaceSubject:
    return PlaceSubject(**_named(text))


def required(meaning: str, text: str) -> RequirementSubject:
    return RequirementSubject.of(meaning, **_named(text))


# ── Terms ────────────────────────────────────────────────────────────────────────────────────────────────────

def number(x: float) -> TermValue:
    return TermValue(value=repr(float(x)), value_type="xs:double")


def boolean(x: bool) -> TermValue:
    return TermValue(value="true" if x else "false", value_type="xs:boolean")


def iri(x: str) -> TermValueReference:
    """A vocabulary individual (draft 9): a ValueReference holding an ExternalReference to the IRI."""
    return individual(x)


def iri_literal(x: str) -> TermValue:
    """What draft 9 no longer allows as an operand: a Property of valueType xs:anyURI (fixture d47 only)."""
    return TermValue(value=x, value_type="xs:anyURI")


Formula = FormulaOperand                   # an arithmetic operand: its text and what each name stands for (the i-th becomes $i)


def _operand(operand) -> dict:
    if operand is None:
        return {}
    if isinstance(operand, TermValue):
        return {"Value": operand}
    if isinstance(operand, (ModelReference, ExternalReference)):
        return {"ValueReference": TermValueReference(value=operand)}
    return formula_fields(operand)


# What the fixtures' authors say in words about a term is its description; its display name is generated.
def holds(name: str, meaning: str | None, subject: ModelReference) -> StateRelation:
    """A boolean state variable as a condition: ``Equals(Fluent, True)``, true where its value is known to be true (draft 8: no bare Fluent)."""
    return exec_condition(meaning, subject, "eq", boolean(True), description=name)


def condition(name: str, meaning: str | None, subject: ModelReference, operator: str, operand=None) -> StateRelation:
    return exec_condition(meaning, subject, operator, operand, description=name)


def effect(name: str, meaning: str | None, subject: ModelReference, operator: str, operand=None,
           rate: ModelReference | None = None):
    return exec_effect(meaning, subject, operator, operand, rate=rate, description=name)


def terms(items) -> dict:
    return {f"Term_{i:02d}": item for i, item in enumerate(items)}


def conj(name: str, *items) -> And:
    return And(description=name, term=terms(items))


def disj(name: str, *items) -> Or:
    return Or(description=name, term=terms(items))


def negation(name: str, *items) -> Not:
    return Not(description=name, term=terms(items))


def variable(text: str, meaning: str = f"{TYPE_AAS}LiquidProduct") -> QuantifiedVariable:
    return QuantifiedVariable.over(meaning, display_name={"en": text})


def exists(name: str, var: QuantifiedVariable, *body) -> Exists:
    return Exists(description=name, Variable=var, Body=Body(term=terms(body)))


def for_all(name: str, var: QuantifiedVariable, *body) -> ForAll:
    return ForAll(description=name, Variable=var, Body=Body(term=terms(body)))


def for_all_effects(name: str, var: QuantifiedVariable, *body) -> EffectForAll:
    return EffectForAll(description=name, Variable=var, Body=EffectBody(term=terms(body)))


def when(name: str, if_: list, then: list) -> When:
    return When(description=name, Condition=WhenCondition(term=terms(if_)), Then=WhenThen(term=terms(then)))


def one_of(name: str, meaning: str, **outcomes) -> OneOfEffects:
    """``outcomes``: idShort -> (meaning, effects) or (meaning, effects, the conditions that select it: D40)."""
    return OneOfEffects(description=name, supplemental_semantic_ids=[EXEC_ONE_OF, meaning], outcome={
        id_short: Outcome(supplemental_semantic_ids=[m], term=terms(effects),
                          Condition=OutcomeCondition(term=terms(selects[0])) if selects else None)
        for id_short, (m, effects, *selects) in outcomes.items()})


def duration(operand) -> ExecutionDuration:
    return ExecutionDuration(**_operand(operand))


def cost(operand) -> ExecutionCost:
    return ExecutionCost(**_operand(operand))


# ── Skills, variables, mappings ──────────────────────────────────────────────────────────────────────────────

def skills(*named: tuple, errors: dict | None = None) -> ModuleSkills:
    """``named``: (skill, [(input, meaning[, (minimum, maximum)])]); ``errors``: the skill errors' idShorts and descriptions."""
    return ModuleSkills(
        id_short="Skills",
        **({"Errors": s.Errors(SkillError={name: s.SkillError(value=str(i + 1), description=text)
                                           for i, (name, text) in enumerate(errors.items())})} if errors else {}),
        Skill={name: ModuleSkill(
            supplemental_semantic_ids=[f"{SKILL}/Primitive"], SemanticId=s.SemanticId(value=f"{SKILL_TYPE}/{name}"),
            Start=s.Start(semantic_id=f"{SKILL}/Start", SkillOperation={"Start": s.SkillOperation(
                id_short="Start", semantic_id=f"{SKILL}/Start", input_variable=[
                    ParameterVariable(id_short=var, value="1.0", value_type="xs:double",
                                      supplemental_semantic_ids=[meaning], qualifiers=limits(*rest))
                    for var, meaning, *rest in inputs])}))
            for name, inputs in named})


def knowledge(*declared: str, measurements=None, **named: StateVariable) -> Variables:
    """A Variables submodel declaring state: ``declared`` are meanings of variables about the AAS itself (named after
    the meaning), ``named`` other StateVariables by idShort."""
    own = {m.rsplit("/", 1)[-1].rsplit(":", 1)[-1]: StateVariable.own(m) for m in declared}
    return Variables(id_short="Variables", Measurements=measurements, Knowledge=Knowledge(variable={**own, **named}))


def unit_knowledge(processes=None, events=None, **initial) -> Variables:
    """A product type's Variables: its units' state (no subject), each variable of ``initial`` (a lab name -> its
    initial value or None), and their ``processes`` and ``events`` (name -> Process or Event)."""
    def declared(value):
        if value is None:
            return {}
        text = repr(float(value)) if isinstance(value, float) else ("true" if value else "false")
        return {"Initial": StateVariableInitial(value=text, value_type="xs:double" if isinstance(value, float) else "xs:boolean")}
    return Variables(id_short="Variables", Knowledge=Knowledge(
        variable={name: StateVariable(supplemental_semantic_ids=[lab(name)], **declared(value))
                  for name, value in initial.items()},
        Processes=Processes(process=processes) if processes else None, Events=Events(event=events) if events else None))


def inside_knowledge(aas: str, path: str, leaf: str = "ReferenceElement") -> ModelReference:
    """An element below the Knowledge of the Variables submodel (``Processes/OpenClock/Subjects/0``)."""
    parts = path.split("/")
    keys = [Key(type_=SML if part == "Subjects" else SMC, value=part) for part in parts[:-1]]
    return ModelReference(key=(sm_key(aas, "Variables"), smc("Knowledge"), *keys, Key(type_=leaf, value=parts[-1])))


def located(aas: str) -> StateVariable:
    """Location, derived (draft 27): the shuttle is at the place that is occupied by it."""
    shuttle, target = (inside_knowledge(aas, f"Location/Derivation/Subjects/{i}") for i in (0, 1))
    return StateVariable.own(LOCATION, Derivation=Derivation(
        Subjects=Subjects(value=[this("This shuttle"), place("Place")]),
        Holds=DerivationHolds(term=terms([condition("It stands there", OCCUPIED_BY, target, "eq", shuttle)]))))


def dynamics_parts(subjects, if_, then, display: str | None = None) -> dict:
    return dict(Subjects=Subjects(value=list(subjects)), Condition=DynamicsCondition(term=terms(if_)),
                Effects=DynamicsEffects(term=terms(then)))


def transfer_point(aas: str) -> ModelReference:
    return element(aas, "Variables", "Measurements/Coordinates/TransferPoint", SMC)


def coordinates() -> MeasurementsGroup:
    return MeasurementsGroup(value={"Coordinates": Coordinates(coordinate={"TransferPoint": RelativeCoordinate(
        id_short="TransferPoint", display_name={"en": "Transfer point"},
        supplemental_semantic_ids=[lab("TransferPoint")], X=CoordinateX(value="100.0"), Y=CoordinateY(value="60.0"))})})


def mapping(aas: str, name: str, sink: str) -> AimcMappingConfiguration:
    """A mapping of the transfer point's coordinate into the state variable ``sink`` of the Knowledge."""
    return AimcMappingConfiguration(
        id_short=name, DefaultPollingInterval="0.0",
        Sources=[SourcesItem(SourceId="TransferPoint", Source=transfer_point(aas))],
        Sinks=[SinksItem(SinkId=sink, Sink=ModelReference(key=(sm_key(aas, "Variables"), smc("Knowledge"), smc(sink))))],
        Transformation=f"function aimc_main(sources)\n  return {{ {sink} = tonumber(sources.TransferPoint.X) or 0 }}\nend\n")


def mappings(*configurations) -> Aimc:
    return Aimc(id_short="AssetInterfacesMappingConfiguration",
                MappingConfigurations=AimcMappingConfigurations(value=list(configurations)))


# ── The fixtures ─────────────────────────────────────────────────────────────────────────────────────────────

FIXTURES: dict[str, Callable[[str], list]] = {}


def fixture(name: str):
    def register(build):
        FIXTURES[name] = build
        return build
    return register


def one(name: str, cap: Cap, **submodels) -> list:
    """The fixture's single AAS: its capability and what it needs besides."""
    return [make_aas(aas_id(name), capability_description=describe(cap), **submodels)]


# Group A: atoms ----------------------------------------------------------------------------------------------

@fixture("a01-literal-number")
def a01(name):
    cap = Cap(aas_id(name), "Filling", lab("Filling"), OFFERED)
    axis, vial = cap.subject(0), cap.subject(1)
    cap.build([this("This axis"), unit("Unit being filled")], pre=[
        condition("Unit empty", CV, vial, "eq", number(0.0)),
        condition("Needle at fill depth", POSITION, axis, "geq", number(40.0))])
    return one(name, cap, variables=knowledge(POSITION))


@fixture("a02-literal-boolean-and-iri")
def a02(name):
    cap = Cap(aas_id(name), "Filling", lab("Filling"), OFFERED)
    vial = cap.subject(0)
    cap.build([unit("Unit being filled")], end=[
        effect("Unit weighed", WEIGHED, vial, "assign", boolean(True)),
        effect("Fill in tolerance", FILL_RESULT, vial, "assign", iri(IN_TOLERANCE))])
    return one(name, cap)


@fixture("a03-parameter-operand")
def a03(name):
    a = aas_id(name)
    cap = Cap(a, "Dosing", lab("Dosing"))
    cap.build([unit("Unit dosed into")], skill="Dispense", end=[
        effect("Unit holds the dosed volume", CV, cap.subject(0), "increase", parameter(a, "Dispense", "Volume"))])
    return one(name, cap, skills=skills(("Dispense", [("Volume", lab("Volume"))])))


@fixture("a04-capability-property-operand")
def a04(name):
    cap = Cap(aas_id(name), "Dosing", lab("Dosing"))
    cap.build([this("This axis")], properties={"FillPosition": (40.0, lab("FillPosition"))}, pre=[
        condition("Needle at fill depth", POSITION, cap.subject(0), "geq", cap.prop("FillPosition"))])
    return one(name, cap, variables=knowledge(POSITION))


@fixture("a05-subject-operand")
def a05(name):
    cap = Cap(aas_id(name), "Occupying", lab("Occupying"), CONTROL)
    cap.build([this("This module"), unit("Unit received")], end=[
        effect("Unit held here", HELD_BY, cap.subject(1), "assign", cap.subject(0))])
    return one(name, cap)


@fixture("a19-implied-occupancy")
def a19(name):
    """The implied occupancy (D45, D50): a module that offers Occupying, occupied by a task; its Filling, which names no
    task, reads OccupiedBy(this module) = the task as the last term of its Invariant, the task its last subject, added by
    the reader, and so is durative."""
    occupying = Cap(aas_id(name), "Occupying", lab("Occupying"), CONTROL)
    occupying.build([this("This module"), unit("Unit received"), occupant()], end=[
        effect("Serves the task", OCCUPIED_BY, occupying.subject(0), "assign", occupying.subject(2))])
    filling = Cap(aas_id(name), "Filling", lab("Filling"), OFFERED)
    filling.build([this("This module"), unit("Unit being filled")], pre=[
        condition("Needle at fill depth", POSITION, filling.subject(0), "geq", number(40.0))])
    return [make_aas(aas_id(name), capability_description=describe(occupying, filling),
                     variables=knowledge(POSITION, OCCUPIED_BY))]


@fixture("a06-formula-arguments")
def a06(name):
    cap = Cap(aas_id(name), "Dosing", lab("Dosing"))
    axis, container = cap.subject(0), cap.subject(1)
    cap.build([this("This axis"), liquid("Container in the nest")], properties={"NestPosition": (70.0, lab("NestPosition"))},
              invariant=[condition("Needle inside the rim", POSITION, axis, "geq", Formula(
                  "NestPosition - RimHeight + 2 * pi",
                  {"NestPosition": cap.prop("NestPosition"), "RimHeight": of_unit(container, "RimHeight")}))])
    return one(name, cap, variables=knowledge(POSITION))


@fixture("a20-subject-set")
def a20(name):
    """a06 with its subjects by name (D75): the same reading, each subject its place in the SubjectSet."""
    cap = Cap(aas_id(name), "Dosing", lab("Dosing"))
    axis, container = cap.subject("Axis"), cap.subject("Unit")
    cap.build({"Axis": this("This axis"), "Unit": liquid("Container in the nest")},
              properties={"NestPosition": (70.0, lab("NestPosition"))},
              invariant=[condition("Needle inside the rim", POSITION, axis, "geq", Formula(
                  "NestPosition - RimHeight + 2 * pi",
                  {"NestPosition": cap.prop("NestPosition"), "RimHeight": of_unit(container, "RimHeight")}))])
    return one(name, cap, variables=knowledge(POSITION))


@fixture("a07-set-valued")
def a07(name):
    cap = Cap(aas_id(name), "Handover", lab("Releasing"), CONTROL)
    tray, leaving, arriving = cap.subject(0), cap.subject(1), cap.subject(2)
    cap.build([this("This tray"), unit("Unit leaving"), unit("Unit arriving")],
              pre=[condition("Tray holds the unit", CARRYING, tray, "in", leaving)],
              end=[effect("Unit leaves the tray", CARRYING, tray, "remove", leaving),
                   effect("Next unit joins", CARRYING, tray, "add", arriving)])
    carrying = StateVariable.own(CARRYING, ValueType=StateVariableValueType(value="reference"),
                                 Cardinality=StateVariableCardinality(value="set"))
    return one(name, cap, variables=knowledge(Carrying=carrying))


@fixture("a08-unchanged")
def a08(name):
    cap = Cap(aas_id(name), "Weighing", lab("Weighing"))
    cap.build([this("This axis")], invariant=[condition("Needle still", POSITION, cap.subject(0), "unchanged")])
    return one(name, cap, variables=knowledge(POSITION))


@fixture("a09-increase-decrease")
def a09(name):
    cap = Cap(aas_id(name), "Dosing", lab("Dosing"))
    target, source = cap.subject(0), cap.subject(1)
    cap.build([unit("Unit dosed into"), unit("Source container")], end=[
        effect("Unit gains 2 mL", CV, target, "increase", number(2.0)),
        effect("Source loses 2 mL", CV, source, "decrease", number(2.0))])
    return one(name, cap)


@fixture("a10-measured-and-clear")
def a10(name):
    cap = Cap(aas_id(name), "Weighing", lab("Weighing"))
    device, vial = cap.subject(0), cap.subject(1)
    cap.build([this("This device"), unit("Unit on the scale")], end=[
        effect("Unit's weight known", FILL_WEIGHT, vial, "measured"),
        effect("Free again", OCCUPIED_BY, device, "clear")])
    return one(name, cap, variables=knowledge(OCCUPIED_BY))


@fixture("a11-end-rate")
def a11(name):
    a = aas_id(name)
    cap = Cap(a, "Dosing", lab("Dosing"))
    cap.build([unit("Unit dosed into")], skill="Dispense", end=[
        effect("Unit holds the dosed volume", CV, cap.subject(0), "increase", parameter(a, "Dispense", "Volume"),
               rate=parameter(a, "Dispense", "FlowRate"))])
    return one(name, cap, skills=skills(("Dispense", [("Volume", lab("Volume")), ("FlowRate", lab("FlowRate"))])))


@fixture("a12-during")
def a12(name):
    cap = Cap(aas_id(name), "Dosing", lab("Dosing"))
    axis, container = cap.subject(0), cap.subject(1)
    cap.build([this("This axis"), liquid("Container in the nest")], properties={"NestPosition": (70.0, lab("NestPosition"))},
              during=[effect("Outlet immersion", lab("OutletImmersion"), container, "assign", Formula(
                  "Position - NestPosition + InnerBottomHeight",
                  {"Position": of_own(aas_id(name), axis, "Position", POSITION), "NestPosition": cap.prop("NestPosition"),
                   "InnerBottomHeight": of_unit(container, "InnerBottomHeight")}))])
    return one(name, cap, variables=knowledge(POSITION))


@fixture("a13-duration-value")
def a13(name):
    cap = Cap(aas_id(name), "MoveToPosition", lab("Transporting"))
    cap.build([this("This shuttle"), place("Target place")], duration=duration(number(3.0)), end=[
        effect("Shuttle at the place", LOCATION, cap.subject(0), "assign", cap.subject(1))])
    return one(name, cap, variables=knowledge(Location=located(aas_id(name))))


@fixture("a14-duration-formula")
def a14(name):
    a = aas_id(name)
    cap = Cap(a, "Dosing", lab("Dosing"))
    cap.build([unit("Unit dosed into")], skill="Dispense", properties={"FlowRate": (1.0, lab("FlowRate"))},
              duration=duration(Formula("Volume / FlowRate", {
                  "Volume": parameter(a, "Dispense", "Volume"), "FlowRate": cap.prop("FlowRate")})),
              end=[effect("Unit holds the dosed volume", CV, cap.subject(0), "increase",
                          parameter(a, "Dispense", "Volume"))])
    return one(name, cap, skills=skills(("Dispense", [("Volume", lab("Volume"))])))


@fixture("a15-min-max")
def a15(name):
    a = aas_id(name)
    cap = Cap(a, "Dosing", lab("Dosing"))
    axis, container = cap.subject(0), cap.subject(1)
    cap.build([this("This axis"), liquid("Container in the nest")], skill="Dispense",
              properties={"NestPosition": (70.0, lab("NestPosition")), "FlowRate": (1.0, lab("FlowRate"))},
              pre=[condition("Needle inside the rim", POSITION, axis, "geq", Formula(
                  "min(NestPosition, 80) - RimHeight",
                  {"NestPosition": cap.prop("NestPosition"), "RimHeight": of_unit(container, "RimHeight")}))],
              duration=duration(Formula("max(2, Volume / FlowRate, 0.5)", {
                  "Volume": parameter(a, "Dispense", "Volume"), "FlowRate": cap.prop("FlowRate")})))
    return one(name, cap, variables=knowledge(POSITION), skills=skills(("Dispense", [("Volume", lab("Volume"))])))


@fixture("a16-cost-value")
def a16(name):
    cap = Cap(aas_id(name), "MoveToPosition", lab("Transporting"))
    cap.build([this("This shuttle"), place("Target place")], duration=duration(number(3.0)), cost=cost(number(2.5)), end=[
        effect("Shuttle at the place", LOCATION, cap.subject(0), "assign", cap.subject(1))])
    return one(name, cap, variables=knowledge(Location=located(aas_id(name))))


@fixture("a17-cost-formula")
def a17(name):
    a = aas_id(name)
    cap = Cap(a, "Dosing", lab("Dosing"))
    cap.build([unit("Unit dosed into")], skill="Dispense", properties={"FlowRate": (1.0, lab("FlowRate"))},
              cost=cost(Formula("max(1, 2 * Volume)", {"Volume": parameter(a, "Dispense", "Volume")})),
              end=[effect("Unit holds the dosed volume", CV, cap.subject(0), "increase",
                          parameter(a, "Dispense", "Volume"))])
    return one(name, cap, skills=skills(("Dispense", [("Volume", lab("Volume"))])))


@fixture("a18-subject-element")
def a18(name):
    """Draft 10: a formula reads its subjects' elements through their types (RelationshipElement Arguments): the unit's
    inner bottom (state: in the LiquidProduct type's Knowledge), the shuttle's mount (static: a coordinate of the
    Shuttle type, its absolute Z), the axis's own origin (an element of this AAS, its absolute Z); the formula says
    what its result is (lab:Position, mm) and is named after it."""
    a = aas_id(name)
    cap = Cap(a, "Positioning", lab("Positioning"))
    axis, vial, shuttle = cap.subject(0), cap.subject(1), cap.subject(2)
    cap.build([this("This axis"), unit("Container under the needle"), carrier("Shuttle holding it")],
              properties={"BottomClearance": (1.0, lab("BottomClearance"))},
              invariant=[condition("Needle above the bottom", POSITION, axis, "leq", Formula(
                  "AxisOrigin - Mount - InnerBottomHeight - BottomClearance", {
                      "AxisOrigin": SubjectElement(THIS_AAS, element(a, "Variables", "Measurements/Coordinates/AxisOrigin", SMC),
                                                   lab("AbsoluteZ")),
                      "Mount": SubjectElement(shuttle, type_element(
                          "Shuttle", "Variables", "Measurements", "Coordinates", "Mount"), lab("AbsoluteZ")),
                      "InnerBottomHeight": of_unit(vial, "InnerBottomHeight"),
                      "BottomClearance": cap.prop("BottomClearance"),
                  }).typed(POSITION, "mm", "Lowest needle position")),
                  condition("Container on the shuttle", HELD_BY, vial, "eq", shuttle)])
    origin = RelativeCoordinate(id_short="AxisOrigin", supplemental_semantic_ids=[lab("AxisOrigin")], Z=CoordinateZ(value="70.0"))
    return one(name, cap, variables=knowledge(POSITION, measurements=MeasurementsGroup(value={
        "Coordinates": Coordinates(coordinate={"AxisOrigin": origin})})))


# Group B: connectives ----------------------------------------------------------------------------------------

@fixture("b01-implicit-and")
def b01(name):
    cap = Cap(aas_id(name), "Filling", lab("Filling"), OFFERED)
    vial = cap.subject(0)
    cap.build([unit("Unit being filled")], pre=[
        condition("Unit empty", CV, vial, "eq", number(0.0)),
        condition("Unit not weighed", WEIGHED, vial, "eq", boolean(False)),
        conj("Open unit", condition("Unit not stoppered", STOPPERED, vial, "eq", boolean(False)),
             condition("Unit not capped", CAPPED, vial, "eq", boolean(False)))])
    return one(name, cap)


@fixture("b02-and-or-not")
def b02(name):
    cap = Cap(aas_id(name), "Inspection", lab("Inspection"), OFFERED)
    vial = cap.subject(0)
    cap.build([unit("Unit inspected")], pre=[
        disj("Weighed or stoppered", holds("Unit weighed", WEIGHED, vial),
             holds("Unit stoppered", STOPPERED, vial)),
        negation("Not inspected", holds("Unit inspected", INSPECTED, vial)),
        conj("Stoppered and not capped", holds("Unit stoppered", STOPPERED, vial),
             negation("Not capped", holds("Unit capped", CAPPED, vial)))])
    return one(name, cap)


@fixture("b03-exists")
def b03(name):
    cap = Cap(aas_id(name), "Unloading", lab("Unloading"), OFFERED)
    tray, any_unit = cap.subject(0), cap.inside("ConditionSet/Pre/Term_00/Variable")
    cap.build([this("This tray")], pre=[exists(
        "A weighed unit is on the tray", variable("Any unit on the tray"),
        condition("Unit held here", HELD_BY, any_unit, "eq", tray),
        holds("Unit weighed", WEIGHED, any_unit))])
    return one(name, cap)


@fixture("b04-forall-condition")
def b04(name):
    cap = Cap(aas_id(name), "Unloading", lab("Unloading"), OFFERED)
    every = cap.inside("ConditionSet/Pre/Term_00/Variable")
    cap.build([this("This tray")], pre=[for_all(
        "Every unit is weighed", variable("Every unit"),
        holds("Unit weighed", WEIGHED, every))])
    return one(name, cap)


@fixture("b05-forall-effect")
def b05(name):
    cap = Cap(aas_id(name), "Releasing", lab("Releasing"), CONTROL)
    shuttle, every = cap.subject(1), cap.inside("EffectSet/End/Term_00/Variable")
    cap.build([this("This module"), carrier("Collecting shuttle")], end=[for_all_effects(
        "Every unit goes on the shuttle", variable("Every unit in the module"),
        effect("Unit on the shuttle", HELD_BY, every, "assign", shuttle))])
    return one(name, cap)


@fixture("b06-when")
def b06(name):
    cap = Cap(aas_id(name), "Filling", lab("Filling"), OFFERED)
    vial = cap.subject(0)
    cap.build([unit("Unit being filled")], end=[when(
        "Weighed if in tolerance", [condition("Fill in tolerance", FILL_RESULT, vial, "eq", iri(IN_TOLERANCE))],
        [effect("Unit weighed", WEIGHED, vial, "assign", boolean(True))])])
    return one(name, cap)


@fixture("b07-oneof-classification")
def b07(name):
    cap = Cap(aas_id(name), "Filling", lab("Filling"), OFFERED)
    vial = cap.subject(0)
    cap.build([unit("Unit being filled")], end=[
        effect("Unit's weight known", FILL_WEIGHT, vial, "measured"),
        one_of("Fill classified", FILL_RESULT,
               InTolerance=(IN_TOLERANCE, [effect("Fill in tolerance", FILL_RESULT, vial, "assign", iri(IN_TOLERANCE))],
                            [condition("Heavy enough", FILL_WEIGHT, vial, "geq", number(1.9))]),
               OutOfTolerance=(OUT_OF_TOLERANCE, [
                   effect("Fill out of tolerance", FILL_RESULT, vial, "assign", iri(OUT_OF_TOLERANCE))],
                   [condition("Too light", FILL_WEIGHT, vial, "lt", number(1.9))]))])
    return one(name, cap)


def expecting(name: str) -> list:
    """b07's Filling without its Conditions, InTolerance qualified as the expected Outcome (draft 25)."""
    cap = Cap(aas_id(name), "Filling", lab("Filling"), OFFERED)
    vial = cap.subject(0)
    classified = one_of("Fill classified", FILL_RESULT, **{
        id_short: (value, [effect(text, FILL_RESULT, vial, "assign", iri(value))])
        for id_short, value, text in (("InTolerance", IN_TOLERANCE, "Fill in tolerance"),
                                      ("OutOfTolerance", OUT_OF_TOLERANCE, "Fill out of tolerance"))})
    classified.outcome["InTolerance"].qualifiers = [expected_outcome()]
    cap.build([unit("Unit being filled")], end=[classified])
    return one(name, cap)


@fixture("b08-oneof-expected-outcome")
def b08(name):
    return expecting(name)


# Group C: subjects, knowledge, goals, specialization ---------------------------------------------------------

@fixture("c01-subjects-every-kind")
def c01(name):
    a, axis = aas_id(name), aas_id(name, "axis")
    cap = Cap(a, "Filling", lab("Filling"), OFFERED)
    cap.build([this("This module"), fixed(aas_ref(axis), "Needle axis"), fixed(transfer_point(a), "Own transfer point"),
               unit("Unit being filled"), carrier("Delivering shuttle"), place("Target place"),
               required(lab("FillVolume"), "Required fill volume")],
              pre=[condition("Unit on the shuttle", HELD_BY, cap.subject(3), "eq", cap.subject(4))])
    return [make_aas(a, capability_description=describe(cap), variables=Variables(
        id_short="Variables", Measurements=coordinates())), make_aas(axis)]


@fixture("c02-knowledge")
def c02(name):
    a = aas_id(name)
    declared = knowledge(
        measurements=coordinates(), Location=located(a),
        ContentVolume=StateVariable.own(CV, Initial=StateVariableInitial(value="0.0", value_type="xs:double")),
        TransferPointX=StateVariable.about(lab("AbsoluteX"), transfer_point(a)))
    return [make_aas(a, variables=declared,
                     asset_interfaces_mapping_configuration=mappings(mapping(a, "TransferPoint", "TransferPointX")))]


@fixture("c03-batch-goal")
def c03(name):
    product, batch = aas_id(name, "product"), aas_id(name, "batch")
    filling = Cap(product, "Filling", lab("Filling"), REQUIRED).build(
        properties={"FillVolume": (2.0, lab("FillVolume"))}, relations=False)
    the_unit = ModelReference(key=(sm_key(batch, "Goal"), Key(type_=SML, value="Subjects"),
                                   Key(type_="ReferenceElement", value="0")))
    goal = Goal(Subjects=Subjects(value=[unit("The unit")]), Condition=GoalCondition(term=terms([
        condition("Filled with the required volume", CV, the_unit, "eq", filling.prop("FillVolume")),
        holds("Weighed", WEIGHED, the_unit)])))
    return [
        make_aas(product, FixtureProduct, capability_description=describe(filling)),
        make_aas(batch, Batch, batch_information=BatchInformation(
            ProductType=BatchProductType(value=aas_ref(product)), Quantity=BatchQuantity(value="3")), goal=goal)]


# Goals with constraints, preferences and a metric (c05 to c08) ---------------------------------------------

def goal_environment(name: str, parts, the_unit_is=unit) -> list:
    """A product type and a batch of it; ``parts(the_unit, batch)`` gives the Goal's condition (a list of terms) and
    the optional Constraints, Preferences and Metric."""
    product, batch = aas_id(name, "product"), aas_id(name, "batch")
    the_unit = ModelReference(key=(sm_key(batch, "Goal"), Key(type_=SML, value="Subjects"),
                                   Key(type_="ReferenceElement", value="0")))
    given = parts(the_unit, batch)
    goal = Goal(Subjects=Subjects(value=[the_unit_is("The unit")]), Condition=GoalCondition(term=terms(given.pop("condition"))),
                **given)
    return [make_aas(product, FixtureProduct), make_aas(batch, Batch, batch_information=BatchInformation(
        ProductType=BatchProductType(value=aas_ref(product)), Quantity=BatchQuantity(value="3")), goal=goal)]


def condition_set(cls, **named):
    return {key: cls(term=terms(items)) for key, items in named.items()}


def always(name, *items):
    return AlwaysConstraint(description=name, term=terms(items))


def sometime(name, *items):
    return SometimeConstraint(description=name, term=terms(items))


def at_most_once(name, *items):
    return AtMostOnceConstraint(description=name, term=terms(items))


def sometime_before(name, trigger, witness):
    return SometimeBeforeConstraint(description=name, Trigger=ConstraintTrigger(term=terms(trigger)),
                                    Witness=ConstraintWitness(term=terms(witness)))


def sometime_after(name, trigger, witness):
    return SometimeAfterConstraint(description=name, Trigger=ConstraintTrigger(term=terms(trigger)),
                                   Witness=ConstraintWitness(term=terms(witness)))


def within(name, seconds, *items):
    return WithinConstraint(description=name, Time=ConstraintTime(value=repr(float(seconds))), term=terms(items))


def constraints(*items) -> GoalConstraints:
    return GoalConstraints(constraint={f"Constraint_{i:02d}": item for i, item in enumerate(items)})


def preference(name, *items) -> Preference:
    return Preference(display_name={"en": name}, term=terms(items))


def preferences(**named: Preference) -> GoalPreferences:
    return GoalPreferences(preference=named)


def total(iri_: str) -> ExternalReference:
    return ExternalReference(key=(Key(type_="GlobalReference", value=iri_),))


def metric(direction: str, text: str, table: dict) -> GoalMetric:
    """A Metric: the Objective Minimize or Maximize (draft 9) wrapping the formula and its Arguments."""
    objective = {"minimize": MetricMinimize, "maximize": MetricMaximize}[direction]
    return GoalMetric(**{objective.model_fields["id_short"].default: objective(**formula_fields(FormulaOperand(text, table)))})


def metric_of(direction: str, reference) -> GoalMetric:
    """A Metric whose objective wraps one reference (total time alone), with no formula."""
    objective = {"minimize": MetricMinimize, "maximize": MetricMaximize}[direction]
    return GoalMetric(**{objective.model_fields["id_short"].default: objective(ValueReference=TermValueReference(value=reference))})


def preference_ref(batch: str, name: str) -> ModelReference:
    return ModelReference(key=(sm_key(batch, "Goal"), smc("Preferences"), smc(name)))


@fixture("c05-goal-constraints")
def c05(name):
    def parts(the_unit, batch):
        def is_(meaning, value):
            name = meaning.rsplit("/", 1)[-1]
            return holds(name, meaning, the_unit) if value else condition(name, meaning, the_unit, "eq", boolean(False))
        return dict(condition=[is_(STOPPERED, True)], Constraints=constraints(
            always("Never spoiled", is_(SPOILED, False)),
            sometime("Weighed at some point", is_(WEIGHED, True)),
            at_most_once("One open stretch", is_(STOPPERED, False)),
            sometime_before("Weigh before stoppering", [is_(STOPPERED, True)], [is_(WEIGHED, True)]),
            sometime_after("Stopper after weighing", [is_(WEIGHED, True)], [is_(STOPPERED, True)]),
            within("Stoppered within ten minutes", 600, is_(STOPPERED, True))))
    return goal_environment(name, parts)


@fixture("c06-goal-preferences")
def c06(name):
    def parts(the_unit, batch):
        return dict(condition=[holds("Weighed", WEIGHED, the_unit)], Preferences=preferences(
            InTolerance=preference("Fill in tolerance", condition("In tolerance", FILL_RESULT, the_unit, "eq", iri(IN_TOLERANCE))),
            Capped=preference("Unit capped", holds("Capped", CAPPED, the_unit))))
    return goal_environment(name, parts)


@fixture("c07-goal-metric")
def c07(name):
    def parts(the_unit, batch):
        return dict(
            condition=[holds("Weighed", WEIGHED, the_unit)],
            Preferences=preferences(InTolerance=preference(
                "Fill in tolerance", condition("In tolerance", FILL_RESULT, the_unit, "eq", iri(IN_TOLERANCE)))),
            Metric=metric("minimize", "Time + 2 * Cost + 5 * Violations", {
                "Time": total(METRIC_TOTAL_TIME), "Cost": total(METRIC_TOTAL_COST),
                "Violations": preference_ref(batch, "InTolerance")}))
    return goal_environment(name, parts)


@fixture("c08-goal-metric-state")
def c08(name):
    def parts(the_unit, batch):
        return dict(condition=[holds("Weighed", WEIGHED, the_unit)],
                    Metric=metric("maximize", "Content", {"Content": of_unit(the_unit, "ContentVolume")}))
    return goal_environment(name, parts, liquid)


@fixture("c12-goal-metric-reference")
def c12(name):
    """The objective wraps one reference, no formula: minimize the plan's total time."""
    def parts(the_unit, batch):
        return dict(condition=[holds("Weighed", WEIGHED, the_unit)], Metric=metric_of("minimize", total(METRIC_TOTAL_TIME)))
    return goal_environment(name, parts)


# Dynamics: processes and events of a product type's Knowledge (c09, c10) ---------------------------------------

def open_product(name: str, dynamics) -> list:
    """A product type with a required Stoppering (OpenRate, MaxOpenTime) and the unit's state OpenTime, Stoppered and
    Spoiled; ``dynamics(product, cap)`` gives ``processes`` and ``events``."""
    product = aas_id(name)
    cap = Cap(product, "Stoppering", lab("Stoppering"), REQUIRED).build(
        properties={"OpenRate": (1.0, lab("OpenRate")), "MaxOpenTime": (600.0, lab("MaxOpenTime"))}, relations=False)
    return [make_aas(product, FixtureProduct, capability_description=describe(cap),
                     variables=unit_knowledge(**dynamics(product, cap), OpenTime=0.0, Stoppered=False, Spoiled=False))]


def the_unit_of(aas: str, path: str) -> ModelReference:
    return inside_knowledge(aas, f"{path}/Subjects/0")


@fixture("c09-process")
def c09(name):
    def dynamics(a, cap):
        unit0 = the_unit_of(a, "Processes/OpenClock")
        return dict(processes={"OpenClock": Process(display_name={"en": "Open time runs"}, **dynamics_parts(
            [unit("Unit")], [condition("Unit open", STOPPERED, unit0, "eq", boolean(False))],
            [effect("Open time grows", OPEN_TIME, unit0, "increase", None, rate=cap.prop("OpenRate"))]))})
    return open_product(name, dynamics)


@fixture("c10-event")
def c10(name):
    def dynamics(a, cap):
        unit0 = the_unit_of(a, "Events/Spoil")
        return dict(events={"Spoil": Event(display_name={"en": "Spoils when open too long"}, **dynamics_parts(
            [unit("Unit")],
            [condition("Open too long", OPEN_TIME, unit0, "gt", cap.prop("MaxOpenTime")),
             condition("Unit open", STOPPERED, unit0, "eq", boolean(False))],
            [effect("Unit spoiled", SPOILED, unit0, "assign", boolean(True))]))})
    return open_product(name, dynamics)


# Derivations (c11, c13) ---------------------------------------------------------------------------------------------

def free_station(name: str, derivation: Derivation | None, meaning: str = FREE, **variable_kwargs) -> list:
    return [make_aas(aas_id(name), variables=Variables(id_short="Variables", Knowledge=Knowledge(variable={
        "Free": StateVariable.own(meaning, Derivation=derivation, **variable_kwargs)})))]


def not_held(a: str) -> Derivation:
    """Free: no unit is held by this station (Not Exists unit: HeldBy = S0)."""
    station = inside_knowledge(a, "Free/Derivation/Subjects/0")
    any_unit = inside_knowledge(a, "Free/Derivation/Holds/Term_00/Term_00/Variable")
    return Derivation(Subjects=Subjects(value=[this("This station")]), Holds=DerivationHolds(term=terms([negation(
        "No unit is held", exists("A unit is held here", variable("Any unit"),
                                  condition("Unit held here", HELD_BY, any_unit, "eq", station)))])))


@fixture("c11-derivation")
def c11(name):
    return free_station(name, not_held(aas_id(name)))


@fixture("c13-derivation-reference")
def c13(name):
    """Location of a carrier: the place whose position is within 5 mm of its own along X (draft 27)."""
    a, x = aas_id(name), lab("AbsoluteX")
    shuttle, target = (inside_knowledge(a, f"Location/Derivation/Subjects/{i}") for i in (0, 1))
    at = Derivation(Subjects=Subjects(value=[this("This shuttle"), place("Place")]), Holds=DerivationHolds(term=terms([
        condition("Not before it", x, shuttle, "geq", Formula("Place - 5", {"Place": SubjectElement(target, target, x)})),
        condition("Not beyond it", x, shuttle, "leq", Formula("Place + 5", {"Place": SubjectElement(target, target, x)}))])))
    return [make_aas(a, variables=Variables(id_short="Variables", Knowledge=Knowledge(variable={
        "Location": StateVariable.own(LOCATION, Derivation=at), "X": StateVariable.own(x)})))]


def specialization(name: str, widen: bool = False, drop_effect: bool = False) -> list:
    """A component's Positioning, and the module's NeedlePositioning that generalizes to it: the module's subjects
    are not in the component's order (its axis is the second), and it narrows the needle's position and adds the unit's
    content. ``widen`` loosens the position bound instead; ``drop_effect`` leaves out the component's End effect."""
    component, module = aas_id(name, "component"), aas_id(name, "module")
    general = Cap(component, "Positioning", lab("Positioning"))
    general.build([this("This axis"), unit("Unit moved")],
                  pre=[condition("Axis lifted", POSITION, general.subject(0), "geq", number(3.0))],
                  end=[effect("Unit no longer weighed", WEIGHED, general.subject(1), "assign", boolean(False))])
    specific = Cap(module, "NeedlePositioning", lab("Positioning"))
    axis, moved = specific.subject(1), specific.subject(2)
    specific.build(
        [this("This module"), fixed(aas_ref(component), "Needle axis"), unit("Unit moved")], general=general,
        pre=[condition("Needle lifted", POSITION, axis, "geq", number(1.0 if widen else 5.0)),
             condition("Unit empty", CV, moved, "eq", number(0.0))],
        end=[effect("Unit no longer capped", CAPPED, moved, "assign", boolean(False)) if drop_effect else
             effect("Unit no longer weighed", WEIGHED, moved, "assign", boolean(False))])
    return [make_aas(component, capability_description=describe(general), variables=knowledge(POSITION)),
            make_aas(module, capability_description=describe(specific))]


@fixture("c04-specialization-superset")
def c04(name):
    return specialization(name)


# Group D: one invalid model per code of section 11 -------------------------------------------------------------

def limits(bounds: tuple | None = None) -> list[Qualifier]:
    """An Operation input's Minimum and Maximum, as a module's skills declare them (qualifiers)."""
    return [] if bounds is None else [Qualifier(type_=kind, value=repr(float(v)), value_type="xs:double", kind="ConceptQualifier")
                                      for kind, v in zip(("Minimum", "Maximum"), bounds)]


def dosing(name: str, build, **submodels) -> list:
    """A Dosing capability the ``build`` function fills in, given the capability."""
    cap = Cap(aas_id(name), "Dosing", lab("Dosing"))
    build(cap)
    return one(name, cap, **submodels)


@fixture("d01-structure-kind")
def d01(name):
    def build(cap):
        term = condition("Unit empty", CV, cap.subject(0), "eq", number(0.0))
        term.semantic_id = f"{BASE_URL}/execution/Maybe/1/0"
        cap.build([unit()], pre=[term])
    return dosing(name, build)


@fixture("d02-structure-meaning")
def d02(name):
    return dosing(name, lambda cap: cap.build([unit()], pre=[
        condition("Unit empty", None, cap.subject(0), "eq", number(0.0))]))


@fixture("d03-structure-operand")
def d03(name):
    return dosing(name, lambda cap: cap.build([unit()], pre=[condition("Unit empty", CV, cap.subject(0), "eq")]))


@fixture("d04-structure-rate")
def d04(name):
    return dosing(name, lambda cap: cap.build(
        [unit()], properties={"FlowRate": (1.0, lab("FlowRate"))}, start=[
            effect("Unit holds a volume", CV, cap.subject(0), "assign", number(1.0), rate=cap.prop("FlowRate"))]))


@fixture("d05-structure-not-arity")
def d05(name):
    def build(cap):
        vial = cap.subject(0)
        cap.build([unit()], pre=[negation("Neither", holds("Unit weighed", WEIGHED, vial),
                                          holds("Unit capped", CAPPED, vial))])
    return dosing(name, build)


@fixture("d06-structure-placement")
def d06(name):
    def build(cap):
        vial = cap.subject(0)
        cap.build([unit()], start=[one_of(
            "Fill classified", FILL_RESULT,
            InTolerance=(IN_TOLERANCE, [effect("Fill in tolerance", FILL_RESULT, vial, "assign", iri(IN_TOLERANCE))]),
            OutOfTolerance=(OUT_OF_TOLERANCE, [
                effect("Fill out of tolerance", FILL_RESULT, vial, "assign", iri(OUT_OF_TOLERANCE))]))])
    return dosing(name, build)


@fixture("d07-structure-subject-name")
def d07(name):
    return dosing(name, lambda cap: cap.build([unit(None)], pre=[condition("Unit empty", CV, cap.subject(0), "eq", number(0.0))]))


@fixture("d08-reference-unresolved")
def d08(name):
    a = aas_id(name)
    return dosing(name, lambda cap: cap.build([unit()], end=[
        effect("Unit holds the dosed volume", CV, cap.subject(0), "increase", parameter(a, "Dispense", "Volume"))]))


@fixture("d09-reference-subject")
def d09(name):
    def build(cap):
        cap.build([unit()], properties={"FillVolume": (2.0, lab("FillVolume"))},
                  pre=[condition("Unit empty", CV, cap.prop("FillVolume"), "eq", number(0.0))])
    return dosing(name, build)


@fixture("d10-reference-scope")
def d10(name):
    def build(cap):
        outside = cap.inside("ConditionSet/Pre/Term_00/Variable")
        cap.build([unit()], pre=[
            exists("A unit is weighed", variable("Any unit"),
                   holds("Unit weighed", WEIGHED, outside)),
            holds("Unit weighed", WEIGHED, outside)])
    return dosing(name, build)


@fixture("d11-operand-type")
def d11(name):
    return dosing(name, lambda cap: cap.build([unit()], pre=[
        condition("Unit weighed", WEIGHED, cap.subject(0), "eq", number(0.0))]))


@fixture("d47-operand-type-anyuri")
def d47(name):
    """A reference-valued property compared with an xs:anyURI Property: draft 9 allows only a reference to the individual."""
    return dosing(name, lambda cap: cap.build([unit()], pre=[
        condition("Fill in tolerance", FILL_RESULT, cap.subject(0), "eq", iri_literal(IN_TOLERANCE))]))


@fixture("d48-reference-type-element")
def d48(name):
    """An Argument reads an element its subject's type does not make mandatory (LiquidProduct has no Weight)."""
    return dosing(name, lambda cap: cap.build([unit()], pre=[
        condition("Content at least the weight", CV, cap.subject(0), "geq", Formula("Weight", {"Weight": SubjectElement(
            cap.subject(0), type_element("LiquidProduct", "Variables", "Knowledge", "Weight"), lab("Weight"))}))]))


@fixture("d49-reference-meaning")
def d49(name):
    """An Argument's meaning is not that of the element it reads (the rim height read as the inner diameter)."""
    return dosing(name, lambda cap: cap.build([unit()], pre=[
        condition("Content at most the diameter", CV, cap.subject(0), "leq", Formula("Diameter", {"Diameter": SubjectElement(
            cap.subject(0), type_element("LiquidProduct", "Variables", "Knowledge", "RimHeight"), lab("InnerDiameter"))}))]))


@fixture("d50-declaration-type")
def d50(name):
    """A capability reads a property of a run-time subject that its type does not declare: a unit of any product (the
    Product type declares only HeldBy) and its content."""
    return dosing(name, lambda cap: cap.build([UnitSubject(display_name={"en": "Unit"})], pre=[
        condition("Unit empty", CV, cap.subject(0), "eq", number(0.0))]))


@fixture("d12-operator-cardinality")
def d12(name):
    return dosing(name, lambda cap: cap.build([unit()], pre=[
        condition("Unit holds 1 mL", CV, cap.subject(0), "in", number(1.0))]))


@fixture("d13-operator-unchanged")
def d13(name):
    return dosing(name, lambda cap: cap.build([unit()], pre=[condition("Content kept", CV, cap.subject(0), "unchanged")]))


@fixture("d14-operator-during")
def d14(name):
    return dosing(name, lambda cap: cap.build([unit()], during=[
        effect("Content grows", CV, cap.subject(0), "increase", number(1.0))]))


@fixture("d15-operator-equal-measured")
def d15(name):
    def build(cap):
        vial = cap.subject(0)
        cap.build([unit()], pre=[condition("Weight as measured", FILL_WEIGHT, vial, "eq", number(2.0))],
                  end=[effect("Unit's weight known", FILL_WEIGHT, vial, "measured")])
    return dosing(name, build)


@fixture("d16-formula-syntax")
def d16(name):
    return dosing(name, lambda cap: cap.build([unit()], pre=[
        condition("Content at least a sum", CV, cap.subject(0), "geq", Formula("2 +* 3", {}))]))


@fixture("d17-formula-argument")
def d17(name):
    """The text uses ``$1``, and there is one argument."""
    return dosing(name, lambda cap: cap.build(
        [unit()], properties={"FillVolume": (2.0, lab("FillVolume"))}, pre=[
            condition("Content at least the volume", CV, cap.subject(0), "geq",
                      IndexedFormula("$0 + $1", [("Volume", cap.prop("FillVolume"))]))]))


@fixture("d18-formula-unused")
def d18(name):
    return dosing(name, lambda cap: cap.build(
        [unit()], properties={"FillVolume": (2.0, lab("FillVolume"))}, pre=[
            condition("Content at least the volume", CV, cap.subject(0), "geq",
                      Formula("Volume", {"Volume": cap.prop("FillVolume"), "Spare": cap.prop("FillVolume")}))]))


@fixture("d46-formula-argument-name")
def d46(name):
    """An argument without a display name."""
    def build(cap):
        term = condition("Content at least the volume", CV, cap.subject(0), "geq",
                         Formula("Volume", {"Volume": cap.prop("FillVolume")}))
        term.Term_01.Arguments.value[0].display_name = None
        cap.build([unit()], properties={"FillVolume": (2.0, lab("FillVolume"))}, pre=[term])
    return dosing(name, build)


@fixture("d19-formula-linear")
def d19(name):
    def build(cap):
        vial = cap.subject(0)
        cap.build([liquid()], pre=[condition("Diameter within the product", lab("InnerDiameter"), vial, "leq", Formula(
            "ContentVolume * FillWeight", {"ContentVolume": of_unit(vial, "ContentVolume"),
                                           "FillWeight": of_unit(vial, "FillWeight")}))],
                  end=[effect("Unit gains a volume", CV, vial, "increase", number(1.0)),
                       effect("Unit's weight set", FILL_WEIGHT, vial, "assign", number(2.0))])
    return dosing(name, build)


@fixture("d42-structure-kind-operator")
def d42(name):
    """A relation whose operator symbol the model does not know (relation1's approx): not a symbol of the kind's list."""
    def build(cap):
        term = condition("Content about one", CV, cap.subject(0), "eq", number(1.0))
        term.supplemental_semantic_ids = ["http://www.openmath.org/cd/relation1#approx"]
        cap.build([unit()], pre=[term])
    return dosing(name, build)


@fixture("d44-structure-operand-unary")
def d44(name):
    """A unary operator (unchanged) with an operand."""
    return dosing(name, lambda cap: cap.build([unit()], invariant=[
        condition("Content kept", CV, cap.subject(0), "unchanged", number(1.0))]))


@fixture("d45-operand-type-fluent")
def d45(name):
    """A number compared with a boolean Fluent: the operand's value type is not the Fluent's."""
    def build(cap):
        vial = cap.subject(0)
        cap.build([unit()], pre=[condition("Unit holds as much as it is weighed", CV, vial, "eq", exec_fluent(WEIGHED, vial))])
    return dosing(name, build)


@fixture("d20-effect-conflict")
def d20(name):
    def build(cap):
        vial = cap.subject(0)
        cap.build([unit()], end=[effect("Unit weighed", WEIGHED, vial, "assign", boolean(True)),
                                 effect("Unit not weighed", WEIGHED, vial, "assign", boolean(False))])
    return dosing(name, build)


@fixture("d21-effect-target")
def d21(name):
    return dosing(name, lambda cap: cap.build([this()], end=[
        effect("Module holds a volume", CV, cap.subject(0), "assign", number(1.0))]))


@fixture("d22-declaration-vocabulary")
def d22(name):
    wrong = StateVariable.own(CV, ValueType=StateVariableValueType(value="boolean"))
    return [make_aas(aas_id(name), variables=knowledge(ContentVolume=wrong))]


@fixture("d23-declaration-kind")
def d23(name):
    a = aas_id(name)
    declared = knowledge(measurements=coordinates(), TransferPointX=StateVariable.about(lab("AbsoluteX"), transfer_point(a)))
    return [make_aas(a, variables=declared, asset_interfaces_mapping_configuration=mappings(
        mapping(a, "First", "TransferPointX"), mapping(a, "Second", "TransferPointX")))]


@fixture("d24-declaration-missing")
def d24(name):
    return dosing(name, lambda cap: cap.build([this("This axis")], pre=[
        condition("Needle at fill depth", POSITION, cap.subject(0), "geq", number(40.0))]))


@fixture("d25-constraint-state")
def d25(name):
    def build(cap):
        limit = ModelReference(key=(*cap.key, smc("CapabilityRelations"), smc("ConstraintSet"), smc("Limit"),
                                    Key(type_="Property", value="BasicConstraint")))
        constraints = {"ConstraintSet": ModuleConstraintSet(PropertyConstraintContainer={"Limit": BasicConstraintContainer(
            BasicConstraint=BasicConstraint(value="ContentVolume <= 10.0"),
            ConstraintType=ConstraintType(value="BasicConstraint"),
            PropertyConditionalType=PropertyConditionalType(value="Condition"),
            ConstraintPropertyRelations=ConstraintPropertyRelations(ConstraintHasProperty={
                "ConstraintHasProperty": ConstraintHasProperty(first=limit, second=cap.prop("ContentVolume"))}))})}
        cap.build([unit()], properties={"ContentVolume": (10.0, CV)}, constraints=constraints)
    return dosing(name, build)


@fixture("d30-dynamics-rate-missing")
def d30(name):
    def dynamics(a, cap):
        unit0 = the_unit_of(a, "Processes/OpenClock")
        return dict(processes={"OpenClock": Process(display_name={"en": "Open time runs"}, **dynamics_parts(
            [unit("Unit")], [condition("Unit open", STOPPERED, unit0, "eq", boolean(False))],
            [effect("Open time grows", OPEN_TIME, unit0, "increase")]))})
    return open_product(name, dynamics)


@fixture("d31-dynamics-event-rate")
def d31(name):
    def dynamics(a, cap):
        unit0 = the_unit_of(a, "Events/Spoil")
        return dict(events={"Spoil": Event(display_name={"en": "Spoils when open too long"}, **dynamics_parts(
            [unit("Unit")], [condition("Open too long", OPEN_TIME, unit0, "gt", cap.prop("MaxOpenTime"))],
            [effect("Open time grows", OPEN_TIME, unit0, "increase", number(1.0), rate=cap.prop("OpenRate"))]))})
    return open_product(name, dynamics)


@fixture("d32-dynamics-operator")
def d32(name):
    def dynamics(a, cap):
        unit0 = the_unit_of(a, "Processes/OpenClock")
        return dict(processes={"OpenClock": Process(display_name={"en": "Open time runs"}, **dynamics_parts(
            [unit("Unit")], [condition("Unit open", STOPPERED, unit0, "eq", boolean(False))],
            [effect("Open time forgotten", OPEN_TIME, unit0, "clear")]))})
    return open_product(name, dynamics)


@fixture("d33-derivation-target")
def d33(name):
    return free_station(name, not_held(aas_id(name)), meaning=WEIGHED)


@fixture("d34-derivation-value-type")
def d34(name):
    return free_station(name, not_held(aas_id(name)), meaning=LOCATION)


@fixture("d35-derivation-missing")
def d35(name):
    return free_station(name, None)


@fixture("d36-goal-time")
def d36(name):
    def parts(the_unit, batch):
        return dict(condition=[holds("Stoppered", STOPPERED, the_unit)], Constraints=constraints(
            within("Stoppered at once", 0, holds("Stoppered", STOPPERED, the_unit))))
    return goal_environment(name, parts)


@fixture("d38-metric-unknown")
def d38(name):
    def parts(the_unit, batch):
        return dict(condition=[holds("Weighed", WEIGHED, the_unit)], Metric=metric(
            "minimize", "Bogus", {"Bogus": total(f"{BASE_URL}/execution/Metric/Bogus/1/0")}))
    return goal_environment(name, parts)


@fixture("d39-formula-linear-min-max")
def d39(name):
    def build(cap):
        vial = cap.subject(0)
        cap.build([liquid()], invariant=[condition("Diameter within the content", lab("InnerDiameter"), vial, "leq", Formula(
            "max(ContentVolume, 1)", {"ContentVolume": of_unit(vial, "ContentVolume")}))],
                  end=[effect("Unit gains a volume", CV, vial, "increase", number(1.0))])
    return dosing(name, build)


def dispense_volume(name: str) -> ModelReference:
    """The Volume input of the fixture's Dispense skill."""
    return ModelReference(key=(sm_key(aas_id(name), "Skills"), smc("Dispense"), smc("Start"),
                               Key(type_="Operation", value="Start"), Key(type_="Property", value="Volume")))


@fixture("d26-call-realized-by")
def d26(name):
    """A SkillInvocation, and no skill realizes the capability (the module has the skill): there is no Operation to call."""
    return dosing(name, lambda cap: cap.build([unit()], call=SkillInvocation.of([(dispense_volume(name), number(1.0))])),
                  skills=skills(("Dispense", [("Volume", lab("Volume"))])))


@fixture("d27-call-coverage")
def d27(name):
    """A SkillInvocation that sends Dispense nothing, though it takes a Volume."""
    return dosing(name, lambda cap: cap.build([unit()], skill="Dispense", call=SkillInvocation()),
                  skills=skills(("Dispense", [("Volume", lab("Volume"))]), errors={"NoContainer": "No container in the nest"}))


@fixture("d51-call-range")
def d51(name):
    """A SkillInvocation that sends Dispense's FlowRate the capability's Range of 0.1 to 20 mL/s (a free input, chosen by the planner),
    though Dispense takes at most 5."""
    flow_rate = ModelReference(key=(sm_key(aas_id(name), "Skills"), smc("Dispense"), smc("Start"),
                                    Key(type_="Operation", value="Start"), Key(type_="Property", value="FlowRate")))

    def build(cap):
        return cap.build([unit()], skill="Dispense", properties={"FlowRate": ((0.1, 20.0), lab("FlowRate"))},
                         call=SkillInvocation.of([(dispense_volume(name), number(1.0)), (flow_rate, cap.prop("FlowRate", "Range"))]))
    return dosing(name, build, skills=skills(("Dispense", [("Volume", lab("Volume"), (0.5, 10.0)),
                                                           ("FlowRate", lab("FlowRate"), (0.1, 5.0))])))


@fixture("d52-structure-expected-outcome")
def d52(name):
    """b08 with OutOfTolerance expected too, which the template refuses: put into its JSON."""
    def both(document):
        capabilities = next(s for s in document["submodels"] if s["idShort"] == "CapabilityDescription")
        element = {"value": capabilities["submodelElements"]}
        for part in ("CapabilitySet", OFFERED, "Filling", "CapabilityRelations", "EffectSet", "End", "Term_00"):
            element = next((e for e in element["value"] if e["idShort"] == part), element)
        inside, outside = (next(o for o in element["value"] if o["idShort"] == s) for s in ("InTolerance", "OutOfTolerance"))
        outside["qualifiers"] = inside["qualifiers"]

    PATCHES[name] = both
    return expecting(name)


@fixture("d28-level-widening")
def d28(name):
    return specialization(name, widen=True)


@fixture("d29-level-incomplete")
def d29(name):
    return specialization(name, drop_effect=True)


# ── The files ────────────────────────────────────────────────────────────────────────────────────────────────

# Group G: process graphs (section 17, flat since D54) ---------------------------------------------------------------
# A Process AAS with its ProcessStructures (one, Main) and the Bindings of its processes; the resources are named, not in the fixture.

def g_structure_id(aas: str) -> str:
    return f"{aas}/submodels/ProcessStructures"


def g_shell(aas_id_: str) -> ModelReference:
    return ModelReference(key=(Key(type_="AssetAdministrationShell", value=aas_id_),))


def g_leaf(meaning: str, **kwargs) -> ps.GraphProcess:
    return ps.GraphProcess(RequiredCapability=ps.NodeRequiredCapability(Capability=Capability(
        semantic_id=IDTA_CAPABILITY, supplemental_semantic_ids=[meaning],
        qualifiers=[Qualifier(type_="CapabilityRoleQualifier/Required", value="true", kind="ConceptQualifier",
                              semantic_id="https://admin-shell.io/idta/CapabilityDescription/CapabilityRoleQualifier/Required/1/0")])),
        **kwargs)


def g_unit_in(aas: str, guard: str) -> ModelReference:
    """The first subject of the Guard ``guard``."""
    return ModelReference(key=(Key(type_="Submodel", value=g_structure_id(aas)), smc(ps.MAIN), smc("Guards"), smc(guard),
                               Key(type_=SML, value="Subjects"), Key(type_="ReferenceElement", value="0")))


def g_process(name: str, processes: dict, bound: dict, roles: dict, edges: dict = None, guards: dict = None) -> list:
    """The fixture's Process AAS (D53, D54): its ``processes``, ``roles`` (name -> (type AAS id or None, the instances it is
    restricted to)), ``bound`` each process's name to the role that runs it, or to a dict of ``by`` (that role),
    ``subjects`` (index -> (role, path or None)) and ``inputs`` ((name, variable path, value) each); ``edges`` its
    Precedes (idShort -> ps.precedes(...)) and ``guards`` its Guards."""
    aas = aas_id(name)
    sid = g_structure_id(aas)
    for process, by in bound.items():
        more = {}
        if isinstance(by, dict):
            more = {"subjects": by.get("subjects"), "inputs": by.get("inputs")}
            by = by["by"]
        processes[process] = processes[process].model_copy(update={"Binding": ps.binding(by, submodel_id=sid, **more)})
    return [ProcessAAS(
        id_short=name.replace("-", "_"), id=aas,
        process_information=ppi.ProcessInformation(
            id_short="ProcessInformation", Product=ppi.Product(), Line=ppi.Line(), Recipe=ppi.Recipe(),
            RecipeRevision=ppi.RecipeRevision(value="0"), Status=ppi.Status(value="Draft")),
        validation=pv.Validation(id_short="Validation", Result=pv.Result(value=""), CheckedBy=pv.CheckedBy(value="")),
        process_structures=ps.ProcessStructures(id=sid, ProcessStructure={ps.MAIN: ps.ProcessStructure(
            Roles=ps.Roles(Role={r: ps.role(t, only, submodel_id=sid) for r, (t, only) in roles.items()}) if roles else None,
            Processes=ps.Processes(Process=processes),
            Precedes=ps.precedes_set(edges or {}),
            Guards=ps.Guards(Guard=guards) if guards else None)}))]


def g_edge(name: str, first: str, second: str, **guard):
    return ps.precedes(first, second, submodel_id=g_structure_id(aas_id(name)), **guard)


def g_resource(name: str, role: str) -> str:
    return aas_id(name, role)


def g_type(name: str, kind: str) -> str:
    """A type AAS of the fixture (named, not in it)."""
    return aas_id(name, f"types/{kind}")


@fixture("g01-occupancy-and-outcome-guards")
def g01(name):
    """Occupying and Releasing as processes (17.4): Occupying takes a shuttle (the role Shuttle, by type), the moves run on
    the one it took; the module occupied beside the move and released after Fill; Fill's outcome guards the moves after it."""
    shuttle, module = "Shuttle", "Module"
    processes = {"OccupyShuttle": g_leaf(lab("Occupying")), "ToModule": g_leaf(lab("Transporting")),
                 "OccupyModule": g_leaf(lab("Occupying")), "Fill": g_leaf(lab("Filling")),
                 "ReleaseModule": g_leaf(lab("Releasing")), "ToGood": g_leaf(lab("Transporting")),
                 "ToBad": g_leaf(lab("Transporting"))}
    return g_process(name, processes, {
        "OccupyShuttle": shuttle, "ToModule": shuttle, "OccupyModule": module, "Fill": module,
        "ReleaseModule": module, "ToGood": shuttle, "ToBad": shuttle},
        {shuttle: (g_type(name, "Shuttle"), ()), module: (None, (g_resource(name, "module"),))},
        {"OccupyShuttle_ToModule": g_edge(name, "OccupyShuttle", "ToModule"),
         "ToModule_Fill": g_edge(name, "ToModule", "Fill"),
         "OccupyModule_Fill": g_edge(name, "OccupyModule", "Fill"),
         "Fill_ReleaseModule": g_edge(name, "Fill", "ReleaseModule"),
         "Fill_ToGood": g_edge(name, "Fill", "ToGood", when=lab("InTolerance")),
         "Fill_ToBad": g_edge(name, "Fill", "ToBad", when=lab("OutOfTolerance"))})


@fixture("g02-condition-guard")
def g02(name):
    station = "Station"
    aas = aas_id(name)
    heavy = ps.Guard(Subjects=Subjects(value=[unit("Unit")]), term=terms([
        condition("Heavy enough", FILL_WEIGHT, g_unit_in(aas, "Heavy"), "geq", number(2.0))]))
    return g_process(name, {"Weigh": g_leaf(lab("Weighing")), "Pass": g_leaf(lab("Unloading")), "Log": g_leaf(lab("Unloading"))},
                     {"Weigh": station, "Pass": station, "Log": station},
                     {station: (g_type(name, "Station"), ())},
                     {"Weigh_Pass": g_edge(name, "Weigh", "Pass", condition="Heavy"),
                      "Weigh_Log": g_edge(name, "Weigh", "Log")},
                     {"Heavy": heavy})


@fixture("g05-open-binding")
def g05(name):
    """A move run by either of two shuttles, chosen per unit (the role Shuttle restricted to them, 17.5); its second subject
    the station's place (an element of the Station role's AAS), its X the value the planner resolved."""
    shuttles = (g_resource(name, "shuttle1"), g_resource(name, "shuttle2"))
    return g_process(name, {"Move": g_leaf(lab("Transporting")), "Unload": g_leaf(lab("Unloading"))},
                     {"Move": {"by": "Shuttle", "subjects": {1: ("Station", "Coordinates#Unload")},
                               "inputs": [("X", "Skills#MoveToPosition.Start.Start.X", "0.36")]},
                      "Unload": "Station"},
                     {"Shuttle": (g_type(name, "Shuttle"), shuttles), "Station": (g_type(name, "Station"), ())},
                     {"Move_Unload": g_edge(name, "Move", "Unload")})


def g_inspected(name, unload=None, reject=None, rejecting=True):
    """A unit inspected from the top and from the side at once: unloaded if it passed both, rejected if it failed one.
    ``unload`` and ``reject``: the Join each states."""
    def joined(meaning, join):
        return g_leaf(lab(meaning), **({"Join": ps.Join(value=join)} if join else {}))
    processes = {"InspectSide": g_leaf(lab("Inspection")), "InspectTop": g_leaf(lab("Inspection")),
                 "Unload": joined("Unloading", unload)}
    ends = {"Unload": "Passed"}
    if rejecting:
        processes["Reject"], ends["Reject"] = joined("Rejecting", reject), "Failed"
    return g_process(name, processes, {p: "Station" for p in processes}, {"Station": (g_type(name, "Station"), ())},
                     {f"{first}_{second}": g_edge(name, first, second, when=lab(outcome))
                      for first in ("InspectSide", "InspectTop") for second, outcome in ends.items()})


@fixture("g06-join")
def g06(name):
    """Two inspections in parallel (17.2 (3)): Unload needs both passed (Join All), Reject one failed (Join Any)."""
    return g_inspected(name, unload="All", reject="Any")


@fixture("g07-timed-precedes")
def g07(name):
    """A carrier that may set off before its station is free (17.1, D82): ToStation starts once OccupyStation has started and ends
    once it has ended; LeaveDepot starts once OccupyStation has started; Fill after ToStation, plain."""
    carrier, station, depot = "Carrier", "Station", "Depot"
    return g_process(name, {"OccupyStation": g_leaf(lab("Occupying")), "ToStation": g_leaf(lab("Transporting")),
                            "LeaveDepot": g_leaf(lab("Releasing")), "Fill": g_leaf(lab("Filling"))},
                     {"OccupyStation": station, "ToStation": carrier, "LeaveDepot": depot, "Fill": station},
                     {carrier: (g_type(name, "Shuttle"), ()), station: (g_type(name, "Station"), ()), depot: (g_type(name, "Depot"), ())},
                     {"OccupyStation_ToStation_StartToStart": g_edge(name, "OccupyStation", "ToStation", relation=ps.START_TO_START),
                      "OccupyStation_ToStation_EndToEnd": g_edge(name, "OccupyStation", "ToStation", relation=ps.END_TO_END),
                      "OccupyStation_LeaveDepot_StartToStart": g_edge(name, "OccupyStation", "LeaveDepot", relation=ps.START_TO_START),
                      "ToStation_Fill": g_edge(name, "ToStation", "Fill")})


def g_two(name, a=None, b=None, bound=True, edges=None, guards=None):
    """Two processes a and b at one station (the base of the invalid graphs)."""
    station = "Station"
    processes = {"A": a or g_leaf(lab("Filling")), "B": b or g_leaf(lab("Unloading"))}
    bound_ = {"A": station, "B": station} if bound else {"A": station}
    return g_process(name, processes, bound_, {station: (g_type(name, "Station"), ())}, edges, guards)


@fixture("g11-graph-leaf")
def g11(name):
    """B requires no capability."""
    return g_two(name, b=ps.GraphProcess())


@fixture("g12-graph-precedes")
def g12(name):
    """An edge from A to a process Processes does not have."""
    return g_two(name, edges={"A_C": g_edge(name, "A", "C")})


@fixture("g13-graph-cycle")
def g13(name):
    return g_two(name, edges={"A_B": g_edge(name, "A", "B"), "B_A": g_edge(name, "B", "A")})


@fixture("g14-graph-guard")
def g14(name):
    """A guarded Precedes with both an Outcome and a Condition (the template refuses it, so the JSON is changed after)."""
    guard = ps.Guard(Subjects=Subjects(value=[unit("Unit")]), term=terms([
        condition("Heavy enough", FILL_WEIGHT, g_unit_in(aas_id(name), "Heavy"), "geq", number(2.0))]))
    sid = g_structure_id(aas_id(name))
    condition_ = _json_element("Condition", ps.GuardCondition(value=ps.guard_ref("Heavy", sid)))

    def both(document):
        structures = next(s for s in document["submodels"] if s["idShort"] == "ProcessStructures")
        edges = next(e for e in structures["submodelElements"][0]["value"] if e["idShort"] == "Precedes")
        next(e for e in edges["value"] if e["idShort"] == "A_B")["annotations"].append(condition_)

    PATCHES[name] = both
    return g_two(name, edges={"A_B": g_edge(name, "A", "B", when=lab("InTolerance"))}, guards={"Heavy": guard})


@fixture("g15-graph-guard-condition")
def g15(name):
    return g_two(name, edges={"A_B": g_edge(name, "A", "B", condition="Missing")})


@fixture("g17-graph-binding")
def g17(name):
    return g_two(name, bound=False)


@fixture("g18-graph-binding-reference")
def g18(name):
    """B runs on a role Roles does not have (17.5)."""
    return g_process(name, {"A": g_leaf(lab("Filling")), "B": g_leaf(lab("Unloading"))},
                     {"A": "Station", "B": "Elsewhere"}, {"Station": (g_type(name, "Station"), ())})


@fixture("g19-graph-join")
def g19(name):
    """Whether a unit that passed only one of two inspections is unloaded is not said: Unload states no Join."""
    return g_inspected(name, rejecting=False)


@fixture("g16-graph-relation")
def g16(name):
    """B ends after A, but nothing says A starts before it: B could wait at its end for a process not on its way."""
    return g_two(name, edges={"A_B_EndToEnd": g_edge(name, "A", "B", relation=ps.END_TO_END)})


PATCHES: dict = {}          # a fixture's name -> what changes its JSON after it is built (what the templates refuse)


def _json_element(name: str, element) -> dict:
    from aas_pydantic.convert_pydantic_model import create_submodel_element
    return json.loads(json.dumps(create_submodel_element(name, element), cls=json_serialization.AASToJsonEncoder))


def environment(aases, patch=None) -> str:
    """The AASs as one AAS environment in JSON: sorted keys, and the sets BaSyx keeps in a fixed order."""
    store = model.DictIdentifiableStore()
    for built in aases:
        for identifiable in build_from_model(built):
            store.add(identifiable)
    document = json.loads(json_serialization.object_store_to_json(store))
    for shell in document.get("assetAdministrationShells", ()):
        shell["submodels"] = sorted(shell.get("submodels", ()), key=lambda ref: ref["keys"][0]["value"])
    document["assetAdministrationShells"] = sorted(document.get("assetAdministrationShells", ()), key=lambda x: x["id"])
    document["submodels"] = sorted(document.get("submodels", ()), key=lambda x: x["id"])
    if patch is not None:
        patch(document)
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def documents() -> dict[str, str]:
    """Each fixture's name and its aas.json."""
    built = {name: build(name) for name, build in sorted(FIXTURES.items())}
    return {name: environment(aases, PATCHES.get(name)) for name, aases in built.items()}


def write(output: Path) -> list[Path]:
    """Write every fixture's aas.json below ``output`` (a directory per fixture)."""
    written = []
    for name, text in documents().items():
        path = output / name / "aas.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        written.append(path)
    return written


def main() -> None:
    for path in write(HERE):
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
