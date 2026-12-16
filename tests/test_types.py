"""The Type AASs (D39): one per kind with a type, of kind Type, derived from the type above it, conforming to it, and
every AAS aas-model builds conforming to the type it is derived from (aas_model.conformance)."""

from __future__ import annotations

import copy
import json

import pytest
from basyx.aas.adapter.json import json_serialization

from aas_model import build_from_model
from aas_model.batch_instances import BATCH_FACTORIES
from aas_model.order_instances import ORDER_FACTORIES
from aas_model.conformance import conformance, derived_from, mandatory
from aas_model.open_time_instances import OPEN_TIME_FACTORIES
from aas_model.product_instances import PRODUCT_FACTORIES
from aas_model.resource_instances import RESOURCE_FACTORIES
from aas_model.resource_instances.modules import MODULE_FACTORIES
from aas_model.types import TYPES, build_type, mandatory_paths, type_id

BY_ID = {type_id(name): name for name in TYPES}


def document(store) -> dict:
    return json.loads(json_serialization.object_store_to_json(store))


@pytest.fixture(scope="module")
def types() -> dict:
    return {name: document(build_type(name)) for name in TYPES}


def test_every_type_is_a_type_aas_of_its_kind_derived_from_the_type_above_it(types):
    for name, spec in TYPES.items():
        shell = types[name]["assetAdministrationShells"][0]
        assert shell["id"] == type_id(name) and shell["idShort"] == f"{name}Type"
        assert shell["assetInformation"]["assetKind"] == "Type"
        assert shell["assetInformation"]["assetType"] == spec.kind
        assert derived_from(types[name]) == (type_id(spec.parent) if spec.parent else None)
        if spec.parent:
            assert list(TYPES).index(spec.parent) < list(TYPES).index(name), "a parent comes first"


def test_every_element_of_a_type_has_a_cardinality_and_the_mandatory_ones_are_its_paths(types):
    for name in TYPES:
        assert set(mandatory(types[name])) == set(mandatory_paths(name))
        for submodel in types[name]["submodels"]:
            assert [q["value"] for q in submodel["qualifiers"] if q["type"] == "SMT/Cardinality"] in (["One"],
                                                                                                    ["ZeroToOne"])


def test_a_type_conforms_to_the_type_above_it(types):
    for name, spec in TYPES.items():
        if spec.parent:
            assert conformance(types[name], types[spec.parent]) == [], name


def test_what_module_control_and_a_shuttles_mount_make_mandatory(types):
    module, shuttle = mandatory(types["Module"]), mandatory(types["PlanarShuttle"])
    assert {"Skills/Occupy", "CapabilityDescription/ModuleControl/Occupying", "Variables/Knowledge/OccupiedBy",
            "HierarchicalStructures"} <= set(module)
    assert "AssetInterfacesDescription/interface_mqtt" not in json.dumps(types["Module"])        # no protocol
    assert {"Variables/Measurements/Coordinates/Mount", "Variables/Knowledge/X",
            "CapabilityDescription/AuxiliaryCapabilities/MoveToPosition"} <= set(shuttle)
    assert {"Variables/Knowledge/InnerBottomHeight", "Variables/Knowledge/HeldBy"} <= set(mandatory(types["LiquidProduct"]))


EXAMPLES = {**MODULE_FACTORIES, **PRODUCT_FACTORIES, **BATCH_FACTORIES, **ORDER_FACTORIES, **OPEN_TIME_FACTORIES,
            **RESOURCE_FACTORIES}


@pytest.mark.parametrize("name", sorted(EXAMPLES))
def test_every_aas_conforms_to_the_type_it_is_derived_from(name, types):
    made = document(build_from_model(EXAMPLES[name]()))
    parent = derived_from(made)
    if parent is None:                       # a batch or an order is an instance of no kind with a type (yet)
        assert made["assetAdministrationShells"][0]["assetInformation"]["assetType"].endswith(("/Batch", "/Order"))
        return
    assert parent in BY_ID, f"{name} is derived from {parent}, which is no type"
    assert conformance(made, types[BY_ID[parent]]) == []


def test_a_missing_or_different_mandatory_element_is_found(types):
    made = document(build_from_model(RESOURCE_FACTORIES["planarShuttle1"]()))
    variables = next(s for s in made["submodels"] if s["idShort"] == "Variables")
    measurements = next(e for e in variables["submodelElements"] if e["idShort"] == "Measurements")
    coordinates = next(e for e in measurements["value"] if e["idShort"] == "Coordinates")
    intact = copy.deepcopy(made)
    coordinates["value"] = [c for c in coordinates["value"] if c["idShort"] != "Mount"]
    assert conformance(made, types["PlanarShuttle"]) == [
        "Variables/Measurements/Coordinates/Mount: missing, mandatory in PlanarShuttleType",
        "Variables/Measurements/Coordinates/Mount/RelativeTo: missing, mandatory in PlanarShuttleType"]
    knowledge = next(e for e in variables["submodelElements"] if e["idShort"] == "Knowledge")
    held = next(e for e in knowledge["value"] if e["idShort"] == "OccupiedBy")
    held["semanticId"]["keys"][0]["value"] = "urn:other"
    assert any(finding.startswith("Variables/Knowledge/OccupiedBy: semanticId urn:other")
               for finding in conformance(made, types["PlanarShuttle"]))
    assert conformance(intact, types["PlanarShuttle"]) == []
