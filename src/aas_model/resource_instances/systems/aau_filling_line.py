"""AAU filling line instance."""

from aas_model.constants import BASE_URL, SYSTEM_TYPE
from aas_pydantic.submodel_templates.hierarchical_structures import EntryNode, Node
from aas_model.resource_template.modules import lab_nameplate
from aas_model.resource_template.resources import ProductionLine, service_point
from aas_model.submodel_templates.hierarchical_structures import ResourceHierarchicalStructures


def aau_filling_line() -> ProductionLine:
    identity = "AAUFillingLine"
    resource_id = f"{BASE_URL}/aas/{identity}"
    children = (
        "StopperingModule", "CappingModule", "FillingModule", "LoadingModule",
        "UnloadingModule", "InspectionModule", "PlanarTable",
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
    # The right edge between unloading and inspection, a slot's centre: no station's point, and no module in a person's way.
    return service_point(line, 660.0, 420.0)
