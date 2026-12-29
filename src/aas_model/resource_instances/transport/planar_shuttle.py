"""Six planar movers sharing the PlanarShuttle type: each the planar controller's PlanarShuttle<N> over OPC UA
(``resource_template.planar_controller``): MoveToPosition, and the pose it measures as the shuttle's position."""

from aas_pydantic import Property
from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SinksItem, SourcesItem
from aas_model.submodel_templates.capability_description import AUXILIARY_CAPABILITIES, RealizedBySkill
from aas_pydantic.submodel_templates.hierarchical_structures import EntryNode, Node
from aas_pydantic.submodel_templates.nameplate import ManufacturerName, ModelNameOfProduct
from aas_model.resource_template import ResourceNameplate
from aas_pydantic.submodel_templates.time_series import Name

from aas_model.constants import BASE_URL, LAB
from aas_model.resource_template.planar_controller import method, planar_contract, variable
from aas_model.resource_template.references import (
    OPCUA_INTERFACE, OPCUA_STATE_INTERVAL_S, action_member_ref, affordance_ref, capability_ref, coordinate_ref,
    operation_variable_ref, series_segment_ref, skill_ref, state_variable_ref,
)
from aas_model.submodel_templates.hierarchical_structures import ResourceHierarchicalStructures
from aas_model.resource_template.resources import PlanarShuttle
from aas_model.submodel_templates import AimcMappingConfiguration, DmpResponseSink, DmpResponseSource
from aas_model.submodel_templates.control_component_instance import (
    OptionalVariable, ParameterVariable, SkillOperation,
)
from aas_model.submodel_templates.parameters import Footprint
from aas_model.submodel_templates.skills import PRIMITIVE, command_skill
from aas_model.submodel_templates.time_series import (
    DmpLinkedSegment, InfluxDb2Target, RecordField, TimeSeriesCollection, TimeSeriesMetadata, TimeSeriesRecord,
    TimeSeriesSegments,
)
from aas_model.submodel_templates.coordinates import CoordinateRelativeTo, CoordinateY, CoordinateYaw, CoordinateZ


def planar_shuttle_1() -> PlanarShuttle:
    return _planar_shuttle(1, x=480.0)


def planar_shuttle_2() -> PlanarShuttle:
    return _planar_shuttle(2, x=240.0)


def planar_shuttle_3() -> PlanarShuttle:
    return _planar_shuttle(3, x=480.0)


def planar_shuttle_4() -> PlanarShuttle:
    return _planar_shuttle(4, x=240.0)


def planar_shuttle_5() -> PlanarShuttle:
    return _planar_shuttle(5, x=480.0)


def planar_shuttle_6() -> PlanarShuttle:
    return _planar_shuttle(6, x=240.0)


def _planar_shuttle(number: int, x: float) -> PlanarShuttle:
    """Shuttle *number*, the table's Xbot<number>, starting at *x*."""
    identity = f"PlanarShuttle{number}"
    parent = "PlanarTable"
    resource_id = f"{BASE_URL}/aas/{identity}"
    # The legacy shuttles shared one serial; their individual serials are unknown.
    resource = PlanarShuttle(
        id_short=identity,
        id=resource_id,
        **_controller(number),
        nameplate=ResourceNameplate(
            UniqueProductIdentifier=resource_id,
            ManufacturerName=ManufacturerName(value={"en": "Planar Motors"}),
            ModelNameOfProduct=ModelNameOfProduct(value={"en": "Planar Motors Shuttle"}),
            CodeOfProduct="Planar Motors Shuttle",
            CountryOfOrigin="DK",
        ),
        hierarchical_structures=ResourceHierarchicalStructures(
            ArcheType="OneUp",
            EntryNode=EntryNode(
                global_asset_id=resource_id, Node={parent: Node(global_asset_id=f"{BASE_URL}/aas/{parent}")}
            ),
        ),
    )
    resource.parameters.parameter["Location"].x.parameter.value = x
    resource.parameters.parameter["Footprint"] = Footprint.of(120.0, 120.0)
    # The face a container stands on: the nest's top, 30 mm above the mover on the lab's shuttles.
    # It is about 30 mm off the mover's centre (to be measured), along the mover's Y, and turned with it: the mount's X
    # points outwards, towards the module (D81).
    mount = resource.variables.Measurements.value["Coordinates"].coordinate["Mount"]
    mount.Y, mount.Z, mount.Yaw = CoordinateY(value="30.0"), CoordinateZ(value="30.0"), CoordinateYaw(value="90.0")

    # MoveToPosition: the skill's Start(Session, X, Y, Rz), answering when the xbot has arrived.
    name = "MoveToPosition"
    resource.skills.Skill[name] = command_skill(
        name, PRIMITIVE, affordance_ref(OPCUA_INTERFACE, "actions", name), SkillOperation(
            # ProductID is not sent to the device; the reply echoes the caller's value (traceability only: where a
            # unit is follows from custody, so it is not a subject of the move).
            in_output_variable=[
                Property(id_short="Uuid", description="The UUID of the command"),
                Property(id_short="ProductID", description="The product the shuttle carries, echoed for tracing"),
            ],
            # X, Y, Theta (mm, degrees): the pose the mount is brought to, in the table's frame. A planned move is built from the
            # target place by MoveToPosition's SkillInvocation (the place's projected pose, the served unit's uuid); a
            # manual move sends a pose and changes no symbolic state.
            input_variable=[
                *(ParameterVariable(id_short=axis, value_type="xs:double", value="0.0",
                                    supplemental_semantic_ids=[f"{LAB}{meaning}"])
                  for axis, meaning in (("X", "TargetX"), ("Y", "TargetY"), ("Theta", "TargetRz"))),
            ],
            output_variable=[
                Property(id_short="State", description="The state of the command being executed"),
                Property(id_short="Outcome", value_type="xs:integer", value="0", qualifiers=[OptionalVariable()]),
            ],
        ),
    )
    # Land and Levitate (D81): where it stands; levitated to one height, HEIGHT. Dismiss (D94): it is not needed there any more.
    for skill in ("Land", "Levitate", "Dismiss"):
        resource.skills.Skill[skill] = command_skill(skill, PRIMITIVE, affordance_ref(OPCUA_INTERFACE, "actions", skill), SkillOperation(
            in_output_variable=[Property(id_short="Uuid", description="The UUID of the command")],
            output_variable=[Property(id_short="State", description="The state of the command being executed")]))
    # MoveToPosition is one skill, to a module's point or to the line's service point.
    for capability, skill in ((name, name), ("MoveToServicePoint", name), ("Landing", "Land"), ("Levitating", "Levitate"),
                              ("Dismissing", "Dismiss")):
        container = resource.capability_description.CapabilitySet[AUXILIARY_CAPABILITIES].CapabilityContainer[capability]
        container.CapabilityRelations.CapabilityRealizedBy[f"RealizedBy_{skill}"] = RealizedBySkill(
            id_short=f"RealizedBy_{skill}", first=capability_ref(AUXILIARY_CAPABILITIES, capability), second=skill_ref(skill))

    # The mover is on the table: relative to its base; its pose, one row per change, into Variables/Measurements/Location.
    resource.variables.Measurements.value["Coordinates"].coordinate["Mover"].RelativeTo = CoordinateRelativeTo(
        value=coordinate_ref("TableBase", f"{BASE_URL}/aas/{parent}"))
    resource.variables.Measurements.value["Location"] = TimeSeriesCollection(
        Metadata=TimeSeriesMetadata(Name=Name(value={"en": "Shuttle position"}), Record=TimeSeriesRecord(field={
            axis: RecordField(value_type="xs:double") for axis in ("x", "y", "yaw")
        })),
        Segments=TimeSeriesSegments(LinkedSegment={
            "Live": DmpLinkedSegment(InfluxDb2Target=InfluxDb2Target(Measurement="transport_position")),
        }),
    )
    return resource


HEIGHT = 1.0
"""How high a shuttle levitates, in mm: the controller's own hover height, until a module needs another (D81)."""


def _plain_mapping(skill: str) -> AimcMappingConfiguration:
    """Land, Levitate or Dismiss onto the controller, answered when the xbot is down or up, or may be moved again."""
    height = f", Z = {HEIGHT}" if skill == "Levitate" else ""
    return AimcMappingConfiguration(
        id_short=skill, DefaultPollingInterval="0.0",
        Sources=[SourcesItem(SourceId="Uuid", Source=operation_variable_ref(skill, "Uuid"))],
        Sinks=[SinksItem(SinkId=skill, Sink=action_member_ref(OPCUA_INTERFACE, skill, "input"))],
        Transformation=f"function aimc_main(sources) return {{ {skill} = {{ Session = sources.Uuid{height} }} }} end",
        ResponseSources=[DmpResponseSource(SourceId="Reply", Source=action_member_ref(OPCUA_INTERFACE, skill, "output"))],
        ResponseTransformation=(
            "function aimc_main(sources, requestSources) local reply = sources.Reply or {} "
            "local ok = reply.Accepted == true and (tonumber(reply.ErrorID) or 0) == 0 "
            "return { Uuid = requestSources.Uuid, State = ok and \"SUCCESS\" or \"FAILURE\" } end"),
        ResponseSinks=[DmpResponseSink(SinkId=member, Sink=operation_variable_ref(skill, member)) for member in ("Uuid", "State")])


def _controller(number: int) -> dict:
    """The shuttle as the planar controller's PlanarShuttle<number>: its PackML commands and state, MoveToPosition, and
    the pose of its xbot (Equipment/Xbot), into the series and, as its position, the state store."""
    module, name = f"PlanarShuttle{number}", "MoveToPosition"
    pose = {axis: {"type": "number", "title": axis, "description": f"Where to go: {axis} ({unit})"}
            for axis, unit in (("X", "mm"), ("Y", "mm"), ("Rz", "deg"))}
    return planar_contract(
        module, "Planar Motors Shuttle",
        actions={name: method(module, f"Skills/{name}/Start", "Start MoveToPosition", pose),
                 "Land": method(module, "Skills/Land/Start", "Start Land"),
                 "Levitate": method(module, "Skills/Levitate/Start", "Start Levitate", {
                     "Z": {"type": "number", "title": "Z", "description": "How high: Z (mm)"}}),
                 "Dismiss": method(module, "Equipment/Xbot/Dismiss", "Dismiss")},
        properties={f"Xbot_{axis}": variable(module, f"Equipment/Xbot/{axis}", f"Xbot_{axis}", f"The xbot's {axis}",
                                             "number", unit) for axis, unit in (("X", "mm"), ("Y", "mm"), ("Rz", "deg"))}
                   | {"XbotState": variable(module, "Equipment/Xbot/XbotState", "XbotState", "The xbot's state", "string"),
                      "KeepsPlace": variable(module, "Equipment/Xbot/KeepsPlace", "KeepsPlace", "It stays where it was sent", "boolean")},
        extra=[
            *(_plain_mapping(skill) for skill in ("Land", "Levitate", "Dismiss")),
            # Whether it is set down, as the PMC reads it (D81).
            AimcMappingConfiguration(
                id_short="Landed", DefaultPollingInterval="0.0",
                Sources=[SourcesItem(SourceId="XbotState", Source=affordance_ref(OPCUA_INTERFACE, "properties", "XbotState"),
                                     PollingInterval=OPCUA_STATE_INTERVAL_S)],
                Sinks=[SinksItem(SinkId="Landed", Sink=state_variable_ref("Landed"))],
                Transformation="function aimc_main(sources) return { Landed = sources.XbotState == \"XBOT_LANDED\" } end",
            ),
            # Whether it stays where it was sent (D94).
            AimcMappingConfiguration(
                id_short="KeepsPlace", DefaultPollingInterval="0.0",
                Sources=[SourcesItem(SourceId="KeepsPlace", Source=affordance_ref(OPCUA_INTERFACE, "properties", "KeepsPlace"),
                                     PollingInterval=OPCUA_STATE_INTERVAL_S)],
                Sinks=[SinksItem(SinkId="KeepsPlace", Sink=state_variable_ref("KeepsPlace"))],
                Transformation="function aimc_main(sources) return { KeepsPlace = sources.KeepsPlace == true } end",
            ),
            AimcMappingConfiguration(
                id_short=name, DefaultPollingInterval="0.0",
                Sources=[SourcesItem(SourceId=member, Source=operation_variable_ref(name, member))
                         for member in ("Uuid", "ProductID", "X", "Y", "Theta")]
                        + [SourcesItem(SourceId="Mount", Source=coordinate_ref("Mount"))],
                Sinks=[SinksItem(SinkId=name, Sink=action_member_ref(OPCUA_INTERFACE, name, "input"))],
                # The device moves its centre: the pose asked for the mount, less where the mount is on it.
                Transformation="""function aimc_main(sources)
    local mount, turned = sources.Mount or {}, tonumber(sources.Theta) or 0
    local x, y, r = tonumber(mount.X) or 0, tonumber(mount.Y) or 0, math.rad(turned - (tonumber(mount.Yaw) or 0))
    return { MoveToPosition = { Session = sources.Uuid,
        X = sources.X - x * math.cos(r) + y * math.sin(r), Y = sources.Y - x * math.sin(r) - y * math.cos(r),
        Rz = turned - (tonumber(mount.Yaw) or 0) } }
end
""",
                ResponseSources=[
                    DmpResponseSource(SourceId="Reply", Source=action_member_ref(OPCUA_INTERFACE, name, "output")),
                ],
                # Answered when the xbot has arrived (the controller's ANSWER_WHEN_DONE): SUCCESS where it was accepted
                # and ended without an error, its ErrorID the Outcome.
                ResponseTransformation=(
                    "function aimc_main(sources, requestSources) local reply = sources.Reply or {} "
                    "local error = tonumber(reply.ErrorID) or 0 "
                    "local ok = reply.Accepted == true and error == 0 "
                    "return { Uuid = requestSources.Uuid, State = ok and \"SUCCESS\" or \"FAILURE\", Outcome = error, "
                    "ProductID = requestSources.ProductID } end"
                ),
                ResponseSinks=[DmpResponseSink(SinkId=member, Sink=operation_variable_ref(name, member))
                               for member in ("Uuid", "State", "Outcome", "ProductID")],
            ),
            # The pose: the mover's in the series row, and its mount's into the state store (Variables/Knowledge/X, Y, Yaw;
            # the table's frame is the line's), where the shuttle's Location is derived from it.
            AimcMappingConfiguration(
                id_short="Location", DefaultPollingInterval="0.0",
                Sources=[SourcesItem(SourceId=axis, Source=affordance_ref(OPCUA_INTERFACE, "properties", f"Xbot_{axis}"),
                                     PollingInterval=OPCUA_STATE_INTERVAL_S)
                         for axis in ("X", "Y", "Rz")]
                        + [SourcesItem(SourceId="Mount", Source=coordinate_ref("Mount"))],
                Sinks=[SinksItem(SinkId="Live", Sink=series_segment_ref("Measurements", "Location")),
                       SinksItem(SinkId="X", Sink=state_variable_ref("X")),
                       SinksItem(SinkId="Y", Sink=state_variable_ref("Y")),
                       SinksItem(SinkId="Yaw", Sink=state_variable_ref("Yaw"))],
                Transformation="""function aimc_main(sources)
    local mount, turned = sources.Mount or {}, sources.Rz or 0.0
    local x, y, r = tonumber(mount.X) or 0, tonumber(mount.Y) or 0, math.rad(turned)
    return { Live = { x = sources.X, y = sources.Y, yaw = turned },
        X = sources.X + x * math.cos(r) - y * math.sin(r), Y = sources.Y + x * math.sin(r) + y * math.cos(r),
        Yaw = 180 - (180 - turned - (tonumber(mount.Yaw) or 0)) % 360 }
end
""",
            ),
        ])
