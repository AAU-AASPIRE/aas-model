"""The loading module."""

from aas_pydantic import Property
from aas_model.constants import BASE_URL, BROKER, SITE
from aas_model.resource_template.modules import lab_nameplate
from aas_model.resource_template.operational import (
    OperationalMqttSkills, OperationalMqttInterfaces, OperationalMqttMappings, OperationalVariables,
)
from aas_model.part_instances import VIAL_2R, VIAL_2R_LOT
from aas_model.resource_template.resources import LoadingModule, in_corner, load, locate, reach
from aas_model.constants import SCHEMA_BASE
from aas_model.json_schema_aid import datapoint_from_schema, load_schema
from aas_model.resource_template.references import (
    MQTT_INTERFACE, action_member_ref, affordance_ref, capability_ref, operation_variable_ref, skill_ref, subject_ref,
)
from aas_model.resource_template.calls import packml_call
from aas_model.submodel_templates.control_component_instance import (
    OptionalVariable, SkillOperation,
)
from aas_model.submodel_templates.skills import PRIMITIVE, command_skill
from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SourcesItem, SinksItem
from aas_model.submodel_templates import AimcMappingConfiguration, DmpResponseSink, DmpResponseSource
from aas_model.submodel_templates.capability_description import OFFERED_CAPABILITIES, ModuleCapabilityRelations, RealizedBySkill
from aas_model.submodel_templates.aid import DmpActionInput, DmpActionOutput, MqttAction, MqttActionForm
from aas_model.resource_instances.modules.robots import KUKA1
from aas_model.submodel_templates.hierarchical_structures import part_with_parts


def loading_module() -> LoadingModule:
    identity = "LoadingModule"
    parent = "AAUFillingLine"
    resource_id = f"{BASE_URL}/aas/{identity}"
    resource = LoadingModule(
        id_short=identity,
        id=resource_id,
        nameplate=lab_nameplate("Loading module of the AP2030 filling line"),
        # A part of the line, built around its robot (KUKA1, a component of it: modules/robots.py).
        hierarchical_structures=part_with_parts(
            resource_id, {parent: f"{BASE_URL}/aas/{parent}"}, {"KUKA1": KUKA1}),
        asset_interfaces_description=OperationalMqttInterfaces(id_short="AssetInterfacesDescription"),
        skills=OperationalMqttSkills(id_short="Skills"),
        asset_interfaces_mapping_configuration=OperationalMqttMappings(
            id_short="AssetInterfacesMappingConfiguration",
        ),
        variables=OperationalVariables(),
    )
    mqtt = resource.asset_interfaces_description.InterfaceTemplateForMQTT["interface_mqtt"]
    mqtt.title.value = "Loading module"
    mqtt.EndpointMetadata.base.value = f"{BROKER}/{SITE}/Loading/"
    # In the table's corner, where its robot (KUKA1) reaches the corner flyway beside it (centre 120, 120), on which the
    # shuttle stands for it. The robot's own base is KUKA1's (modules/robots.py).
    in_corner(resource, "left")
    name = "Loading"
    input_url = f"{SCHEMA_BASE}/command.schema.json"
    output_url = f"{SCHEMA_BASE}/commandResponse.schema.json"
    resource.asset_interfaces_description.InterfaceTemplateForMQTT[
        "interface_mqtt"
    ].InteractionMetadata.actions.property_name[name] = MqttAction(
        title=name,
        synchronous="false",
        input=datapoint_from_schema(load_schema(input_url), cls=DmpActionInput, schema_url=input_url),
        output=datapoint_from_schema(load_schema(output_url), cls=DmpActionOutput, schema_url=output_url),
        forms=MqttActionForm(href=f"CMD/{name}", mqv_qos="2", mqv_responseTopic=f"DATA/{name}"),
    )
    skill = command_skill(name, PRIMITIVE, affordance_ref(MQTT_INTERFACE, "actions", name), SkillOperation(
            in_output_variable=[Property(id_short="Uuid", description="The UUID of the command")],
            output_variable=[
                Property(id_short="State", description="The state of the command being executed"),
                Property(id_short="Outcome", value="0", value_type="xs:integer", qualifiers=[OptionalVariable()]),
            ],
        ),
    )
    resource.skills.Skill[name] = skill
    resource.asset_interfaces_mapping_configuration.MappingConfigurations.value.append(
        AimcMappingConfiguration(
            id_short=name, DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId="Uuid", Source=operation_variable_ref(name, "Uuid"))],
            Sinks=[SinksItem(Sink=action_member_ref(MQTT_INTERFACE, name, "input"), SinkId=name)],
            Transformation=(
                f"function aimc_main(sources) return {{ {name} = {{ Uuid = sources.Uuid }} }} end"
            ),
            ResponseSources=[
                DmpResponseSource(SourceId="Reply", Source=action_member_ref(MQTT_INTERFACE, name, "output")),
            ],
            ResponseTransformation=(
                "function aimc_main(sources) local reply = sources.Reply "
                "return { Uuid = reply.Uuid, State = reply.State, Outcome = reply.Outcome } end"
            ),
            ResponseSinks=[DmpResponseSink(SinkId=member, Sink=operation_variable_ref(name, member))
                           for member in ("Uuid", "State", "Outcome")],
        ),
    )
    container = resource.capability_description.CapabilitySet[OFFERED_CAPABILITIES].CapabilityContainer[name]
    container.CapabilityRelations.CapabilityRealizedBy[f"RealizedBy_{name}"] = RealizedBySkill(
        id_short=f"RealizedBy_{name}", first=capability_ref(OFFERED_CAPABILITIES, name), second=skill_ref(name))
    # The command carries the Session: the task the module serves, whose unit it loads (D50).
    container.CapabilityRelations.SkillInvocation = packml_call(name, {"Uuid": subject_ref(OFFERED_CAPABILITIES, name, "Task")}, uuid=())
    # The empty vials it starts with, in the nest mounted at it (InputNest). The number is a placeholder, as the others': the printed
    # nests' places are its Capacity once one is on the line.
    # Two more than an order takes: a vial the robot drops, or that is still in the nest when its loading fails, is made anew.
    load(resource, VIAL_2R, VIAL_2R_LOT, 100, "piece", reserve=2)
    return reach(locate(resource), 120.0, 90.0)
