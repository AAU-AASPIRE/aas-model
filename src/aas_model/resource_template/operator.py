"""The operator (plan D63, D66 (3)): a person who works on the line, as a resource like a module.

One type, one instance per person under a pseudonymous id: no personal data is in the AAS, who is behind the id stays in
the site's own systems. An instance offers the capabilities the person is qualified for (``capabilities``), with their
conditions, effects, durations and Calls, as a module offers what it can do.

They are reached over REST, by an AID and an AIMC like any other resource. The server is the work list (the web UI's
``server/worklist``), a device whose skills a person carries out::

    POST /operators/<id>/<Skill>   {Session, <parameters>} -> {State, <results>}   SUCCESS or FAILURE
    GET  /operators/<id>/state     {OccupiedBy, Available}

It holds an action until the person has answered it in the web UI (Occupy: accepted; a skill: done or could not be done), as
planar-controller answers when a run has ended, so the DMP and bt-controller call a person as they call a device. Release
answers at once. What the person did is asserted: its End effects are written when the call succeeds; ClearFault's is
the device's own state, so the store shows it when the device does. Where a module is and what it was loaded with is what its
AAS says (Parameters' Installation and MaterialLoad, D84, D85): the person's page has it written there before it answers, so
the store shows that too.
"""

from __future__ import annotations

from typing import Dict, Optional

from aas_pydantic import Capability, Key, ModelReference, Property
from aas_pydantic.submodel_templates import asset_interfaces_description as wot
from aas_pydantic.submodel_templates.asset_interfaces_description import (
    Base, ContentType, EndpointMetadata, HtvMethodName, Title, securityDefinitions, security_t,
)
from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SinksItem, SourcesItem
from aas_pydantic.submodel_templates.nameplate import Nameplate

from aas_model.constants import CAPABILITIES_SUBMODEL_ID, LAB, OPERATOR_TYPE, TYPE_AAS
from aas_model.json_schema_aid import datapoint_from_schema
from aas_model.resource_template.calls import packml_call
from aas_model.resource_template.references import (
    HTTP_INTERFACE, action_member_ref, affordance_ref, capability_ref, operation_variable_ref, series_segment_ref,
    skill_ref, state_variable_ref, subject_ref,
)
from aas_model.resource_template.operational import IN_PRODUCTION_CYCLE, call_log, in_maintenance
from aas_model.resource_template.resources import Resource, occupied_by
from aas_model.submodel_templates import (
    Aimc, AimcMappingConfiguration, AimcMappingConfigurations, DmpActionInput, DmpActionOutput, DmpProperties,
    DmpResponseSink, DmpResponseSource, Synchronous,
)
from aas_model.submodel_templates.aid import (
    DmpAction, DmpActions, DmpAssetInterfacesDescription, DmpHttpInterface, HttpActionForm, HttpForm,
)
from aas_model.submodel_templates.aid.affordances import DmpInteractionMetadata
from aas_model.submodel_templates.capability_description import (
    CHANGEOVER_CAPABILITIES, MODULE_CONTROL_CAPABILITIES as MODULE_CONTROL, ON_REQUEST_CAPABILITIES, RECOVERY_CAPABILITIES,
    ModuleCapabilityContainer, ModuleCapabilityDescription, ModuleCapabilityRelations, ModuleCapabilitySet, RealizedBySkill,
)
from aas_model.submodel_templates.control_component_instance import OptionalVariable, ParameterVariable, SkillOperation
from aas_model.submodel_templates.execution import (
    Body, CarrierSubject, ConditionSet, EffectSet, EndTerms, ExecutionDuration, ExecutionSubject, Exists, ModulePlaceSubject,
    Not, OccupantSubject, OneOfEffects, Or, Outcome, OutcomeCondition, PostTerms, PreTerms, QuantifiedVariable, SelfSubject,
    ServicePointSubject, StoragePlaceSubject, SubjectSet, TermValue, UnitSubject, condition, effect, fluent, individual,
    type_reference,
)
from aas_model.submodel_templates.knowledge import StateVariable, StateVariableInitial
from aas_model.submodel_templates.skills import (
    MODULE_CONTROL as MODULE_CONTROL_SKILL, PRIMITIVE, ModuleSkills, command_skill,
)
from aas_model.submodel_templates.variables import Variables

# Where the DMP reaches the work list: the lab stack's web UI, on the port its nginx does not serve.
WORK_LIST = "http://aas-web-ui:3004"
# How long the work list may hold a call: the longest the DMP allows. A person who has not answered by then has not done it.
ANSWER_WITHIN = "PT15M"
STATE_POLLING_S = "1.0"

TRUE = TermValue(value="true", value_type="xs:boolean")
CONDITIONS = {"Intact": "Found intact", "Damaged": "Found damaged"}

# What a person does, by skill: its parameters, each an IRI but those in NUMBERS (the Operation's inputs).
TASKS = {"RemoveUnit": ("Unit", "Carrier"), "ClearFault": ("Resource",), "InspectUnit": ("Unit",),
         "StopModule": ("Module",), "StartModule": ("Module",),
         "MountModule": ("Module", "Place"), "DismountModule": ("Module",),
         "Replenish": ("Module", "Material", "Amount"), "RemoveMaterial": ("Module",), "EmptyNest": ("Module",)}
NUMBERS = {"Amount", "Loaded"}
# What a person says beside having done it (the Operation's outputs), each with what it means.
ANSWERS = {"InspectUnit": {"Result": ("UnitCondition", "What the unit was found to be")},
           "Replenish": {"Lot": ("MaterialLot", "The lot loaded (its AAS)"),
                         "Loaded": ("MaterialAmount", "How much the module holds now, what was left in it counted too")}}
CONTROL = ("Occupy", "Release")


# ── Capabilities ─────────────────────────────────────────────────────────────────────────────────────────────────────

def _at(capability: str, subject: str, capability_set: str = RECOVERY_CAPABILITIES):
    return subject_ref(capability_set, capability, subject)


def _capability(name: str, meaning: str, skill: str, subjects: dict, pre: list, end: list, seconds: float, inputs: dict,
                capability_set: str = RECOVERY_CAPABILITIES, post: list = ()) -> ModuleCapabilityContainer:
    """A capability the person carries out, by its SkillInvocation to ``skill``; ``seconds``: how long it nominally takes."""
    numbered = lambda terms: {f"Term_{i:02d}": t for i, t in enumerate(terms)}                       # noqa: E731
    return ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}{meaning}"]),
        SubjectSet=SubjectSet.of(**subjects),
        CapabilityRelations=ModuleCapabilityRelations(
            CapabilityRealizedBy={f"RealizedBy_{skill}": RealizedBySkill(
                first=capability_ref(capability_set, name), second=skill_ref(skill))},
            ConditionSet=ConditionSet(Pre=PreTerms(term=numbered(pre)), Post=PostTerms(term=numbered(post)) if post else None),
            EffectSet=EffectSet(End=EndTerms(term=numbered(end))),
            Duration=ExecutionDuration(Value=TermValue(value=str(seconds), value_type="xs:double")),
            SkillInvocation=packml_call(skill, inputs, uuid=()),
        ),
    )


def occupying() -> ModuleCapabilityContainer:
    """Occupying: the person accepts the task. Pre: they take tasks now. End: they serve it."""
    at = lambda s: _at("Occupying", s, MODULE_CONTROL)                                               # noqa: E731
    return _capability(
        "Occupying", "Occupying", "Occupy",
        {"Resource": SelfSubject(display_name={"en": "This operator"}), "Task": OccupantSubject(display_name={"en": "Task accepted"})},
        [condition(f"{LAB}Available", at("Resource"), "eq", TRUE, description="Takes tasks")],
        [effect(f"{LAB}OccupiedBy", at("Resource"), "assign", at("Task"), description="Serves the task")],
        30.0, {"Uuid": at("Task")}, MODULE_CONTROL)


def releasing() -> ModuleCapabilityContainer:
    """Releasing: the person is done with the task. It says nothing of a unit: a person keeps none."""
    at = lambda s: _at("Releasing", s, MODULE_CONTROL)                                               # noqa: E731
    return _capability(
        "Releasing", "Releasing", "Release",
        {"Resource": SelfSubject(display_name={"en": "This operator"}), "Task": OccupantSubject(display_name={"en": "Task served"})},
        [condition(f"{LAB}OccupiedBy", at("Resource"), "eq", at("Task"), description="Serves the task")],
        [effect(f"{LAB}OccupiedBy", at("Resource"), "clear", description="Free again")],
        2.0, {"Uuid": at("Task")}, MODULE_CONTROL)


def in_state(resource, states: tuple, what: str, description: str) -> Or:
    return Or(description=description, term={
        f"Term_{i:02d}": condition(f"{LAB}PackMLState", resource, "eq", individual(f"{LAB}PackML{s}"), description=f"{what} {s}")
        for i, s in enumerate(states)})


def at_rest(resource, what: str) -> Or:
    """``resource`` does not move and will not on its own: Stopped or Aborted."""
    return in_state(resource, ("Stopped", "Aborted"), what, f"{what} at rest")


def remove_unit(in_place: bool = False) -> ModuleCapabilityContainer:
    """RemoveUnit: a unit a carrier kept after a failure is taken off it by hand and out of the line, rejected. A person
    reaches in only where production does not and nothing moves: the carrier is in Maintenance (D66), at rest (Stopped or
    Aborted) and at the line's service point. Where it cannot get there, ``in_place`` (RemoveUnitInPlace, the same skill): where it stands, the table then at rest, Stopped
    or Aborted; no plan does that by itself, only one that is asked for it. End: nobody on the line holds the unit, the carrier one fewer."""
    name = "RemoveUnitInPlace" if in_place else "RemoveUnit"
    group = ON_REQUEST_CAPABILITIES if in_place else RECOVERY_CAPABILITIES
    at = lambda s: _at(name, s, group)                                                               # noqa: E731
    if in_place:
        where = {"Table": ExecutionSubject(display_name={"en": "The table it is on"}, value=type_reference("PlanarTable"))}
        reach = at_rest(at("Table"), "Table")
    else:
        where = {"ServicePoint": ServicePointSubject(display_name={"en": "Service point"})}
        reach = condition(f"{LAB}Location", at("Carrier"), "eq", at("ServicePoint"), description="Carrier at the service point")
    return _capability(
        name, "RemoveUnit", "RemoveUnit",
        {"Resource": SelfSubject(display_name={"en": "This operator"}), "Unit": UnitSubject(display_name={"en": "Unit removed"}),
         "Task": OccupantSubject(display_name={"en": "Task served"}), "Carrier": CarrierSubject(display_name={"en": "Carrier it is on"}),
         **where},
        [condition(f"{LAB}HeldBy", at("Unit"), "eq", at("Carrier"), description="Unit on the carrier"),
         in_maintenance(at("Carrier"), "Carrier in Maintenance"), at_rest(at("Carrier"), "Carrier"), reach],
        [effect(f"{LAB}HeldBy", at("Unit"), "clear", description="Unit off the line"),
         effect(f"{LAB}Occupancy", at("Carrier"), "decrease", TermValue(value="1", value_type="xs:double"),
                description="One fewer on the carrier"),
         effect(f"{LAB}Rejected", at("Unit"), "assign", TRUE, description="Unit rejected")],
        60.0, {"Uuid": at("Task"), "Unit": at("Unit"), "Carrier": at("Carrier")}, group)


def remove_unit_from_module() -> ModuleCapabilityContainer:
    """RemoveUnitFromModule: a unit a module kept after a failure (in a gripper) is taken out by hand and off the line, rejected; the
    same skill. Pre: nothing in the module moves. End: nobody on the line holds the unit."""
    at = lambda s: _at("RemoveUnitFromModule", s)                                                    # noqa: E731
    return _capability(
        "RemoveUnitFromModule", "RemoveUnit", "RemoveUnit",
        _with_a_module(Unit=UnitSubject(display_name={"en": "Unit removed"})),
        [condition(f"{LAB}HeldBy", at("Unit"), "eq", at("Module"), description="Unit in the module"), at_rest(at("Module"), "Module")],
        [effect(f"{LAB}HeldBy", at("Unit"), "clear", description="Unit off the line"),
         effect(f"{LAB}Rejected", at("Unit"), "assign", TRUE, description="Unit rejected")],
        60.0, {"Uuid": at("Task"), "Unit": at("Unit"), "Carrier": at("Module")})


# A module's PackML state is its own (observed): it is so once the module says it, which is what the person confirms.
def stop_module() -> ModuleCapabilityContainer:
    """StopModule: a module is stopped at the machine, for a person to reach in. Pre: it runs, or is held. End: Stopped."""
    at = lambda s: _at("StopModule", s)                                                              # noqa: E731
    return _capability(
        "StopModule", "StopModule", "StopModule", _with_a_module(),
        [in_state(at("Module"), (*IN_PRODUCTION_CYCLE, "Held"), "Module", "Not at rest")],
        [effect(f"{LAB}PackMLState", at("Module"), "assign", individual(f"{LAB}PackMLStopped"), description="Stopped")],
        60.0, {"Uuid": at("Task"), "Module": at("Module")})


def start_module() -> ModuleCapabilityContainer:
    """StartModule: what stopped a module is put right, and the module cleared, reset and started at the machine. The line has no
    command for it: a program does not know what is in a tool's way. Pre: it is out of its production cycle, and waits for
    somebody. End: it runs, in Production."""
    at = lambda s: _at("StartModule", s)                                                             # noqa: E731
    return _capability(
        "StartModule", "StartModule", "StartModule", _with_a_module(),
        [in_state(at("Module"), ("Stopped", "Aborted", "Held"), "Module", "Out of its production cycle")],
        [effect(f"{LAB}PackMLState", at("Module"), "assign", individual(f"{LAB}PackMLExecute"), description="Running"),
         effect(f"{LAB}UnitMode", at("Module"), "assign", individual(f"{LAB}ProductionMode"), description="In Production")],
        300.0, {"Uuid": at("Task"), "Module": at("Module")})


def clear_fault() -> ModuleCapabilityContainer:
    """ClearFault: what made a resource abort is put right, and the resource cleared at the machine. Pre: it is Aborted,
    in Maintenance. End: Stopped (observed: the device says so), its own Reset and Start after."""
    at = lambda s: _at("ClearFault", s)                                                              # noqa: E731
    return _capability(
        "ClearFault", "ClearFault", "ClearFault",
        {"Resource": SelfSubject(display_name={"en": "This operator"}), "Task": OccupantSubject(display_name={"en": "Task served"}),
         "ClearedResource": ExecutionSubject(display_name={"en": "Resource cleared"}, value=type_reference("Resource"))},
        [condition(f"{LAB}PackMLState", at("ClearedResource"), "eq", individual(f"{LAB}PackMLAborted"), description="Aborted"),
         in_maintenance(at("ClearedResource"), "Resource in Maintenance")],
        [effect(f"{LAB}PackMLState", at("ClearedResource"), "assign", individual(f"{LAB}PackMLStopped"), description="Stopped")],
        300.0, {"Uuid": at("Task"), "Resource": at("ClearedResource")})


def inspect_unit() -> ModuleCapabilityContainer:
    """InspectUnit: a unit whose state is in question is looked at. End: what the person answers (UnitCondition); its two
    outcomes, told apart by it, as an inspection module's verdict. Neither is the expected one: it is asked because nobody knows."""
    at = lambda s: _at("InspectUnit", s)                                                             # noqa: E731
    prop = f"{LAB}UnitCondition"
    return _capability(
        "InspectUnit", "InspectUnit", "InspectUnit",
        {"Resource": SelfSubject(display_name={"en": "This operator"}), "Unit": UnitSubject(display_name={"en": "Unit looked at"}),
         "Task": OccupantSubject(display_name={"en": "Task served"})},
        [],
        [effect(prop, at("Unit"), "assign", operation_variable_ref("InspectUnit", "Result"), description="What it was found to be"),
         OneOfEffects(description="Unit looked at", outcome={
             name: Outcome(supplemental_semantic_ids=[f"{LAB}{name}"],
                           Condition=OutcomeCondition(term={"Term_00": condition(
                               prop, at("Unit"), "eq", individual(f"{LAB}{name}"), description=text)}),
                           term={"Term_00": effect(prop, at("Unit"), "assign", individual(f"{LAB}{name}"), description=text)})
             for name, text in CONDITIONS.items()})],
        60.0, {"Uuid": at("Task"), "Unit": at("Unit")})


# ── The line changed over (D85) ─────────────────────────────────────────────────────────────────────────────────────
# How long each takes is a guess until it has been done a few times.

def _set_up(name: str, subject: str):
    return subject_ref(CHANGEOVER_CAPABILITIES, name, subject)


def _no(name: str, term: int, stands_for: str, what: str, body, description: str) -> Not:
    """No object of the kind ``stands_for`` for which ``body`` holds, as the Pre's term ``term`` of the capability ``name``; ``body``
    makes the condition from a reference to it."""
    path = (name, "CapabilityRelations", "ConditionSet", "Pre", f"Term_{term:02d}", "Term_00")
    variable = ModelReference(key=(Key(type_="Submodel", value=CAPABILITIES_SUBMODEL_ID),
                                   *(Key(type_="SubmodelElementCollection", value=v) for v in (CHANGEOVER_CAPABILITIES, *path)),
                                   Key(type_="ReferenceElement", value="Variable")))
    return Not(description=description, term={"Term_00": Exists(
        Variable=QuantifiedVariable.over(stands_for, display_name={"en": what}), Body=Body(term={"Term_00": body(variable)}))})


def _serves_nobody(name: str, term: int) -> Not:
    """The module serves no task: whoever works on it by hand is alone with it."""
    return _no(name, term, f"{LAB}Task", "Any task",
               lambda task: condition(f"{LAB}OccupiedBy", _set_up(name, "Module"), "eq", task), "The module serves no task")


def _with_a_module(**others) -> dict:
    return {"Resource": SelfSubject(display_name={"en": "This operator"}),
            "Module": ExecutionSubject(display_name={"en": "The module"}, value=type_reference("Module")),
            **others, "Task": OccupantSubject(display_name={"en": "Task served"})}


def mount_module() -> ModuleCapabilityContainer:
    """MountModule: a module is taken from storage to a place of the line where none stands, plugged in and started. End: it is
    there (observed: what its AAS says)."""
    at = lambda s: _set_up("MountModule", s)                                                         # noqa: E731
    return _capability(
        "MountModule", "MountModule", "MountModule",
        _with_a_module(Place=ModulePlaceSubject(display_name={"en": "Where it goes"}),
                       Storage=StoragePlaceSubject(display_name={"en": "Where it is kept"})),
        [condition(f"{LAB}InstalledAt", at("Module"), "eq", at("Storage"), description="In storage"),
         _no("MountModule", 1, f"{TYPE_AAS}Module", "Any module",
             lambda other: condition(f"{LAB}InstalledAt", other, "eq", at("Place")), "No module stands there")],
        [effect(f"{LAB}InstalledAt", at("Module"), "assign", at("Place"), description="On the line")],
        300.0, {"Uuid": at("Task"), "Module": at("Module"), "Place": at("Place")}, CHANGEOVER_CAPABILITIES)


def dismount_module() -> ModuleCapabilityContainer:
    """DismountModule: a module that serves no task is stopped, unplugged and taken to storage. End: it is there."""
    at = lambda s: _set_up("DismountModule", s)                                                      # noqa: E731
    return _capability(
        "DismountModule", "DismountModule", "DismountModule",
        _with_a_module(Place=ModulePlaceSubject(display_name={"en": "Where it stands"}),
                       Storage=StoragePlaceSubject(display_name={"en": "Where it is kept"})),
        [condition(f"{LAB}InstalledAt", at("Module"), "eq", at("Place"), description="On the line"),
         _serves_nobody("DismountModule", 1)],
        [effect(f"{LAB}InstalledAt", at("Module"), "assign", at("Storage"), description="In storage")],
        180.0, {"Uuid": at("Task"), "Module": at("Module")}, CHANGEOVER_CAPABILITIES)


def replenish() -> ModuleCapabilityContainer:
    """Replenish: a module that serves no task is loaded with a part, from one lot. It holds none, or the same part already (what is
    left of another is taken out first, RemoveMaterial). End: the part, the lot and how much it holds now, as the person
    says. Post: at least what is wanted of it (AmountWanted), which is what a plan counts on."""
    at = lambda s: _set_up("Replenish", s)                                                           # noqa: E731
    held = f"{LAB}MaterialAmount"
    return _capability(
        "Replenish", "Replenish", "Replenish",
        _with_a_module(Material=ExecutionSubject(display_name={"en": "What it is loaded with"}, value=type_reference("Part"))),
        [Or(description="Empty, or loaded with the same", term={
            "Term_00": Not(description="Empty", term={"Term_00": condition(
                held, at("Module"), "gt", TermValue(value="0", value_type="xs:double"))}),
            "Term_01": condition(f"{LAB}Material", at("Module"), "eq", at("Material"), description="Loaded with the same")}),
         _serves_nobody("Replenish", 1)],
        [effect(f"{LAB}Material", at("Module"), "assign", at("Material"), description="Loaded with it"),
         effect(f"{LAB}MaterialLot", at("Module"), "assign", operation_variable_ref("Replenish", "Lot"), description="From this lot"),
         effect(held, at("Module"), "assign", operation_variable_ref("Replenish", "Loaded"), description="How much it holds now")],
        120.0, {"Uuid": at("Task"), "Module": at("Module"), "Material": at("Material"),
                "Amount": fluent(f"{LAB}AmountWanted", at("Module"))}, CHANGEOVER_CAPABILITIES,
        post=[condition(held, at("Module"), "geq", fluent(f"{LAB}AmountWanted", at("Module")), description="As much as is wanted")])


def remove_material() -> ModuleCapabilityContainer:
    """RemoveMaterial: what is left in a module that serves no task is taken out. End: it holds nothing."""
    at = lambda s: _set_up("RemoveMaterial", s)                                                      # noqa: E731
    return _capability(
        "RemoveMaterial", "RemoveMaterial", "RemoveMaterial", _with_a_module(),
        [_serves_nobody("RemoveMaterial", 0)],
        [effect(f"{LAB}Material", at("Module"), "clear", description="Loaded with nothing"),
         effect(f"{LAB}MaterialLot", at("Module"), "clear", description="From no lot"),
         effect(f"{LAB}MaterialAmount", at("Module"), "assign", TermValue(value="0", value_type="xs:double"), description="None left")],
        120.0, {"Uuid": at("Task"), "Module": at("Module")}, CHANGEOVER_CAPABILITIES)


def empty_nest() -> ModuleCapabilityContainer:
    """EmptyNest: what was delivered is taken out of the nest of a module that serves no task, or the nest is exchanged for an empty
    one. End: none of its places is taken."""
    at = lambda s: _set_up("EmptyNest", s)                                                           # noqa: E731
    return _capability(
        "EmptyNest", "EmptyNest", "EmptyNest", _with_a_module(),
        [_serves_nobody("EmptyNest", 0)],
        [effect(f"{LAB}PlacesTaken", at("Module"), "assign", TermValue(value="0", value_type="xs:double"), description="No place taken")],
        120.0, {"Uuid": at("Task"), "Module": at("Module")}, CHANGEOVER_CAPABILITIES)


RECOVERING = {"RemoveUnit": remove_unit, "ClearFault": clear_fault, "InspectUnit": inspect_unit, "StopModule": stop_module,
              "StartModule": start_module}
CHANGEOVER = {"MountModule": mount_module, "DismountModule": dismount_module, "Replenish": replenish,
              "RemoveMaterial": remove_material, "EmptyNest": empty_nest}
QUALIFICATIONS = (*RECOVERING, *CHANGEOVER)


def capabilities(qualified_for: tuple = QUALIFICATIONS) -> ModuleCapabilityDescription:
    """What an operator offers: accepting and leaving a task, and what they are qualified for (names of ``QUALIFICATIONS``; who
    removes a unit at the service point does so in place and out of a module too). What brings the line back after a fault, what
    does so only on request, and what sets the line up for an order are sets of their own: a plan of an order's units uses
    none of them, and a changeover's nothing but the last."""
    sets = {MODULE_CONTROL: ModuleCapabilitySet(id_short=MODULE_CONTROL, CapabilityContainer={
        "Occupying": occupying(), "Releasing": releasing()})}
    if recovering := {n: RECOVERING[n]() for n in qualified_for if n in RECOVERING}:
        if "RemoveUnit" in recovering:
            recovering["RemoveUnitFromModule"] = remove_unit_from_module()
            sets[ON_REQUEST_CAPABILITIES] = ModuleCapabilitySet(CapabilityContainer={"RemoveUnitInPlace": remove_unit(in_place=True)})
        sets[RECOVERY_CAPABILITIES] = ModuleCapabilitySet(CapabilityContainer=recovering)
    if changeover := {n: CHANGEOVER[n]() for n in qualified_for if n in CHANGEOVER}:
        sets[CHANGEOVER_CAPABILITIES] = ModuleCapabilitySet(CapabilityContainer=changeover)
    return ModuleCapabilityDescription(id_short="CapabilityDescription", CapabilitySet=sets)


# ── The type ─────────────────────────────────────────────────────────────────────────────────────────────────────────

class Operator(Resource):
    """A person on the line. Who they serve and whether they take tasks is observed from the work list."""
    asset_type: str = OPERATOR_TYPE
    derived_from: str = f"{TYPE_AAS}Operator"
    nameplate: Optional[Nameplate] = None                                         # a person has none
    capability_description: ModuleCapabilityDescription = capabilities(())

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        return {"OccupiedBy": occupied_by(),
                "Available": StateVariable.own(f"{LAB}Available",                 # nominal: what a plan of types assumes
                                               Initial=StateVariableInitial(value="true", value_type="xs:boolean"))}


# ── The interface: the work list's REST API ──────────────────────────────────────────────────────────────────────────

SESSION = {"type": "string", "title": "Session", "description": "The task's IRI (D50)"}
PARAMETER = {"type": "string", "format": "uri"}
STATE = {"type": "object", "properties": {
    "OccupiedBy": {"type": "string", "title": "OccupiedBy", "description": "The task accepted, empty when free"},
    "Available": {"type": "boolean", "title": "Available", "description": "Takes tasks now"}}}


NUMBER = {"type": "number"}


def _answer(skill: str) -> dict:
    said = {name: {"type": "string", "enum": list(CONDITIONS)} if skill == "InspectUnit" else NUMBER if name in NUMBERS else PARAMETER
            for name in ANSWERS.get(skill, {})}
    return {"type": "object", "properties": {"State": {"type": "string", "enum": ["SUCCESS", "FAILURE"]}, **said}}


def interface(operator_id: str, title: str, skills: tuple) -> DmpAssetInterfacesDescription:
    """The AID: one HTTP interface to the work list, under the person's id."""
    def action(name: str) -> DmpAction:
        parameters = {p: (NUMBER if p in NUMBERS else PARAMETER) | {"title": p} for p in TASKS.get(name, ())}
        return DmpAction(
            id_short=name, title=Title(value=name), synchronous=Synchronous(value="true"),
            forms=HttpActionForm(href=f"/operators/{operator_id}/{name}", htv_methodName="POST"),
            input=datapoint_from_schema({"type": "object", "properties": {"Session": SESSION, **parameters}},
                                        cls=DmpActionInput),
            output=datapoint_from_schema(_answer(name), cls=DmpActionOutput))
    state = datapoint_from_schema(STATE, key="State", title=Title(value="State"), readOnly="true", forms=HttpForm(
        href=wot.Href(value=f"/operators/{operator_id}/state"), htv_methodName=HtvMethodName(value="GET")))
    aid = DmpAssetInterfacesDescription(id_short="AssetInterfacesDescription")
    aid.InterfaceTemplateForHTTP = {HTTP_INTERFACE: DmpHttpInterface(
        id_short=HTTP_INTERFACE, title=Title(value=title),
        EndpointMetadata=EndpointMetadata(base=Base(value=WORK_LIST), contentType=ContentType(value="application/json"),
                                          security=security_t(), securityDefinitions=securityDefinitions()),
        InteractionMetadata=DmpInteractionMetadata(
            actions=DmpActions(property_name={name: action(name) for name in skills}),
            properties=DmpProperties(property_name={"State": state})))}
    return aid


def _skills(skills: tuple) -> ModuleSkills:
    def operation(name: str) -> SkillOperation:
        kind = lambda variable: "xs:double" if variable in NUMBERS else "xs:string"                  # noqa: E731
        return SkillOperation(
            in_output_variable=[Property(id_short="Uuid", description="The task's IRI (D50)")],
            input_variable=[ParameterVariable(id_short=p, value_type=kind(p), value="0" if p in NUMBERS else "") for p in TASKS.get(name, ())],
            output_variable=[Property(id_short="State", description="SUCCESS once the person has done it, else FAILURE"),
                             *(Property(id_short=v, value_type=kind(v), supplemental_semantic_ids=[f"{LAB}{meaning}"],
                                        qualifiers=[OptionalVariable()], description=text)
                               for v, (meaning, text) in ANSWERS.get(name, {}).items())])
    return ModuleSkills(id_short="Skills", Skill={
        name: command_skill(name, MODULE_CONTROL_SKILL if name in CONTROL else PRIMITIVE,
                            affordance_ref(HTTP_INTERFACE, "actions", name), operation(name)) for name in skills})


# The answer as the Operation's; the call logged (Variables/Log/<skill>) also where it failed.
REPLY = """function aimc_main(sources, requestSources)
    local reply = sources.Reply or {}
    local log = { Outcome = meta.invocation.outcome, DurationMs = meta.invocation.durationMs,
        Operation = { Uuid = requestSources.Uuid, State = reply.State } }
    if meta.invocation.outcome ~= "Succeeded" then return { Log = log } end
    return { Uuid = requestSources.Uuid, State = reply.State, @RESULT@Log = log }
end
"""
RESULTS = {"InspectUnit": f'Result = reply.Result and "{LAB}" .. reply.Result or nil, ',        # one of the vocabulary's
           "Replenish": "Lot = reply.Lot, Loaded = reply.Loaded, "}

# Observed from the work list: the task the person serves, cleared (null) when free, and whether they take tasks.
STATE_LUA = """function aimc_main(sources)
    local by = sources.State.OccupiedBy
    return { OccupiedBy = (by == nil or by == "") and json.null or by, Available = sources.State.Available == true }
end
"""


def mappings(skills: tuple) -> Aimc:
    def call(name: str) -> AimcMappingConfiguration:
        parameters = TASKS.get(name, ())
        sent = ", ".join(["Session = sources.Uuid", *(f"{p} = sources.{p}" for p in parameters)])
        answered = ("Uuid", "State", *ANSWERS.get(name, ()))
        return AimcMappingConfiguration(
            id_short=name, DefaultPollingInterval="0.0", InvocationTimeout=ANSWER_WITHIN,
            Sources=[SourcesItem(SourceId=v, Source=operation_variable_ref(name, v)) for v in ("Uuid", *parameters)],
            Sinks=[SinksItem(SinkId=name, Sink=action_member_ref(HTTP_INTERFACE, name, "input"))],
            Transformation=f"function aimc_main(sources) return {{ {name} = {{ {sent} }} }} end",
            ResponseSources=[DmpResponseSource(SourceId="Reply", Source=action_member_ref(HTTP_INTERFACE, name, "output"))],
            ResponseTransformation=REPLY.replace("@RESULT@", RESULTS.get(name, "")),
            ResponseSinks=[*(DmpResponseSink(SinkId=v, Sink=operation_variable_ref(name, v)) for v in answered),
                           DmpResponseSink(SinkId="Log", Sink=series_segment_ref("Log", name))])
    return Aimc(id_short="AssetInterfacesMappingConfiguration", MappingConfigurations=AimcMappingConfigurations(value=[
        AimcMappingConfiguration(
            id_short="OperatorState", DefaultPollingInterval=STATE_POLLING_S,
            Sources=[SourcesItem(SourceId="State", Source=affordance_ref(HTTP_INTERFACE, "properties", "State"))],
            Sinks=[SinksItem(SinkId=v, Sink=state_variable_ref(v)) for v in ("OccupiedBy", "Available")],
            Transformation=STATE_LUA),
        *(call(name) for name in skills)]))


def operator_contract(operator_id: str, title: str, qualified_for: tuple = QUALIFICATIONS) -> dict:
    """The submodels of an operator who is qualified for ``qualified_for``: what they offer, how they are reached, and the
    log of their calls."""
    skills = (*CONTROL, *qualified_for)
    return {
        "capability_description": capabilities(qualified_for),
        "asset_interfaces_description": interface(operator_id, title, skills),
        "skills": _skills(skills),
        "asset_interfaces_mapping_configuration": mappings(skills),
        "variables": Variables(id_short="Variables", Log=call_log(skills)),
    }
