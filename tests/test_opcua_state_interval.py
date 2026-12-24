"""A state variable observed over OPC UA says how often it is published: without an interval of its own on the source, the
DMP's subscription publishes once a second, and every claim and move of a behaviour tree waits for it."""

import pytest

from aas_model.resource_instances.transport import planar_shuttle
from aas_model.resource_template.operational import OperationalOpcuaMappings
from aas_model.resource_template.planar_controller import mappings
from aas_model.resource_template.references import OPCUA_STATE_INTERVAL_S


def observed(aimc):
    """Every source of the mappings that is a property of an interface."""
    return [source for mapping in aimc.MappingConfigurations.value for source in mapping.Sources.value
            if any(key.value == "properties" for key in source.Source.value.key)
            and any(key.value == "interface_opcua" for key in source.Source.value.key)
            and not any(key.value == "actions" for key in source.Source.value.key)]


@pytest.mark.parametrize("aimc, count", [
    (mappings(), 3), (OperationalOpcuaMappings(), 2),
    (planar_shuttle._controller(1)["asset_interfaces_mapping_configuration"], 7),
], ids=["planar module", "OPC UA station", "planar shuttle"])
def test_every_state_source_over_opcua_has_an_interval(aimc, count):
    sources = observed(aimc)
    assert len(sources) == count
    assert {float(source.PollingInterval.value) for source in sources} == {float(OPCUA_STATE_INTERVAL_S)}
