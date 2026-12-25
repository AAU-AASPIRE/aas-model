"""The lab's resource types and the conventions they share.

- ``resources``: the resource types, from ``Resource`` to the concrete station, shuttle and system types, each with
  the submodels and capabilities that hold for its kind.
- ``operational``: the PackML contract the stations and shuttles speak, per protocol (interfaces, control
  component, mappings, variables), which an instance picks (``mqtt_contract``, ``opcua_contract``), and the
  command schemas.
- ``references``: references into a resource's own submodels and the idShorts of its interfaces.

The submodel templates these build on (IDTA templates and our extensions) are in ``aas_model.submodel_templates``.
"""

from .resources import (
    CappingModule, CompositeResource, FillingModule, InspectionModule, LoadingModule, PlanarShuttle,
    PlanarTable, ProductionLine, Resource, ResourceNameplate, ResourceTypeAAS, Shuttle, SoftwareResource, Station,
    RejectingModule, StopperingModule, System, UnloadingModule,
)
from .operational import mqtt_contract, opcua_contract
from .references import (
    MQTT_INTERFACE, OPCUA_INTERFACE, action_member_ref, affordance_ref, capability_property_ref, capability_ref,
    operation_ref, operation_variable_ref, series_segment_ref, skill_ref, subject_ref,
    variable_ref,
)

__all__ = [
    "Resource", "ResourceNameplate", "ResourceTypeAAS",
    "Station", "StopperingModule", "CappingModule", "FillingModule", "LoadingModule", "UnloadingModule",
    "RejectingModule", "InspectionModule",
    "Shuttle", "PlanarShuttle",
    "SoftwareResource",
    "System", "CompositeResource", "ProductionLine", "PlanarTable",
    "mqtt_contract", "opcua_contract",
    "MQTT_INTERFACE", "OPCUA_INTERFACE",
    "action_member_ref", "affordance_ref", "capability_property_ref", "capability_ref",
    "operation_ref", "operation_variable_ref", "series_segment_ref", "skill_ref", "subject_ref",
    "variable_ref",
]
