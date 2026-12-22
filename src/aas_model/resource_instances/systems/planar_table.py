"""Planar table instance: the planar controller's PlanarTable over OPC UA (``resource_template.planar_controller``)."""

from aas_model.constants import BASE_URL
from aas_pydantic.submodel_templates.hierarchical_structures import EntryNode, Node
from aas_pydantic.submodel_templates.nameplate import ManufacturerName, ManufacturerProductDesignation
from aas_model.resource_template import ResourceNameplate
from aas_model.resource_template.planar_controller import planar_contract
from aas_model.resource_template.resources import PlanarTable, flyways
from aas_model.submodel_templates.hierarchical_structures import ResourceHierarchicalStructures


def planar_table() -> PlanarTable:
    identity = "PlanarTable"
    serial = "PM-S1-2024-001"
    resource_id = f"{BASE_URL}/aas/{identity}"
    children = (
        "PlanarShuttle1", "PlanarShuttle2", "PlanarShuttle3", "PlanarShuttle4", "PlanarShuttle5", "PlanarShuttle6",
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
        # reaches the shuttles. Its commands and state as every module's of the controller (D64).
        **planar_contract("PlanarTable", "Planar Motors Table"),
    )
    # As its PMC reports it (planar-controller's log, 12-22): 3 by 4 flyways, no holes.
    table.variables.Measurements.value["Coordinates"].coordinate.update(flyways(columns=3, rows=4))
    return table
