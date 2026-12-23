"""The role of a capability (IDTA 02020's CapabilityRoleQualifier) as a consumer reads it: a boolean, true once."""
import json

import pytest

from basyx.aas.adapter.json import json_serialization

from aas_model import build_from_model
from aas_model.product_instances import PRODUCT_FACTORIES
from aas_model.resource_instances.modules import MODULE_FACTORIES

ROLE = "https://admin-shell.io/idta/CapabilityDescription/CapabilityRoleQualifier/"


def capabilities(made):
    """(capability set, capability, its roles) of each capability of an AAS, as its JSON has them."""
    objects = build_from_model(made)
    environment = json.loads(json_serialization.object_store_to_json(objects))
    for submodel in environment["submodels"]:
        if submodel["idShort"] != "CapabilityDescription":
            continue
        for held in submodel["submodelElements"]:
            for container in held["value"]:
                capability = next(e for e in container["value"] if e["modelType"] == "Capability")
                yield held["idShort"], container["idShort"], [
                    (q["semanticId"]["keys"][0]["value"], q["valueType"], q["value"])
                    for q in capability.get("qualifiers", []) if q["type"].startswith("CapabilityRoleQualifier")]


@pytest.mark.parametrize("name", list(MODULE_FACTORIES))
def test_what_a_resource_offers_is_offered(name):
    for held, capability, roles in capabilities(MODULE_FACTORIES[name]()):
        expected = [(f"{ROLE}Offered/1/0", "xs:boolean", "true")] if held == "OfferedCapabilities" else []
        assert roles == expected, (held, capability)


@pytest.mark.parametrize("name", list(PRODUCT_FACTORIES))
def test_what_a_product_requires_is_required(name):
    found = list(capabilities(PRODUCT_FACTORIES[name]()))
    assert found
    for held, capability, roles in found:
        assert roles == [(f"{ROLE}Required/1/0", "xs:boolean", "true")], (held, capability)
