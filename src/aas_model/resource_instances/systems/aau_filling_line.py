"""AAU filling line instance."""

from aas_model.constants import BASE_URL, SYSTEM_TYPE
from aas_pydantic.submodel_templates.hierarchical_structures import EntryNode, Node
from aas_model.resource_template.modules import lab_nameplate
from aas_model.resource_template.resources import MODULE_PLACES, ProductionLine, module_places, service_point, waiting_area
from aas_model.submodel_templates.hierarchical_structures import ResourceHierarchicalStructures


def aau_filling_line() -> ProductionLine:
    identity = "AAUFillingLine"
    resource_id = f"{BASE_URL}/aas/{identity}"
    children = (
        "StopperingModule", "CappingModule", "FillingModule", "LoadingModule",
        "UnloadingModule", "RejectingModule", "InspectionModule", "PlanarTable",
    )
    line = ProductionLine(
        id_short=identity,
        id=resource_id,
        asset_type=f"{SYSTEM_TYPE}/FillingLine",
        nameplate=lab_nameplate("The AP2030 filling line"),
        hierarchical_structures=ResourceHierarchicalStructures(
            ArcheType="OneDown",
            EntryNode=EntryNode(
                global_asset_id=resource_id,
                Node={child: Node(global_asset_id=f"{BASE_URL}/aas/{child}") for child in children},
            ),
        ),
    )
    # Between Loading and Unloading, clear of every module's way; the order is the fastest simulated of three (D71).
    waiting_area(line, (300, 60), (420, 60), (420, 180), (300, 180), (300, 300), (420, 300))
    # The right edge between inspection and the rejecting module, a slot's centre: no module's point, and no module in a person's way.
    # The unit is 30 mm nearer the edge than the shuttle's centre, as at a module (D81).
    service_point(line, 690.0, 540.0)
    return module_places(line, MODULE_PLACES)          # where the modules can stand, and be kept (D85)
