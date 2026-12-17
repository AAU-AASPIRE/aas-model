"""The migrated catalog is typed, independent, and usable without legacy YAML."""

import json

import pytest

from aas_model.resource_template.references import skill_ref
from pydantic import BaseModel
from pydantic import ValidationError

from aas_model import Resource, build_from_model, inject_ids
from aas_model.constants import BASE_URL, SCHEMA_BASE
from aas_model.invocation_authoring import operation_path
from aas_model.resource_instances import RESOURCE_FACTORIES
from aas_pydantic.submodel_templates.hierarchical_structures import (
    ArcheType, EntryNode, HierarchicalStructures,
)
from aas_model.resource_template import (
    CompositeResource, Shuttle, SoftwareResource, Station, mqtt_contract, opcua_contract,
)
from aas_model.submodel_templates.aid import DmpAssetInterfacesDescription
from aas_model.resource_template.resources import PlanarShuttle
from aas_pydantic import ExternalReference, Key, ModelReference
from aas_pydantic.submodel_templates.capability_description import CapabilityRealizedBy
from aas_pydantic.convert_pydantic_model import _make_basyx_reference
from test_resource import _document


CATALOG_NAMES = {
    "aauFillingLine", "cappingStation", "dispensingStation", "loadingStation",
    "inspectionStation", "unloadingStation", "orchestrator", "planarShuttle1",
    "planarShuttle2", "planarShuttle3", "planarTable", "productionPlanner",
    "stopperingStation", "inputNest", "goodNest", "rejectNest",
}


def _groups(resource):
    """The authored groups of a resource's Variables."""
    variables = resource.variables
    return filter(None, (variables.State, variables.Measurements, variables.Log))


def test_catalog_covers_every_legacy_resource():
    assert set(RESOURCE_FACTORIES) == CATALOG_NAMES
    identities = [factory().id for factory in RESOURCE_FACTORIES.values()]
    assert len(set(identities)) == len(identities)
    assert all(
        type(factory()).__module__.startswith("aas_model.resource_template.")
        for factory in RESOURCE_FACTORIES.values()
    )


@pytest.mark.parametrize("name", sorted(CATALOG_NAMES))
def test_instances_round_trip_through_specific_and_registration_types(name):
    resource = RESOURCE_FACTORIES[name]()
    encoded = resource.model_dump_json()
    restored = type(resource).model_validate_json(encoded)
    base_restored = Resource.model_validate_json(encoded)

    assert restored.model_dump(mode="json") == json.loads(encoded)
    assert base_restored.model_dump(mode="json") == json.loads(encoded)
    expected = _document(build_from_model(resource))
    assert _document(build_from_model(restored)) == expected
    assert _document(build_from_model(base_restored)) == expected
    assert resource.model_dump_json() == encoded


@pytest.mark.parametrize("name", sorted(CATALOG_NAMES))
def test_each_factory_returns_independent_defaults(name):
    first = RESOURCE_FACTORIES[name]()
    second = RESOURCE_FACTORIES[name]()
    before = second.model_dump_json()
    first.parameters.parameter.clear()
    for group in _groups(first):
        group.value.clear()
    first.skills.Skill.clear()
    first.asset_interfaces_description.InterfaceTemplateForMQTT.clear()
    first.asset_interfaces_description.InterfaceTemplateForOPCUA.clear()
    first.asset_interfaces_mapping_configuration.MappingConfigurations.value.clear()
    assert second.model_dump_json() == before
    assert RESOURCE_FACTORIES[name]().model_dump_json() == before


def _interfaces(resource):
    aid = resource.asset_interfaces_description
    return {**aid.InterfaceTemplateForMQTT, **aid.InterfaceTemplateForOPCUA}


@pytest.mark.parametrize("resource_type, contract", [
    (Resource, None), (Station, None), (Station, mqtt_contract), (Station, opcua_contract), (Shuttle, None),
    (PlanarShuttle, None), (PlanarShuttle, mqtt_contract), (SoftwareResource, None), (CompositeResource, None),
])
def test_resource_types_have_coherent_defaults_and_preserve_empty_imports(resource_type, contract):
    kwargs = {"hierarchical_structures": HierarchicalStructures(
        id_short="HierarchicalStructures", ArcheType=ArcheType(value="OneDown"),
        EntryNode=EntryNode(id_short="EntryNode", global_asset_id="Example"),
    )} if resource_type is CompositeResource else {}
    resource = resource_type(id_short="Example", **kwargs, **(contract() if contract else {}))
    assert isinstance(resource, Resource)
    resolved = resource.model_copy(deep=True)
    inject_ids(resolved)
    for name, skill in resolved.skills.Skill.items():
        _, interface, _, kind, action = (key.value for key in skill.Start.InterfaceReference.value.key)
        assert (kind, action) == ("actions", name)
        assert name in _interfaces(resource)[interface].InteractionMetadata.actions.property_name
        invocation = next(q for q in skill.Start.SkillOperation["Start"].qualifiers
                          if q.type_ == "invocationDelegation")
        assert invocation.value == "http://dmp:8080" + operation_path(
            f"{BASE_URL}/aas/Example/submodels/Skills", f"{name}.Start.Start")
    resource.skills.Skill.clear()
    resource.asset_interfaces_description.InterfaceTemplateForMQTT.clear()
    resource.asset_interfaces_description.InterfaceTemplateForOPCUA.clear()
    for group in _groups(resource):
        group.value.clear()
    resource.asset_interfaces_mapping_configuration.MappingConfigurations.value.clear()
    encoded = resource.model_dump_json()
    assert resource_type.model_validate_json(encoded).model_dump_json() == encoded


def _references(value):
    if isinstance(value, ModelReference):
        yield value
    elif isinstance(value, BaseModel):
        for name in type(value).model_fields:
            yield from _references(getattr(value, name))
    elif isinstance(value, dict):
        for child in value.values():
            yield from _references(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            yield from _references(child)


@pytest.mark.parametrize("name", sorted(CATALOG_NAMES))
def test_all_local_runtime_references_resolve(name):
    resource = RESOURCE_FACTORIES[name]()
    store = build_from_model(resource)
    resolved = resource.model_copy(deep=True)
    inject_ids(resolved)
    for reference in _references(resolved):
        root = reference.key[0].value
        # CCI's optional external type definition is inherited from Resource;
        # it is not a runtime source/sink or part of this instance's store.
        if root == f"{resource.id}/submodels/ControlComponentType":
            continue
        if root.startswith(resource.id):
            assert _make_basyx_reference(reference).resolve(store) is not None


def test_filling_line_and_table_topology_matches_catalog_identities():
    line = RESOURCE_FACTORIES["aauFillingLine"]()
    table = RESOURCE_FACTORIES["planarTable"]()
    station_names = (
        "stopperingStation", "cappingStation", "dispensingStation", "loadingStation",
        "unloadingStation", "inspectionStation",
    )
    stations = [RESOURCE_FACTORIES[name]() for name in station_names]
    assert set(line.hierarchical_structures.EntryNode.Node) == {
        station.id_short for station in stations
    } | {table.id_short, "FillingModuleAAS"}                      # and the example's filling module (examples/aas)
    robots = {"LoadingStationAAS": "KUKA1AAS", "UnloadingStationAAS": "KUKA4AAS"}   # the robot modules' robots
    for station in stations:
        robot = robots.get(station.id_short)
        assert station.hierarchical_structures.ArcheType.value == ("Full" if robot else "OneUp")
        assert set(station.hierarchical_structures.EntryNode.Node) == {line.id_short, *([robot] if robot else [])}
    for number in (1, 2, 3):
        shuttle = RESOURCE_FACTORIES[f"planarShuttle{number}"]()
        assert shuttle.id_short in table.hierarchical_structures.EntryNode.Node
        assert set(shuttle.hierarchical_structures.EntryNode.Node) == {table.id_short}
        assert isinstance(shuttle, Shuttle)


def test_system_type_requires_its_hierarchical_structure():
    with pytest.raises(ValidationError, match="hierarchical_structures"):
        CompositeResource(id_short="IncompleteSystem")


def test_motion_schema_operation_and_mapping_describe_the_same_payload():
    shuttle = RESOURCE_FACTORIES["planarShuttle1"]()
    skill = shuttle.skills.Skill["MoveToPosition"]
    assert [(v.id_short, v.value_type) for v in skill.Start.SkillOperation["Start"].input_variable[:3]] == [
        ("X", "xs:double"), ("Y", "xs:double"), ("Theta", "xs:double"),
    ]
    # Only the pose: which place, and on whose behalf, is the capability's Call's to turn into it.
    assert not skill.Start.SkillOperation["Start"].input_variable[3:]
    # The planar controller's Skills/MoveToPosition/Start(Session, X, Y, Rz) of the shuttle's module, over OPC UA.
    action = shuttle.asset_interfaces_description.InterfaceTemplateForOPCUA[
        "interface_opcua"
    ].InteractionMetadata.actions.property_name["MoveToPosition"]
    assert action.forms.href.value == "/0:Objects/2:PlanarShuttle1/2:Skills/2:MoveToPosition/2:Start"
    assert action.uav_componentOf.value == "/0:Objects/2:PlanarShuttle1/2:Skills/2:MoveToPosition"
    assert action.synchronous.value == "true"
    assert [v.id_short for v in skill.Start.SkillOperation["Start"].in_output_variable] == ["Uuid", "ProductID"]
    mapping = next(
        m for m in shuttle.asset_interfaces_mapping_configuration.MappingConfigurations.value
        if m.id_short == "MoveToPosition"
    )
    assert [source.SourceId.value for source in mapping.Sources.value] == [
        "Uuid", "ProductID", "X", "Y", "Theta",
    ]
    assert b"X = sources.X, Y = sources.Y, Rz = sources.Theta" in mapping.Transformation.value
    assert b"Session = sources.Uuid" in mapping.Transformation.value
    assert [sink.SinkId.value for sink in mapping.ResponseSinks.value] == [
        "Uuid", "State", "Outcome", "ProductID",
    ]
    # The device never sees ProductID; the reply echoes the caller's value.
    assert b"ProductID" not in mapping.Transformation.value
    assert b"ProductID = requestSources.ProductID" in mapping.ResponseTransformation.value
    assert all(sink.Sink.value.key[-2].type_ == "Operation"
               and sink.Sink.value.key[-1].value == sink.SinkId.value
               for sink in mapping.ResponseSinks.value)


def test_extra_station_telemetry_has_variables_and_live_mappings():
    dispensing = RESOURCE_FACTORIES["dispensingStation"]()
    camera = RESOURCE_FACTORIES["inspectionStation"]()
    for resource, kinds in ((dispensing, {"Weight": "TimeSeriesCollection"}),
                            (camera, {"Image": "VariableProp", "QualityResult": "TimeSeriesCollection", "Coordinates": "Coordinates"})):
        assert {k: type(v).__name__ for k, v in resource.variables.Measurements.value.items()} == kinds
        mappings = resource.asset_interfaces_mapping_configuration.MappingConfigurations.value
        assert set(kinds) - {"Coordinates"} <= {m.id_short for m in mappings}       # coordinates are static


def test_software_commands_include_their_native_payload_inputs():
    planner = RESOURCE_FACTORIES["productionPlanner"]()
    assert {v.id_short for v in planner.skills.Skill["Plan"].Start.SkillOperation["Start"].input_variable} == {
        "Assets", "Order",
    }
    assert set(planner.variables.State.value) == {"Station"}
    assert "StationState" in planner.asset_interfaces_description.InterfaceTemplateForMQTT[
        "interface_mqtt"
    ].InteractionMetadata.properties.property_name
    orchestrator = RESOURCE_FACTORIES["orchestrator"]()
    props = orchestrator.asset_interfaces_description.InterfaceTemplateForMQTT[
        "interface_mqtt"
    ].InteractionMetadata.properties.property_name
    assert "State" in props
    assert "StationState" not in props
    mappings = orchestrator.asset_interfaces_mapping_configuration.MappingConfigurations.value
    assert "MQTT" not in {m.id_short for m in mappings}
    assert "StationState" in {m.id_short for m in mappings}
    for name in ("Start", "Unsuspend"):
        inputs = orchestrator.skills.Skill[name].Start.SkillOperation["Start"].input_variable
        assert [v.id_short for v in inputs] == ["Process"]


def test_static_location_does_not_advertise_a_nonexistent_live_interface():
    resource = Station(id_short="Static")
    location = resource.parameters.parameter["Location"]
    assert all(getattr(location, axis).interface_reference is None for axis in ("x", "y", "yaw"))


@pytest.mark.parametrize("contract,interface,state", [
    (mqtt_contract, "interface_mqtt", {"StationState"}),
    (opcua_contract, "interface_opcua", {"State", "ProcessQueue"}),
])
def test_generic_contracts_do_not_claim_instance_specific_operations_or_telemetry(contract, interface, state):
    resource = Station(id_short="Generic", **contract())
    assert set(_interfaces(resource)) == {interface}
    interaction = _interfaces(resource)[interface].InteractionMetadata
    assert set(interaction.actions.property_name) == {"Halt", "Occupy", "Release"}
    assert set(interaction.properties.property_name) == state
    assert set(resource.skills.Skill) == {"Halt", "Occupy", "Release"}
    assert set(resource.variables.State.value) == {"Station"}
    assert resource.capability_description.CapabilitySet == {}


@pytest.mark.parametrize("template", [Resource, Station, SoftwareResource, CompositeResource])
def test_non_station_resources_do_not_inherit_physical_location_or_station_skills(template):
    kwargs = {"hierarchical_structures": HierarchicalStructures(
        id_short="HierarchicalStructures", ArcheType=ArcheType(value="OneDown"),
        EntryNode=EntryNode(id_short="EntryNode", global_asset_id="Generic"),
    )} if template is CompositeResource else {}
    resource = template(id_short="Generic", **kwargs)
    assert _interfaces(resource) == {}
    assert resource.skills.Skill == {}
    assert list(_groups(resource)) == []
    assert ("Location" in resource.parameters.parameter) is (template is Station)


def test_module_control_and_location_are_declared_where_they_hold():
    """A station and a shuttle are under module control and say where they are; the protocol (the skills, the
    interface, the state's series) is the instance's."""
    station, shuttle = Station(id_short="Station"), Shuttle(id_short="Shuttle")
    assert "Location" in station.parameters.parameter and "Location" in shuttle.parameters.parameter
    assert station.skills.Skill == {} and shuttle.skills.Skill == {}
    assert set(station.variables.Knowledge.variable) == {"OccupiedBy"}
    assert set(shuttle.variables.Knowledge.variable) == {"OccupiedBy", "Location", "X", "Y"}
    assert set(shuttle.capability_description.CapabilitySet) == {"ModuleControl"}
    lab = Station(id_short="Lab", **mqtt_contract())
    assert set(lab.skills.Skill) == {"Halt", "Occupy", "Release"}
    assert set(lab.variables.State.value) == {"Station"}
    assert isinstance(RESOURCE_FACTORIES["planarShuttle1"](), Shuttle)
    assert "Location" not in SoftwareResource(id_short="Planner").parameters.parameter


def test_dispensing_type_declares_capability_but_not_vendor_skill_or_weight():
    from aas_model.resource_template.resources import DispensingStation

    station = DispensingStation(id_short="GenericDispensing")
    assert set(station.capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer) == {"Dispensing"}
    assert station.variables.Measurements is None
    assert "Dispensing" not in station.skills.Skill
    assert _interfaces(station) == {}
    concrete = RESOURCE_FACTORIES["dispensingStation"]()
    assert "Dispensing" in concrete.skills.Skill
    action = _interfaces(concrete)["interface_opcua"].InteractionMetadata.actions.property_name["Dispensing"]
    assert set(action.input.properties.property_name) == {"Uuid", "Volume"}
    assert f"{SCHEMA_BASE}/commandResponse.schema.json" in action.output.supplemental_semantic_ids


def test_no_protocol_is_a_default_interface():
    aid = DmpAssetInterfacesDescription(id_short="AssetInterfacesDescription")
    assert aid.InterfaceTemplateForMQTT == {} and aid.InterfaceTemplateForOPCUA == {}
    assert _interfaces(Station(id_short="Generic")) == {}


@pytest.mark.parametrize("name,interface", [
    ("stopperingStation", "interface_mqtt"),
    ("dispensingStation", "interface_opcua"),
])
def test_station_bindings_use_one_protocol_only(name, interface):
    resource = RESOURCE_FACTORIES[name]()
    assert set(_interfaces(resource)) == {interface}
    aid_keys = [
        reference.key for reference in _references(resource)
        if reference.key[0].value.endswith("/submodels/AssetInterfacesDescription")
    ]
    assert aid_keys and {keys[1].value for keys in aid_keys} == {interface}


def test_dispensing_observes_the_weight_at_a_fast_sampling_interval():
    resource = RESOURCE_FACTORIES["dispensingStation"]()
    weight = next(
        m for m in resource.asset_interfaces_mapping_configuration.MappingConfigurations.value
        if m.id_short == "Weight"
    )
    assert weight.Sources.value[0].PollingInterval.value == "0.1"
    prop = _interfaces(resource)["interface_opcua"].InteractionMetadata.properties.property_name["Weight"]
    assert prop.forms.href.value == "/?id=ns=2;s=Station.Weight"
    assert prop.observable.value == "true"


def test_direct_typed_defaults_are_independent_across_resources():
    from aas_model.resource_template.resources import StopperingStation

    assert StopperingStation.model_fields["capability_description"].default_factory is None

    first = Station(id_short="First", **mqtt_contract())
    second = Station(id_short="Second", **mqtt_contract())
    first.variables.State.value.clear()
    first.skills.Skill.clear()
    assert set(second.variables.State.value) == {"Station"}
    assert "Halt" in second.skills.Skill

    first_capability = StopperingStation(id_short="First")
    second_capability = StopperingStation(id_short="Second")
    first_capability.capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer.clear()
    assert "Stoppering" in second_capability.capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer


def test_graph_validation_rejects_invalid_direct_dict_insertions_before_aas_export():
    resource = RESOURCE_FACTORIES["dispensingStation"]()
    resource.skills.Skill["Invalid"] = 42
    with pytest.warns(UserWarning, match="Pydantic serializer warnings"):
        with pytest.raises(ValidationError):
            build_from_model(resource)


def test_shuttle_instances_use_the_shared_shuttle_type():
    for name in ("planarShuttle1", "planarShuttle2", "planarShuttle3"):
        assert type(RESOURCE_FACTORIES[name]()) is PlanarShuttle


def test_orchestrator_http_interface_is_not_inherited_by_other_software():
    orchestrator = RESOURCE_FACTORIES["orchestrator"]()
    http = orchestrator.asset_interfaces_description.InterfaceTemplateForHTTP["interface_http"]
    assert set(http.InteractionMetadata.actions.property_name) == {"Start", "Stop", "Reset"}
    assert "Health" in http.InteractionMetadata.properties.property_name
    assert SoftwareResource(id_short="Generic").asset_interfaces_description.InterfaceTemplateForHTTP == {}
    assert RESOURCE_FACTORIES["productionPlanner"]().asset_interfaces_description.InterfaceTemplateForHTTP == {}


@pytest.mark.parametrize("name", sorted(CATALOG_NAMES))
def test_factory_authored_skills_resolve_their_invocations_and_empty_imports_stay_empty(name):
    resource = RESOURCE_FACTORIES[name]()
    resolved = resource.model_copy(deep=True)
    inject_ids(resolved)
    for skill_name, skill in resolved.skills.Skill.items():
        invocation = next(q for q in skill.Start.SkillOperation["Start"].qualifiers
                          if q.type_ == "invocationDelegation")
        assert invocation.value == "http://dmp:8080" + operation_path(
            f"{BASE_URL}/aas/{resource.id_short}/submodels/Skills", f"{skill_name}.Start.Start")
    resource.skills.Skill.clear()
    resource.asset_interfaces_description.InterfaceTemplateForMQTT.clear()
    resource.asset_interfaces_description.InterfaceTemplateForOPCUA.clear()
    for group in _groups(resource):
        group.value.clear()
    resource.asset_interfaces_mapping_configuration.MappingConfigurations.value.clear()
    encoded = resource.model_dump_json()
    assert Resource.model_validate_json(encoded).model_dump_json() == encoded


@pytest.mark.parametrize("names, template, group", [
    (("stopperingStation", "cappingStation", "dispensingStation"), Station, "OfferedCapabilities"),
    (("loadingStation", "unloadingStation"), Station, "OfferedCapabilities"),
])
def test_related_stations_share_their_type_and_capability_group(names, template, group):
    for name in names:
        resource = RESOURCE_FACTORIES[name]()
        assert isinstance(resource, template)
        assert set(resource.capability_description.CapabilitySet) == {group, "ModuleControl"}


def test_capability_realization_is_explicit_and_not_a_skill_naming_rule():
    resource = RESOURCE_FACTORIES["dispensingStation"]()
    relations = resource.capability_description.CapabilitySet[
        "OfferedCapabilities"
    ].CapabilityContainer["Dispensing"].CapabilityRelations.CapabilityRealizedBy
    assert relations["RealizedBy_Dispensing"].first.key[-1].value == "Capability"
    # The realizing skill is an element of this AAS: a ModelReference into its Skills.
    assert relations["RealizedBy_Dispensing"].second == skill_ref("Dispensing")
    relations["RealizedBy_AlternativeImplementation"] = CapabilityRealizedBy(
        id_short="RealizedBy_AlternativeImplementation",
        first=relations["RealizedBy_Dispensing"].first.model_copy(deep=True),
        second=ExternalReference(key=(Key(
            type_="GlobalReference",
            value="{aas_id}/submodels/Skills/AlternativeImplementation",
        ),)),
    )
    assert "RealizedBy_AlternativeImplementation" in relations


@pytest.mark.parametrize("name, group, capability, skill", [
    ("stopperingStation", "OfferedCapabilities", "Stoppering", "Stoppering"),
    ("cappingStation", "OfferedCapabilities", "Capping", "Capping"),
    ("dispensingStation", "OfferedCapabilities", "Dispensing", "Dispensing"),
    ("loadingStation", "OfferedCapabilities", "Loading", "Loading"),
    ("unloadingStation", "OfferedCapabilities", "Unloading", "Unloading"),
    ("unloadingStation", "OfferedCapabilities", "Scrap", "Scrap"),
    ("inspectionStation", "OfferedCapabilities", "Capture", "Capture"),
    ("planarShuttle1", "AuxiliaryCapabilities", "MoveToPosition", "MoveToPosition"),
    ("orchestrator", "AuxiliaryCapabilities", "Orchestrate", "Start"),
    ("productionPlanner", "AuxiliaryCapabilities", "Plan", "Plan"),
])
def test_capabilities_explicitly_link_to_the_selected_implementation(name, group, capability, skill):
    resource = RESOURCE_FACTORIES[name]()
    container = resource.capability_description.CapabilitySet[group].CapabilityContainer[capability]
    assert skill in resource.skills.Skill
    assert container.CapabilityRelations is not None
    relation = next(iter(container.CapabilityRelations.CapabilityRealizedBy.values()))
    assert relation.first.key[-1].value == "Capability"
    assert relation.second == skill_ref(skill)
    exported = resource.model_copy(deep=True)
    inject_ids(exported)
    target = exported.capability_description.CapabilitySet[group].CapabilityContainer[
        capability
    ].CapabilityRelations.CapabilityRealizedBy[relation.id_short]
    assert target.first.key[0].value == f"{resource.id}/submodels/CapabilityDescription"
    assert [key.value for key in target.second.key] == [
        f"{resource.id}/submodels/Skills", skill,
    ]


def test_optional_operation_outputs_carry_the_dmp_qualifier_through_export():
    from basyx.aas.adapter.json import json_serialization
    from aas_model.builder import build_from_model
    from aas_model.submodel_templates.control_component_instance import OPERATION_VARIABLE_OPTIONAL

    doc = json.loads(json_serialization.object_store_to_json(build_from_model(RESOURCE_FACTORIES["dispensingStation"]())))
    skills = next(s for s in doc["submodels"] if s["idShort"] == "Skills")
    skill = next(s for s in skills["submodelElements"] if s["idShort"] == "Dispensing")
    start = next(e for e in skill["value"] if e["idShort"] == "Start")
    operation = next(e for e in start["value"] if e["modelType"] == "Operation")
    qualifiers = {v["value"]["idShort"]: v["value"].get("qualifiers", [])
                  for v in operation["outputVariables"] + operation["inoutputVariables"]}
    # Outcome may be absent from the reply (commandResponse makes it optional); State and Uuid may not.
    assert qualifiers["State"] == [] and qualifiers["Uuid"] == []
    [optional] = qualifiers["Outcome"]
    assert optional["semanticId"]["keys"][0]["value"] == OPERATION_VARIABLE_OPTIONAL
    assert (optional["type"], optional["value"], optional["valueType"], optional["kind"]) == (
        "Optional", "true", "xs:boolean", "ConceptQualifier")


def test_a_shuttle_holds_its_unit_on_its_mount_above_its_mover_on_its_table():
    """D39: a condition reaches a unit's floor through the shuttle that holds it, so the shuttle's type has a mount; its
    mover follows the reported position, relative to the base of the table that owns it."""
    table = RESOURCE_FACTORIES["planarTable"]()
    assert set(table.variables.Measurements.value["Coordinates"].coordinate) == {"TableBase"}
    shuttle = RESOURCE_FACTORIES["planarShuttle1"]()
    points = shuttle.variables.Measurements.value["Coordinates"].coordinate
    assert set(points) == {"Mover", "Mount"}
    assert points["Mount"].supplemental_semantic_ids == [f"{BASE_URL}/semantics/Mount"]
    assert points["Mount"].RelativeTo.value.key[-1].value == "Mover"
    assert points["Mover"].RelativeTo.value.key[0].value == f"{table.id}/submodels/Variables"
    assert points["Mover"].RelativeTo.value.key[-1].value == "TableBase"
    assert {source.value.key[-1].value for source in points["Mover"].source.values()} == {"X", "Y"}
    assert "Location" in shuttle.variables.Measurements.value


def test_the_vial_states_the_geometry_its_liquid_product_type_declares():
    from aas_model.product_instances import vial_2ml
    from aas_model.product_template import LiquidProduct

    known = vial_2ml().variables.Knowledge.variable
    assert set(LiquidProduct.knowledge()) <= set(known)
    assert {name: known[name].Initial.value for name in ("InnerDiameter", "InnerBottomHeight", "RimHeight")} == {
        "InnerDiameter": "14.0", "InnerBottomHeight": "0.7", "RimHeight": "35.0"}
    assert all(known[name].Initial is None for name in ("HeldBy",))


def test_the_modules_stand_around_the_table_and_their_points_are_where_a_shuttle_stops():
    """Each module's base is relative to the planar table's base; the robots (Loading, Unloading) stand in the bottom
    corners and reach the corner flyway beside them, the other modules stand on an edge with their point where a
    shuttle stands against it (its centre 60 mm in), their bases as the web UI's Configurator places them: one loop from
    Loading to Unloading (17 Dec 2026)."""
    import math
    from aas_model.resource_instances.modules.filling_module import filling_module
    from aas_model.resource_instances.stations.capping_station import capping_station
    from aas_model.resource_instances.stations.inspection_station import inspection_station
    from aas_model.resource_instances.stations.loading_station import loading_station
    from aas_model.resource_instances.stations.stoppering_station import stoppering_station
    from aas_model.resource_instances.stations.unloading_station import unloading_station
    from aas_model.resource_template.resources import TABLE

    def value(coordinate, axis):
        found = getattr(coordinate, axis, None)
        return float(found.value) if found is not None else 0.0

    expected = {loading_station: ("Process", (120, 120)), filling_module: ("Fill", (60, 600)),
                stoppering_station: ("Process", (120, 900)), capping_station: ("Process", (600, 900)),
                inspection_station: ("Process", (660, 600)), unloading_station: ("Process", (600, 120))}
    # The web UI's Configurator's convention (its moduleBase): a module one flyway wide and deep outside the edge, its
    # base its back right corner, X towards the table; the robots' bases are the robots' (its live view's KUKA1, KUKA4).
    bases = {loading_station: (-125.0, -125.0, 90.0), filling_module: (-240.0, 480.0, 0.0),
             stoppering_station: (0.0, 1200.0, -90.0), capping_station: (480.0, 1200.0, -90.0),
             inspection_station: (960.0, 720.0, 180.0), unloading_station: (845.0, -125.0, 90.0)}
    for factory, (name, (x, y)) in expected.items():
        coordinates = factory().variables.Measurements.value["Coordinates"].coordinate
        base, point = coordinates["ModuleBase"], coordinates[name]
        assert base.RelativeTo.value.key[0].value == f"{TABLE}/submodels/Variables", factory.__name__
        assert [k.value for k in base.RelativeTo.value.key[1:]] == ["Measurements", "Coordinates", "TableBase"]
        yaw = math.radians(value(base, "Yaw"))
        px, py = value(point, "X"), value(point, "Y")
        at = (value(base, "X") + px * math.cos(yaw) - py * math.sin(yaw),
              value(base, "Y") + px * math.sin(yaw) + py * math.cos(yaw))
        assert at == pytest.approx((x, y), abs=1e-6), factory.__name__
        assert (value(base, "X"), value(base, "Y"), value(base, "Yaw")) == bases[factory], factory.__name__


def test_the_loading_and_unloading_modules_are_built_around_their_robots():
    """KUKA1 and KUKA4 are Robot components of the loading and unloading modules (their HierarchicalStructures have
    them as parts, beside the line they are part of), each based where its module is (17 Dec 2026)."""
    from aas_model.resource_instances.stations.loading_station import loading_station
    from aas_model.resource_instances.stations.robots import KUKA1, KUKA4, ROBOT_TYPE, kuka1, kuka4
    from aas_model.resource_instances.stations.unloading_station import unloading_station

    for station, robot, robot_id in ((loading_station(), kuka1(), KUKA1), (unloading_station(), kuka4(), KUKA4)):
        entry = station.hierarchical_structures.EntryNode
        assert station.hierarchical_structures.ArcheType.value == "Full"
        assert {node.global_asset_id for node in entry.Node.values()} == {
            robot_id, "https://smartproductionlab.aau.dk/aas/aauFillingLineAAS"}
        assert [r.second.key[-1].value for r in entry.HasPart.values()] == [robot_id.rsplit("/", 1)[-1]]
        assert [r.second.key[-1].value for r in entry.IsPartOf.values()] == ["aauFillingLineAAS"]
        assert robot.id == robot_id and robot.asset_type == ROBOT_TYPE
        base = robot.variables.Measurements.value["Coordinates"].coordinate["RobotBase"]
        assert base.RelativeTo.value.key[0].value == f"{station.id}/submodels/Variables"
        assert [k.value for k in base.RelativeTo.value.key[1:]] == ["Measurements", "Coordinates", "ModuleBase"]
