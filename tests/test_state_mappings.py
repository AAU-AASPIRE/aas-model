"""The mappings that sink into the state store (D36) give it the state the capabilities talk about: their Lua runs in a
Lua 5.2 sandbox like the DMP's (no I/O), the one place Lua stays (D38, D40). Needs lupa (``uv run --with lupa python -m
pytest tests/test_state_mappings.py``)."""

from __future__ import annotations

import json

import pytest
from basyx.aas import model

lupa = pytest.importorskip("lupa.lua52")

from aas_model import build_from_model  # noqa: E402
from aas_model.constants import (  # noqa: E402
    EXECUTION_ONE_OF, EXECUTION_SUBJECT_REQUIREMENT, LAB, PRODUCT_ASSET_TYPE, TYPE_AAS,
)
from aas_model.product_instances import PRODUCT_FACTORIES  # noqa: E402
from aas_model.resource_instances import RESOURCE_FACTORIES  # noqa: E402
from aas_model.resource_instances.modules import MODULE_FACTORIES  # noqa: E402

UNIT = "urn:uuid:7f3a9c2e-5b1d-4e8a-9f60-2d4c8b1a0e57"
PLACE_X, PLACE_Y = 240.0, 660.0

SANDBOX = """
local json_decode, json_encode = ...
return function(code, name)
  local env = { assert = assert, error = error, ipairs = ipairs, next = next, pairs = pairs, pcall = pcall,
                select = select, tonumber = tonumber, tostring = tostring, type = type,
                math = math, string = string, table = table,
                json = { decode = json_decode, encode = json_encode } }
  local chunk, err = load(code, name, "t", env)
  if not chunk then error(err) end
  chunk()
  return env
end
"""

_lua = lupa.LuaRuntime(unpack_returned_tuples=True)
_load = _lua.execute(SANDBOX, lambda text: _table(json.loads(text)), lambda value: json.dumps(_py(value)))


def _table(value):
    if isinstance(value, dict):
        return _lua.table_from({k: _table(v) for k, v in value.items()})
    if isinstance(value, list):
        return _lua.table_from([_table(v) for v in value])
    return value


def _py(value):
    if lupa.lua_type(value) == "table":
        items = {k: _py(v) for k, v in value.items()}
        if items and list(items) == list(range(1, len(items) + 1)):
            return list(items.values())                             # a Lua sequence is an array
        return items
    return value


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


def _mapping(store, sink_id: str):
    """The AIMC mapping of a store's resource with this SinkId."""
    for submodel in store:
        if isinstance(submodel, model.Submodel) and submodel.id_short == "AssetInterfacesMappingConfiguration":
            for mapping in submodel.get_referable("MappingConfigurations").value:
                if any(s.get_referable("SinkId").value == sink_id for s in mapping.get_referable("Sinks").value):
                    return mapping
    raise AssertionError(f"no mapping sinks {sink_id}")


def _transform(mapping, sources: dict) -> dict:
    code = mapping.get_referable("Transformation").value.decode("utf-8")
    return _py(_load(code, "Transformation").aimc_main(_table(sources)))


def test_a_station_sinks_the_head_of_its_queue_as_who_it_serves():
    """The station-state mapping writes the series row and, into the state store, the unit at the queue's head."""
    store = dict(_stores())["dispensingStation"]
    mapping = _mapping(store, "OccupiedBy")
    out = _transform(mapping, {"State": "EXECUTE", "ProcessQueue": ["7f3a9c2e", "0b1d"]})
    assert out["OccupiedBy"] == "urn:uuid:7f3a9c2e"
    assert out["Live"] == {"PackMLState": "EXECUTE", "OccupationState": '["7f3a9c2e", "0b1d"]'}
    assert "OccupiedBy" not in _transform(mapping, {"State": "IDLE", "ProcessQueue": []})    # none: free


def test_a_shuttle_sinks_its_reported_position_beside_the_series_row():
    mapping = _mapping(dict(_stores())["planarShuttle1"], "X")
    out = _transform(mapping, {"Location": {"Position": [240.0, 660.0, 0.5]}})
    assert (out["X"], out["Y"]) == (240.0, 660.0) and out["Live"]["yaw"] == 0.5


def test_the_transfer_points_position_is_composed_with_its_base():
    """Base at (240, 720) turned by 180°, the point 60 mm along the base's Y: (240, 660) in the line's frame, the
    pose MoveToPosition's call sends a shuttle to."""
    mapping = _mapping(dict(_stores())["fillingModule"], "TransferPointX")
    out = _transform(mapping, {"ModuleBase": {"X": "240.0", "Y": "720.0", "Yaw": "180.0"},
                               "TransferPoint": {"Y": "60.0"}})
    assert out["TransferPointX"] == pytest.approx(PLACE_X) and out["TransferPointY"] == pytest.approx(PLACE_Y)
