"""What the stations that take a unit off its shuttle share (unloading, rejecting): a skill commanded over MQTT, whose command
names the task the station serves."""

from aas_pydantic import Property
from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SinksItem, SourcesItem

from aas_model.constants import SCHEMA_BASE
from aas_model.json_schema_aid import datapoint_from_schema, load_schema
from aas_model.resource_template.calls import packml_call
from aas_model.resource_template.references import (
    MQTT_INTERFACE, action_member_ref, affordance_ref, capability_ref, operation_variable_ref, skill_ref, subject_ref,
)
from aas_model.submodel_templates import AimcMappingConfiguration, DmpResponseSink, DmpResponseSource
from aas_model.submodel_templates.aid import DmpActionInput, DmpActionOutput, MqttAction, MqttActionForm
from aas_model.submodel_templates.capability_description import OFFERED_CAPABILITIES, ModuleCapabilityRelations, RealizedBySkill
from aas_model.submodel_templates.control_component_instance import OptionalVariable, SkillOperation
from aas_model.submodel_templates.skills import PRIMITIVE, command_skill


def takes_off(resource, name: str) -> None:
    """The skill ``name``, its command and mapping, and the offered capability of that name realized by it."""
    actions = resource.asset_interfaces_description.InterfaceTemplateForMQTT["interface_mqtt"].InteractionMetadata.actions
    input_url = f"{SCHEMA_BASE}/command.schema.json"
    output_url = f"{SCHEMA_BASE}/commandResponse.schema.json"
    actions.property_name[name] = MqttAction(
        title=name,
        synchronous="true",
        input=datapoint_from_schema(load_schema(input_url), cls=DmpActionInput, schema_url=input_url),
        output=datapoint_from_schema(load_schema(output_url), cls=DmpActionOutput, schema_url=output_url),
        forms=MqttActionForm(href=f"CMD/{name}", mqv_qos="2", mqv_responseTopic=f"DATA/{name}"),
    )
    operation = SkillOperation(
        in_output_variable=[Property(id_short="Uuid", description="The UUID of the command")],
        output_variable=[
            Property(id_short="State", description="The state of the command being executed"),
            Property(id_short="Outcome", value="0", value_type="xs:integer", qualifiers=[OptionalVariable()]),
        ],
    )
    resource.skills.Skill[name] = command_skill(name, PRIMITIVE, affordance_ref(MQTT_INTERFACE, "actions", name), operation)
    resource.asset_interfaces_mapping_configuration.MappingConfigurations.value.append(AimcMappingConfiguration(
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
    ))
    container = resource.capability_description.CapabilitySet[OFFERED_CAPABILITIES].CapabilityContainer[name]
    if container.CapabilityRelations is None:
        container.CapabilityRelations = ModuleCapabilityRelations()
    container.CapabilityRelations.CapabilityRealizedBy[f"RealizedBy_{name}"] = RealizedBySkill(
        id_short=f"RealizedBy_{name}", first=capability_ref(OFFERED_CAPABILITIES, name), second=skill_ref(name))
    # The command carries the Session: the task the station serves, whose unit it takes out of the line (D50).
    container.CapabilityRelations.SkillInvocation = packml_call(
        name, {"Uuid": subject_ref(OFFERED_CAPABILITIES, name, "Task")}, uuid=())
