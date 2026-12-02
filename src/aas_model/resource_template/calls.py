"""The capabilities' Calls (``execution.Call``, D40) that recur across resources.

A unit's IRI is ``urn:uuid:<uuid>`` (D35). A station queues the commands of the unit it serves by that uuid: Occupy
puts it in the process queue and answers SUCCESS once it is at the head, every command the station then runs for the
unit carries it, Release takes it out. So the uuid is both the unit's name and its claim on the station: the Call
sends it as the uuid of the unit's IRI (``EXECUTION_CALL_UUID``).
"""
from __future__ import annotations

from aas_model.resource_template.references import operation_variable_ref
from aas_model.submodel_templates.execution import Call, TermValue

# A PackML command's terminal State: SUCCESS, or not, with no error code to name a cause.
SUCCEEDED = TermValue(value="SUCCESS", value_type="xs:string")


def packml_call(skill: str, inputs: dict, uuid: tuple = ("Uuid",)) -> Call:
    """The Call of the PackML command of ``skill``: ``inputs`` the idShorts of its Operation's inputs -> their operands,
    those in ``uuid`` sent the uuid of their operand's IRI; it succeeded where its State answers SUCCESS."""
    return Call.of([(operation_variable_ref(skill, name), operand, name in uuid) for name, operand in inputs.items()],
                   success=(operation_variable_ref(skill, "State"), SUCCEEDED))
