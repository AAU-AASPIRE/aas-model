"""The Post of a product's required capabilities, generated from the vocabulary's posts (plan D49)."""

import pytest
from aas_pydantic import Capability

from aas_model import build_from_model
from aas_model.constants import LAB
from aas_model.product_instances.vial_2ml import vial_2ml
from aas_model.product_instances.dual_chamber import dual_chamber_syringe
from aas_model.required_posts import NoSuchRequirement, components, with_posts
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
        (f"{LAB}Incorporated", "RequiredCapabilities/Filling/PropertySet/Component/Value"),
        (f"{LAB}FillResult", f"{LAB}InTolerance")]
    assert _post(required["Stoppering"]) == [
        (f"{LAB}Stoppered", True), (f"{LAB}Incorporated", "RequiredCapabilities/Stoppering/PropertySet/Component/Value"),
        (f"{LAB}Closed", "RequiredCapabilities/Stoppering/PropertySet/Closes/Value")]
    assert _post(required["Capping"]) == [
        (f"{LAB}Capped", True), (f"{LAB}Incorporated", "RequiredCapabilities/Capping/PropertySet/Component/Value")]
    assert _post(required["Inspection"]) == [(f"{LAB}Inspected", True), (f"{LAB}InspectionResult", f"{LAB}Passed")]
    for container in required.values():
        ((name, unit),) = container.SubjectSet.SubjectContainer.items()
        assert name == "Unit" and unit.display_name["en"] == "The unit" and unit.Subject.value.key[0].value.endswith("LiquidProduct")


def test_the_vial_with_its_posts_builds():
    assert build_from_model(vial_2ml())


def test_a_classification_whose_measured_property_the_step_does_not_state_is_left_out():
    container = ModuleCapabilityContainer(
        Capability=Capability(semantic_id="x", supplemental_semantic_ids=[f"{LAB}Filling"]),
        PropertySet={"PropertySet": _required()["Filling"].PropertySet["PropertySet"].model_copy(deep=True)})
    del container.PropertySet["PropertySet"].PropertyContainer["FillWeight"]
    with_posts("urn:p", "RequiredCapabilities", {"Filling": container})
    assert [p for p, _ in _post(container)] == [f"{LAB}ContentVolume", f"{LAB}Incorporated"]


def test_a_post_whose_value_the_step_does_not_state_is_refused():
    container = ModuleCapabilityContainer(
        Capability=Capability(semantic_id="x", supplemental_semantic_ids=[f"{LAB}Filling"]))
    with pytest.raises(NoSuchRequirement, match="FillVolume"):
        with_posts("urn:p", "RequiredCapabilities", {"Filling": container})


def test_a_specialized_capability_leaves_what_its_general_one_does():
    container = ModuleCapabilityContainer(
        Capability=Capability(semantic_id="x", supplemental_semantic_ids=[f"{LAB}BottomUpFilling"]),
        PropertySet={"PropertySet": _required()["Filling"].PropertySet["PropertySet"].model_copy(deep=True)})
    with_posts("urn:p", "RequiredCapabilities", {"Filling": container})
    assert [p for p, _ in _post(container)] == [f"{LAB}ContentVolume", f"{LAB}Incorporated", f"{LAB}FillResult"]


def test_what_a_step_puts_into_the_unit_is_the_entry_its_own_bill_of_material_names():
    """Not typed a second time (D91): the required capability's Component is the ProcessBoM's incorporated entry of the bill of
    material. Two steps of one capability put in two entries, also where both are the same part; only the last stopper closes."""
    product = dual_chamber_syringe()
    bill = f"{product.id}/submodels/HierarchicalStructures#EntryNode."
    assert components(product.process_parameters) == {
        "FrontFilling": bill + "FrontCompound", "MiddleStoppering": bill + "MiddleStopper",
        "RearFilling": bill + "RearCompound", "EndStoppering": bill + "EndStopper"}
    required = product.capability_description.CapabilitySet["RequiredCapabilities"].CapabilityContainer
    stated = {step: {n: p.PropertyProperty["Value"].value for n, p in c.PropertySet["PropertySet"].PropertyContainer.items()
                     if n in ("Component", "Closes")} for step, c in required.items()}
    assert stated == {"FrontFilling": {"Component": bill + "FrontCompound"}, "RearFilling": {"Component": bill + "RearCompound"},
                      "MiddleStoppering": {"Component": bill + "MiddleStopper", "Closes": "false"},
                      "EndStoppering": {"Component": bill + "EndStopper", "Closes": "true"}, "Inspection": {}}
    assert [c.Capability.supplemental_semantic_ids for c in required.values()] == [
        [f"{LAB}{name}"] for name in ("Filling", "Stoppering", "Filling", "Stoppering", "Inspection")]
    assert build_from_model(product)


def test_a_step_that_puts_in_two_entries_is_refused():
    parameters = dual_chamber_syringe().process_parameters
    steps = parameters.Processes.Process
    steps["FrontFilling"].ProcessBoM.MaterialUse.update(steps["RearFilling"].ProcessBoM.MaterialUse)
    with pytest.raises(ValueError, match="FrontFilling: puts 2 entries"):
        components(parameters)


def test_a_post_set_to_a_range_is_refused():
    from aas_pydantic.submodel_templates.capability_description import PropertyRange
    from aas_model.submodel_templates.capability_description import StatedProperty, StatedPropertySet
    container = ModuleCapabilityContainer(
        Capability=Capability(semantic_id="x", supplemental_semantic_ids=[f"{LAB}Filling"]),
        PropertySet={"PropertySet": StatedPropertySet(PropertyContainer={"FillVolume": StatedProperty(PropertyRange={
            "Value": PropertyRange(min="1.9", max="2.1", value_type="xs:double",
                                   supplemental_semantic_ids=[f"{LAB}FillVolume"])})})})
    with pytest.raises(NoSuchRequirement, match="range"):
        with_posts("urn:p", "RequiredCapabilities", {"Filling": container})
