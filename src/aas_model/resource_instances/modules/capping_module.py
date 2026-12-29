"""The capping module."""

from aas_pydantic import Property
from aas_model.constants import BASE_URL, BROKER, SITE
from aas_model.resource_template.modules import lab_nameplate
from aas_pydantic.submodel_templates.hierarchical_structures import EntryNode, Node
from aas_model.resource_template.operational import (
    OperationalMqttSkills, OperationalMqttInterfaces, OperationalMqttMappings, OperationalVariables,
)
from aas_model.resource_template.resources import CappingModule, at_place, load, locate, reach
from aas_model.constants import SCHEMA_BASE
from aas_model.json_schema_aid import datapoint_from_schema, load_schema
from aas_model.resource_template.calls import packml_call
from aas_model.part_instances import CRIMP_CAP_13, CRIMP_CAP_13_LOT, VIAL_19X65_SIZE
from aas_model.resource_template.references import (
    MQTT_INTERFACE, subject_ref, action_member_ref, affordance_ref, capability_ref, operation_variable_ref, skill_ref,
)
from aas_model.submodel_templates.control_component_instance import (
    SkillOperation, OptionalVariable,
)
from aas_model.submodel_templates.skills import PRIMITIVE, command_skill
from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SourcesItem, SinksItem
from aas_model.submodel_templates import AimcMappingConfiguration, DmpResponseSink, DmpResponseSource
from aas_model.submodel_templates.capability_description import OFFERED_CAPABILITIES, ModuleCapabilityRelations, RealizedBySkill, stated
from aas_model.submodel_templates.aid import DmpActionInput, DmpActionOutput, MqttAction, MqttActionForm
from aas_model.submodel_templates.hierarchical_structures import ResourceHierarchicalStructures


def capping_module() -> CappingModule:
    identity = "CappingModule"
    parent = "AAUFillingLine"
    resource_id = f"{BASE_URL}/aas/{identity}"
    resource = CappingModule(
        id_short=identity,
        id=resource_id,
        nameplate=lab_nameplate("Capping module of the AP2030 filling line"),
        hierarchical_structures=ResourceHierarchicalStructures(
            ArcheType="OneUp",
            EntryNode=EntryNode(
                global_asset_id=resource_id, Node={parent: Node(global_asset_id=f"{BASE_URL}/aas/{parent}")}
            ),
        ),
        asset_interfaces_description=OperationalMqttInterfaces(id_short="AssetInterfacesDescription"),
        skills=OperationalMqttSkills(id_short="Skills"),
        asset_interfaces_mapping_configuration=OperationalMqttMappings(
            id_short="AssetInterfacesMappingConfiguration",
        ),
        variables=OperationalVariables(),
    )
    mqtt = resource.asset_interfaces_description.InterfaceTemplateForMQTT["interface_mqtt"]
    mqtt.title.value = "Capping module"
    mqtt.EndpointMetadata.base.value = f"{BROKER}/{SITE}/Capping/"
    point = at_place(resource, "N2")   # the top edge, in the middle (N2): N3 shares the rejecting module's flyway
    name = "Capping"
    input_url = f"{SCHEMA_BASE}/command.schema.json"
    output_url = f"{SCHEMA_BASE}/commandResponse.schema.json"
    mqtt.InteractionMetadata.actions.property_name[name] = MqttAction(
        title=name,
        synchronous="true",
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
    # What it is set up for, the one format the line runs (vials of 19 x 65 mm, 13 mm caps): what a product's requirements are
    # matched with (plan D76). Another format is a changeover, or another module.
    container.PropertySet = stated({"ContainerType": ("vial", ""), "GraspDiameter": (str(VIAL_19X65_SIZE["BodyDiameter"]), "mm"), "CapDiameter": ("13.0", "mm")})
    # The type's model stays; the instance adds the skill that realizes it and the SkillInvocation, whose command carries the
    # Session: the task the module serves (D50).
    container.CapabilityRelations.CapabilityRealizedBy[f"RealizedBy_{name}"] = RealizedBySkill(
        id_short=f"RealizedBy_{name}", first=capability_ref(OFFERED_CAPABILITIES, name), second=skill_ref(name))
    container.CapabilityRelations.SkillInvocation = packml_call(name, {"Uuid": subject_ref(OFFERED_CAPABILITIES, name, "Task")}, uuid=())
    # The caps it starts with: how many its magazine takes is not measured yet.
    # Two more than an order takes, since some drop or jam: a guess until it is measured.
    load(resource, CRIMP_CAP_13, CRIMP_CAP_13_LOT, 100, "piece")
    return reach(locate(resource), *point)
