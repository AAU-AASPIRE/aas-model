"""The inspection module (a camera)."""

from aas_pydantic import Property
from aas_model.constants import CSSX, LAB, SCHEMA_BASE
from aas_model.constants import BASE_URL, BROKER, SITE
from aas_model.part_instances import VIAL_19X65_SIZE
from aas_model.resource_template.modules import lab_nameplate
from aas_pydantic.submodel_templates.hierarchical_structures import EntryNode, Node
from aas_model.resource_template.operational import (
    OperationalMqttSkills, OperationalMqttInterfaces, OperationalMqttMappings, OperationalVariables,
)
from aas_model.resource_template.resources import InspectionModule, at_place, locate, reach
from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SourcesItem, SinksItem
from aas_model.submodel_templates import AimcMappingConfiguration, DmpResponseSink, DmpResponseSource
from aas_model.resource_template.calls import packml_call
from aas_model.submodel_templates.execution import EndTerms, effect, name_capability_terms
from aas_model.resource_template.references import (
    MQTT_INTERFACE, subject_ref, action_member_ref, affordance_ref, capability_ref, operation_variable_ref, series_segment_ref,
    skill_ref, variable_ref,
)
from aas_model.submodel_templates.control_component_instance import (
    SkillOperation, OptionalVariable,
)
from aas_model.submodel_templates.skills import PRIMITIVE, command_skill
from aas_model.submodel_templates.capability_description import OFFERED_CAPABILITIES, ModuleCapabilityRelations, RealizedBySkill, stated
from aas_model.json_schema_aid import datapoint_from_schema, load_schema
from aas_model.submodel_templates.variables import MeasurementsGroup, VariableProp
from aas_model.submodel_templates.time_series import (
    DmpLinkedSegment, InfluxDb2Target, RecordField, TimeSeriesCollection, TimeSeriesMetadata, TimeSeriesRecord,
    TimeSeriesSegments,
)
from aas_pydantic.submodel_templates.time_series import Name
from aas_model.submodel_templates.aid import DmpActionInput, DmpActionOutput, MqttAction, MqttActionForm, MqttForm
from aas_pydantic.submodel_templates.asset_interfaces_description import Title
from aas_model.submodel_templates.hierarchical_structures import ResourceHierarchicalStructures


def inspection_module() -> InspectionModule:
    identity = "InspectionModule"
    parent = "AAUFillingLine"
    resource_id = f"{BASE_URL}/aas/{identity}"
    resource = InspectionModule(
        id_short=identity,
        id=resource_id,
        nameplate=lab_nameplate("Inspection module of the AP2030 filling line"),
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
    mqtt.title.value = "Inspection module"
    mqtt.EndpointMetadata.base.value = f"{BROKER}/{SITE}/QualityControl/"
    point = at_place(resource, "E2")   # the right edge, row 1 (E2): from E3 it closes the rejecting module's corner with capping
    name = "Inspection"
    interaction = resource.asset_interfaces_description.InterfaceTemplateForMQTT[
        "interface_mqtt"
    ].InteractionMetadata
    input_url = f"{SCHEMA_BASE}/command.schema.json"
    output_url = f"{SCHEMA_BASE}/commandResponse.schema.json"
    interaction.actions.property_name[name] = MqttAction(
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
                # The module's verdict, as its DMP mapping translates it: the IRI of lab:Passed or lab:Failed.
                Property(id_short="Result", value_type="xs:string", supplemental_semantic_ids=[f"{LAB}InspectionResult"],
                         qualifiers=[OptionalVariable()], description="The module's verdict on the unit"),
            ],
        ),
    )
    resource.skills.Skill[name] = skill
    mappings = resource.asset_interfaces_mapping_configuration.MappingConfigurations.value
    mappings.append(AimcMappingConfiguration(
        id_short=name, DefaultPollingInterval="0.0",
        Sources=[SourcesItem(SourceId="Uuid", Source=operation_variable_ref(name, "Uuid"))],
        Sinks=[SinksItem(Sink=action_member_ref(MQTT_INTERFACE, name, "input"), SinkId=name)],
        Transformation=(
            f"function aimc_main(sources) return {{ {name} = {{ Uuid = sources.Uuid }} }} end"
        ),
        ResponseSources=[DmpResponseSource(SourceId="Reply", Source=action_member_ref(MQTT_INTERFACE, name, "output"))],
        # The module answers Ok or another word; the mapping translates it, no more (it knows no product): Ok is Passed,
        # anything else Failed, and nothing while the command runs.
        ResponseTransformation=(
            "function aimc_main(sources) local reply = sources.Reply local result = nil "
            "if reply.State == 'SUCCESS' then "
            f"if reply.Result == 'Ok' then result = '{LAB}Passed' else result = '{LAB}Failed' end end "
            "return { Uuid = reply.Uuid, State = reply.State, Outcome = reply.Outcome, Result = result } end"
        ),
        ResponseSinks=[DmpResponseSink(SinkId=member, Sink=operation_variable_ref(name, member))
                       for member in ("Uuid", "State", "Outcome", "Result")],
    ))
    container = resource.capability_description.CapabilitySet[OFFERED_CAPABILITIES].CapabilityContainer[name]
    # What it is set up for, the one format the line runs (vials of 19 x 65 mm, its camera): what a product's requirements are
    # matched with (plan D76). Another format is a changeover, or another module.
    container.PropertySet = stated({"ContainerType": ("vial", ""), "GraspDiameter": (str(VIAL_19X65_SIZE["BodyDiameter"]), "mm"), "InspectionMethod": ("vision", "")})
    # The type's model stays; the instance adds the skill that realizes it, the End effect that writes the verdict the
    # Operation answers to the unit (D40: an output reaches the state as an End effect's operand; the type's OneOf then
    # tells the outcomes apart by it), and the SkillInvocation, whose command carries the Session: the task served (D50).
    relations = container.CapabilityRelations
    relations.CapabilityRealizedBy[f"RealizedBy_{name}"] = RealizedBySkill(
        id_short=f"RealizedBy_{name}", first=capability_ref(OFFERED_CAPABILITIES, name), second=skill_ref(name))
    relations.EffectSet.End = EndTerms(term={**relations.EffectSet.End.term, "Term_02": effect(
        f"{LAB}InspectionResult", subject_ref(OFFERED_CAPABILITIES, name, "Unit"), "assign",
        operation_variable_ref(name, "Result"), description="The module's verdict")})
    name_capability_terms(relations, container.SubjectSet)                    # the added effect's display names, as when the relations were built
    relations.SkillInvocation = packml_call(name, {"Uuid": subject_ref(OFFERED_CAPABILITIES, name, "Task")}, uuid=())

    for observation in ("Image", "QualityResult"):
        url = f"{SCHEMA_BASE}/{observation[0].lower() + observation[1:]}.schema.json"
        interaction.properties.property_name[observation] = datapoint_from_schema(
            load_schema(url),
            key=observation,
            schema_url=url,
            title=Title(value=observation),
            observable="true",
            readOnly="true",
            forms=MqttForm(href=f"DATA/{observation}", mqv_retain="true", mqv_qos="0"),
        )
    # The latest image, as a Property: images have no place in a time series. Each quality result, one row into
    # Variables/Measurements/QualityResult.
    resource.variables.Measurements = MeasurementsGroup(value={
        "Image": VariableProp(id_short="Image", supplemental_semantic_ids=[f"{CSSX}#Image"]),
        "QualityResult": TimeSeriesCollection(
            Metadata=TimeSeriesMetadata(Name=Name(value={"en": "Quality results"}), Record=TimeSeriesRecord(field={
                "Uuid": RecordField(value_type="xs:string", description="The inspected product's Uuid"),
                "Result": RecordField(value_type="xs:string", supplemental_semantic_ids=[f"{CSSX}#QualityResult"],
                                      description="Ok or NotOk"),
            })),
            Segments=TimeSeriesSegments(LinkedSegment={
                "Live": DmpLinkedSegment(InfluxDb2Target=InfluxDb2Target(Measurement="inspection_quality")),
            }),
        ),
    })
    mappings.extend([
        AimcMappingConfiguration(
            id_short="Image", DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId="Image", Source=affordance_ref(MQTT_INTERFACE, "properties", "Image"))],
            Sinks=[SinksItem(SinkId="Image", Sink=variable_ref("Measurements", "Image"))],
            Transformation="function aimc_main(sources) return { Image = sources.Image.Image } end",
        ),
        AimcMappingConfiguration(
            id_short="QualityResult", DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId="QualityResult",
                                 Source=affordance_ref(MQTT_INTERFACE, "properties", "QualityResult"))],
            Sinks=[SinksItem(SinkId="Live", Sink=series_segment_ref("Measurements", "QualityResult"))],
            Transformation="function aimc_main(sources) local result = sources.QualityResult "
                           "return { Live = { Uuid = result.Uuid, Result = result.Result } } end",
        ),
    ])
    return reach(locate(resource), *point)
