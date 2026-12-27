"""The line changed over between two orders (vocabulary 0.43, D85): where a module can stand and where it is, what a person does
to move it and to load it, the configuration an order is made on, and the goal a changeover is planned to."""

from __future__ import annotations

import json

import pytest

from aas_model import build_from_model
from aas_model.configuration_template import line_configuration
from aas_model.constants import LAB
from aas_model.resource_instances import RESOURCE_FACTORIES, operator_1
from aas_model.resource_instances.modules import MODULE_FACTORIES
from aas_model.resource_template.operator import ANSWERS, CHANGEOVER, NUMBERS, TASKS
from aas_model.resource_template.resources import LINE, MODULE_PLACES, STORAGE, place_iri, place_name
from aas_model.submodel_templates.capability_description import CHANGEOVER_CAPABILITIES, OFFERED_CAPABILITIES, RECOVERY_CAPABILITIES
from aas_model.task_template import Hold, changeover_task
from test_resource import _document

FACTORIES = {**RESOURCE_FACTORIES, **MODULE_FACTORIES}
STANDS = {"stopperingModule": "N1", "cappingModule": "N2", "fillingModule": "W3", "inspectionModule": "E2"}
BOLTED = ("loadingModule", "unloadingModule", "rejectingModule")


def _line():
    return FACTORIES["AAUFillingLine"]()


def _changeover() -> dict:
    return operator_1().capability_description.CapabilitySet[CHANGEOVER_CAPABILITIES].CapabilityContainer


def test_the_line_says_where_a_module_can_stand_and_where_the_others_are_kept():
    coordinates = _line().variables.Measurements.value["Coordinates"].coordinate
    meant = {name: c.supplemental_semantic_ids for name, c in coordinates.items()}
    assert {n for n, m in meant.items() if m == [f"{LAB}ModulePlace"]} == {place_name(p) for p in MODULE_PLACES}
    assert [n for n, m in meant.items() if m == [f"{LAB}StoragePlace"]] == [STORAGE]
    assert meant["Service"] == [f"{LAB}ServicePoint"]                    # what it had is still there
    build_from_model(_line())


@pytest.mark.parametrize("module, place", STANDS.items())
def test_a_module_that_can_be_moved_says_where_it_is_and_its_base_is_that_places_pose(module, place):
    made, there = FACTORIES[module](), _line().variables.Measurements.value["Coordinates"].coordinate[place_name(place)]
    assert made.parameters.parameter["Installation"].Place.value == place_iri(place)
    base = made.variables.Measurements.value["Coordinates"].coordinate["ModuleBase"]
    for axis in ("X", "Y", "Yaw"):
        assert float(getattr(base, axis).value) == float(getattr(there, axis).value)
    assert base.RelativeTo.value == there.RelativeTo.value
    mapping = next(m for m in made.asset_interfaces_mapping_configuration.MappingConfigurations.value
                   if m.id_short == "Installation")
    assert [s.Sink.value.key[-1].value for s in mapping.Sinks.value] == ["InstalledAt"]
    assert made.variables.Knowledge.variable["InstalledAt"].supplemental_semantic_ids == [f"{LAB}InstalledAt"]


@pytest.mark.parametrize("module", BOLTED)
def test_a_robots_module_is_bolted_down(module):
    made = FACTORIES[module]()
    assert "Installation" not in made.parameters.parameter and "InstalledAt" not in made.variables.Knowledge.variable


def test_an_empty_place_clears_what_is_known_of_it():
    lua = pytest.importorskip("lupa.lua52").LuaRuntime()
    from aas_model.resource_template.resources import INSTALLATION_TRANSFORMATION
    lua.execute("json = { null = 'null' }")
    lua.execute(INSTALLATION_TRANSFORMATION)
    run = lambda place: lua.globals().aimc_main(lua.table(Place=place))["InstalledAt"]               # noqa: E731
    assert run(place_iri("W2")) == place_iri("W2") and run("") == run(None) == "null"


def test_what_sets_the_line_up_is_a_set_of_its_own():
    sets = operator_1().capability_description.CapabilitySet
    assert set(sets[CHANGEOVER_CAPABILITIES].CapabilityContainer) == set(CHANGEOVER)
    assert not set(sets[RECOVERY_CAPABILITIES].CapabilityContainer) & set(CHANGEOVER) and OFFERED_CAPABILITIES not in sets
    for name, container in _changeover().items():
        assert container.Capability.supplemental_semantic_ids == [f"{LAB}{name}"]
        assert set(container.CapabilityRelations.CapabilityRealizedBy) == {f"RealizedBy_{name}"}


def test_no_module_is_mounted_where_one_stands_nor_worked_on_while_it_serves_a_task():
    build_from_model(operator_1())
    mount, dismount = (_changeover()[n].CapabilityRelations.ConditionSet.Pre.term for n in ("MountModule", "DismountModule"))
    nobody = mount["Term_01"].term["Term_00"]
    assert nobody.Variable.value.key[0].value.endswith("/types/Module")
    inside = nobody.Body.term["Term_00"]
    assert inside.Term_00.supplemental_semantic_ids == [f"{LAB}InstalledAt"]
    assert inside.Term_00.Subject.value.key[-1].value == "Variable"        # of any module, not of the one that is mounted
    assert inside.Term_01.value.key[-1].value == "Place"
    free = dismount["Term_01"].term["Term_00"]
    assert free.Variable.value.key[0].value == f"{LAB}Task"
    for name in ("Replenish", "RemoveMaterial"):
        assert f"{LAB}OccupiedBy" in _changeover()[name].CapabilityRelations.ConditionSet.Pre.model_dump_json()


def test_replenishing_ends_with_what_the_person_says_and_at_least_what_was_wanted():
    relations = _changeover()["Replenish"].CapabilityRelations
    ends = {t.Term_00.supplemental_semantic_ids[0].removeprefix(LAB): t.Term_01.value.key[-1].value
            for t in relations.EffectSet.End.term.values()}
    assert ends == {"Material": "Material", "MaterialLot": "Lot", "MaterialAmount": "Loaded"}
    (post,) = relations.ConditionSet.Post.term.values()
    assert (post.Term_00.supplemental_semantic_ids, post.Term_01.supplemental_semantic_ids) == (
        [f"{LAB}MaterialAmount"], [f"{LAB}AmountWanted"])


@pytest.mark.parametrize("skill", CHANGEOVER)
def test_the_work_list_is_asked_with_the_parameters_and_answers_what_the_person_says(skill):
    operator = operator_1()
    interface = operator.asset_interfaces_description.InterfaceTemplateForHTTP["interface_http"]
    assert interface.InteractionMetadata.actions.property_name[skill].forms.href.value == f"/operators/Operator1/{skill}"
    mapping = next(m for m in operator.asset_interfaces_mapping_configuration.MappingConfigurations.value if m.id_short == skill)
    named = lambda items, of: [getattr(i, of).value.key[-1].value for i in items.value]             # noqa: E731
    assert named(mapping.Sources, "Source") == ["Uuid", *TASKS[skill]]
    assert named(mapping.ResponseSinks, "Sink")[:-1] == ["Uuid", "State", *ANSWERS.get(skill, {})]


def test_what_was_loaded_comes_back_as_lot_and_number():
    lua = pytest.importorskip("lupa.lua52").LuaRuntime()
    lua.execute("json = { null = 'null' }  meta = { invocation = { outcome = 'Succeeded', durationMs = 5 } }")
    mapping = next(m for m in operator_1().asset_interfaces_mapping_configuration.MappingConfigurations.value
                   if m.id_short == "Replenish")
    lua.execute(mapping.ResponseTransformation.value)
    out = lua.globals().aimc_main(lua.eval("{ Reply = { State = 'SUCCESS', Lot = 'urn:lot', Loaded = 140 } }"),
                                  lua.eval("{ Uuid = 'urn:t' }"))
    assert (out.State, out.Lot, out.Loaded) == ("SUCCESS", "urn:lot", 140)


def test_an_amount_is_a_number_wherever_it_is_a_variable():
    def properties(node):
        if isinstance(node, dict):
            if node.get("modelType") == "Property" and node.get("idShort") in NUMBERS:
                yield node["idShort"], node["valueType"]
            for child in node.values():
                yield from properties(child)
        elif isinstance(node, list):
            for child in node:
                yield from properties(child)
    skills = next(s for s in _document(build_from_model(operator_1()))["submodels"] if s["idShort"] == "Skills")
    assert set(properties(skills)) == {(name, "xs:double") for name in NUMBERS}


def test_a_configuration_is_the_modules_at_their_places():
    module = "https://example.org/aas/StopperingModule"
    made = line_configuration("https://example.org/aas/Configuration1", "Two stoppering modules", LINE, {module: "Place_W2"},
                              "2026-12-26T09:00:00+00:00", "11.2 s per vial")
    (at,) = made.line_layout.Modules.value
    assert at.Module.value.key[0].value == module and at.Place.value.key[-1].value == "Place_W2"
    assert at.Place.value.key[0].value == f"{LINE}/submodels/Variables"
    build_from_model(made)
    with pytest.raises(ValueError, match="Place_W2"):
        line_configuration("https://example.org/aas/C", "Twice", LINE, {module: "Place_W2", module + "2": "Place_W2"})


def test_the_goal_clears_the_line_before_it_is_built_up_and_loaded():
    a, b, part, lot = (f"https://example.org/aas/{n}" for n in ("A", "B", "Part", "OldLot"))
    task = changeover_task("https://example.org/aas/T", "T", LINE, {a: "Place_W2", b: STORAGE}, {a: Hold(part, 132, lot)})
    terms = list(task.goal.Condition.term.values())
    assert [t.Term_00.supplemental_semantic_ids[0].removeprefix(LAB) for t in terms] == [
        "InstalledAt", "InstalledAt", "MaterialLot", "Material", "MaterialAmount"]
    subjects = [s.value.key[-1].value for s in task.goal.Subjects.value]
    of = lambda t: subjects[int(t.Term_00.Subject.value.key[-1].value)]                              # noqa: E731
    assert [of(t) for t in terms] == [b, a, a, a, a]
    assert subjects == [b, STORAGE, a, "Place_W2", lot, part]
    build_from_model(task)
