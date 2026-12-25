"""The execution trace an order collects (plan 4.15, D48; execution-model.md 17.10), declared as a resource declares the
calls it logs: ``Variables/Log/<series>``, one TimeSeries SMC per record kind, its Record the row's columns and its
LinkedSegment where the rows are.

Structure::

    Variables                        (on the Order AAS)
    └── Log
        ├── Tasks      exec_task     one row per task (a unit's run of the process)
        ├── Nodes      exec_node     one per node of the graph a task ran
        ├── Steps      exec_step     one per phase of a leaf's call cycle
        ├── Checks     exec_check    one per evaluation episode of a condition
        ├── Solves     exec_solve    one per solve of the scheduler
        └── Planned    exec_planned  one per leaf of a task as scheduled

The columns are the same for every order (17.10); what an order decides is where its rows go: the segment's Bucket and
Measurement, and its fixed Tags (``batch``: the order's AAS id, so a series holds this order's rows only). The executor
(bt-controller) reads the declaration from the Order AAS when it runs the order and writes there; the InfluxDB origin and
its token stay the executor's configuration. Columns that differ per row and select rows (the task, the node) are
RecordTags; the rest are fields. Every row also carries the run's tags (process, run, task_kind, controller).
"""

from __future__ import annotations

from typing import Dict, Optional

from pydantic import model_validator

from aas_pydantic.aas_model import AasIdString
from aas_pydantic.submodel_templates.time_series import Name

from aas_model.submodel_templates.time_series import (
    Bucket, DmpLinkedSegment, InfluxDb2Target, Measurement, RecordField, RecordTag, Tag, Tags, TimeSeriesCollection,
    TimeSeriesMetadata, TimeSeriesRecord, TimeSeriesSegments, TargetWriteMode,
)
from aas_model.submodel_templates.variables import LogGroup, Variables

TRACE_BUCKET = "execution"

# The run's tags, on every row.
_RUN = {"process": "The Process AAS the task runs", "run": "The executor's run (a batch started once)",
        "task_kind": "ISA-95's operation type: production, maintenance, quality, inventory",
        "controller": "The executor that wrote the row (bt:<id>)"}
# The fields of every span.
_SPAN = {"span_id": ("xs:string", "The span's id"), "parent_id": ("xs:string", "The enclosing span's id"),
         "status": ("xs:string", "running at the start; at the end how it ended"),
         "end_ns": ("xs:long", "Its end, ns since the epoch"), "duration_ms": ("xs:double", "From start to end")}

# series -> (measurement, name, row tags, fields)
SERIES: Dict[str, tuple] = {
    "Tasks": ("exec_task", "Tasks", {"task": "The task's IRI (D50)"},
              {"unit": ("xs:string", "The unit the task makes"), "error": ("xs:string", "Why it failed"),
               "error_node": ("xs:string", "The node that threw")}),
    "Nodes": ("exec_node", "Graph nodes", {"task": "The task's IRI", "node": "The node, as the compiled tree names it",
                                           "capability": "The capability's short name", "resource": "The instance's AAS id",
                                           "role": "The role it runs on"},
              {"outcome": ("xs:string", "The outcome the call answered"), "error": ("xs:string", "The skill's error"),
               "message": ("xs:string", "The call's message"), "invocation": ("xs:string", "The invocation's id"),
               "call_status": ("xs:string", "The call's status"),
               "capability_path": ("xs:string", "The capability in its resource's AAS"),
               "inputs": ("xs:string", "What the call sent the resource, as sent (JSON)"),
               "outputs": ("xs:string", "What the Operation answered (JSON)"),
               "subjects": ("xs:string", "The subjects' ids and state as read for the call (JSON)"),
               "ahead_ms": ("xs:long", "How long it ran before what it needed by its end had ended (17.2)")}),
    "Steps": ("exec_step", "Call-cycle phases", {"task": "The task's IRI", "node": "The node", "phase": "The phase: pre, "
              "start-effects, call, invoke, reply, end-effects, await, post, cond-wait"},
              {"invocation": ("xs:string", "The invocation's id (invoke)")}),
    "Checks": ("exec_check", "Condition checks", {"task": "The task's IRI", "node": "The node",
                                                  "check": "Pre, Invariant, Post, Guard, Until, Await, Condition"},
               {"result": ("xs:boolean", "The condition's result"), "polls": ("xs:long", "How often it was evaluated"),
                "query": ("xs:string", "The query as evaluated"),
                "evidence": ("xs:string", "On false: what the store held of its subjects (JSON)"),
                "error": ("xs:string", "The store could not answer")}),
    "Solves": ("exec_solve", "Scheduler solves", {"trigger": "start; later ended, failure, outcome, drift, overtaken, window"},
               {"objective": ("xs:long", "The objective's value"), "makespan_ms": ("xs:long", "The makespan"),
                "n": ("xs:long", "Units in progress at once"), "units": ("xs:long", "Units scheduled"),
                "instances": ("xs:long", "Instances of the line"),
                "origin_ns": ("xs:long", "The wall-clock time of the schedule's time 0"),
                "inputs": ("xs:string", "What the solve assumed (JSON)"),
                "conflicts": ("xs:string", "Without a schedule: what cannot hold together (JSON)")}),
    "Planned": ("exec_planned", "Planned leaves", {"task": "The task's IRI", "node": "The leaf's idShort",
                                                   "capability": "The capability's short name",
                                                   "resource": "The instance planned", "role": "The role"},
                {"start_ms": ("xs:long", "Its start from the schedule's time 0"),
                 "assumed_ms": ("xs:long", "The duration assumed"),
                 "reason": ("xs:string", "What holds its start (the tight constraint)"),
                 "path": ("xs:string", "The leaf's path in the ProcessStructures"),
                 "solve_ns": ("xs:long", "When the solve that planned it ended")}),
}


def trace_series(series: str, bucket: str = TRACE_BUCKET, batch: str = "{aas_id}") -> TimeSeriesCollection:
    """One of the trace's series: its row and where its rows go."""
    measurement, name, tags, fields = SERIES[series]
    record: Dict = {key: RecordTag(description=text) for key, text in {**tags, **_RUN}.items()}
    record.update({key: RecordField(value_type=vt, description=text) for key, (vt, text) in {**_SPAN, **fields}.items()})
    return TimeSeriesCollection(
        Metadata=TimeSeriesMetadata(Name=Name(value={"en": name}), Record=TimeSeriesRecord(field=record)),
        Segments=TimeSeriesSegments(LinkedSegment={"Live": DmpLinkedSegment(InfluxDb2Target=InfluxDb2Target(
            Bucket=Bucket(value=bucket), Measurement=Measurement(value=measurement),
            Tags=Tags(tag={"batch": Tag(value=batch)}), WriteMode=TargetWriteMode(value="Asynchronous")))}),
    )


def trace_log(bucket: str = TRACE_BUCKET) -> LogGroup:
    """The trace an order collects, every series of it."""
    return LogGroup(value={series: trace_series(series, bucket) for series in SERIES})


class OrderVariables(Variables):
    """An order's Variables: the execution trace it collects, in its Log, added unless authored."""
    id_short: AasIdString = "Variables"

    @model_validator(mode="after")
    def _the_trace_unless_authored(self):
        if self.Log is None:
            self.Log = trace_log()
        return self
