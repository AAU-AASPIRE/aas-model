"""Each Type AAS against its kind in the ontology (D33): its asset type is a class of the lab's types
(AAU-AASPIRE/ontologies, Vocabulary/types.ttl), its parent type's is that class's parent, and every meaning the shapes
(Vocabulary/types.shacl.ttl) require of the class or a class above it is on an element the type makes mandatory: a
property (lab:hasProperty) in its Knowledge, a point (lab:hasPoint) among its Coordinates. Every AAS aas-model builds
has as asset type its type's class or one below it. Without the ontologies repository beside this one (or
$LAB_ONTOLOGIES naming it), or without rdflib, the tests are skipped."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from basyx.aas.adapter.json import json_serialization

from aas_model import build_from_model
from aas_model.conformance import derived_from
from aas_model.types import TYPES, build_type, type_id
from test_types import EXAMPLES

rdflib = pytest.importorskip("rdflib")
ONTOLOGIES = Path(os.environ.get("LAB_ONTOLOGIES") or Path(__file__).resolve().parents[2] / "ontologies")
KINDS, SHAPES = ONTOLOGIES / "Vocabulary" / "types.ttl", ONTOLOGIES / "Vocabulary" / "types.shacl.ttl"
if not KINDS.is_file():
    pytest.skip(f"no lab types at {KINDS} (clone AAU-AASPIRE/ontologies beside aas-model)", allow_module_level=True)

RDFS, SH = rdflib.RDFS, rdflib.Namespace("http://www.w3.org/ns/shacl#")
LAB = rdflib.Namespace("https://smartproductionlab.aau.dk/semantics/")
BY_ID = {type_id(name): name for name in TYPES}


@pytest.fixture(scope="module")
def kinds():
    return rdflib.Graph().parse(KINDS)


def above(graph, kind: str) -> list:
    """The class and every class above it."""
    return [str(c) for c in graph.transitive_objects(rdflib.URIRef(kind), RDFS.subClassOf)]


def required(kind_graph, kind: str) -> set:
    """(path, meaning) the shapes require of the class or a class above it."""
    shapes, found = rdflib.Graph().parse(SHAPES), set()
    classes = {rdflib.URIRef(c) for c in above(kind_graph, kind)}
    for shape in shapes.subjects(rdflib.RDF.type, SH.NodeShape):
        if shapes.value(shape, SH.targetClass) in classes:
            for prop in shapes.objects(shape, SH.property):
                qualified = shapes.value(prop, SH.qualifiedValueShape)
                found.add((shapes.value(prop, SH.path), str(shapes.value(qualified, SH["class"]))))
    return found


def mandatory_meanings(document: dict) -> dict:
    """The supplemental semantic ids of the elements a Type AAS makes mandatory: (in its Knowledge, among its
    Coordinates)."""
    knowledge, points = set(), set()

    def walk(element, path, required):
        required = required and any(q.get("type") == "SMT/Cardinality" and q.get("value") in ("One", "OneToMany")
                                    for q in element.get("qualifiers", ()))
        meanings = {s["keys"][0]["value"] for s in element.get("supplementalSemanticIds", ())}
        if required and path.startswith("Variables/Knowledge/") and path.count("/") == 2:
            knowledge.update(meanings)
        if required and path.startswith("Variables/Measurements/Coordinates/") and path.count("/") == 3:
            points.update(meanings)
        for child in element.get("value", []) if element.get("modelType") == "SubmodelElementCollection" else []:
            walk(child, f"{path}/{child['idShort']}", required)

    for submodel in document["submodels"]:
        for element in submodel.get("submodelElements", []):
            walk(element, f"{submodel['idShort']}/{element['idShort']}",
                 any(q.get("value") == "One" for q in submodel.get("qualifiers", ())))
    return {"knowledge": knowledge, "points": points}


@pytest.mark.parametrize("name", list(TYPES))
def test_a_type_is_its_kind_and_its_parent_is_its_kinds_parent(name, kinds):
    spec = TYPES[name]
    kind = rdflib.URIRef(spec.kind)
    assert (kind, rdflib.RDF.type, rdflib.OWL.Class) in kinds, f"{spec.kind} is no kind"
    if spec.parent:
        assert kinds.value(kind, RDFS.subClassOf) == rdflib.URIRef(TYPES[spec.parent].kind)


@pytest.mark.parametrize("name", list(TYPES))
def test_what_the_shapes_require_of_a_kind_its_type_makes_mandatory(name, kinds):
    document = json.loads(json_serialization.object_store_to_json(build_type(name)))
    have = mandatory_meanings(document)
    for path, meaning in sorted(required(kinds, TYPES[name].kind)):
        where = "knowledge" if path == LAB.hasProperty else "points"
        assert meaning in have[where], f"{name}: {meaning} is not a mandatory element ({where})"


def test_the_shapes_require_something_of_the_kinds_the_execution_model_reads(kinds):
    assert (LAB.hasPoint, f"{LAB}Mount") in required(kinds, TYPES["PlanarShuttle"].kind)
    assert (LAB.hasProperty, f"{LAB}InnerBottomHeight") in required(kinds, TYPES["LiquidProduct"].kind)


@pytest.mark.parametrize("name", sorted(EXAMPLES))
def test_an_aas_is_of_its_types_kind_or_a_kind_below_it(name, kinds):
    made = json.loads(json_serialization.object_store_to_json(build_from_model(EXAMPLES[name]())))
    parent = derived_from(made)
    if parent is None:
        return
    asset_type = made["assetAdministrationShells"][0]["assetInformation"]["assetType"]
    assert TYPES[BY_ID[parent]].kind in above(kinds, asset_type), f"{asset_type} is not below its type's kind"
