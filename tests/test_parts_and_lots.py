"""The parts of the example line's product, and a lot of each it is loaded with; and every asset's id is its AAS's id."""

from __future__ import annotations

import json

import pytest
from basyx.aas.adapter.json import json_serialization

from aas_model import build_from_model
from aas_model.batch_instances import BATCH_FACTORIES
from aas_model.constants import LAB, STATE_VARIABLE
from aas_model.order_instances import ORDER_FACTORIES
from aas_model.part_instances import LOT_FACTORIES, PART_FACTORIES
from aas_model.process_instances import PROCESS_FACTORIES
from aas_model.product_instances import PRODUCT_FACTORIES
from aas_model.resource_instances import RESOURCE_FACTORIES
from aas_model.resource_instances.modules import MODULE_FACTORIES
from aas_model.submodel_templates.parameters import ExpiryDate

FACTORIES = {**RESOURCE_FACTORIES, **MODULE_FACTORIES, **PRODUCT_FACTORIES, **PART_FACTORIES, **LOT_FACTORIES,
             **BATCH_FACTORIES, **ORDER_FACTORIES, **PROCESS_FACTORIES}


def _document(store) -> dict:
    return json.loads(json_serialization.object_store_to_json(store))


@pytest.mark.parametrize("name", sorted(PART_FACTORIES))
def test_a_part_is_a_kind_of_thing_a_products_bill_of_material_names(name):
    part = PART_FACTORIES[name]()
    shell = _document(build_from_model(part))["assetAdministrationShells"][0]
    assert shell["assetInformation"]["assetKind"] == "Type" and shell["assetInformation"]["globalAssetId"] == part.id
    named = [n.global_asset_id for make in PRODUCT_FACTORIES.values() for n in make().hierarchical_structures.EntryNode.Node.values()]
    assert part.id in named


@pytest.mark.parametrize("name", sorted(LOT_FACTORIES))
def test_a_lot_is_an_instance_of_its_part_with_its_number_expiry_and_status(name):
    lot = LOT_FACTORIES[name]()
    shell = _document(build_from_model(lot))["assetAdministrationShells"][0]
    part = next(p for p in (make() for make in PART_FACTORIES.values()) if p.id == lot.derived_from)
    assert shell["assetInformation"]["assetKind"] == "Instance" and shell["assetInformation"]["assetType"] == part.asset_type
    assert shell["derivedFrom"]["keys"][-1]["value"] == part.id
    assert lot.nameplate.ProductBatchOrLotId is not None and lot.nameplate.ProductTypeId.value == part.id
    expiry = lot.parameters.parameter["ExpiryDate"]
    assert isinstance(expiry, ExpiryDate) and expiry.value > lot.nameplate.DateOfManufacture.value
    status = lot.variables.Knowledge.variable["LotStatus"]
    assert status.semantic_id == STATE_VARIABLE and status.Initial.value == f"{LAB}LotReleased"


@pytest.mark.parametrize("name", sorted(FACTORIES))
def test_an_assets_id_is_an_aas_id(name):
    """Everywhere in the lab an asset's id is its AAS's (.../aas/<Name>); until 25 Dec products and parts had .../assets/<Name>."""
    text = json.dumps(_document(build_from_model(FACTORIES[name]())))
    assert "smartproductionlab.aau.dk/assets/" not in text
