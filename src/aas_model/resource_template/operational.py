"""Typed defaults for the shared operational-device contract.

Every operational device of the lab has a PackML state machine and the
skills Halt, Occupy and Release. The contract is the same over each
protocol; only its native affordances differ:

- MQTT: ``CMD/<Skill>`` requests answered on ``DATA/<Skill>`` (MQTT 5
  request/reply) and the retained ``DATA/State`` (State + ProcessQueue).
- OPC UA: the Methods ``ns=2;s=Module.<Skill>`` of the ``ns=2;s=Module``
  Object and its variables ``Module.State`` and ``Module.ProcessQueue``.

Halt only invokes (``CMD/Halt`` is not answered, ``Module.Halt`` has no
OutputArguments). Occupy and Release answer with the commandResponse; their
mappings name it as ResponseSource and the Operation as ResponseSink.

Module control: Occupy and Release are also capabilities of the device
(``CapabilityDescription/ModuleControl``: Occupying and Releasing, named as the skills),
with what they need and change: occupying hands the unit to the device, which
then serves the unit's task (OccupiedBy, D50); releasing hands it back and frees the
device. The module's process queue arbitrates between tasks: Occupy answers SUCCESS
once the task's IRI is at its head. Who the device serves is observed: the module-state
mapping sinks the queue's head into the state store as well as the series row
(Variables/Knowledge/OccupiedBy), and the behaviour tree waits for it rather than
writing it.

State: ``Variables/State/Module`` records the PackML state and the process
queue over time (measurement ``module_state``); the AAS holds the series, not
the current value.
``Variables/Log/<skill>`` records every Occupy and Release call (measurement
``operation_<skill>``: outcome, duration and the Operation's variables, also
for failed calls); the skill's response mapping writes it. Halt answers
nothing, so it has no log.

Protocol is no kind (D39): no resource type defaults to these classes. An
instance picks them for the protocol its asset speaks, all four at once with
``mqtt_contract()`` or ``opcua_contract()``. Pydantic deep-copies defaults per
constructed model; the contracts are made anew per call.
"""

from typing import ClassVar, Dict, Optional

from aas_pydantic import Capability, ModelReference, Property
from aas_model.submodel_templates.capability_description import (
    MODULE_CONTROL_CAPABILITIES, ModuleCapabilityContainer, ModuleCapabilityDescription, ModuleCapabilityRelations,
    ModuleCapabilitySet, RealizedBySkill,
)
from aas_pydantic.submodel_templates.asset_interfaces_description import (
    Base, ContentType, EndpointMetadata, Title, securityDefinitions, security_t,
)
from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SinksItem, SourcesItem

from aas_model.constants import BROKER, LAB, SCHEMA_BASE, SITE, STATE_OCCUPIED, STATE_OPERATIONAL
from aas_model.submodel_templates import (
    Aimc, AimcMappingConfiguration, AimcMappingConfigurations, DmpResponseSink, DmpResponseSource,
)
from aas_model.submodel_templates.aid import (
    DmpActionInput, DmpActionOutput, DmpAssetInterfacesDescription, DmpForm, DmpOpcuaInterface, DmpProperties,
    MqttAction, MqttActionForm, MqttActions, MqttForm, MqttInteractionMetadata, MqttInterface, OpcuaAction,
    OpcuaActionForm, OpcuaActions, OpcuaInteractionMetadata,
)
from aas_model.submodel_templates.control_component_instance import SkillOperation
from aas_model.submodel_templates.skills import (
    MODULE_CONTROL as MODULE_CONTROL_SKILL, ModuleSkill, ModuleSkills, command_skill,
)
from aas_model.submodel_templates.variables import LogGroup, StateGroup, Variables
from aas_model.submodel_templates.execution import (
    CarrierSubject, condition, ConditionSet, effect, EffectSet, EndTerms, ExecutionDuration, ExecutionSubject, individual,
    Not, Or, PreTerms, type_reference,
    StateRelation,
    OccupantSubject, SelfSubject, SubjectSet, TermValue, UnitSubject,
)
from aas_model.resource_template.calls import packml_call
from aas_pydantic.submodel_templates.time_series import Name
from aas_model.submodel_templates.time_series import (
    DmpLinkedSegment, InfluxDb2Target, RecordField, RecordReference, TimeSeriesCollection, TimeSeriesMetadata,
    TimeSeriesRecord, TimeSeriesSegments,
)
from aas_model.resource_template.references import (
    MQTT_INTERFACE, OPCUA_INTERFACE, OPCUA_STATE_INTERVAL_S, action_member_ref, affordance_ref, capability_ref,
    operation_ref, operation_variable_ref, series_segment_ref, skill_ref, state_variable_ref, subject_ref,
)
from aas_model.json_schema_aid import datapoint_from_schema, load_schema
from aas_pydantic.aas_model import AasIdString
from pydantic import model_validator


PACKML_SKILLS = ("Halt", "Occupy", "Release")

# Halt only invokes: the module takes the command and answers nothing. Its
# Operation has no outputs, its action no output schema (and over MQTT no
# response topic) and its mapping no response.
INVOKE_ONLY_SKILLS = ("Halt",)

# The skills whose calls are logged: those that answer.
LOGGED_SKILLS = tuple(name for name in PACKML_SKILLS if name not in INVOKE_ONLY_SKILLS)

# The CapabilitySet of the capabilities the PackML contract gives every operational device.
MODULE_CONTROL = MODULE_CONTROL_CAPABILITIES

# The OPC UA Object owning the PackML Methods and variables.
OPCUA_MODULE = "ns=2;s=Module"

# A command's request and response (the input and output of every Halt / Occupy / Release / process action), and
# a module's state. Each URL rides as a supplemental semantic id on the DataSchema built from it.
COMMAND_SCHEMA_URL = f"{SCHEMA_BASE}/command.schema.json"
COMMAND_RESPONSE_SCHEMA_URL = f"{SCHEMA_BASE}/commandResponse.schema.json"
MODULE_STATE_SCHEMA_URL = f"{SCHEMA_BASE}/moduleState.schema.json"
COMMAND_SCHEMA = load_schema(COMMAND_SCHEMA_URL)
COMMAND_RESPONSE_SCHEMA = load_schema(COMMAND_RESPONSE_SCHEMA_URL)
MODULE_STATE_SCHEMA = load_schema(MODULE_STATE_SCHEMA_URL)


def module_state(occupation: bool = True) -> StateGroup:
    """``Variables/State/Module``: the PackML state over time and, for a device that is occupied, its process
    queue (measurement ``module_state``)."""
    field = {"PackMLState": RecordField(value_type="xs:string", supplemental_semantic_ids=[STATE_OPERATIONAL])}
    if occupation:
        field["OccupationState"] = RecordField(value_type="xs:string", supplemental_semantic_ids=[STATE_OCCUPIED],
                                               description="The process queue as JSON array text")
    return StateGroup(value={"Module": TimeSeriesCollection(
        Metadata=TimeSeriesMetadata(Name=Name(value={"en": "Module state"}), Record=TimeSeriesRecord(field=field)),
        Segments=TimeSeriesSegments(LinkedSegment={
            "Live": DmpLinkedSegment(InfluxDb2Target=InfluxDb2Target(Measurement="module_state")),
        }),
    )})


def call_log(skills: tuple) -> LogGroup:
    """``Variables/Log``: a series per skill that answers (measurement ``operation_<skill>``), a call's outcome and
    duration next to the Operation itself, referenced: its input, InOut and output variables are fields
    (Operation.Uuid) with their valueTypes and follow its definition."""
    return LogGroup(value={name: TimeSeriesCollection(
        Metadata=TimeSeriesMetadata(Name=Name(value={"en": f"{name} calls"}), Record=TimeSeriesRecord(field={
            "Outcome": RecordField(value_type="xs:string", description="How the invocation ended"),
            "DurationMs": RecordField(value_type="xs:long", description="Time from accepting the call to its answer"),
            "Operation": RecordReference(value=operation_ref(name), description="The invoked Operation's variables"),
        })),
        Segments=TimeSeriesSegments(LinkedSegment={
            "Live": DmpLinkedSegment(InfluxDb2Target=InfluxDb2Target(Measurement=f"operation_{name.lower()}")),
        }),
    ) for name in skills})


class OperationalVariables(Variables):
    """A module's Variables: the history of its PackML state and the logs of the skills that answer.

    The series are added unless authored, not class defaults: a class default is recorded in the AAS, and the
    resource restored from JSON holds a plain Variables without it."""
    id_short: AasIdString = "Variables"
    logged: ClassVar[tuple] = LOGGED_SKILLS

    @model_validator(mode="after")
    def _series_follow_from_the_module(self):
        if self.State is None:
            self.State = module_state()
        if self.Log is None:
            self.Log = call_log(self.logged)
        return self



# ── Capabilities: what Occupy and Release need and change ───────────────────

# The PackML states of a device in its production cycle (D64): ready (Idle), working (Starting, Execute), finishing a job
# and getting ready for the next (Completing, Complete, Resetting: the AP2030 modules run this cycle for every unit), or
# waiting for material (Suspending, Suspended, Unsuspending: it resumes by itself). Not: Stopped, Aborted and the ways
# into and out of them, Held (something to be put right), Undefined; a restarted device waits there until the line has
# cleared, reset and started it.
IN_PRODUCTION_CYCLE = ("Idle", "Starting", "Execute", "Completing", "Complete", "Resetting", "Suspending", "Suspended",
                       "Unsuspending")


def ready_for_production(this) -> dict:
    """What a production task's Occupying needs of the device ``this`` (a subject reference), D64: it is in its production
    cycle (its PackML state, observed; ``IN_PRODUCTION_CYCLE``) and in Production (a resource in Maintenance serves
    maintenance tasks only). A device that reports no state is not."""
    return {
        "Ready": Or(description="Ready: in its PackML production cycle", term={
            f"Term_{i:02d}": condition(f"{LAB}PackMLState", this, "eq", individual(f"{LAB}PackML{state}"), description=state)
            for i, state in enumerate(IN_PRODUCTION_CYCLE)}),
        "Production": condition(f"{LAB}UnitMode", this, "eq", individual(f"{LAB}ProductionMode"),
                                description="In Production"),
    }


def empty(this) -> StateRelation:
    """A carrier holds no unit (D64): its Occupancy, kept by the effects that put a unit on it and take it off, is zero.
    So a shuttle that kept a unit after a failure is never claimed for production again until the unit is off it."""
    return condition(f"{LAB}Occupancy", this, "eq", TermValue(value="0", value_type="xs:double"), description="Holds no unit")


def in_maintenance(this, description: str = "In Maintenance") -> StateRelation:
    """The resource ``this`` is taken out of production, in Maintenance (D64 (7), D66)."""
    return condition(f"{LAB}UnitMode", this, "eq", individual(f"{LAB}MaintenanceMode"), description=description)


def left(shuttle, point: ModelReference) -> Not:
    """The shuttle no longer stands at ``point`` (D86): what a device needs before it lets another task use it, since the
    next shuttle would come to a place that is still taken. True as well where nothing is known of where the shuttle is
    (between two places), as every Not (5.6)."""
    return Not(description="Shuttle has left the point", term={"Term_00": condition(
        f"{LAB}Location", shuttle, "eq", point, description="Shuttle at the point")})


def releasing(point: Optional[ModelReference] = None, this: str = "This device") -> ModuleCapabilityContainer:
    """Releasing (Release) of a device a shuttle brings the unit to and takes it away from: it stops serving the task. Pre: the
    unit is on the shuttle, the device serves the task and, with the ``point`` where the shuttle stands for it, the shuttle
    has ``left`` it. Not where the unit leaves the line (its empty shuttle stays: ``releasing_without_handover``)."""
    at = lambda s: subject_ref(MODULE_CONTROL, "Releasing", s)                                       # noqa: E731
    return ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}Releasing"]),
        SubjectSet=SubjectSet.of(
            Resource=SelfSubject(display_name={"en": this}),
            Shuttle=CarrierSubject(display_name={"en": "Collecting shuttle"}),
            Unit=UnitSubject(display_name={"en": "Unit released"}),
            Task=OccupantSubject(display_name={"en": "Task served"}),
        ),
        CapabilityRelations=ModuleCapabilityRelations(
            CapabilityRealizedBy={"RealizedBy_Release": RealizedBySkill(
                first=capability_ref(MODULE_CONTROL, "Releasing"), second=skill_ref("Release"),
            )},
            ConditionSet=ConditionSet(Pre=PreTerms(term={
                "Term_00": condition(f"{LAB}HeldBy", at("Unit"), "eq", at("Shuttle"), description="Unit on the shuttle"),
                "Term_01": condition(f"{LAB}OccupiedBy", at("Resource"), "eq", at("Task"), description="Serves the task"),
                **({"Term_02": left(at("Shuttle"), point)} if point is not None else {}),
            })),
            EffectSet=EffectSet(End=EndTerms(term={
                "Term_00": effect(f"{LAB}OccupiedBy", at("Resource"), "clear", description="Free again"),
            })),
            Duration=ExecutionDuration(Value=TermValue(value="2.0", value_type="xs:double")),   # nominal, s
            SkillInvocation=packml_call("Release", {"Uuid": at("Task")}, uuid=()),
        ),
    )


class ModuleControlCapabilities(ModuleCapabilitySet):
    """Occupying (Occupy) and Releasing (Release) of a processing module: it starts serving the task whose unit a shuttle
    brings, and stops. No custody moves: the unit stays on the shuttle from its loading to its unloading, the module
    has no means to take it off (Tristan, 12-15; the filling module's were so already, D39). Who the device serves
    (OccupiedBy, observed: the head of its process queue) is the task the unit is produced by (D50) until it is
    released. The module's queue makes one task wait for another, so occupying needs no free device. Where the shuttle
    has to be is said by the capability that works on the unit (the shuttle at the module's processing point), not
    here. Both calls carry the task's IRI (the SkillInvocation), the claim the module queues. Occupying and Releasing never move a
    unit, at any module: a robot cell takes the unit in its own capabilities (``resources``: the loading module's
    Loading, the unloading module's Unloading and Rejecting), and its Occupying and Releasing need no unit on a shuttle."""
    CapabilityContainer: Dict[str, ModuleCapabilityContainer] = {
        "Occupying": ModuleCapabilityContainer(
            Capability=Capability(supplemental_semantic_ids=[f"{LAB}Occupying"]),
            SubjectSet=SubjectSet.of(
                Resource=SelfSubject(display_name={"en": "This device"}),
                Shuttle=CarrierSubject(display_name={"en": "Delivering shuttle"}),
                Unit=UnitSubject(display_name={"en": "Unit served"}),
                Task=OccupantSubject(display_name={"en": "Task served"}),
            ),
            CapabilityRelations=ModuleCapabilityRelations(
                CapabilityRealizedBy={"RealizedBy_Occupy": RealizedBySkill(
                    first=capability_ref(MODULE_CONTROL, "Occupying"), second=skill_ref("Occupy"),
                )},
                ConditionSet=ConditionSet(Pre=PreTerms(term={
                    "Term_00": condition(f"{LAB}HeldBy", subject_ref(MODULE_CONTROL, "Occupying", "Unit"), "eq",
                                         subject_ref(MODULE_CONTROL, "Occupying", "Shuttle"),
                                         description="Unit on the shuttle"),
                    **dict(zip(("Term_01", "Term_02"),
                               ready_for_production(subject_ref(MODULE_CONTROL, "Occupying", "Resource")).values())),
                })),
                EffectSet=EffectSet(End=EndTerms(term={
                    "Term_00": effect(f"{LAB}OccupiedBy", subject_ref(MODULE_CONTROL, "Occupying", "Resource"), "assign",
                                      subject_ref(MODULE_CONTROL, "Occupying", "Task"), description="Serves the task"),
                })),
                Duration=ExecutionDuration(Value=TermValue(value="2.0", value_type="xs:double")),   # nominal, s
                SkillInvocation=packml_call("Occupy", {"Uuid": subject_ref(MODULE_CONTROL, "Occupying", "Task")}, uuid=()),
            ),
        ),
        "Releasing": releasing(),
    }


def occupying_without_handover(this: str, carrier: bool = False, maintenance: bool = False) -> ModuleCapabilityContainer:
    """Occupying (Occupy) with no unit at hand: the device starts serving the task, the unit staying where it is. A
    shuttle's (the unit is put on it later), a robot cell's (the loading module's, the unit in a nest; the unloading
    module's, the unit on the shuttle it unloads). Pre: the device is ready and in Production, a ``carrier`` also empty
    (D64). End: it serves the task. ``maintenance``: the claim of a maintenance task instead (OccupyingInMaintenance, D66
    (5)), of a device in Maintenance, whatever its state and whatever is on it."""
    name = "OccupyingInMaintenance" if maintenance else "Occupying"
    at = lambda s: subject_ref(MODULE_CONTROL, name, s)                                              # noqa: E731
    pre = ([in_maintenance(at("Resource"))] if maintenance else
           list(ready_for_production(at("Resource")).values()) + ([empty(at("Resource"))] if carrier else []))
    return ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}Occupying"]),
        SubjectSet=SubjectSet.of(Resource=SelfSubject(display_name={"en": this}),
                                 Task=OccupantSubject(display_name={"en": "Task served"})),
        CapabilityRelations=ModuleCapabilityRelations(
            CapabilityRealizedBy={"RealizedBy_Occupy": RealizedBySkill(
                first=capability_ref(MODULE_CONTROL, name), second=skill_ref("Occupy"),
            )},
            ConditionSet=ConditionSet(Pre=PreTerms(term={f"Term_{i:02d}": t for i, t in enumerate(pre)})),
            EffectSet=EffectSet(End=EndTerms(term={
                "Term_00": effect(f"{LAB}OccupiedBy", at("Resource"), "assign", at("Task"), description="Serves the task"),
            })),
            Duration=ExecutionDuration(Value=TermValue(value="2.0", value_type="xs:double")),   # nominal, s
            SkillInvocation=packml_call("Occupy", {"Uuid": at("Task")}, uuid=()),
        ),
    )


def releasing_without_handover(this: str, unit: str, point: Optional[ModelReference] = None) -> ModuleCapabilityContainer:
    """Releasing (Release) where the unit is not handed back: the device stops serving a unit it does not hold. A shuttle
    is released once the unit has left it (the unloading module's Unloading or Rejecting took it off), a robot cell once its
    work on the unit is done. Pre: it serves the task, and the unit is not known to be held here (`Not(Equals(HeldBy,
    this))`, true also where custody was cleared, 5.6); with a ``point``, where the task's shuttle takes the unit away from, the
    shuttle that serves the same task has ``left`` it; End: it is free again."""
    at = lambda s: subject_ref(MODULE_CONTROL, "Releasing", s)                                       # noqa: E731
    return ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}Releasing"]),
        SubjectSet=SubjectSet.of(Resource=SelfSubject(display_name={"en": this}),
                                 Unit=UnitSubject(display_name={"en": "Unit released"}),
                                 Task=OccupantSubject(display_name={"en": "Task served"}),
                                 **({"Shuttle": CarrierSubject(display_name={"en": "Collecting shuttle"})} if point is not None else {})),
        CapabilityRelations=ModuleCapabilityRelations(
            CapabilityRealizedBy={"RealizedBy_Release": RealizedBySkill(
                first=capability_ref(MODULE_CONTROL, "Releasing"), second=skill_ref("Release"),
            )},
            ConditionSet=ConditionSet(Pre=PreTerms(term={
                "Term_00": condition(f"{LAB}OccupiedBy", at("Resource"), "eq", at("Task"), description="Serves the task"),
                "Term_01": Not(description="Unit no longer held here", term={
                    "Term_00": condition(f"{LAB}HeldBy", at("Unit"), "eq", at("Resource"), description="Unit held here")}),
                **({"Term_02": condition(f"{LAB}OccupiedBy", at("Shuttle"), "eq", at("Task"), description="Shuttle serves the task"),
                    "Term_03": left(at("Shuttle"), point)} if point is not None else {}),
            })),
            EffectSet=EffectSet(End=EndTerms(term={
                "Term_00": effect(f"{LAB}OccupiedBy", at("Resource"), "clear", description="Free again"),
            })),
            Duration=ExecutionDuration(Value=TermValue(value="2.0", value_type="xs:double")),   # nominal, s
            SkillInvocation=packml_call("Release", {"Uuid": at("Task")}, uuid=()),
        ),
    )


class CarrierControlCapabilities(ModuleCapabilitySet):
    """A carrier's Occupying (Occupy) and Releasing (Release): the shuttle starts serving the unit it carries, and stops
    once the unit has left it. No custody moves: the unit is put on the shuttle by the loading module's robot and taken
    off by the unloading module's (its Unloading or Rejecting), so the shuttle's Releasing needs only that it no longer holds
    the unit: the shuttle is released once the unit is off it. Who the shuttle serves
    (OccupiedBy, observed: the head of its queue) is the task its moves are made for (D50)."""
    CapabilityContainer: Dict[str, ModuleCapabilityContainer] = {
        "Occupying": occupying_without_handover("This shuttle", carrier=True),
        "Releasing": releasing_without_handover("This shuttle", "Unit released"),
    }


# The PackML commands as capabilities (D64 (4), (5); vocabulary 0.29): skill -> (capability, its meaning, the states it is
# taken in, the state or mode it leads to). Each is called with the task it is planned for as its session, and changes
# the device's state or mode only (observed: the tree waits until the device reports it), never a unit.
WAITING_STATES = ("Stopped", "Idle", "Aborted")
MODULE_COMMANDS = {
    "Clear": ("Clearing", "Clearing", ("Aborted",), ("PackMLState", "PackMLStopped")),
    "Reset": ("Resetting", "Resetting", ("Stopped",), ("PackMLState", "PackMLIdle")),
    "Start": ("Starting", "Starting", ("Idle",), ("PackMLState", "PackMLExecute")),
    "Stop": ("Stopping", "Stopping", ("Idle", "Execute"), ("PackMLState", "PackMLStopped")),
    "ToMaintenance": ("ToMaintenance", "ToMaintenance", WAITING_STATES, ("UnitMode", "MaintenanceMode")),
    "ToProduction": ("ToProduction", "ToProduction", WAITING_STATES, ("UnitMode", "ProductionMode")),
}


class CommandedVariables(OperationalVariables):
    """A device's Variables whose PackML commands (``MODULE_COMMANDS``) are skills too: their calls logged as well."""
    logged: ClassVar[tuple] = (*LOGGED_SKILLS, *MODULE_COMMANDS)

# What a part's Reset and Start need of the system it is part of (``parent``), as planar-controller enforces it for a
# shuttle on its table: its Reset the table Idle or in Execute, its Start the table in Execute.
PARENT_STATES = {"Reset": ("Idle", "Execute"), "Start": ("Execute",)}


def module_command(skill: str, this: str = "This device", carrier: bool = False,
                   parent: str | None = None, maintenance: bool = False,
                   capability_set: str = MODULE_CONTROL) -> ModuleCapabilityContainer:
    """The capability of the PackML command ``skill`` (``MODULE_COMMANDS``). Pre: the device in a state that takes it
    (PackML's own condition, which the device enforces; the model mirrors it so a plan never sends one it refuses). A
    ``carrier`` comes back into production only without a unit on it (D64 (4)): its ToProduction needs it empty, its Reset
    empty or in Maintenance (there it runs with the unit still on it, to the service point: D66 (5)). ``parent``: the type of the system the device is part of (``PlanarTable``), a run-time subject
    whose state a Reset or Start needs (``PARENT_STATES``). End: the state or mode it leads to. ToMaintenance says
    nothing of the claim, which the device frees (D66; observed, so the store shows it): that is how a failed task loses
    its resource, not a way for a plan to end, which would leave the unit on it. The units stay on it (Occupancy).
    ``maintenance``: the command as <name>InMaintenance, for a device in Maintenance only; ``capability_set``: the set it is
    in, where not ModuleControl."""
    name, meaning, states, (prop, value) = MODULE_COMMANDS[skill]
    name = f"{name}InMaintenance" if maintenance else name
    at = lambda s: subject_ref(capability_set, name, s)                                             # noqa: E731
    taken = [condition(f"{LAB}PackMLState", at("Resource"), "eq", individual(f"{LAB}PackML{s}"), description=s) for s in states]
    pre = [taken[0] if len(taken) == 1 else Or(description=f"In {', '.join(states)}",
                                               term={f"Term_{i:02d}": t for i, t in enumerate(taken)})]
    if maintenance:
        pre.append(in_maintenance(at("Resource")))
    if carrier and skill == "Reset":
        pre.append(Or(description="Holds no unit, or in Maintenance", term={
            "Term_00": empty(at("Resource")), "Term_01": in_maintenance(at("Resource"))}))
    if carrier and skill == "ToProduction":
        pre.append(empty(at("Resource")))
    subjects = {"Resource": SelfSubject(display_name={"en": this}),
                "Task": OccupantSubject(display_name={"en": "Task it is done for"})}
    if parent and skill in PARENT_STATES:
        subjects["System"] = ExecutionSubject(display_name={"en": "The system it is part of"}, value=type_reference(parent))
        up = [condition(f"{LAB}PackMLState", at("System"), "eq", individual(f"{LAB}PackML{s}"), description=f"System {s}")
              for s in PARENT_STATES[skill]]
        pre.append(up[0] if len(up) == 1 else Or(description=f"System in {' or '.join(PARENT_STATES[skill])}",
                                                 term={f"Term_{i:02d}": t for i, t in enumerate(up)}))
    end = {"Term_00": effect(f"{LAB}{prop}", at("Resource"), "assign", individual(f"{LAB}{value}"),
                             description=value.removeprefix("PackML"))}
    return ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}{meaning}"]),
        SubjectSet=SubjectSet.of(**subjects),
        CapabilityRelations=ModuleCapabilityRelations(
            CapabilityRealizedBy={f"RealizedBy_{skill}": RealizedBySkill(
                first=capability_ref(capability_set, name), second=skill_ref(skill))},
            ConditionSet=ConditionSet(Pre=PreTerms(term={f"Term_{i:02d}": t for i, t in enumerate(pre)})),
            EffectSet=EffectSet(End=EndTerms(term=end)),
            Duration=ExecutionDuration(Value=TermValue(value="2.0", value_type="xs:double")),   # nominal, s
            SkillInvocation=packml_call(skill, {"Uuid": at("Task")}, uuid=()),
        ),
    )


def module_command_capabilities(this: str = "This device", carrier: bool = False,
                                parent: str | None = None) -> Dict[str, ModuleCapabilityContainer]:
    """The PackML commands a line plans with, by capability name: all but Stopping, which would let a production plan stop
    what it runs on. A device in Maintenance is stopped by a plan (StoppingInMaintenance), one in Production only by the task
    that failed on it (Stopping, an auxiliary capability: the executor's, no planner's)."""
    return {MODULE_COMMANDS[s][0]: module_command(s, this, carrier, parent) for s in MODULE_COMMANDS if s != "Stop"}


def module_command_skills(interface: str) -> Dict[str, ModuleSkill]:
    """The PackML commands' skills on ``interface``: each returns the command's Uuid with its State."""
    return {name: command_skill(name, MODULE_CONTROL_SKILL, affordance_ref(interface, "actions", name), SkillOperation(
        in_output_variable=[Property(id_short="Uuid", description="The UUID of the command")],
        output_variable=[Property(id_short="State", description="The state of the command being executed")],
    )) for name in MODULE_COMMANDS}


class PlanarCarrierControlCapabilities(ModuleCapabilitySet):
    """A planar shuttle's module control: a carrier's Occupying and Releasing, and its PackML commands (D64): the
    controller gives every shuttle a state machine and a unit mode of its own."""
    CapabilityContainer: Dict[str, ModuleCapabilityContainer] = {
        "Occupying": occupying_without_handover("This shuttle", carrier=True),
        "OccupyingInMaintenance": occupying_without_handover("This shuttle", carrier=True, maintenance=True),
        "Releasing": releasing_without_handover("This shuttle", "Unit released"),
        **module_command_capabilities("This shuttle", carrier=True, parent="PlanarTable"),
        "StoppingInMaintenance": module_command("Stop", "This shuttle", carrier=True, maintenance=True),
    }


class TableControlCapabilities(ModuleCapabilitySet):
    """A planar table's module control: its PackML commands (D64). Its Reset and Start reach the shuttles in the matching
    state, its Stop and Abort every one (planar-controller); it carries no unit, so no claim of it is planned. No Stopping:
    what it does to every shuttle on it is not said, so no plan may use it."""
    CapabilityContainer: Dict[str, ModuleCapabilityContainer] = module_command_capabilities("This table")


class OperationalCapabilityDescription(ModuleCapabilityDescription):
    """An operational device's capabilities: its own, and the module control every one of them has.

    Module control is added unless authored, not a class default, as the series of ``OperationalVariables``."""
    id_short: AasIdString = "CapabilityDescription"

    @model_validator(mode="after")
    def _module_control_follows_from_the_contract(self):
        if MODULE_CONTROL not in self.CapabilitySet:
            self.CapabilitySet[MODULE_CONTROL] = ModuleControlCapabilities(id_short=MODULE_CONTROL)
        return self


# ── Control component: the PackML skills, bound to one interface ─────────────


def _packml_skills(interface: str) -> Dict[str, ModuleSkill]:
    """Halt, Occupy and Release on ``interface``: the device's own commands (ModuleControl). Halt carries the command's
    Uuid; Occupy and Release return it with the command's State."""
    return {
        **{name: command_skill(name, MODULE_CONTROL_SKILL, affordance_ref(interface, "actions", name), SkillOperation(
            input_variable=[Property(id_short="Uuid", description="The UUID of the command")],
        )) for name in INVOKE_ONLY_SKILLS},
        **{name: command_skill(name, MODULE_CONTROL_SKILL, affordance_ref(interface, "actions", name), SkillOperation(
            in_output_variable=[Property(id_short="Uuid", description="The UUID of the command")],
            output_variable=[Property(id_short="State", description="The state of the command being executed")],
        )) for name in LOGGED_SKILLS},
    }


class OperationalMqttSkills(ModuleSkills):
    """The Skills of a module with the PackML contract over MQTT: Halt, Occupy and Release."""
    Skill: Dict[str, ModuleSkill] = _packml_skills(MQTT_INTERFACE)


class OperationalOpcuaSkills(ModuleSkills):
    """The Skills of a module with the PackML contract over OPC UA: Halt, Occupy and Release."""
    Skill: Dict[str, ModuleSkill] = _packml_skills(OPCUA_INTERFACE)


class CommandedOpcuaSkills(ModuleSkills):
    """Halt, Occupy and Release, and the PackML commands (``MODULE_COMMANDS``), over OPC UA (D64)."""
    Skill: Dict[str, ModuleSkill] = {**_packml_skills(OPCUA_INTERFACE), **module_command_skills(OPCUA_INTERFACE)}


# ── Asset interfaces ─────────────────────────────────────────────────────────

class MqttInterfaces(DmpAssetInterfacesDescription):
    """An MQTT interface without implied skills or module telemetry."""

    InterfaceTemplateForMQTT: dict[str, MqttInterface] = {
        MQTT_INTERFACE: MqttInterface(
            id_short=MQTT_INTERFACE,
            EndpointMetadata=EndpointMetadata(
                base=Base(value=f"{BROKER}/{SITE}/{{module_name}}/"),
                contentType=ContentType(value="application/json"),
                security=security_t(), securityDefinitions=securityDefinitions(),
            ),
            InteractionMetadata=MqttInteractionMetadata(
                actions=MqttActions(), properties=DmpProperties(),
            ),
        ),
    }


class OperationalMqttInterfaces(MqttInterfaces):
    """Shared Halt/Occupy/Release and ModuleState MQTT affordances."""

    InterfaceTemplateForMQTT: dict[str, MqttInterface] = {
        MQTT_INTERFACE: MqttInterface(
            id_short=MQTT_INTERFACE,
            EndpointMetadata=MqttInterfaces(id_short="AssetInterfacesDescription").InterfaceTemplateForMQTT[
                MQTT_INTERFACE
            ].EndpointMetadata,
            InteractionMetadata=MqttInteractionMetadata(
                # CMD/<skill>, answered on DATA/<skill> by MQTT 5 request/reply (Halt is not answered).
                actions=MqttActions(property_name={
                    name: MqttAction(
                        title=name, synchronous="true",
                        input=datapoint_from_schema(COMMAND_SCHEMA, cls=DmpActionInput, schema_url=COMMAND_SCHEMA_URL),
                        output=None if name in INVOKE_ONLY_SKILLS else datapoint_from_schema(
                            COMMAND_RESPONSE_SCHEMA, cls=DmpActionOutput, schema_url=COMMAND_RESPONSE_SCHEMA_URL),
                        forms=MqttActionForm(href=f"CMD/{name}", mqv_qos="2",
                                             mqv_responseTopic=None if name in INVOKE_ONLY_SKILLS else f"DATA/{name}"),
                    ) for name in PACKML_SKILLS
                }),
                properties=DmpProperties(property_name={
                    "ModuleState": datapoint_from_schema(
                        MODULE_STATE_SCHEMA, key="ModuleState", schema_url=MODULE_STATE_SCHEMA_URL,
                        title=Title(value="ModuleState"), observable="true", readOnly="true",
                        forms=MqttForm(href="DATA/State", mqv_retain="true", mqv_qos="0"),
                    ),
                }),
            ),
        ),
    }


class OpcuaInterfaces(DmpAssetInterfacesDescription):
    """An OPC UA interface without implied skills or module telemetry."""

    InterfaceTemplateForOPCUA: dict[str, DmpOpcuaInterface] = {
        OPCUA_INTERFACE: DmpOpcuaInterface(
            id_short=OPCUA_INTERFACE,
            EndpointMetadata=EndpointMetadata(
                base=Base(value="opc.tcp://{module_name}:4840/"),
                # OPC 10101: the binding's default UA serialization
                contentType=ContentType(value="application/octet-stream"),
                security=security_t(), securityDefinitions=securityDefinitions(),
            ),
            InteractionMetadata=OpcuaInteractionMetadata(
                actions=OpcuaActions(), properties=DmpProperties(),
            ),
        ),
    }


class OperationalOpcuaInterfaces(OpcuaInterfaces):
    """Shared Halt/Occupy/Release Methods and the PackML state variables."""

    InterfaceTemplateForOPCUA: dict[str, DmpOpcuaInterface] = {
        OPCUA_INTERFACE: DmpOpcuaInterface(
            id_short=OPCUA_INTERFACE,
            EndpointMetadata=OpcuaInterfaces(id_short="AssetInterfacesDescription").InterfaceTemplateForOPCUA[
                OPCUA_INTERFACE
            ].EndpointMetadata,
            InteractionMetadata=OpcuaInteractionMetadata(
                # The Methods Module.<skill> of the Object Module; Halt has no OutputArguments.
                actions=OpcuaActions(property_name={
                    name: OpcuaAction(
                        title=name, uav_componentOf=OPCUA_MODULE, synchronous="true",
                        input=datapoint_from_schema(COMMAND_SCHEMA, cls=DmpActionInput, schema_url=COMMAND_SCHEMA_URL),
                        output=None if name in INVOKE_ONLY_SKILLS else datapoint_from_schema(
                            COMMAND_RESPONSE_SCHEMA, cls=DmpActionOutput, schema_url=COMMAND_RESPONSE_SCHEMA_URL),
                        forms=OpcuaActionForm(href=f"/?id={OPCUA_MODULE}.{name}"),
                    ) for name in PACKML_SKILLS
                }),
                properties=DmpProperties(property_name={
                    name: datapoint_from_schema(
                        MODULE_STATE_SCHEMA["properties"][name], key=name,
                        title=Title(value=name), observable="true", readOnly="true",
                        forms=DmpForm(href=f"/?id={OPCUA_MODULE}.{name}"),
                    ) for name in ("State", "ProcessQueue")
                }),
            ),
        ),
    }


# ── Mappings: observe the PackML state, invoke the skills ───────────────────

# An answered call: the reply's Uuid and State into the Operation and, also for a failed call, one row into
# Variables/Log/<skill> (outcome, duration and the Operation's variables).
_LOGGED_REPLY_TRANSFORMATION = """function aimc_main(sources, requestSources)
    local reply = sources.Reply or {}
    local log = { Outcome = meta.invocation.outcome, DurationMs = meta.invocation.durationMs,
        Operation = { Uuid = requestSources.Uuid, State = reply.State } }
    if meta.invocation.outcome ~= "Succeeded" then return { Log = log } end
    return { Uuid = reply.Uuid, State = reply.State, Log = log }
end
"""


# A PackML state as the vocabulary's individual (D64): from its PackTags number (planar-controller, a generated module)
# or its name (the AP2030 modules' MQTT "IDLE"); and the unit mode, Production where the device reports none (PackML's
# default mode). Lua put before a mapping's aimc_main.
PACKML_LUA = """local PACKML = { [0] = "Undefined", "Clearing", "Stopped", "Starting", "Idle", "Suspended", "Execute", "Stopping",
    "Aborting", "Aborted", "Holding", "Held", "Unholding", "Suspending", "Unsuspending", "Resetting", "Completing",
    "Complete" }
local LAB = "@LAB@"
local function capitalised(text)
    return string.upper(string.sub(text, 1, 1)) .. string.lower(string.sub(text, 2))
end
local function packml_state(value)
    local number = tonumber(value)
    local name = number and PACKML[number] or nil
    if name == nil and type(value) == "string" and value ~= "" then name = capitalised(value) end
    if name == nil then return nil end
    return LAB .. "PackML" .. name
end
local MODES = { [1] = "Production", [2] = "Maintenance", [3] = "Manual" }
local function unit_mode(value)
    local number = tonumber(value)
    if number then return LAB .. (MODES[number] or "Production") .. "Mode" end
    if type(value) ~= "string" or value == "" then return LAB .. "ProductionMode" end
    return LAB .. capitalised(value) .. "Mode"
end
""".replace("@LAB@", LAB)


# One row into Variables/State/Module and, into the state store, who the module serves: the task whose IRI is at
# the head of the queue (the Session its calls carried, D50), none when it is empty. The occupation queue is written as
# JSON array text: the field is a string, and an empty Lua table would not encode as an array.
_STATE_TRANSFORMATION = PACKML_LUA.replace("{", "{{").replace("}", "}}") + """function aimc_main(sources)
    local queue = {queue} or {{}}
    return {{
        Live = {{
            PackMLState = {state},
            OccupationState = (#queue == 0) and "[]" or json.encode(queue),
        }},
        OccupiedBy = queue[1],
        PackMLState = packml_state({state}),
        UnitMode = unit_mode({mode}),
    }}
end
"""

# The sinks of the module-state mapping: the series, and the state store (Variables/Knowledge/OccupiedBy, PackMLState,
# UnitMode: D64).
_STATE_SINKS = [SinksItem(SinkId="Live", Sink=series_segment_ref("State", "Module")),
                *[SinksItem(SinkId=name, Sink=state_variable_ref(name)) for name in ("OccupiedBy", "PackMLState", "UnitMode")]]


class OperationalMqttMappings(Aimc):
    MappingConfigurations: AimcMappingConfigurations = AimcMappingConfigurations(value=[
        AimcMappingConfiguration(
            id_short="ModuleState", DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId="ModuleState",
                                 Source=affordance_ref(MQTT_INTERFACE, "properties", "ModuleState"))],
            Sinks=_STATE_SINKS,
            Transformation=_STATE_TRANSFORMATION.format(
                queue="sources.ModuleState.ProcessQueue", state="sources.ModuleState.State",
                mode="sources.ModuleState.UnitMode"),
        ),
        # Each skill: the Operation's Uuid into its action's command; Occupy and Release also answer.
        *[AimcMappingConfiguration(
            id_short=name, DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId="Uuid", Source=operation_variable_ref(name, "Uuid"))],
            Sinks=[SinksItem(SinkId=name, Sink=action_member_ref(MQTT_INTERFACE, name, "input"))],
            Transformation=f"function aimc_main(sources) return {{ {name} = {{ Uuid = sources.Uuid }} }} end",
        ) for name in INVOKE_ONLY_SKILLS],
        *[AimcMappingConfiguration(
            id_short=name, DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId="Uuid", Source=operation_variable_ref(name, "Uuid"))],
            Sinks=[SinksItem(SinkId=name, Sink=action_member_ref(MQTT_INTERFACE, name, "input"))],
            Transformation=f"function aimc_main(sources) return {{ {name} = {{ Uuid = sources.Uuid }} }} end",
            ResponseSources=[
                DmpResponseSource(SourceId="Reply", Source=action_member_ref(MQTT_INTERFACE, name, "output")),
            ],
            ResponseTransformation=_LOGGED_REPLY_TRANSFORMATION,
            ResponseSinks=[
                DmpResponseSink(SinkId="Uuid", Sink=operation_variable_ref(name, "Uuid")),
                DmpResponseSink(SinkId="State", Sink=operation_variable_ref(name, "State")),
                DmpResponseSink(SinkId="Log", Sink=series_segment_ref("Log", name)),
            ],
        ) for name in LOGGED_SKILLS],
    ])


class OperationalOpcuaMappings(Aimc):
    MappingConfigurations: AimcMappingConfigurations = AimcMappingConfigurations(value=[
        AimcMappingConfiguration(
            id_short="ModuleState", DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId=name, Source=affordance_ref(OPCUA_INTERFACE, "properties", name),
                                 PollingInterval=OPCUA_STATE_INTERVAL_S)
                     for name in ("State", "ProcessQueue")],
            Sinks=_STATE_SINKS,
            Transformation=_STATE_TRANSFORMATION.format(queue="sources.ProcessQueue", state="sources.State", mode="sources.UnitMode"),
        ),
        # Each skill: the Operation's Uuid into its action's command; Occupy and Release also answer.
        *[AimcMappingConfiguration(
            id_short=name, DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId="Uuid", Source=operation_variable_ref(name, "Uuid"))],
            Sinks=[SinksItem(SinkId=name, Sink=action_member_ref(OPCUA_INTERFACE, name, "input"))],
            Transformation=f"function aimc_main(sources) return {{ {name} = {{ Uuid = sources.Uuid }} }} end",
        ) for name in INVOKE_ONLY_SKILLS],
        *[AimcMappingConfiguration(
            id_short=name, DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId="Uuid", Source=operation_variable_ref(name, "Uuid"))],
            Sinks=[SinksItem(SinkId=name, Sink=action_member_ref(OPCUA_INTERFACE, name, "input"))],
            Transformation=f"function aimc_main(sources) return {{ {name} = {{ Uuid = sources.Uuid }} }} end",
            ResponseSources=[
                DmpResponseSource(SourceId="Reply", Source=action_member_ref(OPCUA_INTERFACE, name, "output")),
            ],
            ResponseTransformation=_LOGGED_REPLY_TRANSFORMATION,
            ResponseSinks=[
                DmpResponseSink(SinkId="Uuid", Sink=operation_variable_ref(name, "Uuid")),
                DmpResponseSink(SinkId="State", Sink=operation_variable_ref(name, "State")),
                DmpResponseSink(SinkId="Log", Sink=series_segment_ref("Log", name)),
            ],
        ) for name in LOGGED_SKILLS],
    ])


# ── The contract per protocol: what an instance passes for the protocol its asset speaks ─────────────────────

def mqtt_contract() -> dict:
    """The modules' contract over MQTT, as the four submodels a module or shuttle instance passes: the interface
    (Halt, Occupy and Release, the module state), the skills, the mappings, and the Variables with the state's series
    and the call logs. New objects on every call."""
    return {
        "asset_interfaces_description": OperationalMqttInterfaces(id_short="AssetInterfacesDescription"),
        "skills": OperationalMqttSkills(id_short="Skills"),
        "asset_interfaces_mapping_configuration": OperationalMqttMappings(id_short="AssetInterfacesMappingConfiguration"),
        "variables": OperationalVariables(),
    }


def opcua_contract() -> dict:
    """The modules' contract over OPC UA (the Methods and variables of the Module Object), as ``mqtt_contract``."""
    return {
        "asset_interfaces_description": OperationalOpcuaInterfaces(id_short="AssetInterfacesDescription"),
        "skills": OperationalOpcuaSkills(id_short="Skills"),
        "asset_interfaces_mapping_configuration": OperationalOpcuaMappings(id_short="AssetInterfacesMappingConfiguration"),
        "variables": OperationalVariables(),
    }
