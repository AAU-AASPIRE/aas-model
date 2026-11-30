"""The "open time" example (``aas_model.open_time_instances``, ``examples/aas/README.md``): a vial with a process and an event, a
press with a derived state, a cost and a min/max duration, and a batch with a constraint, a preference and a metric. That
the checked-in files are what the export writes is ``test_example_line.py``'s test."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from basyx.aas import model

from aas_model import build_from_model
from aas_model.submodel_templates.execution import SYMBOL_NAMES
from aas_model.constants import (
    BASE_URL, EXECUTION_APPLY, EXECUTION_COST, EXECUTION_DURATION, GOAL_CONSTRAINT_ALWAYS, GOAL_METRIC, GOAL_PREFERENCE, METRIC_TOTAL_COST,
    METRIC_TOTAL_TIME, OM_MAX, OM_PLUS, OM_TIMES, STATE_DERIVATION, STATE_EVENT, STATE_PROCESS,
)
from aas_model.open_time_instances import BATCH_ID, OPEN_TIME_FACTORIES, PRODUCT_ID, STATION_ID


def _store() -> model.DictIdentifiableStore:
    store = model.DictIdentifiableStore()
    for factory in OPEN_TIME_FACTORIES.values():
        for identifiable in build_from_model(factory()):
            store.add(identifiable)
    return store


def _walk(element):
    yield element
    if isinstance(element, (model.SubmodelElementCollection, model.SubmodelElementList)):
        for child in element.value:
            yield from _walk(child)


def _all(store):
    for submodel in store:
        if isinstance(submodel, model.Submodel):
            for element in submodel.submodel_element:
                yield from _walk(element)


def _semantic_id(element) -> str:
    return element.semantic_id.key[0].value if element.semantic_id else ""


@pytest.mark.parametrize("name", sorted(OPEN_TIME_FACTORIES))
def test_each_instance_reads_back_from_its_json(name):
    made = OPEN_TIME_FACTORIES[name]()
    again = type(made).model_validate_json(made.model_dump_json())
    assert json.loads(again.model_dump_json()) == json.loads(made.model_dump_json())


def test_every_reference_of_the_example_resolves():
    store = _store()
    checked = 0
    for element in _all(store):
        if isinstance(element, model.ReferenceElement) and isinstance(element.value, model.ModelReference):
            assert element.value.resolve(store) is not None, element.value
            checked += 1
    assert checked >= 20


def test_the_product_types_dynamics_are_a_process_with_a_rate_and_an_event():
    store = _store()
    kinds = {_semantic_id(e): e for e in _all(store) if _semantic_id(e) in (STATE_PROCESS, STATE_EVENT)}
    process, event = kinds[STATE_PROCESS], kinds[STATE_EVENT]
    (effect,) = list(process.get_referable("Effects").value)
    assert SYMBOL_NAMES[effect.get_referable("Operator").value] == "increase"
    assert float(effect.get_referable("Rate").value.resolve(store).value) == 1.0           # the clock: 1 s per s
    assert not any(c.id_short in ("Value", "ValueReference", "Expression") for c in effect.value)   # the Rate is the amount
    assert SYMBOL_NAMES[event.get_referable("Effects").get_referable("Term_00").get_referable("Operator").value] == "assign"
    limit = event.get_referable("Condition").get_referable("Term_00").get_referable("ValueReference").value.resolve(store)
    assert float(limit.value) == 600.0


def test_the_press_has_a_derived_free_with_its_derivation_a_cost_and_a_min_max_duration():
    store = _store()
    press = store.get_item(f"{STATION_ID}/submodels/CapabilityDescription").get_referable(
        ["OfferedCapabilities", "Stoppering", "CapabilityRelations"])
    duration = press.get_referable(["Duration", "Expression"])
    assert duration.display_name["en"] == "max(2, Stroke / Speed)"                          # a view, read by nobody
    (root,) = duration.value
    assert _semantic_id(root) == EXECUTION_APPLY and root.supplemental_semantic_id[0].key[0].value == OM_MAX
    assert [e.id_short for e in root.value] == ["Term_00", "Term_01"]
    assert _semantic_id(press.get_referable("Duration")) == EXECUTION_DURATION
    assert _semantic_id(press.get_referable("Cost")) == EXECUTION_COST
    (cost,) = press.get_referable(["Cost", "Expression"]).value
    assert cost.supplemental_semantic_id[0].key[0].value == OM_PLUS
    assert {e.value.key[-2].value for e in cost.get_referable("Term_00").value} == {"Stroke", "Speed"}     # Stroke / Speed
    free = store.get_item(f"{STATION_ID}/submodels/Variables").get_referable(["Knowledge", "Free"])
    derivation = free.get_referable("Derivation")
    assert _semantic_id(derivation) == STATE_DERIVATION
    assert free.get_referable("ValueType").value == "boolean"
    assert derivation.get_referable("Subjects").value[0].value.key[0].value == STATION_ID    # item 0: the variable's own subject


def test_the_batch_goal_has_a_constraint_a_preference_and_a_metric_over_what_it_names():
    store = _store()
    goal = store.get_item(f"{BATCH_ID}/submodels/Goal")
    (constraint,) = goal.get_referable("Constraints").value
    assert _semantic_id(constraint) == GOAL_CONSTRAINT_ALWAYS
    (preference,) = goal.get_referable("Preferences").value
    assert _semantic_id(preference) == GOAL_PREFERENCE and float(preference.get_referable("Weight").value) == 100.0
    metric = goal.get_referable("Metric")
    assert _semantic_id(metric) == GOAL_METRIC and metric.get_referable("Direction").value == "minimize"
    (root,) = metric.get_referable("Expression").value                           # Time + 10 * Cost + Penalty
    assert root.supplemental_semantic_id[0].key[0].value == OM_PLUS and len(root.value) == 3
    time, times, penalty = (root.get_referable(f"Term_{i:02d}") for i in range(3))
    assert times.supplemental_semantic_id[0].key[0].value == OM_TIMES
    assert [k.value for k in time.value.key] == [METRIC_TOTAL_TIME]
    assert [k.value for k in times.get_referable("Term_01").value.key] == [METRIC_TOTAL_COST]
    assert float(times.get_referable("Term_00").value) == 10.0
    assert penalty.value.resolve(store) is preference


def test_the_vocabulary_has_what_the_example_names():
    rdflib = pytest.importorskip("rdflib")
    path = Path(os.environ.get("LAB_VOCABULARY") or Path(__file__).resolve().parents[2] / "ontologies" / "Vocabulary" / "capabilities.ttl")
    if not path.is_file():
        pytest.skip("no lab vocabulary beside aas-model")
    graph = rdflib.Graph().parse(path)
    lab = rdflib.Namespace(f"{BASE_URL}/semantics/")
    for name in ("OpenTime", "MaxOpenTime", "OpenRate", "Spoiled", "Free", "Stroke", "Speed"):
        assert (lab[name], lab.valueType, None) in graph, name
    for name in ("OpenTime", "Spoiled", "Free"):
        assert (lab[name], lab.cardinality, rdflib.Literal("single")) in graph, name
    assert (lab.Free, lab.derived, rdflib.Literal(True)) in graph
    assert (lab.OpenRate, lab.rateOf, lab.OpenTime) in graph
