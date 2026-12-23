"""The planar table's controller over OPC UA (planar-controller, ``python -m planar``): the interface its table and
shuttles are reached by, laid out as a generated module's.

The controller offers the table and every xbot as a module of its own, in its namespace
``urn:aau:smartproductionlab:planar`` (index 2 on its server)::

  /Objects/<Module>/Occupation      Occupy(Session), Release(Session) -> Accepted, ErrorID; Occupied, OccupiedBy
  /Objects/<Module>/Module          Reset, Start, Stop, Abort, Clear (Session), ChangeMode (Session, Mode)
                                    -> Accepted, ErrorID; State, UnitMode, ErrorID
  /Objects/<Module>/Skills/<Skill>  Start(Session, <parameters>) -> Accepted, ErrorID; State, ErrorID, Parameters, Results
  /Objects/<Module>/Equipment/Xbot  a shuttle's pose: X, Y (mm), Rz (deg), XbotState

Run with ANSWER_WHEN_DONE=1, a skill's Start answers when the run has ended, as the DMP calls an action
(synchronously): Accepted and the run's ErrorID, 0 when it succeeded.

The Skills keep the stations' operations (``OperationalOpcuaSkills``: Uuid in, State out), which the capabilities' Calls
name; the mappings translate: the Operation's Uuid is the method's Session (the task's IRI, D50), and its State is
SUCCESS where the method answered Accepted with ErrorID 0, else FAILURE. Halt is the module's Stop.
"""

from __future__ import annotations

from aas_pydantic.submodel_templates import asset_interfaces_description as wot
from aas_pydantic.submodel_templates.asset_interfaces_description import (
    Base, ContentType, EndpointMetadata, Title, securityDefinitions, security_t,
)
from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SinksItem, SourcesItem

from aas_model.json_schema_aid import datapoint_from_schema
from aas_model.resource_template.operational import (
    INVOKE_ONLY_SKILLS, LOGGED_SKILLS, MODULE_COMMANDS, PACKML_LUA, CommandedOpcuaSkills, CommandedVariables,
)
from aas_model.resource_template.references import (
    OPCUA_INTERFACE, OPCUA_STATE_INTERVAL_S, action_member_ref, affordance_ref, operation_variable_ref,
    series_segment_ref, state_variable_ref,
)
from aas_model.submodel_templates import (
    Aimc, AimcMappingConfiguration, AimcMappingConfigurations, DmpActionInput, DmpActionOutput, DmpProperties,
    DmpProperty, DmpResponseSink, DmpResponseSource, OpcuaAction, OpcuaActions, ReadOnly, Synchronous, UavComponentOf,
)
from aas_model.submodel_templates.aid import DmpAssetInterfacesDescription, DmpOpcuaInterface, OpcuaForm
from aas_model.submodel_templates.aid.bindings.opcua import OpcuaInteractionMetadata

# Where the DMP (in Docker) reaches the controller: on the lab's PC beside it, its port 4842 (4840 and 4841 are the
# modules').
PLANAR_CONTROLLER = "opc.tcp://host.docker.internal:4842/"
NAMESPACE_INDEX = 2

# The module's command each PackML skill is: Occupy and Release the occupation's, Halt the module's Stop; the commands
# of D64 the module's Clear, Reset, Start and Stop, and its ChangeMode with the mode each one sends (1 Production, 2 Maintenance).
COMMANDS = {"Occupy": "Occupation/Occupy", "Release": "Occupation/Release", "Halt": "Module/Stop",
            "Clear": "Module/Clear", "Reset": "Module/Reset", "Start": "Module/Start", "Stop": "Module/Stop",
            "ToMaintenance": "Module/ChangeMode", "ToProduction": "Module/ChangeMode"}
MODES = {"ToMaintenance": 2, "ToProduction": 1}
MODE = {"type": "integer", "title": "Mode", "description": "The PackML unit mode: 1 Production, 2 Maintenance"}

SESSION = {"type": "string", "title": "Session", "description": "The occupation's session: the task's IRI (D50)"}
ANSWER = {"type": "object", "properties": {
    "Accepted": {"type": "boolean", "title": "Accepted"},
    "ErrorID": {"type": "integer", "title": "ErrorID", "minimum": 0, "maximum": 65535}}}


def browse_path(module: str, node: str) -> str:
    """The RelativePath of a node of ``module`` (``Occupation/Occupy``) on the controller's server."""
    return "/0:Objects" + "".join(f"/{NAMESPACE_INDEX}:{p}" for p in [module, *node.split("/")])


def method(module: str, node: str, title: str, arguments: dict | None = None) -> OpcuaAction:
    """A Method of the module, called with the Session and ``arguments`` (name -> JSON Schema), in that order; it answers
    Accepted and ErrorID. Synchronous: it answers when the command (a skill's run) has ended."""
    href = browse_path(module, node)
    action = OpcuaAction(uav_componentOf=UavComponentOf(value=href.rpartition("/")[0]))
    action.title = wot.Title(value=title)
    action.synchronous = Synchronous(value="true")
    action.input = datapoint_from_schema({"type": "object", "properties": {"Session": SESSION, **(arguments or {})}},
                                         cls=DmpActionInput)
    action.output = datapoint_from_schema(ANSWER, cls=DmpActionOutput)
    action.forms.href.value = href
    action.forms.uav_browsePath = wot.UavBrowsePath(value=href)
    return action


def variable(module: str, node: str, key: str, title: str, json_type: str, unit: str | None = None) -> DmpProperty:
    """A variable of the module the controller publishes: read and observed, never written."""
    href = browse_path(module, node)
    p = DmpProperty(forms=OpcuaForm())
    p.key = wot.Key(value=key)
    p.title = wot.Title(value=title)
    p.type = wot.Type(value=json_type)
    p.observable = wot.Observable(value="true")
    p.readOnly = ReadOnly(value="true")
    if unit:
        p.unit = wot.Unit(value=unit)
    p.forms.href.value = href
    p.forms.uav_browsePath = wot.UavBrowsePath(value=href)
    return p


def interface(module: str, title: str, actions: dict, properties: dict) -> DmpAssetInterfacesDescription:
    """The AID: one OPC UA interface to the controller."""
    aid = DmpAssetInterfacesDescription(id_short="AssetInterfacesDescription")
    aid.InterfaceTemplateForOPCUA = {OPCUA_INTERFACE: DmpOpcuaInterface(
        id_short=OPCUA_INTERFACE,
        title=Title(value=title),
        EndpointMetadata=EndpointMetadata(
            base=Base(value=PLANAR_CONTROLLER),
            contentType=ContentType(value="application/octet-stream"),       # OPC 10101: UA serialization
            security=security_t(), securityDefinitions=securityDefinitions(),
        ),
        InteractionMetadata=OpcuaInteractionMetadata(
            actions=OpcuaActions(property_name=actions), properties=DmpProperties(property_name=properties)),
    )}
    return aid


# The answer of a method as the Operation's: the caller's Uuid, State SUCCESS where it was accepted and ended without an
# error; the call logged (Variables/Log/<skill>) also where it failed.
REPLY = """function aimc_main(sources, requestSources)
    local reply = sources.Reply or {}
    local ok = reply.Accepted == true and (tonumber(reply.ErrorID) or 0) == 0
    local state = ok and "SUCCESS" or "FAILURE"
    local log = { Outcome = meta.invocation.outcome, DurationMs = meta.invocation.durationMs,
        Operation = { Uuid = requestSources.Uuid, State = state } }
    if meta.invocation.outcome ~= "Succeeded" then return { Log = log } end
    return { Uuid = requestSources.Uuid, State = state, Log = log }
end
"""

# One row into Variables/State/Station (the state by its name, as the stations report it) and, into the state store, who
# the module serves: its occupant's session, the task's IRI (D50); cleared (null) when it is free.
STATE = PACKML_LUA + """local NAMES = { [0] = "UNDEFINED", "CLEARING", "STOPPED", "STARTING", "IDLE", "SUSPENDED", "EXECUTE", "STOPPING",
    "ABORTING", "ABORTED", "HOLDING", "HELD", "UNHOLDING", "SUSPENDING", "UNSUSPENDING", "RESETTING", "COMPLETING",
    "COMPLETE" }

function aimc_main(sources)
    local by = sources.OccupiedBy
    local free = by == nil or by == ""
    local state = tonumber(sources.State)
    return {
        Live = { PackMLState = state and NAMES[state] or tostring(sources.State),
                 OccupationState = free and "[]" or json.encode({ by }) },
        OccupiedBy = free and json.null or by,
        PackMLState = packml_state(sources.State),
        UnitMode = unit_mode(sources.UnitMode),
    }
end
"""


def mappings(extra: list[AimcMappingConfiguration] = ()) -> Aimc:
    """The module's state, and Halt, Occupy and Release, onto the controller; ``extra`` beside them."""
    return Aimc(id_short="AssetInterfacesMappingConfiguration", MappingConfigurations=AimcMappingConfigurations(value=[
        AimcMappingConfiguration(
            id_short="StationState", DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId=name, Source=affordance_ref(OPCUA_INTERFACE, "properties", name),
                                 PollingInterval=OPCUA_STATE_INTERVAL_S)
                     for name in ("State", "OccupiedBy", "UnitMode")],
            Sinks=[SinksItem(SinkId="Live", Sink=series_segment_ref("State", "Station")),
                   *[SinksItem(SinkId=name, Sink=state_variable_ref(name))
                     for name in ("OccupiedBy", "PackMLState", "UnitMode")]],
            Transformation=STATE,
        ),
        *[AimcMappingConfiguration(
            id_short=name, DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId="Uuid", Source=operation_variable_ref(name, "Uuid"))],
            Sinks=[SinksItem(SinkId=name, Sink=action_member_ref(OPCUA_INTERFACE, name, "input"))],
            Transformation=f"function aimc_main(sources) return {{ {name} = {{ Session = sources.Uuid }} }} end",
        ) for name in INVOKE_ONLY_SKILLS],
        *[AimcMappingConfiguration(
            id_short=name, DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId="Uuid", Source=operation_variable_ref(name, "Uuid"))],
            Sinks=[SinksItem(SinkId=name, Sink=action_member_ref(OPCUA_INTERFACE, name, "input"))],
            Transformation=f"function aimc_main(sources) return {{ {name} = {{ Session = sources.Uuid"
                           f"{f', Mode = {MODES[name]}' if name in MODES else ''} }} }} end",
            ResponseSources=[DmpResponseSource(SourceId="Reply",
                                               Source=action_member_ref(OPCUA_INTERFACE, name, "output"))],
            ResponseTransformation=REPLY,
            ResponseSinks=[DmpResponseSink(SinkId="Uuid", Sink=operation_variable_ref(name, "Uuid")),
                           DmpResponseSink(SinkId="State", Sink=operation_variable_ref(name, "State")),
                           DmpResponseSink(SinkId="Log", Sink=series_segment_ref("Log", name))],
        ) for name in (*LOGGED_SKILLS, *MODULE_COMMANDS)],
        *extra,
    ]))


def planar_contract(module: str, title: str, actions: dict | None = None, properties: dict | None = None,
                    extra: list[AimcMappingConfiguration] = ()) -> dict:
    """The four submodels of a module of the controller (``PlanarTable``, ``PlanarShuttle<N>``), as ``opcua_contract``:
    its PackML commands and state, and ``actions``, ``properties`` and their ``extra`` mappings beside them."""
    return {
        "asset_interfaces_description": interface(module, title, {
            **{name: method(module, node, f"{name} ({node})", {"Mode": MODE} if name in MODES else None)
               for name, node in COMMANDS.items()},
            **(actions or {}),
        }, {
            "State": variable(module, "Module/State", "State", "PackML state: 2 Stopped, 4 Idle, 6 Execute, ...",
                              "integer"),
            "UnitMode": variable(module, "Module/UnitMode", "UnitMode", "PackML unit mode: 1 Production, 2 Maintenance, "
                                 "3 Manual", "integer"),
            "OccupiedBy": variable(module, "Occupation/OccupiedBy", "OccupiedBy",
                                   "The session of the occupant (its task's IRI, D50), empty when free", "string"),
            **(properties or {}),
        }),
        "skills": CommandedOpcuaSkills(id_short="Skills"),
        "asset_interfaces_mapping_configuration": mappings(list(extra)),
        "variables": CommandedVariables(),
    }
