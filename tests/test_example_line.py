"""The filling module and the 2 mL vial: the execution model on real instances, built together as one line."""

from __future__ import annotations

import json
import math

import pytest
from basyx.aas import model

from call_reference import _subject_index, subject_references

from aas_model import build_from_model
from aas_model.submodel_templates.execution import SYMBOL_NAMES
from aas_model.constants import (
    EXECUTION_AND, EXECUTION_OR, EXECUTION_DURING, EXECUTION_EFFECT, EXECUTION_FLUENT, EXECUTION_NOT, EXECUTION_ONE_OF, EXECUTION_RELATION,
    EXECUTION_SUBJECT, EXECUTION_TERM_FORMULA, EXECUTION_TERM_VALUE_REFERENCE, LAB,
    STATE_VARIABLE, TYPE_AAS,
)
from aas_model.batch_instances import BATCH_FACTORIES
from aas_model.product_instances import PRODUCT_FACTORIES
from aas_model.resource_instances.modules import MODULE_FACTORIES
from aas_model.resource_instances.systems.planar_table import planar_table

# The planar table too: the filling module's base is relative to its TableBase (the line's frame).

FACTORIES = {**MODULE_FACTORIES, **PRODUCT_FACTORIES, **BATCH_FACTORIES, "PlanarTable": planar_table}


def _store() -> model.DictIdentifiableStore:
    """Every AAS of the example and the Type AASs built into one store, so references across them resolve (draft 10: an
    Argument reads a subject's element in its type)."""
    from aas_model.types import TYPES, build_type

    store = model.DictIdentifiableStore()
    for factory in FACTORIES.values():
        for identifiable in build_from_model(factory()):
            store.add(identifiable)
    for name in TYPES:
        for identifiable in build_type(name):
            store.add(identifiable)
    return store


def _references(element):
    """Every model reference below an element: ReferenceElement values and both ends of a relationship."""
    if isinstance(element, model.ReferenceElement) and isinstance(element.value, model.ModelReference):
        yield element.value
    if isinstance(element, model.RelationshipElement):
        yield from (end for end in (element.first, element.second) if isinstance(end, model.ModelReference))
    if isinstance(element, (model.SubmodelElementCollection, model.SubmodelElementList)):
        for child in element.value:
            yield from _references(child)


def _submodel(store, aas_id: str, id_short: str) -> model.Submodel:
    return store.get_item(f"{aas_id}/submodels/{id_short}")


def _knowledge(store, aas_id: str) -> list:
    """The state variables an AAS declares: the elements of its Variables/Knowledge but its Target."""
    knowledge = _submodel(store, aas_id, "Variables").get_referable("Knowledge")
    return [element for element in knowledge.value if _semantic_id(element) == STATE_VARIABLE]


def _semantic_id(element) -> str:
    return element.semantic_id.key[0].value if element.semantic_id else ""


def _meaning(element) -> str | None:
    return element.supplemental_semantic_id[0].key[0].value if element.supplemental_semantic_id else None


def _has(element, path: str) -> bool:
    try:
        element.get_referable(path.split("/"))
        return True
    except KeyError:
        return False


def _terms(container, kind: str):
    """A capability's top-level terms of its ConditionSet or EffectSet: (Pre / Invariant / ... / End, term)."""
    if not _has(container, f"CapabilityRelations/{kind}"):
        return
    for section in container.get_referable(["CapabilityRelations", kind]).value:
        for term in section.value:
            yield section.id_short, term


def _fluent(term):
    """The Fluent a term is about: a bare Fluent itself, a relation's or an effect's first child."""
    return term if _semantic_id(term) == EXECUTION_FLUENT else term.get_referable("Term_00")


def _term_meaning(term) -> str | None:
    """The meaning of the property a relation, effect or Fluent is about."""
    return _meaning(_fluent(term))


def _operator(term) -> str:
    """The name of the operator symbol a relation or effect carries as its supplemental semantic id."""
    return next(SYMBOL_NAMES[i.key[0].value] for i in term.supplemental_semantic_id if i.key[0].value in SYMBOL_NAMES)


def _operand(term):
    """A relation's or effect's second child, if it has one."""
    return next((e for e in term.value if e.id_short == "Term_01"), None)


def _subject(store, term):
    return _fluent(term).get_referable("Subject").value.resolve(store)


PRODUCT_TYPES = {f"{TYPE_AAS}Product", f"{TYPE_AAS}LiquidProduct"}


def _is_unit(subject) -> bool:
    """A subject that stands for a unit of a product: an external reference to a product type (draft 10); a subject by name
    is its container (D75)."""
    if isinstance(subject, model.SubmodelElementCollection) and subject.parent.id_short == "SubjectSet":
        subject = subject.get_referable("Subject")
    return isinstance(subject, model.ReferenceElement) and isinstance(subject.value, model.ExternalReference) and subject.value.key[0].value in PRODUCT_TYPES


def _absolute_z(store, coordinate) -> float:
    """A coordinate's Z in the root's frame, composed along its RelativeTo chain (the line's poses have no roll or
    pitch, so the Zs add up)."""
    z = 0.0
    while coordinate is not None:
        z += float(coordinate.get_referable("Z").value)
        relative = next((e for e in coordinate.value if e.id_short == "RelativeTo"), None)
        coordinate = relative.value.resolve(store) if relative is not None and relative.value is not None else None
    return z


def _shuttle_mount_z() -> float:
    """The face a unit stands on, on the lab's planar shuttles: their Mount's Z (above a mover at the table's Z, 0)."""
    from aas_model.resource_instances.transport.planar_shuttle import planar_shuttle_1
    return float(planar_shuttle_1().variables.Measurements.value["Coordinates"].coordinate["Mount"].Z.value)


def _formula(term):
    """A relation's or effect's Formula operand: its Text and its Arguments (draft 10: inside the Formula)."""
    formula = _operand(term)
    return formula.get_referable("Text").value, list(formula.get_referable("Arguments").value)


def _asset(store, subject):
    """The AAS a subject is (Self, a component), or None for one only known at run time."""
    if isinstance(subject, model.SubmodelElementCollection):                                  # a subject by name (D75)
        subject = subject.get_referable("Subject")
    return subject.value.resolve(store) if isinstance(subject.value, model.ModelReference) else None


@pytest.mark.parametrize("name", sorted(FACTORIES))
def test_each_instance_reads_back_from_its_json(name):
    made = FACTORIES[name]()
    again = type(made).model_validate_json(made.model_dump_json())
    assert json.loads(again.model_dump_json()) == json.loads(made.model_dump_json())


def test_every_reference_of_the_capabilities_resolves_in_the_line():
    """The module's and the components' capabilities, which name each other across their AASs."""
    from aas_model.resource_instances.modules.filling_module import LINEAR_AXIS, MODULE, PUMP, SCALE

    store = _store()
    references = [ref for aas_id in (MODULE, LINEAR_AXIS, PUMP, SCALE)
                  for capability_set in _submodel(store, aas_id, "CapabilityDescription").submodel_element
                  for container in capability_set.value for ref in _references(container)]
    unresolved = [ref for ref in references if ref.resolve(store) is None]
    assert len(references) > 50 and not unresolved


def test_each_component_offers_its_capability_and_the_module_specializes_it():
    from aas_model.resource_instances.modules.filling_module import LINEAR_AXIS, MODULE, PUMP, SCALE

    store = _store()
    for aas_id, name in ((LINEAR_AXIS, "Positioning"), (PUMP, "Dosing"), (SCALE, "Weighing")):
        own = _submodel(store, aas_id, "CapabilityDescription").get_referable(["AuxiliaryCapabilities", name])
        realized = own.get_referable(["CapabilityRelations", "RealizedBy"]).second.resolve(store)
        assert realized.id_short in ("MoveAxis", "Dispense", "Weigh")
        here = _submodel(store, MODULE, "CapabilityDescription").get_referable(["AuxiliaryCapabilities", name])
        general = here.get_referable(["CapabilityRelations", "GeneralizedBySet", "GeneralizedBy"]).second
        assert general.resolve(store) is own.get_referable("Capability")
    assert {s.id_short for s in _submodel(store, MODULE, "CapabilityDescription").submodel_element} == {
        "OfferedCapabilities", "AuxiliaryCapabilities", "ModuleControl"}


def test_conditions_and_effects_are_term_trees_in_the_capability_relations():
    """ConditionSet (Pre, Invariant, Post) and EffectSet (Start, During, End) beside 02020's relations, the SubjectSet beside them;
    02020's ConstraintSet is left as IDTA has it, unused."""
    from aas_model.resource_instances.modules.filling_module import MODULE

    store = _store()
    description = _submodel(store, MODULE, "CapabilityDescription")
    dosing = description.get_referable(["AuxiliaryCapabilities", "Dosing"])
    relations = dosing.get_referable("CapabilityRelations")
    assert dosing.get_referable("SubjectSet")
    assert {e.id_short for e in relations.value} >= {"ConditionSet", "EffectSet", "RealizedBy"}
    assert not _has(relations, "ConstraintSet")
    rim = relations.get_referable(["ConditionSet", "Invariant", "Term_00"])
    assert _semantic_id(rim) == EXECUTION_RELATION and _term_meaning(rim) == f"{LAB}Position"
    assert _operator(rim) == "geq" and rim.display_name["en"] == "GreaterOrEqual"          # its operator as a word
    assert rim.get_referable("Term_00").display_name["en"] == "Position"                  # the Fluent: its property's label
    assert rim.get_referable(["Term_00", "Subject"]).display_name["en"] == "Needle axis"  # a reference: what it references
    # Draft 10: a typed formula, named after its quantity, its Arguments inside it, each first whose and second what.
    formula = rim.get_referable("Term_01")
    assert formula.display_name["en"] == "Highest needle position in the container" and _meaning(formula) == f"{LAB}Position"
    assert [(q.type, q.value) for q in formula.qualifier] == [("Unit", "mm")]
    assert formula.get_referable("Arguments").display_name["en"] == "Arguments"
    assert _subject(store, rim).display_name["en"] == "Needle axis"
    text, arguments = _formula(rim)
    assert text == "$0 - $1 - $2 + $3"
    assert [a.display_name["en"] for a in arguments] == ["AxisOrigin", "Mount", "RimHeight", "InsertDepth"]
    origin, mount, rim_height, _ = arguments
    assert rim_height.first.resolve(store).display_name["en"] == "Container under the needle"
    assert rim_height.second.resolve(store).id_short == "RimHeight" and _meaning(rim_height) == f"{LAB}RimHeight"
    assert rim_height.second.key[0].value == f"{TYPE_AAS}LiquidProduct/submodels/Variables"   # through its type
    assert mount.first.resolve(store).display_name["en"] == "Shuttle holding it" and _meaning(mount) == f"{LAB}AbsoluteZ"
    assert mount.second.resolve(store).id_short == "Mount" and mount.second.key[0].value.startswith(f"{TYPE_AAS}Shuttle/")
    assert origin.second.resolve(store).id_short == "LinearAxisOrigin" and _meaning(origin) == f"{LAB}AbsoluteZ"

    during = relations.get_referable(["EffectSet", "During"])
    assert _semantic_id(during) == EXECUTION_DURING
    immersion = during.get_referable("Term_00")
    assert _semantic_id(immersion) == EXECUTION_EFFECT and _term_meaning(immersion) == f"{LAB}OutletImmersion"
    assert {use.display_name["en"]: _meaning(use) for use in _formula(immersion)[1]} == {
        "Position": f"{LAB}Position", "AxisOrigin": f"{LAB}AbsoluteZ", "Mount": f"{LAB}AbsoluteZ",
        "InnerBottomHeight": f"{LAB}InnerBottomHeight", "ContentVolume": f"{LAB}ContentVolume",
        "InnerDiameter": f"{LAB}InnerDiameter"}
    weighing = description.get_referable(["AuxiliaryCapabilities", "Weighing"])
    assert sorted((when, _operator(t)) for when, t in _terms(weighing, "ConditionSet")) == [
        ("Invariant", "unchanged"), ("Pre", "eq")]


def test_a_primitives_conditions_are_term_trees_over_its_resources_own_knowledge():
    """ARSO 0.16: a primitive's Conditions are the execution model's terms (Subjects, Pre, Invariant, Post), not ST strings. Item 0
    of its Subjects is its own AAS; each Fluent reads a variable its resource's Knowledge declares; an operand is a Value or a
    Formula over its Start Operation's inputs (``ABS(ActualPosition - Position) < 0.001`` as two linear relations)."""
    from aas_model.resource_instances.modules.filling_module import LINEAR_AXIS

    store = _store()
    skills = _submodel(store, LINEAR_AXIS, "Skills")
    declared = {_meaning(v) for v in _knowledge(store, LINEAR_AXIS)}
    move = skills.get_referable(["MoveAxis", "Conditions"])
    assert {e.id_short for e in move.value} == {"Subjects", "Pre", "Post"}
    assert move.get_referable("Subjects").value[0].value.key[0].value == LINEAR_AXIS        # the axis itself
    post = list(move.get_referable("Post").value)
    assert [(_term_meaning(t), _operator(t)) for t in post] == [
        (f"{LAB}Moving", "eq"), (f"{LAB}Position", "gt"), (f"{LAB}Position", "lt")]
    for term in post:
        assert _subject(store, term).display_name["en"] == "This axis" and _term_meaning(term) in declared
    assert [_formula(t)[0] for t in post[1:]] == ["$0 - 0.001", "$0 + 0.001"]
    assert _formula(post[1])[1][0].second.resolve(store).id_short == "Position"           # MoveAxis's input
    home = [(_term_meaning(t), _operator(t)) for t in skills.get_referable(["Home", "Conditions", "Post"]).value]
    assert home == [(f"{LAB}AtHome", "eq")] and f"{LAB}Referenced" in declared


def test_subjects_are_an_aas_or_the_semantic_id_of_what_they_stand_for():
    from aas_model.resource_instances.modules.filling_module import LINEAR_AXIS, MODULE

    store = _store()
    subjects = _submodel(store, MODULE, "CapabilityDescription").get_referable(
        ["AuxiliaryCapabilities", "Dosing", "SubjectSet"])
    axis, unit, shuttle = (subjects.get_referable([name, "Subject"]) for name in ("Axis", "Unit", "Shuttle"))
    assert {_semantic_id(s) for s in (axis, unit, shuttle)} == {EXECUTION_SUBJECT}
    assert [subjects.get_referable(name).display_name["en"] for name in ("Axis", "Unit", "Shuttle")] == ["Needle axis", "Container under the needle",
                                                              "Shuttle holding it"]
    assert _asset(store, axis).id == LINEAR_AXIS                                       # one particular asset
    assert _is_unit(unit) and _asset(store, unit) is None                              # known only at run time
    assert unit.value.key[0].value == f"{TYPE_AAS}LiquidProduct"                       # draft 10: the Type AAS of its kind
    assert shuttle.value.key[0].value == f"{TYPE_AAS}Shuttle" and _asset(store, shuttle) is None
    own = _submodel(store, LINEAR_AXIS, "CapabilityDescription").get_referable(
        ["AuxiliaryCapabilities", "Positioning", "SubjectSet", "Resource", "Subject"])
    assert _asset(store, own).id == LINEAR_AXIS                                        # Self: its own AAS


def test_every_capability_the_tree_runs_has_a_call_and_the_skill_is_the_devices_alone():
    """A capability realized by a skill the behaviour tree invokes carries a SkillInvocation (D40), and that
    skill's Operation holds only what the device's action takes and answers; a capability realized by a primitive,
    which its module runs, has none. Each capability is realized by exactly one skill."""
    store, translated, primitives = _store(), set(), set()
    for container in _module_containers(store, every=True):
        relations = container.get_referable("CapabilityRelations")
        (realized_by,) = [e for e in relations.value if isinstance(e, model.RelationshipElement)
                          and e.id_short.startswith("RealizedBy")]
        skill = realized_by.second.resolve(store)
        operation = skill.get_referable(["Start", "Start"])
        assert not any(isinstance(v, model.SubmodelElementCollection) for v in operation.input_variable)
        if any(r.key[0].value.endswith("/Primitive") for r in skill.supplemental_semantic_id):
            assert not _has(container, "CapabilityRelations/SkillInvocation"), container.id_short
            primitives.add(skill.id_short)
            continue
        assert _has(container, "CapabilityRelations/SkillInvocation"), container.id_short
        translated.add(skill.id_short)
    assert translated == {"Filling", "Occupy", "Release"} and primitives == {"MoveAxis", "Dispense", "Weigh"}


def _state_sinks(store, aas: str) -> dict:
    """Which mapping of an AAS's AIMC sinks into each of its state variables (by idShort): its observed state."""
    sunk: dict = {}
    aimc = _submodel(store, aas, "AssetInterfacesMappingConfiguration")
    for mapping in aimc.get_referable("MappingConfigurations").value:
        for sink in mapping.get_referable("Sinks").value:
            target = sink.get_referable("Sink").value.resolve(store)
            if _semantic_id(target) == STATE_VARIABLE:
                assert target.id_short not in sunk, f"{target.id_short}: sunk by two mappings"
                sunk[target.id_short] = mapping
    return sunk


def test_every_state_variable_is_typed_and_a_resources_names_its_subject():
    """A StateVariable carries its meaning's value type and cardinality; a resource's names its subject (its own AAS,
    or an element of it), which resolves; a product type's are about each unit and name none."""
    from aas_model.product_instances.dual_chamber import dual_chamber_syringe
    from aas_model.product_instances.vial_2ml import AAS_ID as VIAL
    from aas_model.resource_instances import RESOURCE_FACTORIES

    DUAL = dual_chamber_syringe().id
    store = _store()
    for identifiable in build_from_model(RESOURCE_FACTORIES["PlanarShuttle1"]()):
        store.add(identifiable)
    checked = 0
    for submodel in store:
        if not isinstance(submodel, model.Submodel) or submodel.id_short != "Variables" or not _has(submodel, "Knowledge") \
                or submodel.id.startswith(TYPE_AAS):          # a Type AAS declares, its instances name their subjects
            continue
        for variable in submodel.get_referable("Knowledge").value:
            if _semantic_id(variable) != STATE_VARIABLE:
                continue
            named = {e.id_short: e for e in variable.value}
            assert named["ValueType"].value in {"number", "boolean", "string", "reference"}, variable.id_short
            assert named["Cardinality"].value in {"single", "set"}, variable.id_short
            if submodel.id.startswith((VIAL, DUAL)):
                assert "Subject" not in named, variable.id_short
            else:
                reference, owner = named["Subject"].value, submodel.id.split("/submodels/")[0]
                assert reference.resolve(store) is not None, variable.id_short
                assert reference.key[0].value == owner or reference.key[0].value.startswith(owner + "/submodels/")
            checked += 1
    assert checked >= 20


def test_places_and_shuttles_project_their_positions_and_location_is_derived():
    """Linked projections (D36): the state store is one more sink of a mapping. The filling module's Fill
    mapping composes the coordinate with the base it is relative to into the fill point's position; the shuttle's
    Location mapping sinks its reported position beside the series row, its module-state mapping who it serves. The
    shuttle's Location is derived from the positions by query, never sunk."""
    from aas_model.resource_instances import RESOURCE_FACTORIES
    from aas_model.resource_instances.modules.filling_module import MODULE

    store = _store()
    shuttle = RESOURCE_FACTORIES["PlanarShuttle1"]()
    for identifiable in build_from_model(shuttle):
        store.add(identifiable)

    def variables(aas: str) -> dict:
        return {_meaning(v): v for v in _knowledge(store, aas)}

    place, sunk = variables(MODULE), _state_sinks(store, MODULE)
    for axis in ("X", "Y", "Yaw"):
        projected = place[f"{LAB}Absolute{axis}"]
        mapping = sunk[projected.id_short]
        sources = {s.get_referable("SourceId").value: s.get_referable("Source").value.resolve(store)
                   for s in mapping.get_referable("Sources").value}
        assert {_meaning(c) for c in sources.values()} == {f"{LAB}ProcessingPoint", f"{LAB}ModuleBase"}
        assert projected.get_referable("Subject").value.resolve(store) is sources["Fill"]  # the place
    own, sunk = variables(shuttle.id), _state_sinks(store, shuttle.id)
    def sink_ids(mapping) -> set:
        return {s.get_referable("SinkId").value for s in mapping.get_referable("Sinks").value}

    assert sunk["X"] is sunk["Y"] is sunk["Yaw"] and sink_ids(sunk["X"]) == {"Live", "X", "Y", "Yaw"}    # beside the series row
    assert sink_ids(sunk["OccupiedBy"]) == {"Live", "OccupiedBy", "PackMLState", "UnitMode"}  # beside the row (D64)
    location = own[f"{LAB}Location"]
    assert location.id_short not in sunk and not any(e.id_short == "Initial" for e in location.value)  # derived


def test_every_term_has_a_generated_display_name_and_says_what_it_states_in_its_description():
    store, terms = _store(), 0
    for container in _module_containers(store, every=True):
        for kind in ("ConditionSet", "EffectSet"):
            for _, term in _terms(container, kind):
                assert term.display_name and term.display_name.get("en"), (container.id_short, term.id_short)
                if _semantic_id(term) in (EXECUTION_RELATION, EXECUTION_EFFECT):
                    from aas_model.constants import SYMBOL_LABELS
                    assert term.description and term.display_name["en"] in SYMBOL_LABELS.values()
                    assert term.get_referable("Term_00").display_name["en"] == _term_meaning(term).rsplit("/", 1)[-1]
                terms += 1
    assert terms == 35


def test_display_names_are_generated_from_the_terms():
    from aas_model.resource_instances.modules.filling_module import MODULE

    store = _store()
    description = _submodel(store, MODULE, "CapabilityDescription")
    filling = description.get_referable(["OfferedCapabilities", "Filling", "CapabilityRelations"])
    end = {t.id_short: t for t in filling.get_referable(["EffectSet", "End"]).value}
    assert [end[k].display_name["en"] for k in sorted(end)] == [
        "Assign", "Assign", "Assign", "OneOf", "Decrease", "Add"]
    assert end["Term_04"].description["en"] == "Liquid used as weighed"
    assert end["Term_04"].get_referable("Term_00").display_name["en"] == "MaterialAmount"
    (used,) = filling.get_referable(["EffectSet", "Start"]).value
    assert (used.display_name["en"], used.description["en"]) == ("Decrease", "Liquid used")
    assert end["Term_00"].description["en"] == "Unit holds the fill volume"          # what the author says, kept
    assert end["Term_00"].get_referable("Term_00").display_name["en"] == "ContentVolume"
    assert end["Term_00"].get_referable(["Term_00", "Subject"]).display_name["en"] == "Unit being filled"
    assert end["Term_00"].get_referable("Term_01").display_name["en"] == "Required fill volume"
    assert end["Term_01"].get_referable("Term_01").display_name["en"] == "Weight"      # the Operation variable's idShort
    assert end["Term_02"].get_referable("Term_01").display_name["en"] == "True"         # a literal: its value as text
    dosing = description.get_referable(["AuxiliaryCapabilities", "Dosing", "CapabilityRelations"])
    assert dosing.get_referable(["ConditionSet", "Pre", "Term_00"]).display_name["en"] == "GreaterOrEqual"
    assert dosing.get_referable(["ConditionSet", "Pre", "Term_00", "Term_01"]).display_name["en"] == "FillPosition"
    weighing = description.get_referable(["AuxiliaryCapabilities", "Weighing", "CapabilityRelations"])
    assert weighing.get_referable(["ConditionSet", "Invariant", "Term_00"]).display_name["en"] == "Unchanged"


def test_the_offered_filling_is_derived_and_bound_to_its_skill():
    from aas_model.resource_instances.modules.filling_module import MODULE

    store = _store()
    filling = _submodel(store, MODULE, "CapabilityDescription").get_referable(["OfferedCapabilities", "Filling"])
    assert _is_unit(filling.get_referable(["SubjectSet", "Unit", "Subject"]))
    effects = {_term_meaning(term): (when, term) for when, term in _terms(filling, "EffectSet")
               if _semantic_id(term) == EXECUTION_EFFECT}
    assert {when for when, _ in effects.values()} == {"End"}
    assert [_term_meaning(term) for when, term in _terms(filling, "EffectSet") if when == "Start"] == [f"{LAB}MaterialAmount"]
    # What it put in, whatever was in the unit before (D91): the volume the product requires, no increase.
    assert _operator(effects[f"{LAB}ContentVolume"][1]) == "assign" and not _has(effects[f"{LAB}ContentVolume"][1], "Rate")
    # Pre: open, enough liquid left, this liquid not in it yet; Invariant: on the shuttle under the needle, served by the module (draft 10: custody
    # at the shuttle).
    assert sorted(when for when, _ in _terms(filling, "ConditionSet")) == ["Invariant"] * 4 + ["Pre"] * 3
    parts = filling.get_referable(["CapabilityRelations", "ComposedOfSet", "ComposedOf"])
    assert {part.second.resolve(store).parent.id_short for part in parts.value
            if isinstance(part, model.RelationshipElement)} == {"Positioning", "Dosing", "Weighing"}


def _unit_properties(store, element) -> set:
    """The meanings of what the terms and Arguments below an element say of a unit."""
    found = set()
    if isinstance(element, model.SubmodelElementCollection):
        subject = next((e for e in element.value if e.id_short == "Subject"), None)
        if subject is not None and isinstance(subject.value, model.ModelReference) and _is_unit(subject.value.resolve(store)):
            found.add(_meaning(element))
        for child in element.value:
            found |= _unit_properties(store, child)
    elif isinstance(element, model.SubmodelElementList):
        for child in element.value:
            found |= _unit_properties(store, child)
    elif isinstance(element, model.RelationshipElement) and isinstance(element.first, model.ModelReference) \
            and _meaning(element):                                       # an Argument reading a subject's element
        target = element.first.resolve(store)
        if isinstance(target, model.ReferenceElement) and _semantic_id(target) == EXECUTION_SUBJECT and _is_unit(target):
            found.add(_meaning(element))
    return found


def test_the_vial_declares_what_the_module_reads_of_its_units():
    """Every property of a unit a capability of the line names is declared by the vial."""
    from aas_model.product_instances.vial_2ml import AAS_ID

    store = _store()
    declared = {_meaning(v) for v in _knowledge(store, AAS_ID)}
    named = set()
    for container in _module_containers(store, every=True):
        named |= _unit_properties(store, container)
    assert named and named <= declared, named - declared


# ── A module's capability specializes its components' and never widens them ─────────────────────────────────────

SPECIALIZES = ("/CapabilityGeneralizedBy/", "/CapabilityComposedOf/")   # the relations whose second is more general


def _stated(container) -> dict:
    """A capability's properties as meaning -> (lowest, highest); a list of choices is left out."""
    found = {}
    for property_container in (container.get_referable("PropertySet").value if _has(container, "PropertySet")
                               else ()):
        value = property_container.get_referable("Value")
        if isinstance(value, model.Range):
            found[_meaning(value)] = (float(value.min), float(value.max))
        elif isinstance(value, model.Property) and value.value is not None:
            found[_meaning(value)] = (float(value.value), float(value.value))
    return found


def _more_general(store, container) -> list:
    """The capability containers a container specializes or is composed of, all the way up."""
    found, stack = [], list(container.get_referable("CapabilityRelations").value)
    while stack:
        element = stack.pop()
        if isinstance(element, model.SubmodelElementCollection):
            stack.extend(element.value)
        elif isinstance(element, model.RelationshipElement) and any(s in _semantic_id(element) for s in SPECIALIZES):
            general = element.second.resolve(store).parent
            found += [general, *_more_general(store, general)]
    return found


def _module_containers(store, every: bool = False):
    """The module's capability containers (with ``every``, the components' too)."""
    from aas_model.resource_instances.modules.filling_module import LINEAR_AXIS, MODULE, PUMP, SCALE

    return [container for aas_id in ((MODULE, LINEAR_AXIS, PUMP, SCALE) if every else (MODULE,))
            for capability_set in _submodel(store, aas_id, "CapabilityDescription").submodel_element
            for container in capability_set.value]


def test_the_module_states_its_capabilities_within_what_their_components_offer():
    """A value the module states for a property is one the capability it specializes, or is made of, allows."""
    store, compared = _store(), []
    for container in _module_containers(store):
        for general in _more_general(store, container):
            offered = _stated(general)
            for meaning, (low, high) in _stated(container).items():
                if meaning in offered:
                    compared.append((container.id_short, meaning))
                    assert offered[meaning][0] <= low and high <= offered[meaning][1], (container.id_short, meaning)
    assert ("Filling", f"{LAB}FillVolume") in compared


def _top_level(term):
    """A term, or the terms of an And, all the way down."""
    if _semantic_id(term) == EXECUTION_AND:
        for child in term.value:
            yield from _top_level(child)
    elif _semantic_id(term) in (EXECUTION_RELATION, EXECUTION_EFFECT, EXECUTION_FLUENT):
        yield term


def _said(store, container) -> dict:
    """What a capability says of each property: (ConditionSet or EffectSet, Pre / ... / End, meaning) -> its bound."""
    said = {}
    for kind in ("ConditionSet", "EffectSet"):
        for when, root in _terms(container, kind):
            for term in _top_level(root):
                said[(kind, when, _term_meaning(term))] = _bound(term)
    return said


def _bound(term) -> tuple:
    """What a term holds: its operator and value, formula or reference."""
    if _semantic_id(term) == EXECUTION_FLUENT:
        return "holds", None
    target = _operand(term)
    return _operator(term), target.value if isinstance(target, model.Property) else str(target.value) \
        if target else None


def test_the_module_adds_to_its_components_conditions_and_effects_and_never_restates_them_otherwise():
    """What the component's capability says of a property holds in the module as it is: restated, it is the same."""
    store, specialized = _store(), 0
    for container in _module_containers(store):
        relations = container.get_referable("CapabilityRelations")
        if not _has(relations, "GeneralizedBySet"):
            continue
        general = relations.get_referable(["GeneralizedBySet", "GeneralizedBy"]).second.resolve(store).parent
        realized = [c.get_referable(["CapabilityRelations", "RealizedBy"]).second.resolve(store)
                    for c in (container, general)]
        assert realized[0] is realized[1], container.id_short      # carried out by the same primitive
        specialized += 1
        own = _said(store, general)
        for key, bound in _said(store, container).items():
            if key in own:
                assert bound == own[key], (container.id_short, key)
    assert specialized == 3


def _component_offers(store, aas) -> dict:
    """What a component offers, over all its capabilities."""
    offered = {}
    for capability_set in _submodel(store, aas.id, "CapabilityDescription").submodel_element:
        for container in capability_set.value:
            offered |= _stated(container)
    return offered


def _evaluate(store, term, unit: dict) -> float:
    """A condition's bound as a number: its value, the property it references, or its formula over its Arguments (a
    unit's property, a Use naming the unit, at the vial's declared value)."""
    operand = _operand(term)
    if _semantic_id(operand) == EXECUTION_TERM_VALUE_REFERENCE:
        return float(operand.value.resolve(store).value)
    if _semantic_id(operand) != EXECUTION_TERM_FORMULA:
        return float(operand.value)
    text, arguments = _formula(term)
    values = {}
    for index, use in enumerate(arguments):
        used = use.second.resolve(store)
        if _meaning(use) == f"{LAB}AbsoluteZ" and used.id_short == "Mount":   # the mount of the shuttle holding it
            values[f"a{index}"] = _shuttle_mount_z()
        elif _meaning(use) == f"{LAB}AbsoluteZ":               # a coordinate: its absolute Z
            values[f"a{index}"] = _absolute_z(store, used)
        elif _semantic_id(used) == STATE_VARIABLE:            # a unit's state, through its type: the vial's value
            values[f"a{index}"] = unit[_meaning(use)]
        else:
            values[f"a{index}"] = float(used.value)
    return eval(text.replace("$", "a"), {"__builtins__": {}}, {"pi": math.pi, **values})


SATISFIABLE = {"eq": lambda low, high, b: low <= b <= high, "lt": lambda low, high, b: low < b,
               "leq": lambda low, high, b: low <= b, "gt": lambda low, high, b: high > b,
               "geq": lambda low, high, b: high >= b}


def test_the_modules_conditions_on_a_component_leave_it_room_within_what_it_offers():
    """Each condition the module sets on a component's property, at the vial's dimensions, is one the component can
    meet: the fill position and the weighing position are within the axis's travel."""
    from aas_model.product_instances.vial_2ml import AAS_ID
    from aas_model.resource_instances.modules.filling_module import MODULE

    store, checked = _store(), []
    unit = {_meaning(v): float(v.get_referable("Initial").value)
            for v in _knowledge(store, AAS_ID) if _has(v, "Initial")}
    for container in _module_containers(store):
        for when, root in _terms(container, "ConditionSet"):
            for term in _top_level(root):
                component = _asset(store, _subject(store, term))
                operator = _operator(term)
                if not isinstance(component, model.AssetAdministrationShell) or component.id == MODULE \
                        or operator not in SATISFIABLE:
                    continue
                low, high = _component_offers(store, component)[_term_meaning(term)]
                bound = _evaluate(store, term, unit)
                assert SATISFIABLE[operator](low, high, bound), (container.id_short, when, operator, bound)
                checked.append((container.id_short, when))
    assert sorted(checked) == [("Dosing", "Invariant"), ("Dosing", "Pre"), ("Positioning", "Invariant"),
                               ("Weighing", "Pre")]


# ── The predicates fit together: move, receive, fill ────────────────────────────────────────────────────────────

def _reference_key(reference) -> str:
    """An identity for what a reference names: its keys, joined."""
    return "/".join(key.value for key in reference.key)


class _Ground:
    """Applies a capability, grounded on concrete subjects, to a symbolic state: (identity, meaning) -> value."""

    def __init__(self, store, state: dict):
        self.store, self.state = store, state

    def _identity(self, subjects, grounding: list, reference) -> str:
        """Who a term's subject reference names: the call's grounding at the subject's place."""
        return grounding[_subject_index(reference, self.store)]

    @staticmethod
    def _check_grounding(subjects, grounding: list) -> None:
        """One entry per subject, in order; a subject the capability fixes is given as it states it."""
        assert len(grounding) == len(subjects)
        for subject, given in zip(subjects, grounding):
            if isinstance(subject.value, model.ModelReference):
                assert given == _reference_key(subject.value)

    @staticmethod
    def _literal(prop):
        if isinstance(prop.value, bool):
            return prop.value
        try:
            return float(prop.value)
        except ValueError:
            return str(prop.value)                                          # a URI: lab:InTolerance

    def holds(self, goal, grounding: list) -> bool:
        """Whether a goal's condition holds for the subjects it is grounded on."""
        subjects = goal.get_referable("Subjects").value
        return all(self._holds(subjects, grounding, term, {}) for term in goal.get_referable("Condition").value)

    def _key(self, subjects, grounding: list, term) -> tuple:
        fluent = _fluent(term)
        return self._identity(subjects, grounding, fluent.get_referable("Subject").value), _meaning(fluent)

    def _holds(self, subjects, grounding: list, term, parameters: dict) -> bool:
        """A bare Fluent holds where its boolean value is known true; a relation compares the Fluent with its operand."""
        if _semantic_id(term) == EXECUTION_NOT:                                  # holds where its one term does not
            (inner,) = term.get_referable("term").value if _has(term, "term") else term.value
            return not self._holds(subjects, grounding, inner, parameters)
        if _semantic_id(term) in (EXECUTION_AND, EXECUTION_OR):                # all of its terms, or one of them
            inner = term.get_referable("term").value if _has(term, "term") else term.value
            held = (self._holds(subjects, grounding, t, parameters) for t in inner)
            return all(held) if _semantic_id(term) == EXECUTION_AND else any(held)
        have = self.state.get(self._key(subjects, grounding, term))
        if _semantic_id(term) == EXECUTION_FLUENT:
            return have is True
        operator = _operator(term)
        want = self._operand(subjects, grounding, term, parameters) if operator != "unchanged" else have
        if operator in ("in", "notin"):                                       # of a set: nothing in it where nothing was said
            return (want in (have or set())) == (operator == "in")
        return {"eq": have == want, "lt": have is not None and have < want, "geq": have is not None and have >= want,
                "gt": have is not None and have > want, "unchanged": True}[operator]

    def _operand(self, subjects, grounding: list, term, parameters: dict):
        operand = _operand(term)
        if _semantic_id(operand) == EXECUTION_FLUENT:
            return self.state.get(self._key(subjects, grounding, operand))
        if _semantic_id(operand) == EXECUTION_TERM_FORMULA:
            text, arguments = _formula(term)
            values = {f"a{i}": self._referred(subjects, grounding, a.second, parameters) for i, a in enumerate(arguments)}
            return eval(text.replace("$", "a"), {"__builtins__": {}}, values)
        if _semantic_id(operand) != EXECUTION_TERM_VALUE_REFERENCE:
            return self._literal(operand)
        return self._referred(subjects, grounding, operand.value, parameters)

    def _referred(self, subjects, grounding: list, target, parameters: dict):
        if isinstance(target, model.ExternalReference):                           # a vocabulary individual (draft 9): its IRI
            return target.key[-1].value
        if target.key[-2].value in ("Subjects", "SubjectSet"):
            return self._identity(subjects, grounding, target)
        resolved = target.resolve(self.store)
        if resolved.id_short in parameters:
            return parameters[resolved.id_short]
        if not isinstance(resolved, (model.Property, model.Range)):          # an element as a value: a place
            return _reference_key(target)
        return self._literal(resolved)

    def apply(self, container, grounding: list, parameters: dict | None = None, outcome: str | None = None,
              fails: bool = False) -> None:
        """Checks Pre and Invariant, then applies the Start effects and, unless the call ``fails``, the End effects, those of
        ``outcome`` where they hold a OneOf (what the SkillInvocation's answer selected). Observed variables (OccupiedBy) are applied here as the DMP's mapping's next
        observation would show them."""
        parameters = parameters or {}
        subjects = subject_references(container)
        self._check_grounding(subjects, grounding)
        for when, term in _terms(container, "ConditionSet"):
            if when != "Pre" and when != "Invariant":
                continue
            assert self._holds(subjects, grounding, term, parameters), (
                f"{container.id_short}: {term.description['en']} ({term.display_name['en']})")
        for when, term in sorted(_terms(container, "EffectSet"), key=lambda found: found[0] != "Start"):
            if when not in ("Start", "End") or (fails and when == "End"):
                continue
            effects = [e for e in term.get_referable(outcome).value if e.id_short != "Condition"] \
                if _semantic_id(term) == EXECUTION_ONE_OF else [term]                      # D40: the Condition selects it
            for effect in effects:
                self._effect(subjects, grounding, effect, parameters)

    def _effect(self, subjects, grounding: list, term, parameters: dict) -> None:
        key, operator = self._key(subjects, grounding, term), _operator(term)
        if operator == "measured":
            self.state[key] = "known"
            return
        if operator == "clear":
            self.state.pop(key, None)
            return
        value = self._operand(subjects, grounding, term, parameters)
        if operator == "add":
            self.state[key] = {*(self.state.get(key) or ()), value}
        elif operator == "assign":
            self.state[key] = value
        else:
            self.state[key] = (self.state.get(key) or 0) + (value if operator == "increase" else -value)


def test_a_shuttle_brings_a_vial_the_module_takes_it_and_fills_it():
    """The line's predicates chain: each step's preconditions are what the steps before made true, matched by the
    properties' semantic ids and the subjects' identities. Occupying needs the vial on the shuttle and has the module
    serve it, wherever the shuttle waits (the planar controller queues them); MoveToPosition puts the shuttle at the
    filling module's Fill point; Filling needs the vial on that shuttle there, under the needle, served by the module
    (draft 10: custody stays at the shuttle)."""
    from aas_model.resource_instances import RESOURCE_FACTORIES
    from aas_model.batch_instances.vial_2ml_batch import AAS_ID as BATCH
    from aas_model.resource_instances.modules.filling_module import MODULE, FILL_POINT
    from aas_pydantic import Key, ModelReference

    store = _store()
    shuttle = RESOURCE_FACTORIES["PlanarShuttle1"]()
    for identifiable in build_from_model(shuttle):
        store.add(identifiable)
    vial, place = "urn:uuid:7f3a9c2e-5b1d-4e8a-9f60-2d4c8b1a0e57", _reference_key(ModelReference(key=FILL_POINT))
    task = "https://smartproductionlab.aau.dk/aas/Vial2mLProcess/tasks/1"    # the occupant: the vial's task (D50)
    state_initial = {(vial, f"{LAB}Weighed"): False, (vial, f"{LAB}Closed"): False}
    module = _submodel(store, MODULE, "CapabilityDescription")
    move = _submodel(store, shuttle.id, "CapabilityDescription").get_referable(["AuxiliaryCapabilities", "MoveToPosition"])
    state = {(vial, f"{LAB}HeldBy"): shuttle.id, (vial, f"{LAB}ContentVolume"): 0.0, **state_initial}
    for device in (shuttle.id, MODULE):                   # ready and in Production (D64); the shuttle counted empty, as the
        state[(device, f"{LAB}PackMLState")] = f"{LAB}PackMLExecute"      # example has no Loading put the vial on it
        state[(device, f"{LAB}UnitMode")] = f"{LAB}ProductionMode"
    state[(shuttle.id, f"{LAB}Occupancy")] = 0.0
    state[(shuttle.id, f"{LAB}Landed")] = False
    line = _Ground(store, state)

    # Each call's Grounding: who the capability's subjects are, in their order (fixed ones as the model states them).
    occupying = module.get_referable(["ModuleControl", "Occupying"])
    handover = [MODULE, shuttle.id, vial, task]
    line.apply(occupying, handover)                                         # the module serves the vial's task
    assert state[(vial, f"{LAB}HeldBy")] == shuttle.id and state[(MODULE, f"{LAB}OccupiedBy")] == task
    # Filling's subjects include what the vial requires (bound when the tree is built: 2.0 mL) and the shuttle holding it;
    # the reply chose the outcome.
    liquid = "vial:EntryNode.Liquid"                      # the entry of the bill of material the step puts in (D91)
    filling = [MODULE, vial, 2.0, "vial:RequiredFillWeight", shuttle.id, task, 1.0, liquid]     # before it: the liquid's density
    left = (MODULE, f"{LAB}MaterialAmount")
    for amount in (None, 1.5):                                              # nothing loaded, or less than the vial requires
        state[left] = amount
        with pytest.raises(AssertionError, match="Enough liquid left"):
            line.apply(module.get_referable(["OfferedCapabilities", "Filling"]), filling, {"Volume": 2.0, "Weight": 1.95},
                       "InTolerance")
    state[left] = 250.0
    with pytest.raises(AssertionError, match="Shuttle under the needle"):
        line.apply(module.get_referable(["OfferedCapabilities", "Filling"]), filling, {"Volume": 2.0, "Weight": 1.95},
                   "InTolerance")                                           # not there yet
    with pytest.raises(AssertionError, match="Serves the task"):
        line.apply(move, [shuttle.id, place, task])                         # the shuttle serves no task yet
    served = _submodel(store, shuttle.id, "CapabilityDescription").get_referable(["ModuleControl", "Occupying"])
    line.apply(served, [shuttle.id, task])                                  # the shuttle serves the vial's task
    line.apply(move, [shuttle.id, place, task])                             # the shuttle drives to the module for it
    assert state[(shuttle.id, f"{LAB}Location")] == place and state[(vial, f"{LAB}HeldBy")] == shuttle.id
    with pytest.raises(AssertionError, match="Shuttle landed"):             # the scale weighs what rests on it (D81)
        line.apply(module.get_referable(["OfferedCapabilities", "Filling"]), filling, {"Volume": 2.0, "Weight": 1.95},
                   "InTolerance")
    height = _submodel(store, shuttle.id, "CapabilityDescription").get_referable("AuxiliaryCapabilities")
    line.apply(height.get_referable("Landing"), [shuttle.id, task])
    before = dict(state)
    line.apply(module.get_referable(["OfferedCapabilities", "Filling"]), filling, {"Volume": 2.0}, fails=True)
    assert state[left] == 248.0 and state == {**before, left: 248.0}        # a fill that fails: the liquid ordered counts as gone
    state.update(before)
    line.apply(module.get_referable(["OfferedCapabilities", "Filling"]), filling, {"Volume": 2.0, "Weight": 1.95},
               "InTolerance")                                               # the call sent 2.0 mL; it answered 1.95 g
    assert state[(vial, f"{LAB}ContentVolume")] == 2.0 and state[(vial, f"{LAB}FillWeight")] == 1.95
    assert state[(vial, f"{LAB}FillResult")] == f"{LAB}InTolerance" and state[(vial, f"{LAB}Incorporated")] == {liquid}
    with pytest.raises(AssertionError, match="Not in the unit yet"):        # the same liquid a second time
        line.apply(module.get_referable(["OfferedCapabilities", "Filling"]), filling, {"Volume": 2.0, "Weight": 1.95}, "InTolerance")
    assert state[left] == pytest.approx(248.05)                             # less by what the scale says, at 1 g/mL
    with pytest.raises(AssertionError, match="Shuttle levitated"):
        line.apply(move, [shuttle.id, place, task])                         # nor does it drive landed
    line.apply(height.get_referable("Levitating"), [shuttle.id, task])
    with pytest.raises(AssertionError, match="Shuttle has left the point"):
        line.apply(module.get_referable(["ModuleControl", "Releasing"]), handover)      # the next one could not come yet (D86)
    line.apply(move, [shuttle.id, place, task], fails=True)                 # a move has begun: at no place until it arrives
    assert (shuttle.id, f"{LAB}Location") not in state
    line.apply(module.get_referable(["ModuleControl", "Releasing"]), handover)
    assert state[(vial, f"{LAB}HeldBy")] == shuttle.id and (MODULE, f"{LAB}OccupiedBy") not in state
    # The batch's goal, applied to this unit, now holds; for a unit that was not filled, it does not.
    goal = _submodel(store, BATCH, "Goal")
    assert line.holds(goal, [vial]) and not line.holds(goal, ["urn:uuid:00000000-0000-4000-8000-000000000018"])

    # The shuttle lets the vial go only once it no longer holds it (plan D43, D45): the unloading module's Unloading takes
    # it off at the module's processing point and into a nest mounted there (custody from the shuttle to the nest, D51
    # (2)). Occupying the module moves nothing (as at every module): the vial stays on the shuttle until Unloading.
    released = _submodel(store, shuttle.id, "CapabilityDescription").get_referable(["ModuleControl", "Releasing"])
    with pytest.raises(AssertionError, match="Unit no longer held here"):
        line.apply(released, [shuttle.id, vial, task])                      # the vial is still on it
    module = RESOURCE_FACTORIES["unloadingModule"]()
    for identifiable in build_from_model(module):
        store.add(identifiable)
    unloading = _submodel(store, module.id, "CapabilityDescription")
    occupy = unloading.get_referable(["ModuleControl", "Occupying"])
    with pytest.raises(AssertionError, match="Ready: in its PackML production cycle"):     # it reports nothing yet (D64)
        line.apply(occupy, [module.id, task])
    state[(module.id, f"{LAB}PackMLState")] = f"{LAB}PackMLIdle"
    with pytest.raises(AssertionError, match="In Production"):
        line.apply(occupy, [module.id, task])
    state[(module.id, f"{LAB}UnitMode")] = f"{LAB}ProductionMode"
    line.apply(occupy, [module.id, task])
    assert state[(vial, f"{LAB}HeldBy")] == shuttle.id and state[(module.id, f"{LAB}OccupiedBy")] == task
    with pytest.raises(AssertionError, match="Unit no longer held here"):
        line.apply(released, [shuttle.id, vial, task])                      # occupying the module took nothing off
    from aas_model.resource_instances.nests import good_nest
    nest = good_nest()
    state[(nest.id, f"{LAB}MountedAt")] = module.id                         # asserted, the nest's Initial
    unload = unloading.get_referable(["OfferedCapabilities", "Unloading"])
    state[(module.id, f"{LAB}PlacesTaken")] = 0.0                            # somebody has emptied its nest (D92)
    with pytest.raises(AssertionError, match="A delivery nest"):             # the module's nests, by purpose (D57)
        line.apply(unload, [module.id, vial, task, nest.id, shuttle.id])
    state[(nest.id, f"{LAB}NestPurpose")] = f"{LAB}Delivery"                  # asserted, the nest's Initial
    with pytest.raises(AssertionError, match="Shuttle at the processing point"):
        line.apply(unload, [module.id, vial, task, nest.id, shuttle.id])    # its robot reaches only its point
    point = _reference_key(ModelReference(key=(Key(type_="Submodel", value=f"{module.id}/submodels/Variables"),
                                               *(Key(type_="SubmodelElementCollection", value=v)
                                                 for v in ("Measurements", "Coordinates", "Process")))))
    line.apply(move, [shuttle.id, point, task])                             # the shuttle drives the vial there
    state[(shuttle.id, f"{LAB}Occupancy")] = 1.0                               # as a Loading would have left it
    dismiss = height.get_referable("Dismissing")
    assert state[(shuttle.id, f"{LAB}KeepsPlace")] is True                   # it stays where it was sent (D94)
    with pytest.raises(AssertionError, match="Holds no unit"):         # and is not dismissed with the vial on it
        line.apply(dismiss, [shuttle.id, task])
    line.apply(unload, [module.id, vial, task, nest.id, shuttle.id])
    assert state[(vial, f"{LAB}HeldBy")] == nest.id                          # in the delivery nest
    assert state[(shuttle.id, f"{LAB}Occupancy")] == 0                        # the shuttle empty again (D64)
    assert state[(vial, f"{LAB}Delivered")] is True
    line.apply(dismiss, [shuttle.id, task])                                  # not needed any more: it may go out of the way
    assert state[(shuttle.id, f"{LAB}KeepsPlace")] is False
    line.apply(unloading.get_referable(["ModuleControl", "Releasing"]), [module.id, vial, task])
    line.apply(released, [shuttle.id, vial, task])
    assert (module.id, f"{LAB}OccupiedBy") not in state and (shuttle.id, f"{LAB}OccupiedBy") not in state


def test_the_batch_names_its_product_how_many_and_the_goal_each_unit_is_to_reach():
    """Products are modelled at batch level only (D10): the batch lists no units; each BT instance mints the IRI of
    the unit it makes (D35)."""
    from aas_model.batch_instances.vial_2ml_batch import AAS_ID as BATCH
    from aas_model.product_instances.vial_2ml import AAS_ID as VIAL

    store = _store()
    information = _submodel(store, BATCH, "BatchInformation")
    assert information.get_referable("ProductType").value.resolve(store).id == VIAL
    assert int(information.get_referable("Quantity").value) == 3
    submodels = {s.id_short for s in store if isinstance(s, model.Submodel) and s.id.startswith(BATCH)}
    assert submodels == {"BatchInformation", "Goal"}

    goal = _submodel(store, BATCH, "Goal")
    (each,) = goal.get_referable("Subjects").value
    assert _is_unit(each) and each.display_name["en"] == "The unit"
    (either,) = goal.get_referable("Condition").value                       # good, or rejected
    assert _semantic_id(either) == EXECUTION_OR
    good, rejected = either.value
    assert _semantic_id(good) == EXECUTION_AND and _term_meaning(rejected) == f"{LAB}Rejected"
    terms = list(good.value)
    assert {_term_meaning(t) for t in terms} == {f"{LAB}ContentVolume", f"{LAB}Weighed", f"{LAB}FillResult"}
    assert all(_subject(store, t) is each for t in terms)
    assert _semantic_id(terms[1]) == EXECUTION_RELATION and terms[1].display_name["en"] == "Equals"     # no bare Fluent
    assert terms[1].get_referable("Term_01").value is True and terms[1].get_referable("Term_01").display_name["en"] == "True"
    assert terms[0].display_name["en"] == "Equals" and terms[0].get_referable("Term_01").display_name["en"] == "FillVolume"
    fill_volume = terms[0].get_referable("Term_01").value.resolve(store)
    assert fill_volume.value == 2.0 and _meaning(fill_volume) == f"{LAB}FillVolume"   # the vial's required volume
    declared = {_meaning(v) for v in _knowledge(store, VIAL)}
    assert {_term_meaning(t) for t in (*terms, rejected)} <= declared


def test_every_capability_of_the_line_says_how_long_it_takes():
    """A planner of durative actions needs a duration for each: a Duration, or the Rate of an End effect (an axis at
    its speed, a dose at its flow rate); a module's specialization takes its component's. Filling's is the sum of its
    steps: 2 x 40 mm at 12.5 mm/s, 2 mL at 1 mL/s, and the weighing's 0.2 s."""
    from aas_model.resource_instances import RESOURCE_FACTORIES

    store = _store()
    for identifiable in build_from_model(RESOURCE_FACTORIES["PlanarShuttle1"]()):
        store.add(identifiable)
    shuttle_move = _submodel(store, RESOURCE_FACTORIES["PlanarShuttle1"]().id, "CapabilityDescription").get_referable(
        ["AuxiliaryCapabilities", "MoveToPosition"])
    timed = {}
    for container in (*_module_containers(store, every=True), shuttle_move):
        relations = container.get_referable("CapabilityRelations")
        if _has(relations, "Duration"):
            timed[container.id_short] = "Duration"
        elif any(_has(term, "Rate") for when, term in _terms(container, "EffectSet") if when == "End"):
            timed[container.id_short] = "Rate"
        elif _has(relations, "GeneralizedBySet"):
            timed[container.id_short] = "specializes"
    assert set(timed) == {c.id_short for c in (*_module_containers(store, every=True), shuttle_move)}
    assert timed["Positioning"] in ("Rate", "specializes") and timed["MoveToPosition"] == "Duration"

    from aas_model.resource_instances.modules.filling_module import MODULE
    duration = _submodel(store, MODULE, "CapabilityDescription").get_referable(
        ["OfferedCapabilities", "Filling", "CapabilityRelations", "Duration"])
    arguments = duration.get_referable(["Formula", "Arguments"]).value
    values = {use.display_name["en"]: float(use.second.resolve(store).value) for use in arguments
              if isinstance(getattr(use.second.resolve(store), "value", None), (int, float, str))}
    # Bound at run time (D40): the 2 mL vial's rim, 35 mm; the face it stands on, 70 mm down the axis (the axis's zero less
    # the Mount of the shuttle that holds it); the call's volume. The needle goes 40 mm down, as it did as a constant.
    values.update(AxisOrigin=100.0, Mount=30.0, RimHeight=35.0, Volume=2.0)
    assert values["InsertDepth"] == 5.0 and values["Speed"] == 12.5 and values["Weighing"] == 0.2
    assert [use.display_name["en"] for use in arguments] == [
        "AxisOrigin", "Mount", "RimHeight", "InsertDepth", "Speed", "Volume", "FlowRate", "Weighing"]
    assert duration.get_referable("Formula").display_name["en"] == "Formula"
    numbers = {f"a{i}": values[use.display_name["en"]] for i, use in enumerate(arguments)}
    assert eval(duration.get_referable(["Formula", "Text"]).value.replace("$", "a"), {"__builtins__": {}}, numbers) == pytest.approx(8.6)


def test_a_fond_planner_finds_the_outcomes_a_filling_can_have():
    """Non-determinism is stated in the AASs (D23): failure outcomes from the errors the module's skills can answer
    with, and the in/out-of-tolerance split of a measured result, Filling's OneOf, recorded in a FillResult the product
    declares. Which outcome happened, each Outcome's Condition says (D40), from the weight the module answers and the
    product's requirement on it, a subject of Filling."""
    from aas_model.product_instances.vial_2ml import AAS_ID as VIAL
    from aas_model.resource_instances.modules.filling_module import MODULE

    store = _store()
    errors = _submodel(store, MODULE, "Skills").get_referable("Errors")
    codes = {error.id_short: error.value for error in errors.value}
    assert len(codes) == 4 and len(set(codes.values())) == 4                  # one outcome each, told apart

    filling = _submodel(store, MODULE, "CapabilityDescription").get_referable(["OfferedCapabilities", "Filling"])
    # Known once Filling has run: measured, or (D40) assigned the module's answer, an output of its Operation.
    answered = lambda t: _operator(t) == "assign" and _semantic_id(_operand(t)) == EXECUTION_TERM_VALUE_REFERENCE and any(  # noqa: E731
        k.type == model.KeyTypes.OPERATION for k in _operand(t).value.key)
    measured = {_term_meaning(t) for when, t in _terms(filling, "EffectSet") if _semantic_id(t) == EXECUTION_EFFECT
                and (_operator(t) == "measured" or answered(t)) and _is_unit(_subject(store, t))}
    assert measured == {f"{LAB}FillWeight"}
    (one_of,) = [t for _, t in _terms(filling, "EffectSet") if _semantic_id(t) == EXECUTION_ONE_OF]
    results = {o.id_short: o.get_referable("Term_00").get_referable("Term_01").value.key[-1].value for o in one_of.value}   # draft 9: an ExternalReference
    assert results == {"InTolerance": f"{LAB}InTolerance", "OutOfTolerance": f"{LAB}OutOfTolerance"}
    required = [filling.get_referable(["SubjectSet", name, "Subject"]) for name in ("RequiredFillVolume", "RequiredFillWeight")]
    assert {s.value.key[0].value for s in required} == {f"{LAB}FillVolume", f"{LAB}FillWeight"}
    required = _submodel(store, VIAL, "CapabilityDescription").get_referable(["RequiredCapabilities", "Filling"])
    assert _meaning(required.get_referable("Capability")) == _meaning(filling.get_referable("Capability"))
    bounds = {_meaning(entry.get_referable("Value")): entry.get_referable("Value")
              for entry in required.get_referable("PropertySet").value}
    for meaning in measured:                                                  # each measured result has bounds
        assert isinstance(bounds[meaning], model.Range) and bounds[meaning].min < bounds[meaning].max
    declared = {_meaning(v) for v in _knowledge(store, VIAL)}
    assert f"{LAB}FillResult" in declared


def test_the_checked_in_example_files_are_what_the_export_writes():
    import importlib.util
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("export_examples", root / "scripts" / "export_examples.py")
    export = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(export)
    stale = [name for name, text in export.documents().items()
             if not (root / "examples" / "aas" / name).exists()
             or (root / "examples" / "aas" / name).read_text(encoding="utf-8") != text]
    assert not stale, f"run: python scripts/export_examples.py ({', '.join(stale)})"
