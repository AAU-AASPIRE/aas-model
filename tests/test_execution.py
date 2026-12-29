"""The execution semantics of capabilities: SubjectSet, and ConditionSet and EffectSet in the CapabilityRelations; their
structure, references and how they serialize."""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError
from aas_pydantic import Key, ModelReference
from basyx.aas import model

from aas_model import build_from_model
from aas_model.constants import (
    EXECUTION_AND, EXECUTION_EFFECT, EXECUTION_FLUENT, EXECUTION_FOR_ALL, EXECUTION_ONE_OF, EXECUTION_OR,
    EXECUTION_RELATION, EXECUTION_SUBJECT_REQUIREMENT, EXECUTION_WHEN, LAB, OPERATION_VARIABLE_ACCEPTS_REFERENCE,
    OPERATION_VARIABLE_PARAMETER, PRODUCT_ASSET_TYPE,
)
from aas_model.resource_instances import RESOURCE_FACTORIES
from aas_model.resource_instances.modules import MODULE_FACTORIES, filling_module  # noqa: E402

FACTORIES = {**RESOURCE_FACTORIES, "fillingModule": filling_module}
from aas_model.resource_template.operational import MODULE_CONTROL, OperationalCapabilityDescription
from aas_model.submodel_templates.capability_description import ModuleCapabilityDescription
from aas_model.constants import TYPE_AAS
from aas_model.submodel_templates.execution import (
    SubjectElement, TermFormula, THIS_AAS, type_element,
    CONDITION_OPERATORS, EFFECT_OPERATORS, SYMBOL_NAMES, UNARY_OPERATORS,
    And, Body, ConditionSet, EffectSet, EndTerms, Exists, Fluent, ForAll, FormulaOperand, Not, OneOfEffects, Or, Outcome, PreTerms,
    QuantifiedVariable, StateEffect, StateRelation, TermValue, When, WhenCondition, WhenThen, condition, effect, expected_outcome, fluent,
    generate_display_names, individual, operator_name,
)

OPERATIONAL = ("stopperingModule", "cappingModule", "fillingModule", "loadingModule", "unloadingModule",
               "rejectingModule", "inspectionModule", *(f"PlanarShuttle{number}" for number in range(1, 7)))


def _capability_description(store):
    return next(s for s in store if isinstance(s, model.Submodel) and s.id_short == "CapabilityDescription")


def _operator(term) -> str:
    return SYMBOL_NAMES[next(i.key[0].value for i in term.supplemental_semantic_id if i.key[0].value in SYMBOL_NAMES)]


def _references(element):
    """Every model reference below an element: ReferenceElement values and both ends of a relationship."""
    if isinstance(element, model.ReferenceElement) and isinstance(element.value, model.ModelReference):
        yield element.id_short, element.value
    if isinstance(element, model.RelationshipElement):
        for end in (element.first, element.second):
            # an Argument's element of a run-time subject is in the subject's Type AAS (draft 10): another AAS, which
            # modreg's reference.type-element checks
            if isinstance(end, model.ModelReference) and not end.key[0].value.startswith(TYPE_AAS):
                yield element.id_short, end
    if isinstance(element, (model.SubmodelElementCollection, model.SubmodelElementList)):
        for child in element.value:
            yield from _references(child)


@pytest.mark.parametrize("name", OPERATIONAL)
def test_every_operational_device_has_module_control_realized_by_its_packml_skills(name):
    resource = FACTORIES[name]()
    containers = resource.capability_description.CapabilitySet[MODULE_CONTROL].CapabilityContainer
    commands = {"Clearing", "Resetting", "Starting", "StoppingInMaintenance", "ToMaintenance", "ToProduction"} if "Shuttle" in name else set()
    maintained = {"OccupyingInMaintenance"} if commands else set()        # what a recovery claims it with (D66 (5))
    assert set(containers) == {"Occupying", "Releasing"} | commands | maintained      # a planar shuttle's commands too (D64)
    for command in commands:
        (realized,) = containers[command].CapabilityRelations.CapabilityRealizedBy.values()
        assert realized.second.key[-1].value in resource.skills.Skill
    assert containers["Occupying"].Capability.supplemental_semantic_ids == [f"{LAB}Occupying"]
    assert containers["Releasing"].Capability.supplemental_semantic_ids == [f"{LAB}Releasing"]
    skills = resource.skills.Skill
    for container, skill in (("Occupying", "Occupy"), ("Releasing", "Release")):
        (realized,) = containers[container].CapabilityRelations.CapabilityRealizedBy.values()
        assert realized.second.key[-1].value == skill and skill in skills


def test_module_control_is_added_unless_authored_and_survives_json():
    description = OperationalCapabilityDescription()
    assert MODULE_CONTROL in description.CapabilitySet
    restored = ModuleCapabilityDescription.model_validate_json(description.model_dump_json())
    assert restored.model_dump(mode="json") == description.model_dump(mode="json")


@pytest.mark.parametrize("name", OPERATIONAL)
def test_every_reference_of_a_capability_resolves_in_the_built_resource(name):
    """Subjects, the properties of subjects, conditions and effects, and what relates them, all resolve."""
    store = build_from_model(FACTORIES[name]())
    if name == "fillingModule":                  # its capabilities name its components' (their AASs)
        for factory in MODULE_FACTORIES.values():
            for identifiable in build_from_model(factory()):
                if store.get(identifiable.id) is None:
                    store.add(identifiable)
    found = 0
    for capability_set in _capability_description(store).submodel_element:
        for container in capability_set.value:
            for id_short, reference in _references(container):
                assert reference.resolve(store) is not None, f"{container.id_short}: {id_short} does not resolve"
                found += 1
    assert found


def test_module_control_states_what_it_needs_and_changes_in_its_relations():
    store = build_from_model(FACTORIES["stopperingModule"]())
    relations = _capability_description(store).get_referable([MODULE_CONTROL, "Occupying", "CapabilityRelations"])
    pre = {t.description["en"]: t for t in relations.get_referable(["ConditionSet", "Pre"]).value}
    assert set(pre) == {"Unit on the shuttle", "Ready: in its PackML production cycle", "In Production"}   # D64; where the shuttle
    # stands is the planar controller's (it queues)
    held = pre["Unit on the shuttle"]                                                   # generated: each node its own name
    assert [held.display_name["en"], held.get_referable("Term_00").display_name["en"],
            held.get_referable(["Term_00", "Subject"]).display_name["en"], held.get_referable("Term_01").display_name["en"]] == [
        "Equals", "HeldBy", "Unit served", "Delivering shuttle"]
    end = {t.description["en"]: t for t in relations.get_referable(["EffectSet", "End"]).value}
    assert set(end) == {"Serves the task"}     # no custody moves: the unit stays on the shuttle (a processing module's)
    served = end["Serves the task"]                                                     # observed: the tree waits
    assert served.get_referable("Term_00").supplemental_semantic_id[0].key[0].value == f"{LAB}OccupiedBy"
    assert served.get_referable(["Term_00", "Subject"]).value.resolve(store).display_name["en"] == "This device"
    assert served.get_referable("Term_01").value.resolve(store).display_name["en"] == "Task served"   # the occupant (D50)
    releasing = _capability_description(store).get_referable([MODULE_CONTROL, "Releasing", "CapabilityRelations"])
    pre = {t.description["en"] for t in releasing.get_referable(["ConditionSet", "Pre"]).value}
    assert "Serves the task" in pre
    end = {t.description["en"]: t for t in releasing.get_referable(["EffectSet", "End"]).value}
    assert _operator(end["Free again"]) == "clear" and len(end["Free again"].value) == 1      # unary: the Fluent only
    # The skill's Operation is the device's command and nothing more; the SkillInvocation builds it from the subjects (D40).
    occupy = FACTORIES["stopperingModule"]().skills.Skill["Occupy"].Start.SkillOperation["Start"]
    assert not occupy.input_variable and [v.id_short for v in occupy.in_output_variable] == ["Uuid"]
    assert [v.id_short for v in occupy.output_variable] == ["State"]
    call = relations.get_referable("SkillInvocation")
    (sent,) = call.get_referable("Inputs").value                                  # the task's IRI, its claim (D50)
    assert sent.get_referable("Variable").value.key[-1].value == "Uuid"
    assert sent.get_referable("ValueReference").value.resolve(store).display_name["en"] == "Task served"
    assert not sent.supplemental_semantic_id                                      # sent as the IRI it is, no uuid
    assert call.get_referable(["Success", "Value"]).value == "SUCCESS"


def test_dispensing_binds_the_unit_and_the_volume_of_its_operation():
    resource = FACTORIES["fillingModule"]()
    filling = resource.capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer["Filling"]
    relations, subjects = filling.CapabilityRelations, filling.SubjectSet.SubjectContainer
    unit = subjects["Unit"].Subject
    # Draft 10: a run-time subject stands for the Type AAS of its kind; the unit's content is LiquidProduct's.
    assert unit.value.type_ == "ExternalReference" and unit.value.key[0].value == f"{TYPE_AAS}LiquidProduct"
    # Enough liquid left (tests/test_material_load.py), the unit open, and this liquid not in it yet (D91).
    left, pre, not_yet = relations.ConditionSet.Pre.term.values()
    assert left.Term_00.supplemental_semantic_ids == [f"{LAB}MaterialAmount"]
    assert isinstance(pre, StateRelation) and pre.Term_00.supplemental_semantic_ids == [f"{LAB}Closed"]
    assert (operator_name(pre), pre.Term_01.value) == ("eq", "false")
    assert pre.display_name == {"en": "Equals"} and pre.Term_00.display_name == {"en": "Closed"}
    assert pre.Term_00.Subject.display_name == {"en": "Unit being filled"} and pre.Term_01.display_name == {"en": "False"}
    assert operator_name(not_yet) == "notin" and not_yet.Term_01.value.key[-1].value == "RequiredComponent"
    end = relations.EffectSet.End.term["Term_00"]                  # what this filling put in; the others, what the weighing leaves
    assert isinstance(end, StateEffect) and operator_name(end) == "assign"
    assert end.Term_01.value.key[-1].value == "RequiredFillVolume"
    assert relations.CapabilityRealizedBy                              # the instance added its skill

    required = subjects["RequiredFillVolume"].Subject                    # the volume the product requires
    assert EXECUTION_SUBJECT_REQUIREMENT in required.supplemental_semantic_ids
    assert required.value.type_ == "ExternalReference" and required.value.key[0].value == f"{LAB}FillVolume"
    # The module's SkillInvocation is the behaviour tree's to evaluate (tests/test_call.py checks what it sends): no Inputs listed.

    operation = resource.skills.Skill["Filling"].Start.SkillOperation["Start"]
    variables = {v.id_short: v for v in operation.input_variable}
    assert set(variables) == {"Volume", "InsertPosition"}                 # the device's, nothing else (the plan gives the needle's)
    assert variables["Volume"].semantic_id == OPERATION_VARIABLE_PARAMETER
    assert variables["Volume"].supplemental_semantic_ids == [f"{LAB}FillVolume"]        # the module's name for it
    assert any(q.semantic_id == OPERATION_VARIABLE_ACCEPTS_REFERENCE for q in variables["Volume"].qualifiers)


def test_a_capability_states_its_subjects_once():
    from aas_model.submodel_templates.execution import SelfSubject, Subjects

    container = FACTORIES["fillingModule"]().capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer["Filling"]
    relations = container.CapabilityRelations.model_copy(update={"Subjects": Subjects(value=[SelfSubject(display_name={"en": "This"})])})
    with pytest.raises(ValueError, match="states its subjects once"):
        type(container)(Capability=container.Capability, SubjectSet=container.SubjectSet, CapabilityRelations=relations)


def test_a_shuttle_move_takes_the_shuttle_to_a_place_the_call_names():
    """MoveToPosition's subjects are the shuttle, the target place and the unit it serves; the shuttle must be occupied
    by that unit, and it ends at that place. The place is the call's: the SkillInvocation sends the device the place's pose."""
    from aas_model.submodel_templates.coordinates import VAR_COORDINATE

    resource = FACTORIES["PlanarShuttle1"]()
    container = resource.capability_description.CapabilitySet["AuxiliaryCapabilities"].CapabilityContainer["MoveToPosition"]
    assert container.Capability.supplemental_semantic_ids == [f"{LAB}Transporting"]
    relations = container.CapabilityRelations
    subjects = container.SubjectSet.SubjectContainer
    assert list(subjects) == ["Resource", "Place", "Task"]
    place = subjects["Place"].Subject
    assert [s.display_name["en"] for s in subjects.values()] == ["This shuttle", "Target place", "Task served"]
    pre, mode, up = relations.ConditionSet.Pre.term.values()
    assert up.Term_00.supplemental_semantic_ids == [f"{LAB}Landed"] and up.Term_01.value == "false"   # levitated (D81)
    assert mode.Term_00.supplemental_semantic_ids == [f"{LAB}UnitMode"]    # to a module in Production only (D66 (5))
    assert (operator_name(pre), pre.Term_00.supplemental_semantic_ids) == ("eq", [f"{LAB}OccupiedBy"])
    assert [k.value for k in pre.Term_00.Subject.value.key[-2:]] == ["SubjectSet", "Resource"]
    assert [k.value for k in pre.Term_01.value.key[-2:]] == ["SubjectSet", "Task"]
    assert place.value.type_ == "ExternalReference" and place.value.key[0].value == f"{LAB}ProcessingPoint"
    end, stays = relations.EffectSet.End.term.values()
    assert (stays.Term_00.supplemental_semantic_ids, stays.Term_01.value) == ([f"{LAB}KeepsPlace"], "true")   # D94
    assert (operator_name(end), end.Term_00.supplemental_semantic_ids) == ("assign", [f"{LAB}Location"])
    assert [k.value for k in end.Term_00.Subject.value.key[-2:]] == ["SubjectSet", "Resource"]
    assert [k.value for k in end.Term_01.value.key[-2:]] == ["SubjectSet", "Place"]
    assert end.display_name == {"en": "Assign"} and end.Term_00.display_name == {"en": "Location"}
    assert end.Term_00.Subject.display_name == {"en": "This shuttle"} and end.Term_01.display_name == {"en": "Target place"}

    operation = resource.skills.Skill["MoveToPosition"].Start.SkillOperation["Start"]
    assert [v.id_short for v in operation.input_variable] == ["X", "Y", "Theta"]
    sent = {i.Variable.value.key[-1].value: i for i in relations.SkillInvocation.Inputs.value}
    assert sent["X"].Fluent.supplemental_semantic_ids == [f"{LAB}AbsoluteX"]                 # the place's pose
    assert [k.value for k in sent["X"].Fluent.Subject.value.key[-2:]] == ["SubjectSet", "Place"]


def test_a_shuttle_is_dismissed_only_empty_and_then_keeps_no_place():
    """D94: what a task does once it needs the shuttle no longer, found by its meaning; realized by the controller's Dismiss."""
    resource = FACTORIES["PlanarShuttle1"]()
    container = resource.capability_description.CapabilitySet["AuxiliaryCapabilities"].CapabilityContainer["Dismissing"]
    assert container.Capability.supplemental_semantic_ids == [f"{LAB}Dismissing"]
    assert set(container.CapabilityRelations.CapabilityRealizedBy) == {"RealizedBy_Dismiss"} and "Dismiss" in resource.skills.Skill
    serves, empty = container.CapabilityRelations.ConditionSet.Pre.term.values()
    assert serves.Term_00.supplemental_semantic_ids == [f"{LAB}OccupiedBy"]
    assert (operator_name(empty), empty.Term_00.supplemental_semantic_ids) == ("eq", [f"{LAB}Occupancy"])
    (end,) = container.CapabilityRelations.EffectSet.End.term.values()
    assert (end.Term_00.supplemental_semantic_ids, end.Term_01.value) == ([f"{LAB}KeepsPlace"], "false")
    kept = resource.variables.Knowledge.variable["KeepsPlace"]
    assert kept.Initial.value == "false"                                       # so a recovery brings it back to that


@pytest.mark.parametrize("name", ["LoadingModule", "UnloadingModule", "RejectingModule", "FillingModule", "StopperingModule",
                                  "CappingModule", "InspectionModule"])
def test_the_shuttle_stays_at_the_point_while_a_module_works_there(name):
    from aas_model.resource_template import resources
    offered = getattr(resources, name)(id_short=name).capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer
    (capability,) = offered.values()
    conditions = capability.CapabilityRelations.ConditionSet
    asked = lambda terms: [t.Term_00.supplemental_semantic_ids for t in terms.term.values() if hasattr(t, "Term_00")]  # noqa: E731
    assert [f"{LAB}Location"] in asked(conditions.Invariant)
    if name in ("LoadingModule", "UnloadingModule", "RejectingModule"):         # and before a piece or a place counts as used
        assert [f"{LAB}Location"] in asked(conditions.Pre)


def test_the_filling_modules_fill_point_is_a_place_a_shuttle_can_be_sent_to():
    """What a planner grounds the Target place with: a coordinate of the line, here the filling module's Fill point (a
    processing point), relative to the module's base."""
    from aas_model.resource_instances.modules import MODULE_FACTORIES
    from aas_model.resource_instances.modules.filling_module import FILL_POINT
    from aas_model.submodel_templates.coordinates import VAR_COORDINATE
    from aas_pydantic import ModelReference
    from aas_pydantic.convert_pydantic_model import _make_basyx_reference

    store = model.DictIdentifiableStore()
    for factory in (MODULE_FACTORIES["fillingModule"], FACTORIES["PlanarShuttle1"]):
        for identifiable in build_from_model(factory()):
            store.add(identifiable)
    point = _make_basyx_reference(ModelReference(key=FILL_POINT)).resolve(store)
    assert point.semantic_id.key[0].value == VAR_COORDINATE
    assert point.supplemental_semantic_id[0].key[0].value == f"{LAB}ProcessingPoint"   # what a place subject is
    assert point.get_referable("RelativeTo").value.resolve(store).id_short == "ModuleBase"


def test_term_kinds_nest_survive_json_and_are_told_apart_by_semantic_id_in_aas():
    subject = ModelReference(key=(Key(type_="Submodel", value="urn:x"), Key(type_="SubmodelElementList", value="Subjects"),
                                  Key(type_="ReferenceElement", value="0")))
    check = condition(f"{LAB}ContentVolume", subject, "eq", TermValue(value="0", value_type="xs:int"))
    bare = condition(f"{LAB}Stoppered", subject, "eq", TermValue(value="true", value_type="xs:boolean"))   # a boolean is eq
    change = effect(f"{LAB}ContentVolume", subject, "assign", TermValue(value="1", value_type="xs:int"))
    conditions = ConditionSet(Pre=PreTerms(term={
        "Term_00": And(term={"Term_00": check, "Term_01": Or(term={"Term_00": check, "Term_01": bare})}),
        "Term_01": ForAll(Variable=QuantifiedVariable.over(PRODUCT_ASSET_TYPE, display_name={"en": "Any unit"}),
                          Body=Body(term={"Term_00": check})),
        "Term_02": Not(term={"Term_00": bare}),
    }))
    effects = EffectSet(End=EndTerms(term={
        "Term_00": When(Condition=WhenCondition(term={"Term_00": check}), Then=WhenThen(term={"Term_00": change})),
        "Term_01": OneOfEffects(outcome={"In": Outcome(term={"Term_00": change}), "Out": Outcome()}),
    }))
    for made in (conditions, effects):
        restored = type(made).model_validate_json(made.model_dump_json())
        assert json.loads(restored.model_dump_json()) == json.loads(made.model_dump_json())
    pre = ConditionSet.model_validate_json(conditions.model_dump_json()).Pre.term
    assert (type(pre["Term_00"]), type(pre["Term_00"].term["Term_01"]), type(pre["Term_01"])) == (And, Or, ForAll)
    assert type(pre["Term_00"].term["Term_00"]) is StateRelation and type(pre["Term_02"].term["Term_00"]) is StateRelation
    assert type(pre["Term_00"].term["Term_00"].Term_00) is Fluent and type(
        pre["Term_00"].term["Term_00"].Term_01) is TermValue                                     # positional children
    variable = pre["Term_01"].Variable                      # the quantifier declares what it ranges over
    assert variable.value.type_ == "ExternalReference" and variable.value.key[0].value == PRODUCT_ASSET_TYPE
    assert variable.display_name == {"en": "Any unit"}
    end = EffectSet.model_validate_json(effects.model_dump_json()).End.term
    assert (type(end["Term_00"]), type(end["Term_01"])) == (When, OneOfEffects)

    resource = FACTORIES["fillingModule"]()
    relations = resource.capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer[
        "Filling"].CapabilityRelations
    relations.ConditionSet, relations.EffectSet = conditions, effects
    built = _capability_description(build_from_model(resource)).get_referable(
        ["OfferedCapabilities", "Filling", "CapabilityRelations"])
    ids = {path: built.get_referable(path.split("/")).semantic_id.key[0].value for path in (
        "ConditionSet/Pre/Term_00", "ConditionSet/Pre/Term_00/Term_01", "ConditionSet/Pre/Term_01",
        "ConditionSet/Pre/Term_00/Term_00", "ConditionSet/Pre/Term_00/Term_00/Term_00", "ConditionSet/Pre/Term_02/Term_00", "EffectSet/End/Term_00", "EffectSet/End/Term_01",
        "EffectSet/End/Term_00/Then/Term_00")}
    assert ids == {
        "ConditionSet/Pre/Term_00": EXECUTION_AND, "ConditionSet/Pre/Term_00/Term_01": EXECUTION_OR,
        "ConditionSet/Pre/Term_01": EXECUTION_FOR_ALL, "ConditionSet/Pre/Term_00/Term_00": EXECUTION_RELATION,
        "ConditionSet/Pre/Term_00/Term_00/Term_00": EXECUTION_FLUENT, "ConditionSet/Pre/Term_02/Term_00": EXECUTION_RELATION,
        "EffectSet/End/Term_00": EXECUTION_WHEN, "EffectSet/End/Term_01": EXECUTION_ONE_OF,
        "EffectSet/End/Term_00/Then/Term_00": EXECUTION_EFFECT,
    }


def test_one_outcome_of_a_oneof_may_be_the_expected_one():
    one = OneOfEffects(outcome={"In": Outcome(qualifiers=[expected_outcome()]), "Out": Outcome()})
    restored = OneOfEffects.model_validate_json(one.model_dump_json())
    assert {name: o.expected for name, o in restored.outcome.items()} == {"In": True, "Out": False}
    with pytest.raises(ValidationError, match="at most one Outcome"):
        OneOfEffects(outcome={"In": Outcome(qualifiers=[expected_outcome()]), "Out": Outcome(qualifiers=[expected_outcome()])})


@pytest.mark.parametrize("resource, capability, expected", [
    ("fillingModule", "Filling", "InTolerance"), ("inspectionModule", "Inspection", "Passed")])
def test_a_filling_is_expected_in_tolerance_and_an_inspection_to_pass(resource, capability, expected):
    relations = FACTORIES[resource]().capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer[
        capability].CapabilityRelations
    (one,) = [t for t in relations.EffectSet.End.term.values() if isinstance(t, OneOfEffects)]
    assert [name for name, o in one.outcome.items() if o.expected] == [expected]


def test_a_fluent_is_no_condition_term_of_its_own():
    subject = ModelReference(key=(Key(type_="Submodel", value="urn:x"), Key(type_="SubmodelElementList", value="Subjects"),
                                  Key(type_="ReferenceElement", value="0")))
    with pytest.raises(ValidationError):
        Not(term={"Term_00": fluent(f"{LAB}Stoppered", subject)})                   # draft 8: Equals(Fluent, True) instead
    with pytest.raises(ValidationError):
        PreTerms(term={"Term_00": fluent(f"{LAB}Stoppered", subject)})


def test_a_relation_and_an_effect_carry_their_operator_as_the_symbol_and_nothing_else_of_it():
    subject = ModelReference(key=(Key(type_="Submodel", value="urn:x"), Key(type_="SubmodelElementList", value="Subjects"),
                                  Key(type_="ReferenceElement", value="0")))
    geq = condition(f"{LAB}Position", subject, "geq", TermValue(value="1", value_type="xs:double"))
    assert geq.supplemental_semantic_ids == ["http://www.openmath.org/cd/relation1#geq"]       # the symbol, not the property
    assert geq.Term_00.supplemental_semantic_ids == [f"{LAB}Position"]                      # the property, on the Fluent
    assert operator_name(geq) == "geq" and geq.semantic_id.endswith("/execution/Relation/1/0")
    assert operator_name(effect(f"{LAB}Position", subject, "clear")) == "clear"
    assert {*CONDITION_OPERATORS, *EFFECT_OPERATORS} >= UNARY_OPERATORS == {"unchanged", "measured", "clear"}
    assert set(SYMBOL_NAMES.values()) == {*CONDITION_OPERATORS, *EFFECT_OPERATORS}
    with pytest.raises(KeyError):
        condition(f"{LAB}Position", subject, "assign")                  # an effect's operator is no condition's
    with pytest.raises(KeyError):
        effect(f"{LAB}Position", subject, "equal")                      # nor draft 3's word


def test_a_relation_may_compare_two_fluents_and_a_formula_names_its_arguments():
    subject = ModelReference(key=(Key(type_="Submodel", value="urn:x"), Key(type_="SubmodelElementList", value="Subjects"),
                                  Key(type_="ReferenceElement", value="0")))
    other = ModelReference(key=(*subject.key[:-1], Key(type_="ReferenceElement", value="1")))
    pair = condition(f"{LAB}Position", subject, "geq", fluent(f"{LAB}Position", other))
    assert type(pair.Term_01) is Fluent and "Arguments" not in StateRelation.model_fields     # a formula holds its own
    restored = StateRelation.model_validate_json(pair.model_dump_json())
    assert type(restored.Term_01) is Fluent and restored.Term_01.supplemental_semantic_ids == [f"{LAB}Position"]
    # Draft 10: a Formula is an SMC (its Text and Arguments); every Argument is a RelationshipElement, first whose value it is.
    limit = ModelReference(key=(Key(type_="Submodel", value="urn:x"), Key(type_="Property", value="Limit")))
    pair = condition(f"{LAB}Position", subject, "geq", FormulaOperand("Limit * 2 + Rim", {
        "Limit": limit, "Rim": SubjectElement(other, type_element("LiquidProduct", "Variables", "Knowledge", "RimHeight"),
                                             f"{LAB}RimHeight")}).typed(f"{LAB}Position", "mm", "Highest position"))
    formula = pair.Term_01
    assert type(formula) is TermFormula and formula.Text.value == "$0 * 2 + $1"
    assert formula.display_name == {"en": "Highest position"} and formula.supplemental_semantic_ids == [f"{LAB}Position"]
    assert [(q.type_, q.value) for q in formula.qualifiers] == [("Unit", "mm")]
    own, rim = formula.Arguments.value
    assert [a.display_name["en"] for a in (own, rim)] == ["Limit", "Rim"]
    assert (own.first, own.second) == (THIS_AAS, limit)                       # an element of this AAS
    assert rim.first == other and rim.supplemental_semantic_ids == [f"{LAB}RimHeight"]
    assert [k.value for k in rim.second.key] == [f"{TYPE_AAS}LiquidProduct/submodels/Variables", "Knowledge", "RimHeight"]
    restored = StateRelation.model_validate_json(pair.model_dump_json())
    assert type(restored.Term_01) is TermFormula and restored.Term_01.Arguments.value[1].first == other
    assert FormulaOperand.of("max(Limit, 1) + pi * 2e3", Limit=limit).indexed().text == "max($0, 1) + pi * 2e3"
    with pytest.raises(ValueError, match="SubjectElement"):                  # draft 9's (subject, meaning) pair is gone
        FormulaOperand.of("Rim", Rim=(other, f"{LAB}RimHeight")).indexed()


def test_every_node_is_named_after_itself_and_the_authors_words_are_kept_as_the_description():
    from aas_model.constants import SYMBOL_LABELS
    from aas_model.submodel_templates.execution import Subjects, UnitSubject

    subjects = Subjects(value=[UnitSubject(display_name={"en": "Unit"}), UnitSubject(display_name={"en": "Axis"})])
    keys = lambda i: ModelReference(key=(Key(type_="Submodel", value="urn:x"), Key(type_="SubmodelElementList", value="Subjects"),
                                         Key(type_="ReferenceElement", value=str(i))))
    true = TermValue(value="true", value_type="xs:boolean")
    terms = {
        "Term_00": condition(f"{LAB}ContentVolume", keys(0), "eq", TermValue(value="0.0", value_type="xs:double"),
                             description="Unit empty"),
        "Term_01": condition(f"{LAB}Stoppered", keys(0), "eq", true),
        "Term_02": Not(term={"Term_00": condition(f"{LAB}Stoppered", keys(0), "eq", true)}),
        "Term_03": condition(f"{LAB}Stoppered", keys(0), "eq", TermValue(value="false", value_type="xs:boolean")),
        "Term_04": condition(f"{LAB}Position", keys(1), "geq", fluent(f"{LAB}Position", keys(0))),
        "Term_05": condition(f"{LAB}Position", keys(1), "unchanged"),
        "Term_06": And(term={}), "Term_07": Or(term={}),
        "Term_08": condition(f"{LAB}Result", keys(0), "neq", individual(f"{LAB}InTolerance")),
        "Term_09": condition(f"{LAB}Position", keys(1), "leq", FormulaOperand("Limit * 2", {"Limit": keys(0)})),
        "Term_10": Exists(Variable=QuantifiedVariable.over(PRODUCT_ASSET_TYPE, display_name={"en": "Any unit"}), Body=Body(term={
            "Term_00": condition(f"{LAB}Stoppered", ModelReference(key=(
                Key(type_="Submodel", value="urn:x"), *(Key(type_="SubmodelElementCollection", value=v)
                                                         for v in ("ConditionSet", "Pre", "Term_10")),
                Key(type_="ReferenceElement", value="Variable"))), "eq", true)})),
        "Term_11": ForAll(Variable=QuantifiedVariable.over(PRODUCT_ASSET_TYPE), Body=Body(term={})),
    }
    generate_display_names(subjects, {("ConditionSet", "Pre"): terms})
    assert [t.display_name["en"] for t in terms.values()] == [
        "Equals", "Equals", "Not", "Equals", "GreaterOrEqual", "Unchanged", "And", "Or", "NotEquals", "LessOrEqual", "Exists", "ForAll"]
    assert terms["Term_00"].description == "Unit empty"
    first, second = terms["Term_00"], terms["Term_04"]
    assert (first.Term_00.display_name["en"], first.Term_00.Subject.display_name["en"], first.Term_01.display_name["en"]) == (
        "ContentVolume", "Unit", "0.0")
    assert terms["Term_01"].Term_01.display_name["en"] == "True" and terms["Term_03"].Term_01.display_name["en"] == "False"
    assert terms["Term_08"].Term_01.display_name["en"] == "InTolerance"                       # an IRI: its local name
    assert (second.Term_00.display_name["en"], second.Term_00.Subject.display_name["en"]) == ("Position", "Axis")
    assert (second.Term_01.display_name["en"], second.Term_01.Subject.display_name["en"]) == ("Position", "Unit")
    assert terms["Term_02"].term["Term_00"].display_name["en"] == "Equals"
    formula = terms["Term_09"]                                  # no readable view: "Formula", its list "Arguments", the author's names
    assert (formula.Term_01.display_name["en"], formula.Term_01.Text.display_name["en"],
            formula.Term_01.Arguments.display_name["en"], formula.Term_01.Arguments.value[0].display_name["en"]) == (
        "Formula", "Text", "Arguments", "Limit")
    quantifier = terms["Term_10"]                               # structural children by their role; the Variable keeps its name
    assert (quantifier.Variable.display_name["en"], quantifier.Body.display_name["en"]) == ("Any unit", "Body")
    assert quantifier.Body.term["Term_00"].Term_00.Subject.display_name["en"] == "Any unit"     # a reference to the Variable
    assert terms["Term_11"].Variable.display_name["en"] == "Variable"                          # none authored: its role
    effects = {
        "Term_00": effect(f"{LAB}Stoppered", keys(0), "assign", true),
        "Term_01": effect(f"{LAB}ContentVolume", keys(0), "increase", keys(1)),
        "Term_02": effect(f"{LAB}FillWeight", keys(0), "measured"),
        "Term_03": effect(f"{LAB}OccupiedBy", keys(1), "clear"),
        "Term_04": effect(f"{LAB}Carrying", keys(1), "add", keys(0)),
        "Term_05": effect(f"{LAB}Carrying", keys(1), "remove", keys(0)),
        "Term_06": effect(f"{LAB}ContentVolume", keys(0), "decrease", TermValue(value="1.0", value_type="xs:double")),
        "Term_07": When(Condition=WhenCondition(term={}), Then=WhenThen(term={})),
        "Term_08": OneOfEffects(outcome={"InTolerance": Outcome(supplemental_semantic_ids=[f"{LAB}InTolerance"]),
                                         "Other": Outcome()}),
    }
    generate_display_names(subjects, {("EffectSet", "End"): effects})
    assert [t.display_name["en"] for t in effects.values()] == [
        "Assign", "Increase", "Measured", "Clear", "Add", "Remove", "Decrease", "When", "OneOf"]
    assert effects["Term_01"].Term_01.display_name["en"] == "Axis"                            # a reference: the Subjects item's
    assert (effects["Term_07"].Condition.display_name["en"], effects["Term_07"].Then.display_name["en"]) == ("Condition", "Then")
    assert [o.display_name["en"] for o in effects["Term_08"].outcome.values()] == ["InTolerance", "Outcome"]
    assert {*SYMBOL_LABELS.values()} >= {t.display_name["en"] for t in effects.values() if t.supplemental_semantic_ids}


def test_a_product_declares_the_state_of_its_units():
    from aas_model.product_template import Product
    from aas_model.submodel_templates.knowledge import Knowledge, StateVariable, StateVariableInitial
    from aas_model.submodel_templates.variables import Variables

    product = Product(id_short="DemoVialAAS", variables=Variables(id_short="Variables", Knowledge=Knowledge(
        variable={"ContentVolume": StateVariable(
            supplemental_semantic_ids=[f"{LAB}ContentVolume"],
            Initial=StateVariableInitial(value="0.0", value_type="xs:double"))},
    )))
    restored = Product.model_validate_json(product.model_dump_json())
    assert restored.variables.Knowledge.variable["ContentVolume"].Initial.value == "0.0"
    store = build_from_model(restored)
    variables = next(s for s in store if isinstance(s, model.Submodel) and s.id_short == "Variables")
    assert variables.id.endswith("/submodels/Variables")
    assert [e.id_short for e in variables.submodel_element] == ["Knowledge"]       # a product type's Variables
    assert {e.id_short for e in variables.get_referable("Knowledge").value} == {"ContentVolume", "Target"}


def test_the_planar_table_offers_its_packml_commands_and_reports_its_state_and_mode():
    """D64: the line brings the table up after a restart (its Reset and Start reach the shuttles), and sees its state."""
    from aas_model.resource_instances.systems.planar_table import planar_table
    table = planar_table()
    containers = table.capability_description.CapabilitySet[MODULE_CONTROL].CapabilityContainer
    assert set(containers) == {"Clearing", "Resetting", "Starting", "ToMaintenance", "ToProduction"}
    for container in containers.values():
        (realized,) = container.CapabilityRelations.CapabilityRealizedBy.values()
        assert realized.second.key[-1].value in table.skills.Skill
    assert {"PackMLState", "UnitMode", "OccupiedBy"} <= set(type(table).knowledge())
    (state,) = [m for m in table.asset_interfaces_mapping_configuration.MappingConfigurations.value
                if m.id_short == "ModuleState"]
    assert {sink.SinkId.value for sink in state.Sinks.value} >= {"PackMLState", "UnitMode"}


def test_going_into_maintenance_is_no_way_for_a_plan_to_give_up_a_claim():
    """D66: the device frees the claim of the task that failed, which the store observes; a plan may not count on it: with
    Stopping it was the cheapest end of a production plan, the vial left on the shuttle (22 Dec)."""
    containers = FACTORIES["PlanarShuttle1"]().capability_description.CapabilitySet[MODULE_CONTROL].CapabilityContainer
    ends = lambda name: [(operator_name(t), t.Term_00.supplemental_semantic_ids[0].removeprefix(LAB))   # noqa: E731
                         for t in containers[name].CapabilityRelations.EffectSet.End.term.values()]
    assert ends("ToMaintenance") == [("assign", "UnitMode")]
    assert ends("ToProduction") == [("assign", "UnitMode")]


def test_building_one_aas_leaves_what_names_this_aas_open_for_the_next():
    """Ids are resolved in place: a formula's reference to its own AAS is its own copy, not the constant every AAS shares."""
    from aas_model.id_injector import inject_ids
    from aas_model.resource_instances.modules.filling_module import filling_module
    from aas_model.submodel_templates.execution import THIS_AAS
    inject_ids(filling_module())
    assert THIS_AAS.key[0].value == "{aas_id}"
