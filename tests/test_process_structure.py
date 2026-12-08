"""The ProcessStructure: the process graph of a Process AAS (execution model, section 17)."""

import pytest
from basyx.aas import model

from aas_pydantic import convert_model_to_submodel, convert_model_to_submodel_template
from aas_model.process_instances import filling_slice
from aas_model.process_instances.filling_slice import FILLING_MODULE, LAB, shell
from aas_model.submodel_templates.process_structure import (
    CSS, PPRL, Claim, ClaimResource, GuardLeaf, ProcessNode, ProcessStructure, Precedes, node_ref, outcome, precedes,
)


def test_a_guarded_precedes_is_an_annotated_relationship_with_the_concepts_it_stands_for():
    edge = precedes(("Scope",), "a", "b", when=f"{LAB}InTolerance", leaf=("Scope", "a"))
    sm = convert_model_to_submodel(filling_slice().process_structure)
    shuttle = sm.get_referable("EntryNode").get_referable("ClaimShuttle")
    guarded = shuttle.get_referable("ClaimModule_MoveToUnloading")
    assert isinstance(guarded, model.AnnotatedRelationshipElement)
    assert {a.id_short for a in guarded.annotation} == {"Outcome", "Leaf"}
    assert guarded.supplemental_semantic_id[0].key[0].value == f"{PPRL}directlyPrecedes"
    assert edge.second.key[-1].value == "b" and edge.Leaf.value.key[-1].value == "a"


def test_every_node_is_a_process():
    sm = convert_model_to_submodel(filling_slice().process_structure)
    entry = sm.get_referable("EntryNode")
    assert entry.supplemental_semantic_id[0].key[0].value == f"{CSS}Process"
    filling = entry.get_referable("ClaimShuttle").get_referable("ClaimModule").get_referable("Filling")
    assert filling.supplemental_semantic_id[0].key[0].value == f"{CSS}Process"
    assert filling.entity_type is model.EntityType.CO_MANAGED_ENTITY


@pytest.mark.parametrize("make, message", [
    (lambda: Precedes(first=node_ref("a"), second=node_ref("b"), Outcome=outcome(f"{LAB}InTolerance")), "Leaf"),
    (lambda: Precedes(first=node_ref("a"), second=node_ref("b"), Leaf=GuardLeaf(value=node_ref("a"))), "Leaf"),
    (lambda: Claim(), "Resource or its Candidates"),
    (lambda: ProcessNode(Claim=Claim(Resource=ClaimResource(value=shell(FILLING_MODULE))),
                         RequiredCapability=filling_slice().process_structure.EntryNode.Node["ClaimShuttle"]
                         .Node["MoveToModule"].RequiredCapability), "claim scope requires no capability"),
])
def test_an_ill_formed_element_is_refused(make, message):
    with pytest.raises(ValueError, match=message):
        make()


def test_the_slice_survives_its_dump():
    made = filling_slice()
    again = type(made).model_validate_json(made.model_dump_json())
    edge = again.process_structure.EntryNode.Node["ClaimShuttle"].Precedes["ClaimModule_MoveToRejection"]
    assert edge.Outcome.value.key[0].value == f"{LAB}OutOfTolerance"


def test_the_template_declares_the_graphs_elements():
    template = convert_model_to_submodel_template(ProcessStructure, "urn:test:ProcessStructure")
    entry = template.get_referable("EntryNode")
    assert {e.id_short for e in entry.statement} >= {"Node", "Precedes", "Guard", "Composition"}
    node = entry.get_referable("Node")
    assert {e.id_short for e in node.statement} >= {"Claim", "Repeat", "OnlyIf", "RequiredCapability"}
    assert isinstance(entry.get_referable("Precedes"), model.AnnotatedRelationshipElement)
