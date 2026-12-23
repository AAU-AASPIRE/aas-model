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
the device's own state, so the store shows it when the device does.
"""

from __future__ import annotations

from typing import Dict, Optional

from aas_pydantic import Capability, Property
from aas_pydantic.submodel_templates import asset_interfaces_description as wot
from aas_pydantic.submodel_templates.asset_interfaces_description import (
    Base, ContentType, EndpointMetadata, HtvMethodName, Title, securityDefinitions, security_t,
)
from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SinksItem, SourcesItem
from aas_pydantic.submodel_templates.nameplate import Nameplate

from aas_model.constants import LAB, OPERATOR_TYPE, TYPE_AAS
from aas_model.json_schema_aid import datapoint_from_schema
from aas_model.resource_template.calls import packml_call
from aas_model.resource_template.references import (
    HTTP_INTERFACE, action_member_ref, affordance_ref, capability_ref, operation_variable_ref, series_segment_ref,
    skill_ref, state_variable_ref, subject_ref,
)
from aas_model.resource_template.operational import call_log, in_maintenance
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
    MODULE_CONTROL_CAPABILITIES as MODULE_CONTROL, OFFERED_CAPABILITIES, ModuleCapabilityContainer,
    ModuleCapabilityDescription, ModuleCapabilityRelations, ModuleCapabilitySet, RealizedBySkill,
)
from aas_model.submodel_templates.control_component_instance import OptionalVariable, ParameterVariable, SkillOperation
from aas_model.submodel_templates.execution import (
    CarrierSubject, ConditionSet, EffectSet, EndTerms, ExecutionDuration, ExecutionSubject, OccupantSubject, OneOfEffects,
    Or, Outcome, OutcomeCondition, PreTerms, SelfSubject, ServicePointSubject, SubjectSet, TermValue, UnitSubject, condition,
    effect, individual, type_reference,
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

# What a person does, by skill: its parameters (the Operation's input -> the index of the subject it is given).
TASKS = {"RemoveUnit": {"Unit": 1, "Carrier": 3}, "ClearFault": {"Resource": 2}, "InspectUnit": {"Unit": 1}}
CONTROL = ("Occupy", "Release")


# ── Capabilities ─────────────────────────────────────────────────────────────────────────────────────────────────────

def _at(capability: str, subject: str, capability_set: str = OFFERED_CAPABILITIES):
    return subject_ref(capability_set, capability, subject)


def _capability(name: str, meaning: str, skill: str, subjects: dict, pre: list, end: list, seconds: float, inputs: dict,
                capability_set: str = OFFERED_CAPABILITIES) -> ModuleCapabilityContainer:
    """A capability the person carries out, by its SkillInvocation to ``skill``; ``seconds``: how long it nominally takes."""
    return ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}{meaning}"]),
        SubjectSet=SubjectSet.of(**subjects),
        CapabilityRelations=ModuleCapabilityRelations(
            CapabilityRealizedBy={f"RealizedBy_{skill}": RealizedBySkill(
                first=capability_ref(capability_set, name), second=skill_ref(skill))},
            ConditionSet=ConditionSet(Pre=PreTerms(term={f"Term_{i:02d}": t for i, t in enumerate(pre)})),
            EffectSet=EffectSet(End=EndTerms(term={f"Term_{i:02d}": t for i, t in enumerate(end)})),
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


def at_rest(resource, what: str) -> Or:
    """``resource`` does not move and will not on its own: Stopped or Aborted."""
    return Or(description=f"{what} at rest", term={
        f"Term_{i:02d}": condition(f"{LAB}PackMLState", resource, "eq", individual(f"{LAB}PackML{s}"), description=f"{what} {s}")
        for i, s in enumerate(("Stopped", "Aborted"))})


def remove_unit(in_place: bool = False) -> ModuleCapabilityContainer:
    """RemoveUnit: a unit a carrier kept after a failure is taken off it by hand and out of the line, rejected. A person
    reaches in only where production does not and nothing moves: the carrier is in Maintenance (D66), at rest (Stopped or
    Aborted) and at the line's service point. Where it cannot get there, ``in_place`` (RemoveUnitInPlace, the same skill): where it stands, the table then at rest, Stopped
    or Aborted. End: nobody on the line holds the unit, the carrier one fewer."""
    name = "RemoveUnitInPlace" if in_place else "RemoveUnit"
    at = lambda s: _at(name, s)                                                                      # noqa: E731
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
        60.0, {"Uuid": at("Task"), "Unit": at("Unit"), "Carrier": at("Carrier")})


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
    outcomes, told apart by it, as an inspection station's verdict. Neither is the expected one: it is asked because nobody knows."""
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


OFFERED = {"RemoveUnit": remove_unit, "ClearFault": clear_fault, "InspectUnit": inspect_unit}


def capabilities(qualified_for: tuple = tuple(OFFERED)) -> ModuleCapabilityDescription:
    """What an operator offers: accepting and leaving a task, and what they are qualified for (names of ``OFFERED``; who
    removes a unit at the service point does so in place too)."""
    sets = {MODULE_CONTROL: ModuleCapabilitySet(id_short=MODULE_CONTROL, CapabilityContainer={
        "Occupying": occupying(), "Releasing": releasing()})}
    if qualified_for:
        sets[OFFERED_CAPABILITIES] = ModuleCapabilitySet(CapabilityContainer={
            **{n: OFFERED[n]() for n in qualified_for},
            **({"RemoveUnitInPlace": remove_unit(in_place=True)} if "RemoveUnit" in qualified_for else {})})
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


def _answer(skill: str) -> dict:
    result = {"Result": {"type": "string", "enum": list(CONDITIONS)}} if skill == "InspectUnit" else {}
    return {"type": "object", "properties": {"State": {"type": "string", "enum": ["SUCCESS", "FAILURE"]}, **result}}


def interface(operator_id: str, title: str, skills: tuple) -> DmpAssetInterfacesDescription:
    """The AID: one HTTP interface to the work list, under the person's id."""
    def action(name: str) -> DmpAction:
        parameters = {p: PARAMETER | {"title": p} for p in TASKS.get(name, {})}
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
        result = [Property(id_short="Result", value_type="xs:string", supplemental_semantic_ids=[f"{LAB}UnitCondition"],
                           qualifiers=[OptionalVariable()], description="What the unit was found to be")]
        return SkillOperation(
            in_output_variable=[Property(id_short="Uuid", description="The task's IRI (D50)")],
            input_variable=[ParameterVariable(id_short=p, value_type="xs:string", value="") for p in TASKS.get(name, {})],
            output_variable=[Property(id_short="State", description="SUCCESS once the person has done it, else FAILURE"),
                             *(result if name == "InspectUnit" else [])])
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
RESULT = f'Result = reply.Result and "{LAB}" .. reply.Result or nil, '

# Observed from the work list: the task the person serves, cleared (null) when free, and whether they take tasks.
STATE_LUA = """function aimc_main(sources)
    local by = sources.State.OccupiedBy
    return { OccupiedBy = (by == nil or by == "") and json.null or by, Available = sources.State.Available == true }
end
"""


def mappings(skills: tuple) -> Aimc:
    def call(name: str) -> AimcMappingConfiguration:
        parameters = tuple(TASKS.get(name, {}))
        sent = ", ".join(["Session = sources.Uuid", *(f"{p} = sources.{p}" for p in parameters)])
        answered = ("Uuid", "State", *(("Result",) if name == "InspectUnit" else ()))
        return AimcMappingConfiguration(
            id_short=name, DefaultPollingInterval="0.0", InvocationTimeout=ANSWER_WITHIN,
            Sources=[SourcesItem(SourceId=v, Source=operation_variable_ref(name, v)) for v in ("Uuid", *parameters)],
            Sinks=[SinksItem(SinkId=name, Sink=action_member_ref(HTTP_INTERFACE, name, "input"))],
            Transformation=f"function aimc_main(sources) return {{ {name} = {{ {sent} }} }} end",
            ResponseSources=[DmpResponseSource(SourceId="Reply", Source=action_member_ref(HTTP_INTERFACE, name, "output"))],
            ResponseTransformation=REPLY.replace("@RESULT@", RESULT if name == "InspectUnit" else ""),
            ResponseSinks=[*(DmpResponseSink(SinkId=v, Sink=operation_variable_ref(name, v)) for v in answered),
                           DmpResponseSink(SinkId="Log", Sink=series_segment_ref("Log", name))])
    return Aimc(id_short="AssetInterfacesMappingConfiguration", MappingConfigurations=AimcMappingConfigurations(value=[
        AimcMappingConfiguration(
            id_short="OperatorState", DefaultPollingInterval=STATE_POLLING_S,
            Sources=[SourcesItem(SourceId="State", Source=affordance_ref(HTTP_INTERFACE, "properties", "State"))],
            Sinks=[SinksItem(SinkId=v, Sink=state_variable_ref(v)) for v in ("OccupiedBy", "Available")],
            Transformation=STATE_LUA),
        *(call(name) for name in skills)]))


def operator_contract(operator_id: str, title: str, qualified_for: tuple = tuple(OFFERED)) -> dict:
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
