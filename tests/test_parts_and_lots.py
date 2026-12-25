"""The parts of the example line's product; and every asset's id is its AAS's id."""

from __future__ import annotations

import json

import pytest
from basyx.aas.adapter.json import json_serialization

from aas_model import build_from_model
from aas_model.batch_instances import BATCH_FACTORIES
from aas_model.order_instances import ORDER_FACTORIES
from aas_model.part_instances import PART_FACTORIES
from aas_model.process_instances import PROCESS_FACTORIES
from aas_model.product_instances import PRODUCT_FACTORIES
from aas_model.resource_instances import RESOURCE_FACTORIES
from aas_model.resource_instances.modules import MODULE_FACTORIES

FACTORIES = {**RESOURCE_FACTORIES, **MODULE_FACTORIES, **PRODUCT_FACTORIES, **PART_FACTORIES, **BATCH_FACTORIES,
             **ORDER_FACTORIES, **PROCESS_FACTORIES}


def _document(store) -> dict:
    return json.loads(json_serialization.object_store_to_json(store))


@pytest.mark.parametrize("name", sorted(PART_FACTORIES))
def test_a_part_is_a_kind_of_thing_the_vials_bill_of_material_names(name):
    part = PART_FACTORIES[name]()
    shell = _document(build_from_model(part))["assetAdministrationShells"][0]
    assert shell["assetInformation"]["assetKind"] == "Type" and shell["assetInformation"]["globalAssetId"] == part.id
    nodes = PRODUCT_FACTORIES["vial2mL"]().hierarchical_structures.EntryNode.Node
    assert part.id in {node.global_asset_id for node in nodes.values()}


@pytest.mark.parametrize("name", sorted(FACTORIES))
def test_an_assets_id_is_an_aas_id(name):
    """Everywhere in the lab an asset's id is its AAS's (.../aas/<Name>); until 25 Dec products and parts had .../assets/<Name>."""
    text = json.dumps(_document(build_from_model(FACTORIES[name]())))
    assert "smartproductionlab.aau.dk/assets/" not in text
