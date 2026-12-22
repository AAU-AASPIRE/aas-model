"""Where a line's free shuttles wait (D71): slots of its table, a queue, clear of the stations."""

from aas_model.resource_instances import RESOURCE_FACTORIES, aau_filling_line, planar_table
from aas_model.resource_template.resources import ProductionLine

from test_service_point import _points


def _slots():
    found = planar_table().variables.Measurements.value["Coordinates"].coordinate
    centres = [(float(c.X.value), float(c.Y.value)) for name, c in found.items() if name.startswith("Flyway_")]
    return {(x + dx, y + dy) for x, y in centres for dx in (-60, 60) for dy in (-60, 60)}


def _waiting():
    routing = aau_filling_line().parameters.parameter["PlanarRouting"]
    assert routing.Lanes.value == [] and routing.TurnSpots.value == []          # they travel anywhere
    return [(float(p.X.value), float(p.Y.value)) for p in routing.IdleArea.value]


def test_the_waiting_area_is_a_queue_of_slots_with_one_for_every_shuttle():
    waiting = _waiting()
    assert set(waiting) <= _slots() and len(set(waiting)) == len(waiting)
    assert all(abs(ax - bx) + abs(ay - by) == 120 for (ax, ay), (bx, by) in zip(waiting, waiting[1:]))
    assert len(waiting) >= sum(name.startswith("PlanarShuttle") for name in RESOURCE_FACTORIES)


def test_a_waiting_shuttle_stands_in_no_stations_place():
    assert all(max(abs(x - px), abs(y - py)) >= 120.0 for x, y in _waiting() for px, py in _points())


def test_only_the_line_has_it():
    assert "PlanarRouting" not in planar_table().parameters.parameter
    aau_filling_line()
    assert ProductionLine.model_fields["parameters"].default.parameter == {}    # the lab line's, not every line's
