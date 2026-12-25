"""The rejecting module."""

from aas_model.constants import BASE_URL, BROKER, SITE
from aas_model.resource_instances.modules.robot_cell import takes_off
from aas_model.resource_instances.modules.robots import KUKA5
from aas_model.resource_template.modules import lab_nameplate
from aas_model.resource_template.operational import (
    OperationalMqttInterfaces, OperationalMqttMappings, OperationalMqttSkills, OperationalVariables,
)
from aas_model.resource_template.resources import RejectingModule, in_corner, locate, reach
from aas_model.submodel_templates.hierarchical_structures import part_with_parts


def rejecting_module() -> RejectingModule:
    identity = "RejectingModule"
    parent = "AAUFillingLine"
    resource_id = f"{BASE_URL}/aas/{identity}"
    resource = RejectingModule(
        id_short=identity,
        id=resource_id,
        nameplate=lab_nameplate("Rejecting module of the AP2030 filling line"),
        # A part of the line, built around its robot (KUKA5, a component of it: modules/robots.py).
        hierarchical_structures=part_with_parts(
            resource_id, {parent: f"{BASE_URL}/aas/{parent}"}, {"KUKA5": KUKA5}),
        asset_interfaces_description=OperationalMqttInterfaces(id_short="AssetInterfacesDescription"),
        skills=OperationalMqttSkills(id_short="Skills"),
        asset_interfaces_mapping_configuration=OperationalMqttMappings(
            id_short="AssetInterfacesMappingConfiguration",
        ),
        variables=OperationalVariables(),
    )
    mqtt = resource.asset_interfaces_description.InterfaceTemplateForMQTT["interface_mqtt"]
    mqtt.title.value = "Rejecting module"
    mqtt.EndpointMetadata.base.value = f"{BROKER}/{SITE}/Rejecting/"
    # In the table's top right corner, between the places N3 and E4 (neither has a module), where its robot (KUKA5) reaches the
    # corner flyway (centre 600, 840), on which the shuttle stands for it; the vial 30 mm nearer the edge, as at a module (D81).
    in_corner(resource, "top right")
    takes_off(resource, "Rejecting")
    return reach(locate(resource), 600.0, 870.0)
