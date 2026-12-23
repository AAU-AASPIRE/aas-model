"""The ProcessStructure: the process graph of a Process AAS (execution model, section 17), flat (plan D54)."""

import pytest
from basyx.aas import model

from aas_pydantic import convert_model_to_submodel, convert_model_to_submodel_template
from aas_model.process_instances import filling_slice
from aas_model.process_instances.filling_slice import LAB
from aas_model.submodel_templates.process_structure import (
    CSS, PPRL, GraphProcess, GuardCondition, GuardedPrecedes, Join, ProcessStructure, guard_ref, outcome, precedes, process_ref,
)


def test_an_unguarded_precedes_is_a_relationship_and_a_guarded_one_an_annotated_relationship():
    sm = convert_model_to_submodel(filling_slice().process_structure)
    edges = sm.get_referable("Precedes")
    plain, guarded = edges.get_referable("Filling_ReleaseModule"), edges.get_referable("Filling_MoveToUnloading")
    assert type(plain) is model.RelationshipElement
    assert isinstance(guarded, model.AnnotatedRelationshipElement)
    assert {a.id_short for a in guarded.annotation} == {"Outcome"}
    assert plain.semantic_id == guarded.semantic_id
    assert guarded.supplemental_semantic_id[0].key[0].value == f"{PPRL}directlyPrecedes"
    assert [k.value for k in guarded.first.key[1:]] == ["Processes", "Filling"]


def test_the_structure_is_flat_every_process_a_leaf_of_processes():
    sm = convert_model_to_submodel(filling_slice().process_structure)
    assert {e.id_short for e in sm.submodel_element} == {"Roles", "Processes", "Precedes"}
    filling = sm.get_referable("Processes").get_referable("Filling")
    assert filling.supplemental_semantic_id[0].key[0].value == f"{CSS}Process"
    assert {e.id_short for e in filling.value} == {"RequiredCapability", "Binding"}
    role = filling.get_referable("Binding").get_referable("Resource").value
    assert [k.value for k in role.key[1:]] == ["Roles", "FillingModule"]


@pytest.mark.parametrize("make", [
    lambda: GuardedPrecedes(first=process_ref("a"), second=process_ref("b")),
    lambda: GuardedPrecedes(first=process_ref("a"), second=process_ref("b"), Outcome=outcome(f"{LAB}InTolerance"),
                            Condition=GuardCondition(value=guard_ref("g"))),
])
def test_a_guarded_precedes_has_one_guard(make):
    with pytest.raises(ValueError, match="one of them"):
        make()


def test_precedes_is_guarded_only_when_given_a_guard():
    assert type(precedes("a", "b")).__name__ == "Precedes"
    assert precedes("a", "b", condition="g").Condition.value.key[-1].value == "g"


def test_a_process_joins_on_any_or_all():
    assert GraphProcess(Join=Join(value="All")).Join.value == "All" and GraphProcess().Join is None
    with pytest.raises(ValueError, match="Any or All"):
        GraphProcess(Join=Join(value="Some"))


def test_the_slice_survives_its_dump():
    made = filling_slice()
    again = type(made).model_validate_json(made.model_dump_json())
    edge = again.process_structure.Precedes.GuardedPrecedes["Filling_MoveToRejection"]
    assert edge.Outcome.value.key[0].value == f"{LAB}OutOfTolerance"
    assert set(again.process_structure.Processes.Process) == set(made.process_structure.Processes.Process)


def test_the_template_declares_the_graphs_elements():
    template = convert_model_to_submodel_template(ProcessStructure, "urn:test:ProcessStructure")
    assert {e.id_short for e in template.submodel_element} >= {"Roles", "Processes", "Precedes", "Guards"}
    process = template.get_referable("Processes").get_referable("Process")
    assert {e.id_short for e in process.value} >= {"RequiredCapability", "Binding", "Refines", "Join"}
    edges = template.get_referable("Precedes")
    assert type(edges.get_referable("Precedes")) is model.RelationshipElement
    assert isinstance(edges.get_referable("GuardedPrecedes"), model.AnnotatedRelationshipElement)
