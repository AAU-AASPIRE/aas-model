"""Planar table instance: the planar controller's PlanarTable over OPC UA (``resource_template.planar_controller``)."""

from aas_model.constants import BASE_URL
from aas_pydantic.submodel_templates.hierarchical_structures import EntryNode, Node
from aas_pydantic.submodel_templates.nameplate import ManufacturerName, ManufacturerProductDesignation
from aas_model.resource_template import ResourceNameplate
from aas_model.resource_template.planar_controller import interface, method
from aas_model.resource_template.resources import PlanarTable
from aas_model.resource_template.references import (
    OPCUA_INTERFACE, action_member_ref, affordance_ref, operation_variable_ref,
)
from aas_model.submodel_templates.control_component_instance import (
    SkillOperation,
)
from aas_model.submodel_templates.skills import MODULE_CONTROL, command_skill
from aas_model.submodel_templates.aimc import DmpMappingConfiguration
from aas_pydantic import Property
from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import (
    Sink as SinkReference, SourcesItem, SinksItem,
)
from aas_model.submodel_templates.hierarchical_structures import ResourceHierarchicalStructures


def planar_table() -> PlanarTable:
    identity = "planarTableAAS"
    serial = "PM-S1-2024-001"
    resource_id = f"{BASE_URL}/aas/{identity}"
    children = (
        "planarTableShuttle1AAS", "planarTableShuttle2AAS", "planarTableShuttle3AAS",
    )
    table = PlanarTable(
        id_short=identity,
        id=resource_id,
        specific_asset_ids={"serialNumber": serial},
        nameplate=ResourceNameplate(
            URIOfTheProduct=resource_id,
            ManufacturerName=ManufacturerName(value={"en": "Planar Motors"}),
            ManufacturerProductDesignation=ManufacturerProductDesignation(value={"en": "Planar Motors Table"}),
            ManufacturerProductType="Planar Motors Table",
            OrderCodeOfManufacturer=serial,
            SerialNumber=serial,
            YearOfConstruction="2024",
            CountryOfOrigin="DK",
        ),
        hierarchical_structures=ResourceHierarchicalStructures(
            ArcheType="OneDown",
            EntryNode=EntryNode(
                global_asset_id=resource_id,
                Node={child: Node(global_asset_id=f"{BASE_URL}/aas/{child}") for child in children},
            ),
        ),
        # Halting the entire table is distinct from halting an individual shuttle: the table module's Stop, which
        # reaches the shuttles.
        asset_interfaces_description=interface("PlanarTable", "Planar Motors Table",
                                               {"Halt": method("PlanarTable", "Module/Stop", "Halt (Module/Stop)")}, {}),
    )
    name = "Halt"
    table.skills.Skill[name] = command_skill(name, MODULE_CONTROL, affordance_ref(OPCUA_INTERFACE, "actions", name),
                                             SkillOperation(input_variable=[
                                                 Property(id_short="Uuid", description="The UUID of the command")]))
    table.asset_interfaces_mapping_configuration.MappingConfigurations.value.append(
        DmpMappingConfiguration(
            id_short=name,
            DefaultPollingInterval="0.0",
            Transformation=f"function aimc_main(sources) return {{ {name} = {{ Session = sources.Uuid }} }} end",
            Sources=[SourcesItem(SourceId="Uuid", Source=operation_variable_ref(name, "Uuid"))],
            Sinks=[SinksItem(Sink=SinkReference(value=action_member_ref(OPCUA_INTERFACE, name, "input")), SinkId=name)],
        ),
    )
    return table
