"""What the line learns of its durations (plan D65; execution-model.md 17.11): the LearnedVariables of Variables, the
Learnable qualifier, a Formula's signature."""

import json

from aas_pydantic import Key, ModelReference, convert_model_to_submodel
from basyx.aas.adapter.json import AASToJsonEncoder, json_serialization

from aas_model import build_from_model
from aas_model.resource_instances import planar_shuttle_1
from aas_model.submodel_templates import learned_durations as l
from aas_model.submodel_templates.variables import VAR_LEARNED, LearnedVariablesGroup, Variables


def _json(obj):
    return json.loads(json.dumps(obj, cls=AASToJsonEncoder))


def _children(element):
    return {c.get("idShort"): c for c in element.get("value") or element.get("submodelElements") or []}


def _shuttle():
    return json.loads(json_serialization.object_store_to_json(build_from_model(planar_shuttle_1())))


def _move(document):
    sm = next(s for s in document["submodels"] if s["idShort"] == "CapabilityDescription")
    move = _children(_children(_children(sm)["AuxiliaryCapabilities"])["MoveToPosition"])
    return move


def test_a_learned_duration_names_what_it_learns_and_holds_its_quantiles_and_parameters():
    ref = ModelReference(key=(Key(type_="Submodel", value="urn:x/submodels/CapabilityDescription"),
                              Key(type_="SubmodelElementCollection", value="MoveToPosition")))
    sm = _json(convert_model_to_submodel(Variables(id="urn:x/submodels/Variables", id_short="Variables", LearnedVariables=LearnedVariablesGroup(value={
        "MoveToPosition": l.LearnedDuration(
            Duration=l.LearnedFor(value=ref), Residual=l.LearnedResidual(value="Difference"),
            FittedTo=l.LearnedFittedTo(value="sig"),
            Parameters=l.LearnedParameters(value=[l.LearnedParameter(Replaces=l.ParameterReplaces(value=ref),
                                                                     Value=l.ParameterValue(value="480.0"))]),
            Quantiles=l.LearnedQuantiles(P50=l.LearnedP50(value="0.1"), P95=l.LearnedP95(value="0.9")),
            Count=l.LearnedCount(value="40"), Mean=l.LearnedMean(value="0.2"))}))))
    group = _children(sm)["LearnedVariables"]
    assert group["semanticId"]["keys"][0]["value"] == VAR_LEARNED
    learned = _children(_children(group)["MoveToPosition"])
    assert _children(group)["MoveToPosition"]["semanticId"]["keys"][0]["value"] == l._sid("LearnedDuration")
    assert set(learned) >= {"Duration", "Residual", "FittedTo", "Parameters", "Quantiles", "Count", "Mean"}
    assert learned["Duration"]["value"]["keys"][-1]["value"] == "MoveToPosition"
    parameter = _children(learned["Parameters"]["value"][0])
    assert parameter["Value"]["value"] == "480.0" and parameter["Replaces"]["modelType"] == "ReferenceElement"
    assert set(_children(learned["Quantiles"])) == {"P50", "P95"}
    assert l.LearnedQuantiles().P50 is not None  # the median always, the tails from MIN_TAILS runs on


def test_the_move_lets_its_speed_and_overhead_be_learned_not_its_acceleration():
    move = _move(_shuttle())
    properties = _children(move["PropertySet"])
    learnable = {name for name, element in properties.items()
                 if any(q.get("type") == "Learnable" for q in _children(element)["Value"].get("qualifiers") or [])}
    assert learnable == {"CallOverhead"}      # what is commanded is not learned (D69)


def test_a_formula_s_signature_changes_with_its_text_and_with_its_arguments_order():
    formula = _children(_children(_move(_shuttle())["CapabilityRelations"])["Duration"])["Formula"]
    signature = l.formula_signature(formula)
    lines = signature.split("\n")
    assert lines[0].startswith("sqrt(") and len(lines) == 1 + 10    # X0 Y0 X1 Y1 Yaw0 Yaw1 RotationSpeed Speed Acceleration CallOverhead
    assert any(line.endswith("/PropertySet/Speed/Value") for line in lines)
    swapped = json.loads(json.dumps(formula))
    arguments = _children(swapped)["Arguments"]["value"]
    arguments[0], arguments[1] = arguments[1], arguments[0]
    assert l.formula_signature(swapped) != signature
    edited = json.loads(json.dumps(formula))
    _children(edited)["Text"]["value"] += " + 1"
    assert l.formula_signature(edited) != signature
