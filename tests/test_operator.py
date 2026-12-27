"""The operator (plan D63, D66 (3)): a person offered to the line like a module, reached through the work list's REST API."""

import json

import pytest

from aas_model import build_from_model
from aas_model.constants import LAB
from aas_model.resource_instances.operators import operator, operator_1
from aas_model.resource_template.operator import ANSWER_WITHIN, RECOVERING, REPLY, STATE_LUA
from test_resource import _document


def _offered(resource) -> dict:
    return resource.capability_description.CapabilitySet["RecoveryCapabilities"].CapabilityContainer


def test_an_operator_offers_what_they_are_qualified_for():
    assert set(_offered(operator_1())) == {*RECOVERING, "RemoveUnitFromModule"}
    on_request = operator_1().capability_description.CapabilitySet["OnRequestCapabilities"].CapabilityContainer
    assert set(on_request) == {"RemoveUnitInPlace"}
    one = operator("Operator9", ("InspectUnit",))
    assert set(_offered(one)) == {"InspectUnit"} and set(one.capability_description.CapabilitySet) == {"ModuleControl", "RecoveryCapabilities"}
    assert set(one.skills.Skill) == {"Occupy", "Release", "InspectUnit"}
    interface = one.asset_interfaces_description.InterfaceTemplateForHTTP["interface_http"]
    assert set(interface.InteractionMetadata.actions.property_name) == {"Occupy", "Release", "InspectUnit"}


def test_every_skill_is_a_held_call_to_the_work_list():
    resource = operator_1()
    interface = resource.asset_interfaces_description.InterfaceTemplateForHTTP["interface_http"]
    mappings = {m.id_short: m for m in resource.asset_interfaces_mapping_configuration.MappingConfigurations.value}
    for name in resource.skills.Skill:
        action = interface.InteractionMetadata.actions.property_name[name]
        assert action.forms.href.value == f"/operators/Operator1/{name}"
        assert action.forms.htv_methodName.value == "POST"
        assert mappings[name].InvocationTimeout.value == ANSWER_WITHIN
    assert float(mappings["OperatorState"].DefaultPollingInterval.value) > 0      # nobody pushes it


def test_who_the_person_is_is_not_in_the_aas():
    text = json.dumps(_document(build_from_model(operator_1())))
    assert "Nameplate" not in text and "Operator1" in text


@pytest.fixture
def lua():
    lupa = pytest.importorskip("lupa.lua52")
    runtime = lupa.LuaRuntime(unpack_returned_tuples=True)
    runtime.execute("json = { null = 'NULL' }  meta = { invocation = { outcome = 'Succeeded', durationMs = 5 } }")
    return runtime


@pytest.mark.parametrize("by, expected", [("", "NULL"), ("urn:t", "urn:t")])
def test_the_store_shows_whom_the_person_serves(lua, by, expected):
    lua.execute(STATE_LUA)
    out = lua.globals().aimc_main(lua.eval(f"{{ State = {{ OccupiedBy = '{by}', Available = false }} }}"))
    assert (out.OccupiedBy, out.Available) == (expected, False)


def test_what_the_person_found_is_a_condition_of_the_vocabulary(lua):
    mapping = next(m for m in operator_1().asset_interfaces_mapping_configuration.MappingConfigurations.value
                   if m.id_short == "InspectUnit")
    text = mapping.ResponseTransformation.value
    lua.execute(text.decode() if isinstance(text, bytes) else text)
    main = lua.globals().aimc_main
    out = main(lua.eval("{ Reply = { State = 'SUCCESS', Result = 'Damaged' } }"), lua.eval("{ Uuid = 'urn:t' }"))
    assert (out.Uuid, out.State, out.Result) == ("urn:t", "SUCCESS", f"{LAB}Damaged")
    declined = main(lua.eval("{ Reply = { State = 'FAILURE' } }"), lua.eval("{ Uuid = 'urn:t' }"))
    assert declined.State == "FAILURE" and declined.Result is None
    assert "@RESULT@" in REPLY
