"""The line's service point (D66 (4)): where a person reaches a shuttle, clear of the stations, for maintenance only."""

import math

import pytest

from aas_model.constants import LAB
from aas_model.resource_instances import RESOURCE_FACTORIES, aau_filling_line, planar_shuttle_1, planar_table
from aas_model.resource_instances.modules import filling_module
from aas_model.resource_template.resources import SERVICE_POINT_TRANSFORMATION


def _points():
    """Every station's point in the table's frame."""
    for make in [*RESOURCE_FACTORIES.values(), filling_module]:
        measured = make().variables.Measurements
        coordinates = measured.value["Coordinates"].coordinate if measured and "Coordinates" in measured.value else {}
        if "ModuleBase" not in coordinates:
            continue
        number = lambda c, axis: float(getattr(getattr(c, axis), "value", None) or 0.0)              # noqa: E731
        base = coordinates["ModuleBase"]
        yaw = math.radians(number(base, "Yaw"))
        for point in coordinates.values():
            if f"{LAB}ProcessingPoint" in (point.supplemental_semantic_ids or []):
                x, y = number(point, "X"), number(point, "Y")
                yield (number(base, "X") + x * math.cos(yaw) - y * math.sin(yaw),
                       number(base, "Y") + x * math.sin(yaw) + y * math.cos(yaw))


def test_a_shuttle_at_the_service_point_blocks_no_station():
    service = aau_filling_line().variables.Measurements.value["Coordinates"].coordinate["Service"]
    x, y = float(service.X.value), float(service.Y.value)
    points = list(_points())
    assert len(points) >= 6
    assert all(max(abs(x - px), abs(y - py)) >= 120.0 for px, py in points)          # a shuttle is 120 mm square


def test_the_table_has_the_layout_a_line_is_drawn_on():
    """The lab's table, 720 by 960 mm; the service point is the centre of one of its slots."""
    found = planar_table().variables.Measurements.value["Coordinates"].coordinate
    centres = [(float(c.X.value), float(c.Y.value)) for name, c in found.items() if name.startswith("Flyway_")]
    assert len(centres) == 12 and "TableBase" in found
    assert (max(x for x, _ in centres) + 120, max(y for _, y in centres) + 120) == (720, 960)
    slots = {(x + dx, y + dy) for x, y in centres for dx in (-60, 60) for dy in (-60, 60)}
    assert (660.0, 420.0) in slots
    assert "Flyway_0_0" not in type(planar_table()).coordinates()              # an instance's, not the type's


def test_a_shuttle_goes_there_in_maintenance_only_by_the_skill_it_moves_with():
    capabilities = planar_shuttle_1().capability_description.CapabilitySet["AuxiliaryCapabilities"].CapabilityContainer
    move, service = (capabilities[n].CapabilityRelations for n in ("MoveToPosition", "MoveToServicePoint"))
    place = lambda n: capabilities[n].SubjectSet.SubjectContainer["Place"].Subject             # noqa: E731
    assert place("MoveToServicePoint").value.key[0].value == f"{LAB}ServicePoint"
    assert place("MoveToPosition").value.key[0].value == f"{LAB}ProcessingPoint"
    assert "MaintenanceMode" in service.ConditionSet.Pre.model_dump_json()
    assert "MaintenanceMode" not in move.ConditionSet.Pre.model_dump_json()
    assert "ProductionMode" in move.ConditionSet.Pre.model_dump_json()
    assert "PackMLExecute" in service.ConditionSet.Pre.model_dump_json()        # the device moves in Execute only
    assert set(service.CapabilityRealizedBy) == set(move.CapabilityRealizedBy) == {"RealizedBy_MoveToPosition"}


def test_where_it_is_goes_to_the_store():
    lupa = pytest.importorskip("lupa.lua52")
    runtime = lupa.LuaRuntime()
    runtime.execute(SERVICE_POINT_TRANSFORMATION)
    out = runtime.globals().aimc_main(runtime.eval("{ Service = { X = '660.0', Y = '360.0' } }"))
    assert (out.ServiceX, out.ServiceY) == (660.0, 360.0)
