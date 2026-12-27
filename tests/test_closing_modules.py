"""The modules after Filling (plan 4.14 step 6f): what Stoppering, Capping and Inspection need and change, on their types;
the instances keep it and add their SkillInvocation (and Inspection the End effect that writes the module's verdict)."""

from aas_model.resource_instances.modules.capping_module import capping_module
from aas_model.resource_instances.modules.inspection_module import inspection_module
from aas_model.resource_instances.modules.stoppering_module import stoppering_module
from aas_model.submodel_templates.capability_description import OFFERED_CAPABILITIES
from aas_model.submodel_templates.execution import OneOfEffects


def _relations(resource, name):
    return resource.capability_description.CapabilitySet[OFFERED_CAPABILITIES].CapabilityContainer[name].CapabilityRelations


def _properties(terms):
    return [t.Term_00.supplemental_semantic_ids[0].rsplit("/", 1)[-1] for t in terms.values()]


def test_each_module_states_every_property_the_vial_requires_of_it():
    """What the matcher compares (plan D76): a property a module does not state would leave it out. What the step puts into the unit
    and whether that closes it is the product's own (D91): no module states it."""
    from aas_model.product_instances.vial_2ml import vial_2ml
    required = vial_2ml().capability_description.CapabilitySet["RequiredCapabilities"].CapabilityContainer
    for module, name in ((stoppering_module(), "Stoppering"), (capping_module(), "Capping"), (inspection_module(), "Inspection")):
        offered = module.capability_description.CapabilitySet[OFFERED_CAPABILITIES].CapabilityContainer[name].PropertySet
        wanted = {n: p for n, p in required[name].PropertySet["PropertySet"].PropertyContainer.items() if n not in ("Component", "Closes")}
        given = offered["PropertySet"].PropertyContainer
        assert set(given) == set(wanted)
        for prop, container in wanted.items():
            w, g = container.PropertyProperty["Value"], given[prop].PropertyProperty["Value"]
            assert (g.value, g.value_type, [q.value for q in g.qualifiers]) == (w.value, w.value_type, [q.value for q in w.qualifiers])


def test_stoppering_needs_the_unit_filled_and_open_on_a_shuttle_at_its_point_and_stoppers_it():
    relations = _relations(stoppering_module(), "Stoppering")
    assert _properties(relations.ConditionSet.Pre.term) == ["ContentVolume", "Closed", "MaterialAmount", "Incorporated"]
    # The unit stays on the shuttle, which stands at the module's processing point while it works (12-15).
    assert _properties(relations.ConditionSet.Invariant.term) == ["HeldBy", "Location", "OccupiedBy", "Landed"]
    assert _properties(relations.EffectSet.End.term) == ["Stoppered", "Incorporated", "Closed"]
    assert _properties(relations.EffectSet.Start.term) == ["MaterialAmount"]         # gone also where the call fails
    assert relations.SkillInvocation is not None and relations.CapabilityRealizedBy


def test_capping_needs_the_unit_stoppered_and_not_capped_and_caps_it():
    relations = _relations(capping_module(), "Capping")
    assert _properties(relations.ConditionSet.Pre.term) == ["Stoppered", "Closed", "Capped", "MaterialAmount", "Incorporated"]
    assert _properties(relations.ConditionSet.Invariant.term) == ["HeldBy", "Location", "OccupiedBy"]
    assert _properties(relations.EffectSet.End.term) == ["Capped", "Incorporated"]
    assert _properties(relations.EffectSet.Start.term) == ["MaterialAmount"]


def test_inspection_writes_the_modules_verdict_and_branches_on_it():
    resource = inspection_module()
    relations = _relations(resource, "Inspection")
    end = relations.EffectSet.End.term
    verdict = end["Term_02"]
    assert verdict.Term_01.value.key[-1].value == "Result"                  # the Operation's output
    one_of = end["Term_01"]
    assert isinstance(one_of, OneOfEffects) and set(one_of.outcome) == {"Passed", "Failed"}
    mapping = next(m for m in resource.asset_interfaces_mapping_configuration.MappingConfigurations.value
                   if m.id_short == "Inspection")
    lua = mapping.ResponseTransformation.value.decode("utf-8")
    assert "Passed" in lua and "Failed" in lua


def test_the_inspection_mapping_translates_the_modules_answer_and_nothing_more():
    """Ok is Passed, any other word Failed, and nothing while the command runs (Lua as the DMP runs it)."""
    import pytest
    pytest.importorskip("lupa.lua52")
    from test_state_mappings import _load, _py, _table
    mapping = next(m for m in inspection_module().asset_interfaces_mapping_configuration.MappingConfigurations.value
                   if m.id_short == "Inspection")
    main = _load(mapping.ResponseTransformation.value.decode("utf-8"), "ResponseTransformation").aimc_main
    answer = lambda **reply: _py(main(_table({"Reply": {"Uuid": "u", **reply}})))
    assert answer(State="SUCCESS", Result="Ok")["Result"].endswith("Passed")
    assert answer(State="SUCCESS", Result="NotOk")["Result"].endswith("Failed")
    assert "Result" not in answer(State="RUNNING")
