"""What bringing the line back needs of the model (plan D66 (5), D88): a shuttle taken out, claimed and moved in Maintenance,
its unit removed by a person, a module stopped, emptied and started by one, the task's goal, and its record with the order."""
from aas_model import build_from_model
from aas_model.constants import LAB
from aas_model.order_template import Order
from aas_model.resource_instances import operator_1, planar_shuttle_1, planar_table
from aas_model.submodel_templates import deviations as d, recoveries as r
from aas_model.task_template import recovery_task

SHUTTLE, TABLE = "https://example.org/aas/PlanarShuttle1", "https://example.org/aas/PlanarTable"


def _control(resource) -> dict:
    return resource.capability_description.CapabilitySet["ModuleControl"].CapabilityContainer


def _pre(container) -> str:
    return container.CapabilityRelations.ConditionSet.Pre.model_dump_json()


def test_a_plan_stops_a_shuttle_in_maintenance_only_a_failed_task_also_in_production():
    shuttle = _control(planar_shuttle_1())
    auxiliary = planar_shuttle_1().capability_description.CapabilitySet["AuxiliaryCapabilities"].CapabilityContainer
    planned, failed = shuttle["StoppingInMaintenance"], auxiliary["Stopping"]
    for stop in (planned, failed):
        assert stop.Capability.supplemental_semantic_ids == [f"{LAB}Stopping"] and f"{LAB}PackMLExecute" in _pre(stop)
        assert f"{LAB}PackMLStopped" in stop.CapabilityRelations.EffectSet.End.model_dump_json()
    assert f"{LAB}MaintenanceMode" in _pre(planned) and f"{LAB}UnitMode" not in _pre(failed)
    assert "Stopping" not in shuttle and not any("Stopping" in n for n in _control(planar_table()))


def test_a_shuttle_with_a_unit_on_it_runs_in_maintenance_but_never_returns_to_production():
    shuttle = _control(planar_shuttle_1())
    assert f"{LAB}Occupancy" in _pre(shuttle["Resetting"]) and f"{LAB}MaintenanceMode" in _pre(shuttle["Resetting"])
    assert f"{LAB}Occupancy" in _pre(shuttle["ToProduction"])
    claim = shuttle["OccupyingInMaintenance"]
    assert claim.Capability.supplemental_semantic_ids == [f"{LAB}Occupying"]
    assert f"{LAB}MaintenanceMode" in _pre(claim) and f"{LAB}ProductionMode" not in _pre(claim)
    assert f"{LAB}ProductionMode" in _pre(shuttle["Occupying"])


def test_a_person_reaches_in_at_the_service_point_or_with_the_table_at_rest():
    sets = operator_1().capability_description.CapabilitySet
    offered = {**sets["RecoveryCapabilities"].CapabilityContainer, **sets["OnRequestCapabilities"].CapabilityContainer}
    there, in_place = _pre(offered["RemoveUnit"]), _pre(offered["RemoveUnitInPlace"])
    for pre in (there, in_place):                                  # the carrier out of production and not moving
        assert f"{LAB}MaintenanceMode" in pre and f"{LAB}PackMLStopped" in pre and f"{LAB}PackMLExecute" not in pre
    assert f"{LAB}Location" in there and f"{LAB}Location" not in in_place
    for capability in (offered["RemoveUnit"], offered["RemoveUnitInPlace"], offered["RemoveUnitFromModule"]):
        assert set(capability.CapabilityRelations.CapabilityRealizedBy) == {"RealizedBy_RemoveUnit"}


def test_a_person_stops_empties_and_starts_a_module_the_line_cannot_command():
    offered = operator_1().capability_description.CapabilitySet["RecoveryCapabilities"].CapabilityContainer
    stop, take, start = (offered[n] for n in ("StopModule", "RemoveUnitFromModule", "StartModule"))
    end = lambda c: c.CapabilityRelations.EffectSet.End.model_dump_json()                            # noqa: E731
    assert f"{LAB}PackMLExecute" in _pre(stop) and f"{LAB}PackMLStopped" in end(stop)
    assert f"{LAB}PackMLStopped" in _pre(take) and f"{LAB}PackMLExecute" not in _pre(take) and f"{LAB}HeldBy" in end(take)
    assert f"{LAB}PackMLAborted" in _pre(start) and f"{LAB}PackMLHeld" in _pre(start) and f"{LAB}PackMLIdle" not in _pre(start)
    assert f"{LAB}PackMLExecute" in end(start) and f"{LAB}ProductionMode" in end(start)


STARTS = [(f"{LAB}PackMLState", f"{LAB}PackMLExecute", "xs:anyURI"), (f"{LAB}Landed", "false", "xs:boolean"),
          (f"{LAB}UnitMode", f"{LAB}ProductionMode", "xs:anyURI"), (f"{LAB}Occupancy", "0", "xs:double")]


def test_the_goal_is_the_unit_off_the_line_and_the_resources_as_they_start():
    task = recovery_task("https://example.org/aas/R", "R", {SHUTTLE: STARTS, TABLE: STARTS[:1]}, unit_on=SHUTTLE)
    subjects = task.goal.Subjects.value
    assert [s.value.key[0].value for s in subjects[1:]] == [SHUTTLE, TABLE]      # once each; the unit first
    terms = [t.model_dump_json() for t in task.goal.Condition.term.values()]
    assert len(terms) == 7 and f"{LAB}Rejected" in terms[0] and f"{LAB}HeldBy" in terms[1]
    # in the order they can be reached: empty, in production, running, and what it does only while it runs
    assert [next(p for p in ("Occupancy", "UnitMode", "PackMLState", "Landed") if f"{LAB}{p}\"" in t) for t in terms[2:]] == [
        "Occupancy", "UnitMode", "PackMLState", "Landed", "PackMLState"]
    build_from_model(task)
    without = recovery_task("https://example.org/aas/R", "R", {SHUTTLE: STARTS[:1]})
    assert len(without.goal.Subjects.value) == 1 and len(without.goal.Condition.term) == 1


def test_an_order_keeps_how_the_line_was_brought_back():
    record = r.Recovery(
        RecoveryId=r.RecoveryId(value="https://example.org/aas/Order1/recoveries/1"),
        Units=r.RecoveryUnits(value=[r.RecoveredUnit(Unit=r.RecoveredUnitIri(value="urn:uuid:a"))]),
        Parts=r.RecoveryParts(value=[r.RecoveryPart(Unit=r.PartUnit(value="urn:uuid:a"), Steps=r.PartSteps(value=[]))]))
    assert (record.Result.value, record.InPlace.value, record.Parts.value[0].Result.value) == ("Asked", "false", "Planned")
    order = Order(id_short="Order1", id="https://example.org/aas/Order1", recoveries=r.Recoveries(Records=r.RecoveryRecords(value=[record])))
    build_from_model(order)


def test_an_order_from_before_keeps_the_recovery_of_one_deviation():
    assert d.Deviation().Recovery is None
    recovery = d.DeviationRecovery(PlannedAt=d.RecoveryPlannedAt(value="2026-12-22T12:00:00+00:00"))
    assert (recovery.Result.value, recovery.InPlace.value, recovery.Process) == ("Planned", "false", None)
