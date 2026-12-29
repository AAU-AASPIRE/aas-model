"""The mappings that sink into the state store (D36) give it the state the capabilities talk about: their Lua runs in a
Lua 5.2 sandbox like the DMP's (no I/O), the one place Lua stays (D38, D40). Needs lupa (``uv run --with lupa python -m
pytest tests/test_state_mappings.py``)."""

from __future__ import annotations

import json
import math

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
local json_decode, json_encode, json_null = ...
return function(code, name)
  local env = { assert = assert, error = error, ipairs = ipairs, next = next, pairs = pairs, pcall = pcall,
                select = select, tonumber = tonumber, tostring = tostring, type = type,
                math = math, string = string, table = table,
                json = { decode = json_decode, encode = json_encode, null = json_null } }
  local chunk, err = load(code, name, "t", env)
  if not chunk then error(err) end
  chunk()
  return env
end
"""

_lua = lupa.LuaRuntime(unpack_returned_tuples=True)
_NULL = _lua.table()                                    # the DMP's json.null: a value that clears its sink
_same = _lua.eval("rawequal")
_load = _lua.execute(SANDBOX, lambda text: _table(json.loads(text)), lambda value: json.dumps(_py(value)), _NULL)


def _table(value):
    if isinstance(value, dict):
        return _lua.table_from({k: _table(v) for k, v in value.items()})
    if isinstance(value, list):
        return _lua.table_from([_table(v) for v in value])
    return value


def _py(value):
    if lupa.lua_type(value) == "table" and _same(value, _NULL):
        return None
    if lupa.lua_type(value) == "table":
        items = {k: _py(v) for k, v in value.items()}
        if items and list(items) == list(range(1, len(items) + 1)):
            return list(items.values())                             # a Lua sequence is an array
        return items
    return value


def _stores():
    """Each resource the example line and the modules name, in a store of its own (the module with its components)."""
    module = model.DictIdentifiableStore()
    for factory in MODULE_FACTORIES.values():
        for identifiable in build_from_model(factory()):
            module.add(identifiable)
    yield "fillingModule", module
    for name in ("stopperingModule", "PlanarShuttle1"):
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


def test_a_module_sinks_the_head_of_its_queue_as_who_it_serves():
    """The module-state mapping writes the series row and, into the state store, the unit at the queue's head."""
    store = dict(_stores())["stopperingModule"]
    mapping = _mapping(store, "OccupiedBy")
    out = _transform(mapping, {"ModuleState": {"State": "EXECUTE", "ProcessQueue": ["7f3a9c2e", "0b1d"]}})
    assert out["OccupiedBy"] == "7f3a9c2e"                  # the head as the module publishes it
    assert out["Live"] == {"PackMLState": "EXECUTE", "OccupationState": '["7f3a9c2e", "0b1d"]'}
    assert "OccupiedBy" not in _transform(mapping, {"ModuleState": {"State": "IDLE", "ProcessQueue": []}})    # none: free


def test_a_shuttle_sinks_its_measured_pose_beside_the_series_row():
    """The planar controller's Equipment/Xbot X, Y and Rz, as it publishes them: the position into the store."""
    mapping = _mapping(dict(_stores())["PlanarShuttle1"], "X")
    out = _transform(mapping, {"X": 240.0, "Y": 660.0, "Rz": 0.5})
    assert (out["X"], out["Y"]) == (240.0, 660.0) and out["Live"]["yaw"] == 0.5


@pytest.mark.parametrize("side", [{"X": "0.0", "Y": "30.0", "Yaw": "90.0"}, {"X": "30.0", "Y": "0.0", "Yaw": "0.0"}])
@pytest.mark.parametrize("place", [(120.0, 90.0, -90.0), (30.0, 600.0, 180.0), (120.0, 930.0, 90.0), (690.0, 600.0, 0.0),
                                   (217.0, 431.0, 37.0)])            # the last at no edge, on no slot, at no right angle
def test_the_mount_is_brought_to_the_place_and_read_back_there(place, side):
    """D81: a call names where the mount goes; the device is sent where its centre then is, and the centre it reports puts
    the mount back at the place, so whatever compares a shuttle with a place knows nothing of the offset, nor on which of
    the shuttle's sides it is."""
    mount = {**side, "Z": "30.0"}
    x, y, yaw = place
    shuttle = dict(_stores())["PlanarShuttle1"]
    sent = _transform(_mapping(shuttle, "MoveToPosition"),
                      {"Uuid": "u", "ProductID": "u", "X": x, "Y": y, "Theta": yaw, "Mount": mount})["MoveToPosition"]
    assert sent["Rz"] == yaw - float(side["Yaw"])
    assert math.hypot(sent["X"] - x, sent["Y"] - y) == pytest.approx(30.0)
    assert (x - sent["X"], y - sent["Y"]) == pytest.approx((30 * math.cos(math.radians(yaw)), 30 * math.sin(math.radians(yaw))))
    read = _transform(_mapping(shuttle, "X"), {"X": sent["X"], "Y": sent["Y"], "Rz": sent["Rz"], "Mount": mount})
    assert (read["X"], read["Y"], read["Yaw"]) == pytest.approx(place)
    assert (read["Live"]["x"], read["Live"]["y"]) == (sent["X"], sent["Y"])                  # the series: the mover's own


def test_the_lab_s_shuttles_hold_the_unit_on_their_y_side():
    """D81: 30 mm from the mover's centre along its Y, turned with it, so at a module west of the table (its point's X
    points there, 180 degrees) a shuttle stands at 90 degrees, as the layouts drawn by hand turn it."""
    from aas_model.resource_instances import RESOURCE_FACTORIES
    for name in ("PlanarShuttle1", "PlanarShuttle2", "PlanarShuttle3"):
        mount = RESOURCE_FACTORIES[name]().variables.Measurements.value["Coordinates"].coordinate["Mount"]
        pose = {axis: getattr(mount, axis).value for axis in ("X", "Y", "Z", "Yaw")}
        assert {axis: float(v) for axis, v in pose.items()} == {"X": 0.0, "Y": 30.0, "Z": 30.0, "Yaw": 90.0}
        sent = _transform(_mapping(dict(_stores())["PlanarShuttle1"], "MoveToPosition"),
                          {"Uuid": "u", "ProductID": "u", "X": 30.0, "Y": 600.0, "Theta": 180.0, "Mount": pose})["MoveToPosition"]
        assert (sent["X"], sent["Y"], sent["Rz"]) == pytest.approx((60.0, 600.0, 90.0))


def test_a_shuttle_is_landed_where_the_controller_reads_it_so():
    mapping = _mapping(dict(_stores())["PlanarShuttle1"], "Landed")
    assert _transform(mapping, {"XbotState": "XBOT_LANDED"}) == {"Landed": True}
    assert _transform(mapping, {"XbotState": "XBOT_IDLE"}) == {"Landed": False}


def test_a_shuttle_keeps_its_place_where_the_controller_says_so_and_is_dismissed_by_the_task_it_serves():
    shuttle = dict(_stores())["PlanarShuttle1"]
    mapping = _mapping(shuttle, "KeepsPlace")
    assert _transform(mapping, {"KeepsPlace": True}) == {"KeepsPlace": True}
    assert _transform(mapping, {"KeepsPlace": False}) == {"KeepsPlace": False}
    assert _transform(_mapping(shuttle, "Dismiss"), {"Uuid": "u"}) == {"Dismiss": {"Session": "u"}}


def test_a_shuttle_sinks_its_occupant_and_clears_it_when_free():
    """The controller's Occupation/OccupiedBy (the task's IRI, D50) is who the shuttle serves; empty clears it."""
    mapping = _mapping(dict(_stores())["PlanarShuttle1"], "OccupiedBy")
    task = "https://smartproductionlab.aau.dk/aas/Order0007Process/tasks/1"
    out = _transform(mapping, {"State": 6, "OccupiedBy": task})
    assert out["OccupiedBy"] == task and out["Live"] == {"PackMLState": "EXECUTE", "OccupationState": json.dumps([task])}
    free = _transform(mapping, {"State": 6, "OccupiedBy": ""})
    assert free["OccupiedBy"] is None and free["Live"]["OccupationState"] == "[]"


def test_the_fill_points_position_is_composed_with_its_base():
    """Base at (240, 720) turned by 180°, the point 60 mm along the base's Y: (240, 660) in the line's frame, the
    pose MoveToPosition's call sends a shuttle to."""
    mapping = _mapping(dict(_stores())["fillingModule"], "FillX")
    out = _transform(mapping, {"ModuleBase": {"X": "240.0", "Y": "720.0", "Yaw": "180.0"},
                               "Fill": {"Y": "60.0"}})
    assert out["FillX"] == pytest.approx(PLACE_X) and out["FillY"] == pytest.approx(PLACE_Y)
    assert out["FillYaw"] == 180.0
    turned = _transform(mapping, {"ModuleBase": {"Yaw": "-90.0"}, "Fill": {"X": "270.0", "Yaw": "180.0"}})
    assert turned["FillYaw"] == 90.0
