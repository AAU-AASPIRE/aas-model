"""The Process AAS a product's Bill of Process gives before planning (plan D52 (2), (5), D54): one process per step,
refining it and requiring its capability, in the sequence's order."""

import pytest

from aas_model.process_instances import NotPlannable, process_from_product, process_id, vial_2ml_process
from aas_model.product_instances.vial_2ml import AAS_ID, vial_2ml


def test_the_vials_process_has_a_process_per_step_in_order_each_refining_it():
    process = vial_2ml_process()
    assert process.id == process_id(AAS_ID) == AAS_ID.removesuffix("AAS") + "Process"
    structure = process.process_structures.ProcessStructure["Main"]
    assert list(structure.Processes.Process) == ["Filling", "Stoppering", "Capping", "Inspection"]
    sequence = vial_2ml().production_sequence.id
    for i, (name, node) in enumerate(structure.Processes.Process.items()):
        assert [k.value for k in node.Refines.value.key] == [sequence, "Steps", f"Step_{i:04d}"]
        assert node.RequiredCapability.Capability.supplemental_semantic_ids == [
            f"https://smartproductionlab.aau.dk/semantics/{name}"]
    assert [(e.first.key[-1].value, e.second.key[-1].value) for e in structure.Precedes.Precedes.values()] == [
        ("Filling", "Stoppering"), ("Stoppering", "Capping"), ("Capping", "Inspection")]
    assert not structure.Precedes.GuardedPrecedes
    assert process.process_information.Product.value.key[0].value == AAS_ID
    assert process.bindings is None and structure.Roles is None      # the planner binds the processes it adds (D53)


def test_steps_side_by_side_are_refused_for_now():
    product = vial_2ml()
    product.production_sequence.Steps.Step["Step_0001"].Order.value = "0"
    with pytest.raises(NotPlannable, match="share an Order"):
        process_from_product(product, "urn:line")


def test_two_steps_of_one_nodeid_are_refused_and_a_step_without_one_is_named_by_its_idshort():
    product = vial_2ml()
    product.production_sequence.Steps.Step["Step_0001"].NodeId.value = "Filling"
    with pytest.raises(NotPlannable, match="share a NodeId"):
        process_from_product(product, "urn:line")
    product = vial_2ml()
    product.production_sequence.Steps.Step["Step_0001"].NodeId = None
    assert list(process_from_product(product, "urn:line").process_structures.ProcessStructure["Main"].Processes.Process)[1] == "Step_0001"
