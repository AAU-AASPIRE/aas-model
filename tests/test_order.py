"""The Order AAS (plan D56, 4.16 gap 1): what an order asks, in its order lines, and where it stands."""

import json

from basyx.aas import model
from basyx.aas.adapter.json import json_serialization

from aas_model import build_from_model
from aas_model.constants import ORDER_ASSET_TYPE, SM_ORDER_INFORMATION, SM_ORDER_STATUS
from aas_model.order_instances import vial_2ml_order
from aas_model.order_instances.vial_2ml_order import AAS_ID, LINE
from aas_model.product_instances.vial_2ml import AAS_ID as VIAL
from aas_model.submodel_templates.order import ORDER, STATES


def _document():
    return json.loads(json_serialization.object_store_to_json(build_from_model(vial_2ml_order())))


def _by_name(elements):
    return {e["idShort"]: e for e in elements if "idShort" in e}


def test_the_order_asks_for_order_lines_on_a_line_by_a_date_and_names_no_nests():
    doc = _document()
    (shell,) = doc["assetAdministrationShells"]
    assert shell["id"] == AAS_ID and shell["assetInformation"]["assetType"] == ORDER_ASSET_TYPE
    subs = {sm["idShort"]: sm for sm in doc["submodels"]}
    assert set(subs) == {"OrderInformation", "OrderStatus", "ControlRecipe", "Variables"}   # Variables: its trace
    info = subs["OrderInformation"]
    assert info["semanticId"]["keys"][0]["value"] == SM_ORDER_INFORMATION
    i = _by_name(info["submodelElements"])
    assert set(i) == {"OrderNumber", "Line", "DueDate", "Priority", "OrderGoal", "OrderLines"}   # no nests (D57)
    goal = {e["idShort"]: e["value"] for e in i["OrderGoal"]["value"]}
    assert goal == {"Target": "AllUnitsEnded", "MaxRejectRate": "0.2", "Objective": "Tardiness"}   # 4.16 gap 6
    assert i["Line"]["value"]["keys"][0]["value"] == LINE and i["DueDate"]["valueType"] == "xs:dateTime"
    (line,) = i["OrderLines"]["value"]
    assert "idShort" not in line and line["semanticId"]["keys"][0]["value"] == f"{ORDER}/OrderLine/1/0"
    fields = _by_name(line["value"])
    assert fields["ProductType"]["value"]["keys"][0]["value"] == VIAL and fields["Quantity"]["value"] == "10"
    assert "Process" not in fields                          # none pinned: the order manager plans one (D56 (1))
    sampling = {e["idShort"]: e["value"] for e in fields["Sampling"]["value"]}
    assert sampling == {"Kind": "Every", "Every": "3", "Offset": "0"}                  # the order's sampling (D56 (3))
    every = [e for sm in doc["submodels"] if sm["idShort"] != "Variables" for e in _walk(sm["submodelElements"])]
    assert all(e["semanticId"]["keys"][0]["value"].startswith(ORDER) for e in every)


def _walk(elements):
    for e in elements:
        yield e
        if isinstance(e.get("value"), list):
            yield from _walk([v for v in e["value"] if isinstance(v, dict) and "modelType" in v])


def test_the_status_is_the_order_managers_record():
    status = {sm["idShort"]: sm for sm in _document()["submodels"]}["OrderStatus"]
    assert status["semanticId"]["keys"][0]["value"] == SM_ORDER_STATUS
    s = _by_name(status["submodelElements"])
    assert s["State"]["value"] == "Scheduled" and set(STATES) >= {"Created", "Scheduled"}
    first = s["History"]["value"][0]
    assert {e["idShort"]: e["value"] for e in first["value"]} == {"State": "Created", "At": "2026-12-16T09:00:00+00:00"}


def test_the_control_recipe_has_a_task_per_unit_with_its_index_and_whether_it_is_sampled():
    """4.16 gaps 4 and 9: one task per unit, its index in its order line and Sampled from the line's sampling (every
    third from 0); the task's and unit's IRIs, the source slot, the bindings and the schedule are not known yet."""
    from aas_model.constants import SM_CONTROL_RECIPE
    from aas_model.order_instances.vial_2ml_order import PROCESS
    recipe = {sm["idShort"]: sm for sm in _document()["submodels"]}["ControlRecipe"]
    assert recipe["semanticId"]["keys"][0]["value"] == SM_CONTROL_RECIPE
    r = _by_name(recipe["submodelElements"])
    assert r["Process"]["value"]["keys"][0]["value"] == PROCESS
    tasks = [{e["idShort"]: e["value"] for e in task["value"]} for task in r["Tasks"]["value"]]
    assert [t["Index"] for t in tasks] == [str(i) for i in range(10)]
    assert [i for i, t in enumerate(tasks) if t["Sampled"] == "true"] == [0, 3, 6, 9]
    assert all(t["Status"] == "Scheduled" and t["OrderLine"] == "0" for t in tasks)
    assert all(set(t) == {"Index", "OrderLine", "Sampled", "Status"} for t in tasks)
    sampled = next(e for e in r["Tasks"]["value"][0]["value"] if e["idShort"] == "Sampled")
    assert sampled["supplementalSemanticIds"][0]["keys"][0]["value"].endswith("/semantics/Sampled")


def test_the_order_reads_back_with_the_basyx_deserializer():
    from basyx.aas.adapter.json import read_aas_json_file
    import io
    store = read_aas_json_file(io.StringIO(json.dumps(_document())), failsafe=False)
    info = next(o for o in store if o.id == f"{AAS_ID}/submodels/OrderInformation")
    lines = info.get_referable("OrderLines")
    assert isinstance(lines, model.SubmodelElementList) and len(lines.value) == 1


def test_every_optional_element_of_the_order_takes_a_value():
    """A field named like its class would read as None (pydantic): each optional element is given and kept."""
    from aas_pydantic import Key, ModelReference
    from aas_model.submodel_templates import order as t
    shell = ModelReference(key=(Key(type_="AssetAdministrationShell", value="https://example/p"),))
    recipe = t.ControlRecipe(Process=t.RecipeProcess(value=shell), RecipeRevision=t.ControlRecipeRevision(value="2"),
                             Tasks=t.RecipeTasks(value=[t.RecipeTask(
                                 Index=t.TaskIndex(value="0"), Task=t.TaskIri(value="https://example/p/tasks/1"),
                                 Unit=t.TaskUnit(value="urn:uuid:1"), SourceSlot=t.TaskSourceSlot(value="4"),
                                 Bindings=t.TaskBindings(value=[t.TaskBinding(Role=t.BindingRole(value=shell),
                                                                              Instance=t.BindingInstance(value=shell))]),
                                 PlannedStart=t.TaskPlannedStart(value="2026-12-16T10:00:00+00:00"),
                                 PlannedEnd=t.TaskPlannedEnd(value="2026-12-16T10:01:00+00:00"))]))
    assert recipe.RecipeRevision.value == "2" and recipe.Tasks.value[0].SourceSlot.value == "4"
    line = t.OrderLine(Process=t.OrderLineProcess(value=shell), RecipeRevision=t.OrderLineRecipeRevision(value="2"))
    assert line.Process is not None and line.RecipeRevision.value == "2"
    info = t.OrderInformation(Line=t.OrderProductionLine(value=shell), DueDate=t.OrderDueDate(value="2026-12-20T00:00:00Z"),
                              Priority=t.OrderPriority(value="1"), Instances=t.OrderInstances(value="2"))
    assert info.Line is not None and info.Instances.value == "2"
    goal = t.OrderGoal(Target=t.GoalTarget(value="GoodUnits"), MaxRejectRate=t.GoalMaxRejectRate(value="0.1"),
                       Objective=t.GoalObjective(value="Makespan"))
    assert t.OrderInformation(OrderGoal=goal).OrderGoal.MaxRejectRate.value == "0.1"
    status = t.OrderStatus(Outcome=t.OrderOutcome(value="Fulfilled"), Late=t.OrderLate(value="false"),
                           Progress=t.OrderProgress(Delivered=t.ProgressDelivered(value="3"),
                                                    Rejected=t.ProgressRejected(value="1")),
                           Reasons=t.OrderReasons(value=[]), Warnings=t.OrderWarnings(value=[]),
                           History=t.OrderHistory(value=[t.HistoryEntry(Note=t.HistoryNote(value="n"))]))
    assert status.History.value[0].Note.value == "n" and status.Reasons is not None
    assert status.Outcome.value == "Fulfilled" and status.Progress.Rejected.value == "1"


def test_an_order_says_who_can_make_it():
    """Eligibility (plan D76): a verdict per step and resource, and per role the instances the scheduler may choose."""
    from aas_pydantic import Key, ModelReference, Property
    from aas_model.submodel_templates import order as t
    shell = ModelReference(key=(Key(type_="AssetAdministrationShell", value="https://example/p"),))
    found = t.Eligibility(
        Steps=t.EligibilitySteps(value=[t.StepEligibility(
            Step=t.EligibilityStep(value="Filling"), Required=t.EligibilityRequired(value="lab:Filling"), Resource=t.EligibilityResource(value=shell),
            Capability=t.EligibilityCapability(value="OfferedCapabilities/Filling"), Eligible=t.Eligible(value="false"),
            Reasons=t.EligibilityReasons(value=[Property(value="too much")]))]),
        Roles=t.EligibilityRoles(value=[t.RoleEligibility(
            Role=t.EligibilityRole(value="FillingModule"),
            Instances=t.EligibilityInstances(value=[t.EligibilityInstance(value=shell)]))]))
    (step,), (role,) = found.Steps.value, found.Roles.value
    assert (step.Eligible.value, step.Reasons.value[0].value) == ("false", "too much")
    assert role.Role.value == "FillingModule" and role.Instances.value[0].value == shell


def test_an_order_declares_the_execution_trace_it_collects():
    """Variables/Log on the Order AAS (plan 4.15): a series per record kind of spec 17.10, its rows in the bucket
    execution, selected by the order's own id; the columns that differ per row are RecordTags."""
    from aas_model.id_injector import inject_ids
    from aas_model.order_instances.vial_2ml_order import vial_2ml_order
    from aas_model.submodel_templates.execution_trace import SERIES
    from aas_model.submodel_templates.time_series import RecordField, RecordTag

    order = vial_2ml_order()
    inject_ids(order)
    log = order.variables.Log.value
    assert list(log) == list(SERIES)
    measurements = {name: s.Segments.LinkedSegment["Live"].InfluxDb2Target.Measurement.value for name, s in log.items()}
    assert measurements == {"Tasks": "exec_task", "Nodes": "exec_node", "Steps": "exec_step", "Checks": "exec_check",
                            "Solves": "exec_solve", "Planned": "exec_planned"}
    for series in log.values():
        target = series.Segments.LinkedSegment["Live"].InfluxDb2Target
        assert target.Bucket.value == "execution"
        assert target.Tags.tag["batch"].value == order.id
    nodes = log["Nodes"].Metadata.Record.field
    assert isinstance(nodes["task"], RecordTag) and isinstance(nodes["node"], RecordTag)
    assert isinstance(nodes["span_id"], RecordField) and isinstance(nodes["outcome"], RecordField)


def test_a_tag_value_may_be_an_iri_but_not_break_a_flux_string():
    import pytest
    from aas_model.submodel_templates.time_series import Tag

    assert Tag(id_short="batch", value="https://smartproductionlab.aau.dk/aas/Order0032").value.endswith("Order0032")
    with pytest.raises(ValueError):
        Tag(id_short="batch", value='a" or "b')


def test_a_deviation_closed_without_a_recovery_of_its_own_says_how():
    from aas_pydantic import Property
    from aas_model.submodel_templates import deviations as d
    order = vial_2ml_order()
    order.deviations = d.Deviations(Records=d.DeviationRecords(value=[
        d.Deviation(Closure=d.DeviationClosure(At=d.ClosureAt(value="2026-12-22T12:00:00+00:00"), Reason=d.ClosureReason(value="gone"),
                                               StillOpen=d.ClosureStillOpen(value=[Property(value="S is Aborted")]))),
        d.Deviation(Closure=d.DeviationClosure(ClosedWith=d.ClosedWith(value="https://example/p/tasks/1/deviation")))]))
    doc = json.loads(json_serialization.object_store_to_json(build_from_model(order)))
    records = _by_name(next(s for s in doc["submodels"] if s["idShort"] == "Deviations")["submodelElements"])["Records"]["value"]
    person, other = (_by_name(_by_name(r["value"])["Closure"]["value"]) for r in records)
    assert set(person) == {"At", "Reason", "StillOpen"} and person["StillOpen"]["value"][0]["value"] == "S is Aborted"
    assert set(other) == {"At", "ClosedWith"} and other["ClosedWith"]["value"].endswith("/deviation")


def test_an_orders_deviations_say_what_failed_and_where_its_evidence_is():
    """D66: one record per task that failed; an order with none has no Deviations."""
    from aas_pydantic import Key, ModelReference, Property
    from aas_model.constants import DEVIATION, LAB, SM_DEVIATIONS
    from aas_model.submodel_templates import deviations as d
    order = vial_2ml_order()
    assert order.deviations is None
    task, shuttle = "https://example/p/tasks/1", "https://example/aas/Shuttle1"
    order.deviations = d.Deviations(Records=d.DeviationRecords(value=[d.Deviation(
        DeviationId=d.DeviationId(value=f"{task}/deviation"), State=d.DeviationState(value="Open"),
        RaisedAt=d.DeviationRaisedAt(value="2026-12-22T12:00:00+00:00"), Task=d.DeviationTask(value=task),
        Unit=d.DeviationUnit(value="urn:uuid:1"),
        Concerns=d.DeviationConcerns(value=[Property(value="urn:uuid:1"), Property(value=shuttle)]),
        Cause=d.DeviationCause(
            Node=d.CauseNode(value="07 Filling"), Capability=d.CauseCapability(value="CapabilityDescription/Filling"),
            Resource=d.CauseResource(value=ModelReference(key=(Key(type_="AssetAdministrationShell", value=shuttle),))),
            Check=d.CauseCheck(value="Pre"), CallStatus=d.CauseCallStatus(value="PreconditionFailed"),
            Error=d.CauseError(value="E"), Message=d.CauseMessage(value="m"), Invocation=d.CauseInvocation(value="urn:uuid:2")))]))
    doc = json.loads(json_serialization.object_store_to_json(build_from_model(order)))
    sm = next(s for s in doc["submodels"] if s["idShort"] == "Deviations")
    assert sm["semanticId"]["keys"][0]["value"] == SM_DEVIATIONS
    (record,) = _by_name(sm["submodelElements"])["Records"]["value"]
    r = _by_name(record["value"])
    assert set(r) == {"DeviationId", "State", "RaisedAt", "Task", "Unit", "Concerns", "Cause"}
    assert r["State"]["supplementalSemanticIds"][0]["keys"][0]["value"] == f"{LAB}DeviationState"
    assert [e["value"] for e in r["Concerns"]["value"]] == ["urn:uuid:1", shuttle]
    assert set(_by_name(r["Cause"]["value"])) == {"Node", "Capability", "Resource", "Check", "CallStatus", "Error", "Message",
                                                  "Invocation"}
    assert all(e["semanticId"]["keys"][0]["value"].startswith(DEVIATION) for e in _walk(sm["submodelElements"])
               if "semanticId" in e)
