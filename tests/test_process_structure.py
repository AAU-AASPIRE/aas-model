"""The ProcessStructure: the process graph of a Process AAS (execution model, section 17), flat (plan D54), one per way to make the product (D77)."""

import pytest
from basyx.aas import model

from aas_pydantic import convert_model_to_submodel, convert_model_to_submodel_template
from aas_model.process_instances import filling_slice
from aas_model.process_instances.filling_slice import LAB
from aas_model.submodel_templates.process_structure import (
    CSS, END_TO_END, PPRL, START_TO_START, GraphProcess, GuardCondition, GuardedPrecedes, Join, ProcessStructure, ProcessStructures,
    guard_ref, outcome, precedes, precedes_set, process_ref,
)


def test_an_unguarded_precedes_is_a_relationship_and_a_guarded_one_an_annotated_relationship():
    sm = convert_model_to_submodel(filling_slice().process_structures).get_referable("Main")
    edges = sm.get_referable("Precedes")
    plain, guarded = edges.get_referable("Filling_ReleaseModule"), edges.get_referable("Filling_MoveToUnloading")
    assert type(plain) is model.RelationshipElement
    assert isinstance(guarded, model.AnnotatedRelationshipElement)
    assert {a.id_short for a in guarded.annotation} == {"Outcome"}
    assert plain.semantic_id == guarded.semantic_id
    assert guarded.supplemental_semantic_id[0].key[0].value == f"{PPRL}directlyPrecedes"
    assert [k.value for k in guarded.first.key[1:]] == ["Main", "Processes", "Filling"]


def test_the_structure_is_flat_every_process_a_leaf_of_processes():
    sm = convert_model_to_submodel(filling_slice().process_structures).get_referable("Main")
    assert {e.id_short for e in sm.value} == {"Roles", "Processes", "Precedes"}
    filling = sm.get_referable("Processes").get_referable("Filling")
    assert filling.supplemental_semantic_id[0].key[0].value == f"{CSS}Process"
    assert {e.id_short for e in filling.value} == {"RequiredCapability", "Binding"}
    role = filling.get_referable("Binding").get_referable("Resource").value
    assert [k.value for k in role.key[1:]] == ["Main", "Roles", "FillingModule"]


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


def test_a_precedes_between_other_ends_is_annotated_with_its_relation():
    sid = "urn:p/submodels/ProcessStructures"
    edges = {"a_b_StartToStart": precedes("a", "b", submodel_id=sid, relation=START_TO_START),
             "a_b_EndToEnd": precedes("a", "b", submodel_id=sid, relation=END_TO_END), "b_c": precedes("b", "c", submodel_id=sid)}
    ways = ProcessStructures(id=sid, ProcessStructure={"Main": ProcessStructure(Precedes=precedes_set(edges))})
    written = convert_model_to_submodel(ways).get_referable("Main").get_referable("Precedes")
    assert {e.id_short for e in written.value} == set(edges)
    timed = written.get_referable("a_b_EndToEnd")
    assert isinstance(timed, model.AnnotatedRelationshipElement) and timed.semantic_id == written.get_referable("b_c").semantic_id
    assert [(a.id_short, a.value) for a in timed.annotation] == [("Relation", END_TO_END)]
    again = ProcessStructures.model_validate_json(ways.model_dump_json()).ProcessStructure["Main"].Precedes
    assert {k: e.Relation.value for k, e in again.TimedPrecedes.items()} == {"a_b_StartToStart": START_TO_START, "a_b_EndToEnd": END_TO_END}


def test_a_precedes_between_other_ends_has_no_guard():
    with pytest.raises(ValueError, match="a guard is on an edge from an end to a start"):
        precedes("a", "b", condition="g", relation=START_TO_START)
    with pytest.raises(ValueError, match="StartToStart or EndToEnd"):
        precedes("a", "b", relation="StartToEnd")


def test_a_process_joins_on_any_or_all():
    assert GraphProcess(Join=Join(value="All")).Join.value == "All" and GraphProcess().Join is None
    with pytest.raises(ValueError, match="Any or All"):
        GraphProcess(Join=Join(value="Some"))


def test_the_slice_survives_its_dump():
    made = filling_slice()
    again = type(made).model_validate_json(made.model_dump_json())
    edge = again.process_structures.ProcessStructure["Main"].Precedes.GuardedPrecedes["Filling_MoveToRejection"]
    assert edge.Outcome.value.key[0].value == f"{LAB}OutOfTolerance"
    assert set(again.process_structures.ProcessStructure["Main"].Processes.Process) == set(made.process_structures.ProcessStructure["Main"].Processes.Process)


def test_the_template_declares_the_graphs_elements():
    template = convert_model_to_submodel_template(ProcessStructures, "urn:test:ProcessStructures").get_referable("ProcessStructure")
    assert {e.id_short for e in template.value} >= {"Roles", "Processes", "Precedes", "Guards"}
    process = template.get_referable("Processes").get_referable("Process")
    assert {e.id_short for e in process.value} >= {"RequiredCapability", "Binding", "Refines", "Join"}
    edges = template.get_referable("Precedes")
    assert type(edges.get_referable("Precedes")) is model.RelationshipElement
    assert isinstance(edges.get_referable("GuardedPrecedes"), model.AnnotatedRelationshipElement)
    assert {a.id_short for a in edges.get_referable("TimedPrecedes").annotation} == {"Relation"}


def test_a_process_aas_holds_several_structures_each_naming_its_own_elements():
    sid = "urn:p/submodels/ProcessStructures"
    ways = ProcessStructures(id=sid, ProcessStructure={name: ProcessStructure(
        Precedes={"Precedes": {"a_b": precedes("a", "b", submodel_id=sid, structure=name)}}) for name in ("OneFiller", "TwoFillers")})
    sm = convert_model_to_submodel(ways)
    assert {e.id_short for e in sm.submodel_element} == {"OneFiller", "TwoFillers"}
    edge = sm.get_referable("TwoFillers").get_referable("Precedes").get_referable("a_b")
    assert [k.value for k in edge.first.key] == [sid, "TwoFillers", "Processes", "a"]
