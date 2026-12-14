"""The Post of a product's required capabilities, generated from the vocabulary's posts (plan D49)."""

import pytest
from aas_pydantic import Capability

from aas_model import build_from_model
from aas_model.constants import LAB
from aas_model.product_instances.vial_2ml import vial_2ml
from aas_model.required_posts import NoSuchRequirement, with_posts
from aas_model.submodel_templates.capability_description import ModuleCapabilityContainer


def _required(vial=None):
    return (vial or vial_2ml()).capability_description.CapabilitySet["RequiredCapabilities"].CapabilityContainer


def _post(container):
    """(property, operand) of each Post term: the operand a boolean, an individual's IRI, or a reference's last keys."""
    found = []
    for term in container.CapabilityRelations.ConditionSet.Post.term.values():
        fluent, operand = term.Term_00, term.Term_01
        value = operand.value
        if isinstance(value, str):
            shown = value == "true"
        elif value.key[0].type_ == "GlobalReference":
            shown = value.key[0].value
        else:
            shown = "/".join(k.value for k in value.key[1:])
        found.append((fluent.supplemental_semantic_ids[0], shown))
    return found


def test_each_step_of_the_vial_leaves_its_capabilitys_post_on_the_unit():
    required = _required()
    assert _post(required["Filling"]) == [
        (f"{LAB}ContentVolume", "RequiredCapabilities/Filling/PropertySet/FillVolume/Value"),
        (f"{LAB}FillResult", f"{LAB}InTolerance")]
    assert _post(required["Stoppering"]) == [(f"{LAB}Stoppered", True)]
    assert _post(required["Capping"]) == [(f"{LAB}Capped", True)]
    assert _post(required["Inspection"]) == [(f"{LAB}Inspected", True), (f"{LAB}InspectionResult", f"{LAB}Passed")]
    for container in required.values():
        assert [s.display_name["en"] for s in container.CapabilityRelations.Subjects.value] == ["The unit"]


def test_the_vial_with_its_posts_builds():
    assert build_from_model(vial_2ml())


def test_a_classification_whose_measured_property_the_step_does_not_state_is_left_out():
    container = ModuleCapabilityContainer(
        Capability=Capability(semantic_id="x", supplemental_semantic_ids=[f"{LAB}Filling"]),
        PropertySet={"PropertySet": _required()["Filling"].PropertySet["PropertySet"].model_copy(deep=True)})
    del container.PropertySet["PropertySet"].PropertyContainer["FillWeight"]
    with_posts("urn:p", "RequiredCapabilities", {"Filling": container})
    assert [p for p, _ in _post(container)] == [f"{LAB}ContentVolume"]


def test_a_post_whose_value_the_step_does_not_state_is_refused():
    container = ModuleCapabilityContainer(
        Capability=Capability(semantic_id="x", supplemental_semantic_ids=[f"{LAB}Filling"]))
    with pytest.raises(NoSuchRequirement, match="FillVolume"):
        with_posts("urn:p", "RequiredCapabilities", {"Filling": container})
