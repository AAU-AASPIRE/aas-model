"""References into a resource's own submodels, one function per path, and the idShorts of its interfaces.

A reference's shape follows where its element sits in the AAS, not the element's class, so the paths are
kept here in one place. The submodel ids (``constants``) are resolved by the id injector.
"""

from __future__ import annotations

from aas_pydantic import Key, ModelReference

from aas_model.constants import (
    AID_SUBMODEL_ID, CAPABILITIES_SUBMODEL_ID, PARAMETERS_SUBMODEL_ID, SKILLS_SUBMODEL_ID, VARIABLES_SUBMODEL_ID,
)

# The idShorts of an asset's one interface per protocol. No protocol is a default: every reference into the AID
# names its interface.
MQTT_INTERFACE = "interface_mqtt"
OPCUA_INTERFACE = "interface_opcua"
HTTP_INTERFACE = "interface_http"

# How often a state variable observed over OPC UA is sampled and published, in seconds: a Source's PollingInterval.
# Without one the DMP subscribes with a publishing interval of 1 s, and the behaviour tree, which waits for an observed
# effect (a claim, a move), waits for that. The mapping's DefaultPollingInterval does not reach an observed source.
OPCUA_STATE_INTERVAL_S = "0.1"


def _collections(*names: str) -> tuple[Key, ...]:
    return tuple(Key(type_="SubmodelElementCollection", value=name) for name in names)


def affordance_ref(interface: str, kind: str, name: str) -> ModelReference:
    """The affordance ``name`` of ``interface`` in the AID; ``kind`` is ``properties``, ``actions`` or
    ``events``."""
    return ModelReference(key=(Key(type_="Submodel", value=AID_SUBMODEL_ID),
                               *_collections(interface, "InteractionMetadata", kind, name)))


def action_member_ref(interface: str, action: str, schema: str, *members: str) -> ModelReference:
    """The ``input`` or ``output`` DataSchema of an action, or one of its object members
    (``.../output/properties/State``)."""
    keys = affordance_ref(interface, "actions", action).key + _collections(schema)
    for member in members:
        keys += _collections("properties", member)
    return ModelReference(key=keys)


def skill_ref(name: str) -> ModelReference:
    """The skill ``name`` in the Skills submodel (ARSO)."""
    return ModelReference(key=(Key(type_="Submodel", value=SKILLS_SUBMODEL_ID), *_collections(name)))


def operation_ref(skill: str, command: str = "Start") -> ModelReference:
    """The delegated Operation of a skill's command (``Skills/<skill>/<command>/<command>``, the Operation named like
    its command); AIMC Sources and response Sinks address its variables (:func:`operation_variable_ref`)."""
    return ModelReference(key=skill_ref(skill).key + _collections(command) + (Key(type_="Operation", value=command),))


def operation_variable_ref(skill: str, variable: str, element_type: str = "Property") -> ModelReference:
    """One variable of a skill's delegated Operation."""
    return ModelReference(key=operation_ref(skill).key + (Key(type_=element_type, value=variable),))


def variable_ref(*path: str) -> ModelReference:
    """A Property in a group of Variables, e.g. ``variable_ref("Measurements", "Image")``. The key types are what
    the Variables submodel stores: the resolver checks reference key types against the repository."""
    return ModelReference(key=(Key(type_="Submodel", value=VARIABLES_SUBMODEL_ID), *_collections(*path[:-1]),
                               Key(type_="Property", value=path[-1])))


def state_variable_ref(name: str) -> ModelReference:
    """A state variable of the resource's Knowledge (``Variables/Knowledge/<name>``): the sink of a mapping that keeps
    it in the state store (observed state, D36), as a series segment is the sink of one that keeps a time series."""
    return ModelReference(key=(Key(type_="Submodel", value=VARIABLES_SUBMODEL_ID),
                               Key(type_="SubmodelElementCollection", value="Knowledge"),
                               Key(type_="SubmodelElementCollection", value=name)))


def parameter_ref(*path: str) -> ModelReference:
    """A Property of the resource's Parameters, e.g. ``parameter_ref("MaterialLoad", "Lot")``: the source of a mapping that
    puts a setting into the state store."""
    return ModelReference(key=(Key(type_="Submodel", value=PARAMETERS_SUBMODEL_ID), *_collections(*path[:-1]),
                               Key(type_="Property", value=path[-1])))


def derivation_subject_ref(name: str, index: int) -> ModelReference:
    """An item of the Subjects of a state variable's Derivation (``Variables/Knowledge/<name>/Derivation/Subjects/<index>``)."""
    return ModelReference(key=(*state_variable_ref(name).key, *_collections("Derivation"),
                               Key(type_="SubmodelElementList", value="Subjects"),
                               Key(type_="ReferenceElement", value=str(index))))


def coordinate_ref(name: str, aas_id: str = "{aas_id}") -> ModelReference:
    """A coordinate of an AAS's Variables (``Variables/Measurements/Coordinates/<name>``): what another coordinate is
    relative to. Of this AAS unless ``aas_id`` names another (a shuttle's mover is relative to its table's base)."""
    return ModelReference(key=(Key(type_="Submodel", value=f"{aas_id}/submodels/Variables"),
                               *_collections("Measurements", "Coordinates", name)))


def series_segment_ref(group: str, series: str, segment: str = "Live") -> ModelReference:
    """A TimeSeries LinkedSegment in Variables, e.g. ``.../Variables/State/Module/Segments/Live``: the target
    of a history Sink."""
    return ModelReference(key=(Key(type_="Submodel", value=VARIABLES_SUBMODEL_ID),
                               *_collections(group, series, "Segments", segment)))


def capability_ref(capability_set: str, name: str) -> ModelReference:
    """The Capability ``name`` of a CapabilitySet in the CapabilityDescription."""
    return ModelReference(key=(Key(type_="Submodel", value=CAPABILITIES_SUBMODEL_ID),
                               *_collections(capability_set, name), Key(type_="Capability", value="Capability")))


def capability_property_ref(capability_set: str, name: str, prop: str) -> ModelReference:
    """The Property ``prop`` of a capability, in its PropertyContainer of the same name
    (``.../<name>/PropertySet/<prop>/<prop>``): a named value or a characteristic a condition or effect uses."""
    return ModelReference(key=(Key(type_="Submodel", value=CAPABILITIES_SUBMODEL_ID),
                               *_collections(capability_set, name, "PropertySet", prop),
                               Key(type_="Property", value=prop)))


def subject_ref(capability_set: str, name: str, subject: str) -> ModelReference:
    """A subject of a capability, by its name in the SubjectSet (``.../<name>/SubjectSet/<subject>``, D75): what a condition or
    effect is about, or the value it compares with."""
    return ModelReference(key=(Key(type_="Submodel", value=CAPABILITIES_SUBMODEL_ID),
                               *_collections(capability_set, name, "SubjectSet", subject)))
