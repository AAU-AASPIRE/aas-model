"""The unloading station."""

from aas_model.constants import BASE_URL, BROKER, SITE
from aas_model.resource_instances.stations.robot_cell import takes_off
from aas_model.resource_instances.stations.robots import KUKA4
from aas_model.resource_template.modules import lab_nameplate
from aas_model.resource_template.operational import (
    OperationalMqttInterfaces, OperationalMqttMappings, OperationalMqttSkills, OperationalVariables,
)
from aas_model.resource_template.resources import UnloadingModule, in_corner, locate, reach
from aas_model.submodel_templates.hierarchical_structures import part_with_parts


def unloading_station() -> UnloadingModule:
    identity = "UnloadingModule"
    parent = "AAUFillingLine"
    resource_id = f"{BASE_URL}/aas/{identity}"
    resource = UnloadingModule(
        id_short=identity,
        id=resource_id,
        nameplate=lab_nameplate("Unloading station of the AP2030 filling line"),
        # A part of the line, built around its robot (KUKA4, a component of it: stations/robots.py).
        hierarchical_structures=part_with_parts(
            resource_id, {parent: f"{BASE_URL}/aas/{parent}"}, {"KUKA4": KUKA4}),
        asset_interfaces_description=OperationalMqttInterfaces(id_short="AssetInterfacesDescription"),
        skills=OperationalMqttSkills(id_short="Skills"),
        asset_interfaces_mapping_configuration=OperationalMqttMappings(
            id_short="AssetInterfacesMappingConfiguration",
        ),
        variables=OperationalVariables(),
    )
    mqtt = resource.asset_interfaces_description.InterfaceTemplateForMQTT["interface_mqtt"]
    mqtt.title.value = "Unloading station"
    mqtt.EndpointMetadata.base.value = f"{BROKER}/{SITE}/Unloading/"
    # In the table's corner, where its robot (KUKA4) reaches the corner flyway beside it (centre 600, 120), on which the
    # shuttle stands for it. The robot's own base is KUKA4's (stations/robots.py).
    in_corner(resource, "right")
    takes_off(resource, "Unloading")
    return reach(locate(resource), 600.0, 90.0)
