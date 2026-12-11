"""The Calls (D40): each sends exactly what the realizing Operation takes, its answer names only outcomes the capability
declares and errors the skill can answer with, and what each sends and reads is what its comments say (evaluated as
the behaviour tree does: ``call_reference``)."""

from __future__ import annotations

import pytest
from basyx.aas import model

from aas_model import build_from_model
from aas_model.constants import EXECUTION_ONE_OF, EXECUTION_SUBJECT_REQUIREMENT, LAB, TYPE_AAS
from aas_model.product_instances import PRODUCT_FACTORIES
from aas_model.resource_instances import RESOURCE_FACTORIES
from aas_model.resource_instances.modules import MODULE_FACTORIES
from call_reference import Evaluation, Unknown

UNIT = "urn:uuid:7f3a9c2e-5b1d-4e8a-9f60-2d4c8b1a0e57"
PLACE_X, PLACE_Y = 240.0, 660.0
RIM_HEIGHT = 35.0                     # the 2 mL vial's
FILL_WEIGHT = 1.8                    # what the unit weighed after its fill: underfilled (the vial requires 1.9 to 2.1 g)
# What the planner resolves and writes into the plan: the face the vial stands on, 70 mm down the needle's axis (the
# axis's zero less the Mount of the shuttle holding it, absolute Z read through the frame chain the tree does not walk).
PLANNED = {"NestPosition": 70.0}


def _stores():
    """Each resource the example line and the stations name, in a store of its own (the module with its components)."""
    module = model.DictIdentifiableStore()
    for factory in MODULE_FACTORIES.values():
        for identifiable in build_from_model(factory()):
            module.add(identifiable)
    yield "fillingModule", module
    for name in ("dispensingStation", "stopperingStation", "planarShuttle1"):
        store = model.DictIdentifiableStore()
        for identifiable in build_from_model(RESOURCE_FACTORIES[name]()):
            store.add(identifiable)
        yield name, store



def _called():
    """(resource, capability, its relations, the realizing Operation, the store) for every capability with a Call."""
    found = []
    for name, store in _stores():
        for submodel in store:
            if not isinstance(submodel, model.Submodel) or submodel.id_short != "CapabilityDescription":
                continue
            for capability_set in submodel.submodel_element:
                for container in capability_set.value:
                    relations = container.get_referable("CapabilityRelations") if any(
                        e.id_short == "CapabilityRelations" for e in container.value) else None
                    if relations is None or not any(e.id_short == "Call" for e in relations.value):
                        continue
                    found.append((name, container, relations, _operation(relations, store), store))
    return found


def _operation(relations, store) -> model.Operation:
    """The Operation of the one skill the capability is realized by."""
    (realized_by,) = [e for e in relations.value if isinstance(e, model.RelationshipElement)
                      and e.id_short.startswith("RealizedBy")]
    pending = [realized_by.second.resolve(store)]
    while pending:
        element = pending.pop(0)
        if isinstance(element, model.Operation):
            return element
        if isinstance(element, (model.SubmodelElementCollection, model.SubmodelElementList)):
            pending.extend(element.value)
    raise AssertionError(f"{relations.parent.id_short}: its skill has no Operation")


def _required(meaning: str):
    """What the vial requires of its filling, with this meaning: a number, or a Range as {min, max}."""
    store = model.DictIdentifiableStore()
    for identifiable in build_from_model(PRODUCT_FACTORIES["vial2mL"]()):
        store.add(identifiable)
    description = next(s for s in store if isinstance(s, model.Submodel) and s.id_short == "CapabilityDescription")
    for entry in description.get_referable(["RequiredCapabilities", "Filling", "PropertySet"]).value:
        value = entry.get_referable("Value")
        if value.supplemental_semantic_id and value.supplemental_semantic_id[0].key[0].value == meaning:
            return {"min": float(value.min), "max": float(value.max)} if isinstance(value, model.Range) \
                else float(value.value)
    raise AssertionError(f"the vial requires nothing with meaning {meaning}")



def _subjects(relations) -> list[dict]:
    """The subjects as the behaviour tree hands them to a script: the unit, its requirements, a shuttle serving it, a
    place in the line's frame."""
    subjects = []
    for subject in relations.get_referable("Subjects").value:
        reference = subject.value
        meaning = reference.key[0].value
        entry = {"id": meaning, "state": {f"{LAB}OccupiedBy": UNIT, f"{LAB}AbsoluteX": PLACE_X,
                                         f"{LAB}AbsoluteY": PLACE_Y, f"{LAB}RimHeight": RIM_HEIGHT,
                                         f"{LAB}FillWeight": FILL_WEIGHT}}
        # A unit stands for a product type (draft 10: the Type AAS of its kind, the Product type or one below it).
        if isinstance(reference, model.ExternalReference) and meaning in (f"{TYPE_AAS}Product", f"{TYPE_AAS}LiquidProduct"):
            entry["id"] = UNIT
        if any(k.value == EXECUTION_SUBJECT_REQUIREMENT for r in subject.supplemental_semantic_id for k in r.key):
            entry["value"] = _required(meaning)
        subjects.append(entry)
    return subjects



def _variables(operation, *kinds) -> dict:
    return {v.id_short: v for kind in kinds for v in getattr(operation, kind)}


def _optional(variable) -> bool:
    return any(q.type == "Optional" and q.value in (True, "true") for q in variable.qualifier)


def _call(relations, store, subjects=None, planned=PLANNED) -> dict:
    return Evaluation(relations, store, subjects if subjects is not None else _subjects(relations), planned=planned).call()


def _reply(relations, store, outputs: dict, subjects=None) -> dict:
    return Evaluation(relations, store, subjects if subjects is not None else _subjects(relations), outputs).reply(_errors(store))


def _outcomes(relations) -> set[str]:
    effects = relations.get_referable("EffectSet")
    return {outcome.id_short for section in effects.value for term in section.value
            if term.semantic_id and term.semantic_id.key[0].value == EXECUTION_ONE_OF for outcome in term.value}


def _errors(store) -> dict[str, str]:
    """The skills' errors: code -> idShort."""
    return {str(error.value): error.id_short for submodel in store if isinstance(submodel, model.Submodel)
            and submodel.id_short == "Skills" for element in submodel.submodel_element
            if element.id_short == "Errors" for error in element.value}


CALLED = _called()
IDS = [f"{n}-{c.id_short}" for n, c, *_ in CALLED]


def test_the_capabilities_the_behaviour_tree_runs_have_calls():
    named = {(name, container.id_short) for name, container, *_ in CALLED}
    assert {("fillingModule", "Filling"), ("fillingModule", "Occupying"), ("fillingModule", "Releasing"),
            ("dispensingStation", "Dispensing"), ("dispensingStation", "Occupying"), ("dispensingStation", "Releasing"),
            ("stopperingStation", "Occupying"), ("planarShuttle1", "MoveToPosition"),
            ("planarShuttle1", "Occupying")} <= named


@pytest.mark.parametrize("name, container, relations, operation, store", CALLED, ids=IDS)
def test_the_call_sends_exactly_what_the_operation_takes(name, container, relations, operation, store):
    sent = _call(relations, store)
    takes = _variables(operation, "input_variable", "in_output_variable")
    assert set(sent) <= set(takes), f"{container.id_short} sends what {operation.id_short} does not take"
    required = {n for n, v in takes.items() if not _optional(v)}
    assert required <= set(sent), f"{container.id_short} leaves out {required - set(sent)}"


@pytest.mark.parametrize("name, container, relations, operation, store", CALLED, ids=IDS)
def test_the_answer_names_only_declared_outcomes_and_errors(name, container, relations, operation, store):
    answered = _variables(operation, "output_variable", "in_output_variable")
    success = {"State": "SUCCESS", "ErrorID": 0, "Weight": 2.0, "Outcome": 0, "Uuid": UNIT[9:]}
    failure = {**success, "State": "FAILURE", "ErrorID": 3}
    outcomes = _outcomes(relations)
    ok = _reply(relations, store, {k: v for k, v in success.items() if k in answered})
    assert ok["ok"] is True and (ok.get("outcome") in outcomes if outcomes else "outcome" not in ok)
    if answered:                                                    # a skill that answers can fail
        failed = _reply(relations, store, {k: v for k, v in failure.items() if k in answered})
        assert failed["ok"] is False and failed.get("error") in set(_errors(store).values()) | {None}


def test_filling_classifies_the_weight_against_what_the_product_requires():
    (relations, store) = [(r, s) for n, c, r, o, s in CALLED if (n, c.id_short) == ("fillingModule", "Filling")][0]
    # The vial's required FillVolume, and the needle's depth from the vial's rim: 70 - 35 + 5 = 40 mm.
    assert _call(relations, store) == {"Volume": 2.0, "NestPosition": 70.0, "RimHeight": 35.0, "InsertDepth": 5.0}
    with pytest.raises(Unknown, match="AbsoluteZ"):                 # unless the plan gives it, the tree cannot say
        _call(relations, store, planned={})
    assert _reply(relations, store, {"ErrorID": 0, "Weight": 1.95}) == {"ok": True, "outcome": "InTolerance"}
    assert _reply(relations, store, {"ErrorID": 0, "Weight": 2.3}) == {"ok": True, "outcome": "OutOfTolerance"}
    assert _reply(relations, store, {"ErrorID": 0, "Weight": 1.0}) == {"ok": True, "outcome": "Underfilled"}
    assert _reply(relations, store, {"ErrorID": 3, "Weight": 0.0}) == {"ok": False, "error": "PumpFault"}


def test_topping_up_doses_the_shortfall_and_classifies_again():
    (relations, store) = [(r, s) for n, c, r, o, s in CALLED if (n, c.id_short) == ("fillingModule", "ToppingUp")][0]
    # The required 2.0 mL less what the measured 1.9 g holds at 1.0 g/mL.
    sent = _call(relations, store)
    assert sent["Volume"] == pytest.approx(2.0 - FILL_WEIGHT / 1.0) and sent["NestPosition"] == 70.0
    assert _reply(relations, store, {"ErrorID": 0, "Weight": 1.95}) == {"ok": True, "outcome": "InTolerance"}
    assert _reply(relations, store, {"ErrorID": 0, "Weight": 1.0}) == {"ok": True, "outcome": "OutOfTolerance"}
    assert _reply(relations, store, {"ErrorID": 0, "Weight": 2.3}) == {"ok": True, "outcome": "OutOfTolerance"}


def test_a_station_command_carries_the_units_uuid_its_queue_holds():
    named = {(n, c.id_short): (r, s) for n, c, r, o, s in CALLED}
    assert _call(*named["dispensingStation", "Occupying"]) == {"Uuid": UNIT[len("urn:uuid:"):]}
    assert _call(*named["dispensingStation", "Dispensing"]) == {"Uuid": UNIT[len("urn:uuid:"):], "Volume": 2.0}
    assert _reply(*named["dispensingStation", "Dispensing"], {"Uuid": "x", "State": "ABORTED"}) == {"ok": False}


def test_a_move_goes_to_the_places_pose_for_the_unit_the_shuttle_serves():
    (move, store) = [(r, s) for n, c, r, o, s in CALLED if (n, c.id_short) == ("planarShuttle1", "MoveToPosition")][0]
    assert _call(move, store) == {"Uuid": UNIT[len("urn:uuid:"):], "ProductID": UNIT, "X": PLACE_X, "Y": PLACE_Y,
                                  "Theta": 0.0}
    idle = _subjects(move)
    del idle[0]["state"][f"{LAB}OccupiedBy"]
    with pytest.raises(Unknown, match="OccupiedBy"):
        _call(move, store, idle)
