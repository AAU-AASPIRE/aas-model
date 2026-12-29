"""The migrated catalog is typed, independent, and usable without legacy YAML."""

import json

import pytest

from aas_model.resource_template.references import skill_ref
from pydantic import BaseModel
from pydantic import ValidationError

from aas_model import Resource, build_from_model, inject_ids
from aas_model.constants import BASE_URL
from aas_model.invocation_authoring import operation_path
from aas_model.resource_instances import RESOURCE_FACTORIES
from aas_model.resource_instances.modules import filling_module  # noqa: E402

FACTORIES = {**RESOURCE_FACTORIES, "fillingModule": filling_module}
from aas_pydantic.submodel_templates.hierarchical_structures import (
    ArcheType, EntryNode, HierarchicalStructures,
)
from aas_model.resource_template import (
    CompositeResource, Shuttle, SoftwareResource, Module, mqtt_contract, opcua_contract,
)
from aas_model.submodel_templates.aid import DmpAssetInterfacesDescription
from aas_model.resource_template.resources import PlanarShuttle
from aas_pydantic import ExternalReference, Key, ModelReference
from aas_pydantic.submodel_templates.capability_description import CapabilityRealizedBy
from aas_pydantic.convert_pydantic_model import _make_basyx_reference
from test_resource import _document


CATALOG_NAMES = {
    "AAUFillingLine", "cappingModule", "loadingModule",
    "inspectionModule", "unloadingModule", "rejectingModule", "orchestrator", "PlanarShuttle1",
    "PlanarShuttle2", "PlanarShuttle3", "PlanarShuttle4", "PlanarShuttle5", "PlanarShuttle6", "PlanarTable",
    "productionPlanner",
    "stopperingModule", "inputNest", "goodNest", "rejectBin", "Operator1",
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
    resource = FACTORIES[name]()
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
    first = FACTORIES[name]()
    second = FACTORIES[name]()
    before = second.model_dump_json()
    first.parameters.parameter.clear()
    for group in _groups(first):
        group.value.clear()
    first.skills.Skill.clear()
    first.asset_interfaces_description.InterfaceTemplateForMQTT.clear()
    first.asset_interfaces_description.InterfaceTemplateForOPCUA.clear()
    first.asset_interfaces_mapping_configuration.MappingConfigurations.value.clear()
    assert second.model_dump_json() == before
    assert FACTORIES[name]().model_dump_json() == before


def _interfaces(resource):
    aid = resource.asset_interfaces_description
    return {**aid.InterfaceTemplateForMQTT, **aid.InterfaceTemplateForOPCUA}


@pytest.mark.parametrize("resource_type, contract", [
    (Resource, None), (Module, None), (Module, mqtt_contract), (Module, opcua_contract), (Shuttle, None),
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
    resource = FACTORIES[name]()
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
    line = FACTORIES["AAUFillingLine"]()
    table = FACTORIES["PlanarTable"]()
    module_names = (
        "stopperingModule", "cappingModule", "loadingModule",
        "unloadingModule", "rejectingModule", "inspectionModule",
    )
    modules = [FACTORIES[name]() for name in module_names]
    assert set(line.hierarchical_structures.EntryNode.Node) == {
        module.id_short for module in modules
    } | {table.id_short, "FillingModule"}                      # and the filling module (examples/aas)
    robots = {"LoadingModule": "KUKA1", "UnloadingModule": "KUKA4", "RejectingModule": "KUKA5"}   # the robot modules' robots
    for module in modules:
        robot = robots.get(module.id_short)
        assert module.hierarchical_structures.ArcheType.value == ("Full" if robot else "OneUp")
        assert set(module.hierarchical_structures.EntryNode.Node) == {line.id_short, *([robot] if robot else [])}
    for number in (1, 2, 3):
        shuttle = FACTORIES[f"PlanarShuttle{number}"]()
        assert shuttle.id_short in table.hierarchical_structures.EntryNode.Node
        assert set(shuttle.hierarchical_structures.EntryNode.Node) == {table.id_short}
        assert isinstance(shuttle, Shuttle)


def test_system_type_requires_its_hierarchical_structure():
    with pytest.raises(ValidationError, match="hierarchical_structures"):
        CompositeResource(id_short="IncompleteSystem")


def test_motion_schema_operation_and_mapping_describe_the_same_payload():
    shuttle = FACTORIES["PlanarShuttle1"]()
    skill = shuttle.skills.Skill["MoveToPosition"]
    assert [(v.id_short, v.value_type) for v in skill.Start.SkillOperation["Start"].input_variable[:3]] == [
        ("X", "xs:double"), ("Y", "xs:double"), ("Theta", "xs:double"),
    ]
    # Only the pose: which place, and on whose behalf, is the capability's SkillInvocation's to turn into it.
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
        "Uuid", "ProductID", "X", "Y", "Theta", "Mount",      # where the mount is on the device (D81)
    ]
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


def test_extra_module_telemetry_has_variables_and_live_mappings():
    camera = FACTORIES["inspectionModule"]()
    for resource, kinds in ((camera, {"Image": "VariableProp", "QualityResult": "TimeSeriesCollection", "Coordinates": "Coordinates"}),):
        assert {k: type(v).__name__ for k, v in resource.variables.Measurements.value.items()} == kinds
        mappings = resource.asset_interfaces_mapping_configuration.MappingConfigurations.value
        assert set(kinds) - {"Coordinates"} <= {m.id_short for m in mappings}       # coordinates are static


def test_software_commands_include_their_native_payload_inputs():
    planner = FACTORIES["productionPlanner"]()
    assert {v.id_short for v in planner.skills.Skill["Plan"].Start.SkillOperation["Start"].input_variable} == {
        "Assets", "Order",
    }
    assert set(planner.variables.State.value) == {"Module"}
    assert "ModuleState" in planner.asset_interfaces_description.InterfaceTemplateForMQTT[
        "interface_mqtt"
    ].InteractionMetadata.properties.property_name
    orchestrator = FACTORIES["orchestrator"]()
    props = orchestrator.asset_interfaces_description.InterfaceTemplateForMQTT[
        "interface_mqtt"
    ].InteractionMetadata.properties.property_name
    assert "State" in props
    assert "ModuleState" not in props
    mappings = orchestrator.asset_interfaces_mapping_configuration.MappingConfigurations.value
    assert "MQTT" not in {m.id_short for m in mappings}
    assert "ModuleState" in {m.id_short for m in mappings}
    for name in ("Start", "Unsuspend"):
        inputs = orchestrator.skills.Skill[name].Start.SkillOperation["Start"].input_variable
        assert [v.id_short for v in inputs] == ["Process"]


def test_static_location_does_not_advertise_a_nonexistent_live_interface():
    resource = Module(id_short="Static")
    location = resource.parameters.parameter["Location"]
    assert all(getattr(location, axis).interface_reference is None for axis in ("x", "y", "yaw"))


@pytest.mark.parametrize("contract,interface,state", [
    (mqtt_contract, "interface_mqtt", {"ModuleState"}),
    (opcua_contract, "interface_opcua", {"State", "ProcessQueue"}),
])
def test_generic_contracts_do_not_claim_instance_specific_operations_or_telemetry(contract, interface, state):
    resource = Module(id_short="Generic", **contract())
    assert set(_interfaces(resource)) == {interface}
    interaction = _interfaces(resource)[interface].InteractionMetadata
    assert set(interaction.actions.property_name) == {"Halt", "Occupy", "Release"}
    assert set(interaction.properties.property_name) == state
    assert set(resource.skills.Skill) == {"Halt", "Occupy", "Release"}
    assert set(resource.variables.State.value) == {"Module"}
    assert resource.capability_description.CapabilitySet == {}


@pytest.mark.parametrize("template", [Resource, Module, SoftwareResource, CompositeResource])
def test_non_module_resources_do_not_inherit_physical_location_or_module_skills(template):
    kwargs = {"hierarchical_structures": HierarchicalStructures(
        id_short="HierarchicalStructures", ArcheType=ArcheType(value="OneDown"),
        EntryNode=EntryNode(id_short="EntryNode", global_asset_id="Generic"),
    )} if template is CompositeResource else {}
    resource = template(id_short="Generic", **kwargs)
    assert _interfaces(resource) == {}
    assert resource.skills.Skill == {}
    assert list(_groups(resource)) == []
    assert ("Location" in resource.parameters.parameter) is (template is Module)


def test_module_control_and_location_are_declared_where_they_hold():
    """A module and a shuttle are under module control and say where they are; the protocol (the skills, the
    interface, the state's series) is the instance's."""
    module, shuttle = Module(id_short="Module"), Shuttle(id_short="Shuttle")
    assert "Location" in module.parameters.parameter and "Location" in shuttle.parameters.parameter
    assert module.skills.Skill == {} and shuttle.skills.Skill == {}
    assert set(module.variables.Knowledge.variable) == {"OccupiedBy", "PackMLState", "UnitMode"}
    assert set(shuttle.variables.Knowledge.variable) == {"OccupiedBy", "PackMLState", "UnitMode", "Occupancy", "Location", "X", "Y",
                                                             "Yaw", "Landed", "KeepsPlace"}
    assert set(shuttle.capability_description.CapabilitySet) == {"ModuleControl"}
    lab = Module(id_short="Lab", **mqtt_contract())
    assert set(lab.skills.Skill) == {"Halt", "Occupy", "Release"}
    assert set(lab.variables.State.value) == {"Module"}
    assert isinstance(FACTORIES["PlanarShuttle1"](), Shuttle)
    assert "Location" not in SoftwareResource(id_short="Planner").parameters.parameter


def test_filling_type_declares_capability_and_its_point_but_not_skill_or_values():
    from aas_model.resource_template.resources import FillingModule

    module = FillingModule(id_short="GenericFilling")
    assert set(module.capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer) == {"Filling"}
    (coordinates,) = module.variables.Measurements.value.values()       # where a shuttle stands for it; what it measures is the instance's
    assert set(coordinates.coordinate) == {"ModuleBase", "Process"}
    assert "Filling" not in module.skills.Skill
    assert _interfaces(module) == {}
    assert "Filling" in FACTORIES["fillingModule"]().skills.Skill       # the lab's filling module has it, as a skill of its own


def test_no_protocol_is_a_default_interface():
    aid = DmpAssetInterfacesDescription(id_short="AssetInterfacesDescription")
    assert aid.InterfaceTemplateForMQTT == {} and aid.InterfaceTemplateForOPCUA == {}
    assert _interfaces(Module(id_short="Generic")) == {}


@pytest.mark.parametrize("name,interface", [
    ("stopperingModule", "interface_mqtt"),
    ("PlanarShuttle1", "interface_opcua"),
])
def test_module_bindings_use_one_protocol_only(name, interface):
    resource = FACTORIES[name]()
    assert set(_interfaces(resource)) == {interface}
    aid_keys = [
        reference.key for reference in _references(resource)
        if reference.key[0].value.endswith("/submodels/AssetInterfacesDescription")
    ]
    assert aid_keys and {keys[1].value for keys in aid_keys} == {interface}


def test_direct_typed_defaults_are_independent_across_resources():
    from aas_model.resource_template.resources import StopperingModule

    assert StopperingModule.model_fields["capability_description"].default_factory is None

    first = Module(id_short="First", **mqtt_contract())
    second = Module(id_short="Second", **mqtt_contract())
    first.variables.State.value.clear()
    first.skills.Skill.clear()
    assert set(second.variables.State.value) == {"Module"}
    assert "Halt" in second.skills.Skill

    first_capability = StopperingModule(id_short="First")
    second_capability = StopperingModule(id_short="Second")
    first_capability.capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer.clear()
    assert "Stoppering" in second_capability.capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer


def test_graph_validation_rejects_invalid_direct_dict_insertions_before_aas_export():
    resource = FACTORIES["fillingModule"]()
    resource.skills.Skill["Invalid"] = 42
    with pytest.warns(UserWarning, match="Pydantic serializer warnings"):
        with pytest.raises(ValidationError):
            build_from_model(resource)


def test_shuttle_instances_use_the_shared_shuttle_type():
    for name in (f"PlanarShuttle{number}" for number in range(1, 7)):
        assert type(FACTORIES[name]()) is PlanarShuttle


def test_orchestrator_http_interface_is_not_inherited_by_other_software():
    orchestrator = FACTORIES["orchestrator"]()
    http = orchestrator.asset_interfaces_description.InterfaceTemplateForHTTP["interface_http"]
    assert set(http.InteractionMetadata.actions.property_name) == {"Start", "Stop", "Reset"}
    assert "Health" in http.InteractionMetadata.properties.property_name
    assert SoftwareResource(id_short="Generic").asset_interfaces_description.InterfaceTemplateForHTTP == {}
    assert FACTORIES["productionPlanner"]().asset_interfaces_description.InterfaceTemplateForHTTP == {}


@pytest.mark.parametrize("name", sorted(CATALOG_NAMES))
def test_factory_authored_skills_resolve_their_invocations_and_empty_imports_stay_empty(name):
    resource = FACTORIES[name]()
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
    (("stopperingModule", "cappingModule"), Module, "OfferedCapabilities"),
    (("loadingModule", "unloadingModule", "rejectingModule"), Module, "OfferedCapabilities"),
])
def test_related_modules_share_their_type_and_capability_group(names, template, group):
    for name in names:
        resource = FACTORIES[name]()
        assert isinstance(resource, template)
        assert set(resource.capability_description.CapabilitySet) == {group, "ModuleControl"}


def test_capability_realization_is_explicit_and_not_a_skill_naming_rule():
    resource = FACTORIES["stopperingModule"]()
    relations = resource.capability_description.CapabilitySet[
        "OfferedCapabilities"
    ].CapabilityContainer["Stoppering"].CapabilityRelations.CapabilityRealizedBy
    assert relations["RealizedBy_Stoppering"].first.key[-1].value == "Capability"
    # The realizing skill is an element of this AAS: a ModelReference into its Skills.
    assert relations["RealizedBy_Stoppering"].second == skill_ref("Stoppering")
    relations["RealizedBy_AlternativeImplementation"] = CapabilityRealizedBy(
        id_short="RealizedBy_AlternativeImplementation",
        first=relations["RealizedBy_Stoppering"].first.model_copy(deep=True),
        second=ExternalReference(key=(Key(
            type_="GlobalReference",
            value="{aas_id}/submodels/Skills/AlternativeImplementation",
        ),)),
    )
    assert "RealizedBy_AlternativeImplementation" in relations


@pytest.mark.parametrize("name, group, capability, skill", [
    ("stopperingModule", "OfferedCapabilities", "Stoppering", "Stoppering"),
    ("cappingModule", "OfferedCapabilities", "Capping", "Capping"),
    ("loadingModule", "OfferedCapabilities", "Loading", "Loading"),
    ("unloadingModule", "OfferedCapabilities", "Unloading", "Unloading"),
    ("rejectingModule", "OfferedCapabilities", "Rejecting", "Rejecting"),
    ("inspectionModule", "OfferedCapabilities", "Inspection", "Inspection"),
    ("PlanarShuttle1", "AuxiliaryCapabilities", "MoveToPosition", "MoveToPosition"),
    ("orchestrator", "AuxiliaryCapabilities", "Orchestrate", "Start"),
    ("productionPlanner", "AuxiliaryCapabilities", "Plan", "Plan"),
])
def test_capabilities_explicitly_link_to_the_selected_implementation(name, group, capability, skill):
    resource = FACTORIES[name]()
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

    doc = json.loads(json_serialization.object_store_to_json(build_from_model(FACTORIES["stopperingModule"]())))
    skills = next(s for s in doc["submodels"] if s["idShort"] == "Skills")
    skill = next(s for s in skills["submodelElements"] if s["idShort"] == "Stoppering")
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
    table = FACTORIES["PlanarTable"]()
    points = set(table.variables.Measurements.value["Coordinates"].coordinate)
    assert {name for name in points if not name.startswith("Flyway_")} == {"TableBase"}
    shuttle = FACTORIES["PlanarShuttle1"]()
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
        "InnerDiameter": "16.75", "InnerBottomHeight": "1.4", "RimHeight": "65.0"}
    assert all(known[name].Initial is None for name in ("HeldBy",))


def test_the_modules_stand_around_the_table_and_their_points_are_where_a_shuttle_stops():
    """Each module's base is relative to the planar table's base; the robots (Loading, Unloading) stand in the bottom
    corners and reach the corner flyway beside them, the other modules stand on an edge with their point where the unit
    is on a shuttle against it (its centre 60 mm in, the unit 30 mm nearer: D81), its X at the module; their bases as the web UI's Configurator places them: one loop from
    Loading to Unloading (17 Dec 2026)."""
    import math
    from aas_model.resource_instances.modules.filling_module import filling_module
    from aas_model.resource_instances.modules.capping_module import capping_module
    from aas_model.resource_instances.modules.inspection_module import inspection_module
    from aas_model.resource_instances.modules.loading_module import loading_module
    from aas_model.resource_instances.modules.stoppering_module import stoppering_module
    from aas_model.resource_instances.modules.rejecting_module import rejecting_module
    from aas_model.resource_instances.modules.unloading_module import unloading_module
    from aas_model.resource_template.resources import TABLE

    def value(coordinate, axis):
        found = getattr(coordinate, axis, None)
        return float(found.value) if found is not None else 0.0

    expected = {loading_module: ("Process", (120, 90)), filling_module: ("Fill", (30, 600)),
                stoppering_module: ("Process", (120, 930)), capping_module: ("Process", (360, 930)),
                inspection_module: ("Process", (690, 360)), unloading_module: ("Process", (600, 90)),
                rejecting_module: ("Process", (600, 870))}
    # The web UI's Configurator's convention (its moduleBase): a module one flyway wide and deep outside the edge, its
    # base its back right corner, X towards the table; Loading and Unloading in the
    # bottom corners' squares, facing up along the table, Rejecting in the top right one's, facing down.
    bases = {loading_module: (0.0, -240.0, 90.0), filling_module: (-240.0, 480.0, 0.0),
             stoppering_module: (0.0, 1200.0, -90.0), capping_module: (240.0, 1200.0, -90.0),
             inspection_module: (960.0, 480.0, 180.0), unloading_module: (960.0, -240.0, 90.0),
             rejecting_module: (720.0, 1200.0, -90.0)}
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
        assert value(point, "Yaw") == 180.0, factory.__name__
        assert (value(base, "X"), value(base, "Y"), value(base, "Yaw")) == bases[factory], factory.__name__


def test_the_loading_unloading_and_rejecting_modules_are_built_around_their_robots():
    """KUKA1, KUKA4 and KUKA5 are Robot components of the loading, unloading and rejecting modules (their HierarchicalStructures have
    them as parts, beside the line they are part of), each standing where it did before the modules' bases became their
    squares' corners, as every module's (22 Dec 2026)."""
    from aas_model.resource_instances.modules.loading_module import loading_module
    from aas_model.resource_instances.modules.rejecting_module import rejecting_module
    from aas_model.resource_instances.modules.robots import KUKA1, KUKA4, KUKA5, ROBOT_TYPE, kuka1, kuka4, kuka5
    from aas_model.resource_instances.modules.unloading_module import unloading_module

    for module, robot, robot_id in ((loading_module(), kuka1(), KUKA1), (unloading_module(), kuka4(), KUKA4),
                                     (rejecting_module(), kuka5(), KUKA5)):
        entry = module.hierarchical_structures.EntryNode
        assert module.hierarchical_structures.ArcheType.value == "Full"
        assert {node.global_asset_id for node in entry.Node.values()} == {
            robot_id, "https://smartproductionlab.aau.dk/aas/AAUFillingLine"}
        assert [r.second.key[-1].value for r in entry.HasPart.values()] == [robot_id.rsplit("/", 1)[-1]]
        assert [r.second.key[-1].value for r in entry.IsPartOf.values()] == ["AAUFillingLine"]
        assert robot.id == robot_id and robot.asset_type == ROBOT_TYPE
        base = robot.variables.Measurements.value["Coordinates"].coordinate["RobotBase"]
        assert base.RelativeTo.value.key[0].value == f"{module.id}/submodels/Variables"
        assert [k.value for k in base.RelativeTo.value.key[1:]] == ["Measurements", "Coordinates", "ModuleBase"]
        module = module.variables.Measurements.value["Coordinates"].coordinate["ModuleBase"]
        up = {90.0: 1, -90.0: -1}[float(module.Yaw.value)]       # the module's X along the table's Y or against it
        at = (float(module.X.value) - up * float(base.Y.value), float(module.Y.value) + up * float(base.X.value))
        assert at == {KUKA1: (-125.0, -125.0), KUKA4: (845.0, -125.0), KUKA5: (845.0, 1085.0)}[robot_id]


def test_a_rejected_unit_ends_in_the_rejecting_modules_bin_and_unloading_only_unloads():
    unloading, rejecting, held = (FACTORIES[n]() for n in ("unloadingModule", "rejectingModule", "rejectBin"))
    offered = lambda r: set(r.capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer)   # noqa: E731
    assert (offered(unloading), offered(rejecting)) == ({"Unloading"}, {"Rejecting"})
    assert not {"Rejecting"} & set(unloading.skills.Skill)
    assert held.variables.Knowledge.variable["MountedAt"].Initial.value == rejecting.id
    assert set(held.variables.Knowledge.variable) == {"MountedAt"}               # no purpose, no slots: a bin is for one thing
