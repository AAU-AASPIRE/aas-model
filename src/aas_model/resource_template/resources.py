"""The lab's resource types: one AAS class per kind of resource (ontologies, Vocabulary/types.ttl), each with the
submodels that apply to it.

``Resource`` declares the typed submodels without claiming a location, interface, skill or observation. Its
subtypes add what holds for their kind: a module and a shuttle are under module control and state where they are,
and a module declares its capabilities (``capability_description``):
what each means (the lab vocabulary, as a supplemental semantic id) and, where its type alone says it, what it
needs and changes (its SubjectSet, ConditionSet and EffectSet). An
instance (``aas_model.resource_instances``) binds its own skills and observations. A full JSON export restores
through ``Resource.model_validate_json()``.
"""

from __future__ import annotations

from typing import Dict, Optional, Tuple

from aas_pydantic import AAS, Capability, ExternalReference, Key, ModelReference
from aas_pydantic.submodel_templates.capability_description import PropertyProperty
from pydantic import model_validator
from aas_pydantic.submodel_templates.hierarchical_structures import HierarchicalStructures
from aas_pydantic.submodel_templates.nameplate import (
    AddressInformation, AddressInformation_t, CityName, CountryCode, ManufacturerName, ModelNameOfProduct, Nameplate,
    PostalCode, StreetName, StreetNo, UniqueProductIdentifier,
)

from aas_model.constants import (
    CAPABILITIES_SUBMODEL_ID, BASE_URL, CSSX, LAB, MODULE_TYPE, PLANAR_TABLE_TYPE, PRODUCTION_LINE_TYPE, RESOURCE_TYPE, SHUTTLE_ASSET_TYPE, SOFTWARE_TYPE,
    BIN_TYPE, SYSTEM_TYPE, NEST_TYPE, TYPE_AAS,
)
from aas_model.submodel_templates import Aimc, AimcMappingConfigurations
from aas_model.submodel_templates.learned_durations import learnable
from aas_model.submodel_templates.capability_description import (
    AUXILIARY_CAPABILITIES, OFFERED_CAPABILITIES,
    ModuleCapabilityContainer, ModuleCapabilityDescription, ModuleCapabilityRelations, ModuleCapabilitySet, RealizedBySkill,
    StatedProperty, StatedPropertySet,
)
from aas_model.submodel_templates.execution import (
    CarrierSubject, condition, ConditionSet, effect, EffectSet, EndTerms, ExecutionDuration, ExecutionSubject, expected_outcome, individual,
    FormulaOperand, formula_fields, SubjectElement, type_element,
    InvariantTerms, OccupantSubject, PlaceSubject, PostTerms, PreTerms, ServicePointSubject, type_reference,
    RequirementSubject, SelfSubject, StartTerms, Subjects, SubjectSet, TermValue, UnitSubject, fluent, OneOfEffects, Outcome,
    OutcomeCondition,
)
from aas_model.submodel_templates.knowledge import (
    Derivation, DerivationHolds, Knowledge, StateVariable, StateVariableInitial,
)
from aas_model.resource_template.calls import packml_call
from aas_model.submodel_templates.aid import DmpAssetInterfacesDescription
from aas_model.submodel_templates.skills import ModuleSkills
from aas_model.submodel_templates.hierarchical_structures import ResourceHierarchicalStructures
from aas_model.submodel_templates.parameters import (
    InstalledPlace, Installation, LoadCapacity, LoadedUnit, MaterialLoad, NestCapacity, NestPlaces, PlanarRouting, Position, ResourceParameters, RoutingIdleArea, RoutingPoint,
)
from aas_model.submodel_templates.coordinates import (
    Coordinates, CoordinateRelativeTo, CoordinateSource, CoordinateX, CoordinateY, CoordinateYaw, RelativeCoordinate,
)
from aas_model.submodel_templates.variables import MeasurementsGroup, Variables
from aas_model.resource_template.operational import (
    CarrierControlCapabilities, ModuleControlCapabilities, OperationalCapabilityDescription, module_command,
    PlanarCarrierControlCapabilities, TableControlCapabilities,
    empty, occupying_without_handover, releasing, releasing_without_handover,
)
from aas_model.submodel_templates.capability_description import MODULE_CONTROL_CAPABILITIES as MODULE_CONTROL
from aas_model.resource_template.references import (
    capability_ref, coordinate_ref, derivation_subject_ref, parameter_ref, skill_ref, state_variable_ref, subject_ref,
)


# ── Nameplate ────────────────────────────────────────────────────────────────────────────────────────────────────────

class ResourceNameplate(Nameplate):
    """A resource's Nameplate: the lab's address unless the instance names its manufacturer's."""
    AddressInformation: AddressInformation_t = AddressInformation(
        StreetName=StreetName(value={"en": "Fibigerstr\u00e6de"}), StreetNo=StreetNo(value="14"),
        PostalCode=PostalCode(value="9220"),
        CityName=CityName(value={"en": "Aalborg \u00d8st"}),
        CountryCode=CountryCode(value="DK"),
    )


# ── Resource ─────────────────────────────────────────────────────────────────────────────────────────────────────────

class Resource(AAS):
    """Python-authored Resource AAS with shared, independently owned defaults.

    Pass typed submodels to the constructor. Ids, identity macros and the
    skills' invocation addresses are resolved when the AAS is built.
    Standard Pydantic JSON serialization preserves the complete authored
    structure; restoring it does not deep-merge additional resource defaults.
    Use ``aas_model.build_from_model(resource)`` to produce a BaSyx store.

    Resource supplies typed submodels, but does not claim any protocol,
    module skills, telemetry or physical location. Those are inherited by
    the resource types for which they actually apply.
    """

    model_config = {"extra": "forbid"}
    asset_type: str = RESOURCE_TYPE
    # The Type AAS of the kind: each class below names its own, or the nearest above it (aas_model.types).
    derived_from: str = f"{TYPE_AAS}Resource"

    # ── Nameplate (included unless explicitly omitted: a person has none) ──
    nameplate: Optional[Nameplate] = ResourceNameplate(
        id_short="Nameplate",
        UniqueProductIdentifier=UniqueProductIdentifier(value="{aas_id}"),
        ManufacturerName=ManufacturerName(value={"en": "Not specified"}),
        ModelNameOfProduct=ModelNameOfProduct(value={"en": "Resource"}),
    )

    # ── Asset Interfaces Description ──────────────────────────────────────
    asset_interfaces_description: DmpAssetInterfacesDescription = DmpAssetInterfacesDescription(
        id_short="AssetInterfacesDescription",
    )

    # ── Skills (ARSO): each skill's commands, the action that carries each out, its Operation ───────
    skills: Optional[ModuleSkills] = ModuleSkills(id_short="Skills")

    # ── Capability Description (included unless explicitly omitted) ──────────
    capability_description: Optional[ModuleCapabilityDescription] = ModuleCapabilityDescription(
        id_short="CapabilityDescription",
    )

    # ── Variables ─────────────────────────────────────────────────────────
    variables: Variables = Variables(id_short="Variables")

    # ── Parameters ────────────────────────────────────────────────────────
    parameters: ResourceParameters = ResourceParameters(
        id_short="Parameters", parameter={},
    )
    # ── Asset Interfaces Mapping Configuration ──────────────────────────────
    asset_interfaces_mapping_configuration: Aimc = Aimc(
        id_short="AssetInterfacesMappingConfiguration",
        MappingConfigurations=AimcMappingConfigurations(value=[]),
    )
    # ── Optional submodels (no defaults — modules opt in) ────────────────
    hierarchical_structures: Optional[ResourceHierarchicalStructures] = None

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        """The state variables a resource of this type declares in its Variables/Knowledge: none unless its type says."""
        return {}

    @classmethod
    def coordinates(cls) -> Dict[str, RelativeCoordinate]:
        """The points a resource of this type has in its Variables/Measurements/Coordinates (a shuttle's mover and
        mount, a table's base): none unless its type says. The instance states where they are."""
        return {}

    # A nameplate that derives its product hierarchy (the lab's) reads it from the asset type.
    @model_validator(mode="after")
    def _nameplate_says_what_it_is(self):
        nameplate = getattr(self, "nameplate", None)
        if getattr(nameplate, "DERIVES_PRODUCT_HIERARCHY", False):
            nameplate.derive_from(self.asset_type)
        return self

    # The type's points are added unless Measurements are authored, as its Knowledge is: the resource restored from
    # JSON holds what was authored.
    @model_validator(mode="after")
    def _has_the_points_of_its_type(self):
        variables = getattr(self, "variables", None)
        if variables is not None and variables.Measurements is None and (declared := self.coordinates()):
            variables.Measurements = MeasurementsGroup(value={"Coordinates": Coordinates(coordinate=declared)})
        return self

    # The Knowledge is added unless authored, not a class default, as a module's series are (``OperationalVariables``):
    # the resource restored from JSON holds what was authored.
    @model_validator(mode="after")
    def _declares_what_is_known_of_it(self):
        variables = getattr(self, "variables", None)
        if variables is not None and variables.Knowledge is None and (declared := self.knowledge()):
            variables.Knowledge = Knowledge(variable=declared)
        return self


# Existing registration-service consumers import this name.
ResourceTypeAAS = Resource


# ── Who a resource serves ────────────────────────────────────────────────────────────────────────────────────────

def occupied_by() -> StateVariable:
    """Who a resource under module control serves: the head of its process queue. Observed: the module-state mapping
    sinks it into Variables/Knowledge/OccupiedBy (D36)."""
    return StateVariable.own(f"{LAB}OccupiedBy")


# What a plan of types assumes of a resource it occupies (D64): running (Execute) and in Production. Observed, so never
# written by anyone but the DMP; the Initial is the nominal value a plan starts from, the executor checks the store.
# Execute, not Idle: no PackML command applies in it (Start needs Idle, the mode changes a waiting state), so a
# production plan never holds one (ENHSP's greedy search took the table's Start in, harmless to its heuristic).
NOMINAL_STATE = f"{LAB}PackMLExecute"
NOMINAL_MODE = f"{LAB}ProductionMode"


def readiness() -> Dict[str, StateVariable]:
    """A resource's PackML state and unit mode (D64), observed: the module-state mapping sinks them beside OccupiedBy.
    Production occupies a resource only in its production cycle and in Production."""
    return {
        "PackMLState": StateVariable.own(f"{LAB}PackMLState",
                                         Initial=StateVariableInitial(value=NOMINAL_STATE, value_type="xs:anyURI")),
        "UnitMode": StateVariable.own(f"{LAB}UnitMode",
                                      Initial=StateVariableInitial(value=NOMINAL_MODE, value_type="xs:anyURI")),
    }


def occupancy() -> StateVariable:
    """How many units a carrier holds (D64): asserted, kept by the effects that put a unit on it and take it off; it
    starts empty."""
    return StateVariable.own(f"{LAB}Occupancy", Initial=StateVariableInitial(value="0", value_type="xs:double"))


# ── What a module is loaded with ───────────────────────────────────────────────────

def stock() -> Dict[str, StateVariable]:
    """What is known of the material a module uses up (vocabulary 0.42): the part and the lot it is loaded with, observed
    (``load``), and how much is left, asserted: what was loaded at first (its Initial), then what the effects of the
    capabilities that use it leave. What was loaded changes only when somebody loads the module, so the AAS holds it
    (Parameters/MaterialLoad); what is left changes with every unit, so it is the state store's alone. And how much it is to
    hold for the orders to come (0.43), asserted by who plans them: what a person who replenishes it is asked for."""
    return {name: StateVariable.own(f"{LAB}{name}") for name in ("Material", "MaterialLot", "MaterialAmount", "AmountWanted")}


def loadable(unit: str = "piece", capacity: float | None = None) -> ResourceParameters:
    """The Parameters of a module that uses up a material: where it stands and what it is loaded with (nothing yet), counted in
    ``unit``, ``capacity`` the most that fits in, where that is the same for every module of the type."""
    return ResourceParameters(id_short="Parameters", parameter={"Location": Position(), "MaterialLoad": MaterialLoad(
        Unit=LoadedUnit(value=unit), Capacity=None if capacity is None else LoadCapacity(value=str(float(capacity))))})


def material_left(resource, amount, text: str) -> dict:
    """The module has at least ``amount`` of its material left (a Pre of what uses it)."""
    return condition(f"{LAB}MaterialAmount", resource, "geq", amount, description=text)


def material_used(resource, amount, text: str) -> dict:
    """``amount`` of the module's material is gone. The module's program does not report it, so what the capability says is
    counted, as a Start effect: a call that fails applies no End effects, and the stopper it took is gone all the same. The
    count is then too low rather than too high. A module that measures what it used corrects it (``material_measured``)."""
    return effect(f"{LAB}MaterialAmount", resource, "decrease", amount, description=text)


def material_measured(resource, beyond: FormulaOperand, text: str) -> dict:
    """What the module measured it used, less what was counted when the call started (``material_used``): ``beyond`` is that
    difference, over what the call answered (an End effect; negative where it used less)."""
    return effect(f"{LAB}MaterialAmount", resource, "decrease", beyond, description=text)


def liquid_measured(resource, weight, density, volume) -> dict:
    """What a scale says of the liquid that left the module, in place of the volume counted when the call started
    (``material_measured``): ``weight`` as the call answered it, over the liquid's ``density``, less the ``volume`` the call was sent.
    Only a module that weighs says so, so it is no part of the type: the instance states it, and modreg where a module's program
    answers the weight."""
    return material_measured(resource, FormulaOperand.of("Weight / Density - Volume", Weight=weight, Density=density, Volume=volume)
                             .typed(f"{LAB}MaterialAmount", "mL", "Liquid used beyond the volume ordered"), "Liquid used as weighed")


ONE = TermValue(value="1", value_type="xs:double")
"""One piece of what a module is loaded with."""


# ── What a module puts into a nest ─────────────────────────────────────────────────

NEST = 25.0
"""The places of a nest of the lab's robots: 5 x 5, for every primary packaging."""


def with_nest(places: float = NEST) -> ResourceParameters:
    """The Parameters of a module that puts containers into a nest: where it stands, and how many the nest has places for."""
    return ResourceParameters(id_short="Parameters", parameter={"Location": Position(), "NestPlaces": NestPlaces(
        Capacity=NestCapacity(value=str(float(places))))})


def places_taken() -> Dict[str, StateVariable]:
    """How many places of its nest are taken (vocabulary 0.47), asserted: one more with every container put into it, none once a person
    has emptied it (``EmptyNest``). Not known at first, so without an Initial: a nest nobody has looked at is not taken to be empty,
    or a container is put onto another."""
    return {"PlacesTaken": StateVariable.own(f"{LAB}PlacesTaken")}


def place_free(resource) -> dict:
    """The nest has a place left (a Pre of what puts something into it)."""
    return condition(f"{LAB}PlacesTaken", resource, "lt", parameter_ref("NestPlaces", "Capacity"), description="A place free in the nest")


def place_used(resource) -> dict:
    """One more place taken, counted when the call starts, as what a module uses up (``material_used``): where a call fails nobody
    knows whether the container is in its place, and the next must not be put onto it."""
    return effect(f"{LAB}PlacesTaken", resource, "increase", ONE, description="One more place taken")


# An empty value clears the variable: the module holds nothing.
MATERIAL_LOAD_TRANSFORMATION = """function aimc_main(sources)
  local function loaded(value) return (value == nil or value == "") and json.null or value end
  return { Material = loaded(sources.Material), MaterialLot = loaded(sources.Lot) }
end
"""


def load(module, material: str, lot: str, amount: float, unit: str):
    """The module loaded with ``amount`` (in ``unit``) of the part ``material`` (its asset) from ``lot`` (its AAS): its MaterialLoad, what
    puts it into the state store (``load_mapping``), and the amount left, which starts as the amount loaded. How much fits in stays as
    the type has it."""
    of_the_type = module.parameters.parameter["MaterialLoad"].Capacity
    module.parameters.parameter["MaterialLoad"] = MaterialLoad.of(material, lot, amount, unit).model_copy(update={"Capacity": of_the_type})
    module.variables.Knowledge.variable["MaterialAmount"].Initial = StateVariableInitial(
        value=str(float(amount)), value_type="xs:double")
    mappings = module.asset_interfaces_mapping_configuration.MappingConfigurations.value
    if not any(m.id_short == "MaterialLoad" for m in mappings):
        mappings.append(load_mapping())
    return module


def load_mapping():
    """What puts the part and the lot a module is loaded with (Parameters/MaterialLoad) into the state store: static sources, read
    again when one changes, as ``locate``'s."""
    from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SinksItem, SourcesItem
    from aas_model.submodel_templates import AimcMappingConfiguration
    return AimcMappingConfiguration(
        id_short="MaterialLoad", DefaultPollingInterval="0.0",
        Sources=[SourcesItem(SourceId=name, Source=parameter_ref("MaterialLoad", name)) for name in ("Material", "Lot")],
        Sinks=[SinksItem(SinkId=name, Sink=state_variable_ref(name)) for name in ("Material", "MaterialLot")],
        Transformation=MATERIAL_LOAD_TRANSFORMATION)


# ── Where a module stands ──────────────────────────────────────────────────────────

TABLE = f"{BASE_URL}/aas/PlanarTable"
"""The planar table the line's modules stand around: their bases are relative to its TableBase (the line's frame)."""
LINE = f"{BASE_URL}/aas/AAUFillingLine"
MODULE_PLACES = {"W2": ("left", 360.0), "W3": ("left", 600.0), "N1": ("top", 120.0), "N2": ("top", 360.0),
                 "E2": ("right", 360.0), "E3": ("right", 600.0)}
"""The places of the lab's line where a module can stand (deploy's places.yaml: those with a cable and power), by the names
the web UI gives them: the table's edge and how far along it (mm) the module's front has its middle."""
STORAGE = "Storage"


def place_name(place: str) -> str:
    """The coordinate of the line that a place (``W2``) or its storage is."""
    return place if place == STORAGE else f"Place_{place}"


def place_iri(place: str, line: str = LINE) -> str:
    """A place of the line as the state store names it: ``<submodel id>#<idShortPath>``."""
    return f"{line}/submodels/Variables#Measurements.Coordinates.{place_name(place)}"


INSTALLATION_TRANSFORMATION = """function aimc_main(sources)
  local place = sources.Place
  return { InstalledAt = (place == nil or place == "") and json.null or place }
end
"""


def installed(module, place: str, line: str = LINE):
    """A module that can be moved, at ``place`` of the line or in its storage (D85): its Installation, what is known of it
    (InstalledAt, observed) and the mapping that puts the one into the other (a static source, read again when it changes, as
    ``load``'s). Its pose there is its ModuleBase, which whoever moves the module sets with it."""
    from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SinksItem, SourcesItem
    from aas_model.submodel_templates import AimcMappingConfiguration
    module.parameters.parameter["Installation"] = Installation(Place=InstalledPlace(value=place_iri(place, line)))
    module.variables.Knowledge.variable["InstalledAt"] = StateVariable.own(f"{LAB}InstalledAt")
    mappings = module.asset_interfaces_mapping_configuration.MappingConfigurations.value
    if not any(m.id_short == "Installation" for m in mappings):
        mappings.append(AimcMappingConfiguration(
            id_short="Installation", DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId="Place", Source=parameter_ref("Installation", "Place"))],
            Sinks=[SinksItem(SinkId="InstalledAt", Sink=state_variable_ref("InstalledAt"))],
            Transformation=INSTALLATION_TRANSFORMATION))
    return module


def module_places(line: "ProductionLine", places: Dict[str, Tuple[str, float]], table: str = TABLE) -> "ProductionLine":
    """The places where a module can stand at the line, each the pose a module's base has there, and where the others are
    kept (D85): coordinates of the line, beside its service point."""
    about = lambda name, meaning, title, pose: RelativeCoordinate(                                    # noqa: E731
        id_short=place_name(name), display_name={"en": title}, supplemental_semantic_ids=[f"{LAB}{meaning}"],
        RelativeTo=CoordinateRelativeTo(value=coordinate_ref("TableBase", table)), **pose)
    if "Coordinates" not in line.variables.Measurements.value:
        line.variables.Measurements.value["Coordinates"] = Coordinates(coordinate={})
    coordinates = line.variables.Measurements.value["Coordinates"].coordinate
    for name, (side, along) in places.items():
        x, y, yaw = edge_pose(side, along)
        coordinates[place_name(name)] = about(name, "ModulePlace", f"Place {name} for a module", {
            "X": CoordinateX(value=str(x)), "Y": CoordinateY(value=str(y)), "Yaw": CoordinateYaw(value=str(yaw))})
    coordinates[STORAGE] = about(STORAGE, "StoragePlace", "Where modules are kept that are not on the line", {})
    return line


# ── Modules ─────────────────────────────────────────────────────────────────────────────────────

class Module(Resource):
    """What the line's modules share (types.ttl: Module; never "station"): they are under module control (Occupy,
    Release), so their Knowledge declares who they serve, and they state where they stand (Parameters/Location). The
    protocol is the instance's (``operational.mqtt_contract``, ``opcua_contract``)."""

    asset_type: str = MODULE_TYPE
    derived_from: str = f"{TYPE_AAS}Module"
    parameters: ResourceParameters = ResourceParameters(id_short="Parameters")

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        return {"OccupiedBy": occupied_by(), **readiness()}


class AtAProcessingPoint(Module):
    """A module that works on a unit a shuttle brings: it has a processing point, where the shuttle stands for its
    process (a Target of a move), and knows where that point is in the line's frame (observed: the Process mapping
    ``locate`` adds sinks it, so a query can tell whether a shuttle is at it; D36), as the filling module's Fill point.
    The unit stays on the shuttle; no module but a robot cell takes it off (Tristan, 12-15). The base is the instance's
    Parameters/Location (``locate``)."""

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        return {**super().knowledge(),
                **{f"Process{axis}": StateVariable.about(f"{LAB}Absolute{axis}", coordinate_ref("Process"))
                   for axis in ("X", "Y", "Yaw")}}

    @classmethod
    def coordinates(cls) -> Dict[str, RelativeCoordinate]:
        return {
            "ModuleBase": RelativeCoordinate(id_short="ModuleBase", supplemental_semantic_ids=[f"{LAB}ModuleBase"]),
            # Its X points at the module, against the base's: a carrier's mount is brought onto it, position and angle (D81).
            "Process": RelativeCoordinate(
                id_short="Process", display_name={"en": "Where the unit is for the module's process"},
                supplemental_semantic_ids=[f"{LAB}ProcessingPoint"],
                RelativeTo=CoordinateRelativeTo(value=coordinate_ref("ModuleBase")), Y=CoordinateY(value="60.0"),
                Yaw=CoordinateYaw(value="180.0")),
        }


TABLE_WIDTH, TABLE_DEPTH, FLYWAY = 720.0, 960.0, 240.0
"""The planar table: X across its 3 flyways, Y along its 4, in mm."""


def place(module, x: float, y: float, yaw: float):
    """Where a module's base is in the table's frame (mm, degrees): its Parameters/Location, which ``locate`` copies
    into its ModuleBase."""
    where = module.parameters.parameter["Location"]
    where.x.parameter.value, where.y.parameter.value, where.yaw.parameter.value = float(x), float(y), float(yaw)
    return module


def _in_frame(x: float, y: float, yaw: float, u: float, v: float) -> tuple[float, float]:
    import math
    r = math.radians(yaw)
    return round(x + u * math.cos(r) - v * math.sin(r), 6) + 0.0, round(y + u * math.sin(r) + v * math.cos(r), 6) + 0.0


def edge_pose(side: str, along: float) -> tuple[float, float, float]:
    """The pose of a module's base that stands as ``on_edge`` says."""
    front = _front(side, along)
    x, y = _in_frame(*front, FLYWAY / 2, -FLYWAY)
    yaw = (front[2] + 90.0) % 360.0
    return x, y, yaw - 360.0 if yaw > 180.0 else yaw


def _front(side: str, along: float) -> tuple[float, float, float]:
    return {"bottom": (along, 0.0, 0.0), "top": (along, TABLE_DEPTH, 180.0),
            "left": (0.0, along, -90.0), "right": (TABLE_WIDTH, along, 90.0)}[side]


def at_place(module, place: str) -> tuple[float, float]:
    """A module at one of the line's ``MODULE_PLACES``: standing there (``on_edge``) and known to (``installed``). Returns its
    point, as ``on_edge`` does."""
    installed(module, place)
    return on_edge(module, *MODULE_PLACES[place])


def on_edge(module, side: str, along: float) -> tuple[float, float]:
    """A module standing against one of the table's edges (bottom, top, left, right) with the middle of its front
    ``along`` mm along that edge, placed as the web UI's Configurator places one (its moduleBase): one flyway wide and
    deep, outside the table, its base its back right corner seen from the module towards the table, turned so that X
    points towards the table and Y to its left. Returns its point in the table's frame, 30 mm in: where the unit is on a
    shuttle that stands against the edge, its centre 60 mm in and its mount 30 mm from that (D81). A module whose unit
    is elsewhere gives ``reach`` its own point."""
    place(module, *edge_pose(side, along))
    return _in_frame(*_front(side, along), 0.0, 30.0)


def in_corner(module, side: str):
    """A module standing in one of the table's corners: the bottom ones (left, right), facing up along the table, or the top
    right one (top right), facing down along it; the square one flyway wide outside both edges, its base that square's
    back right corner as every module's (``on_edge``)."""
    return place(module, *{"left": (0.0, -FLYWAY, 90.0), "right": (TABLE_WIDTH + FLYWAY, -FLYWAY, 90.0),
                            "top right": (TABLE_WIDTH, TABLE_DEPTH + FLYWAY, -90.0)}[side])


def reach(module, x: float, y: float):
    """A module whose point is not 60 mm in front of its base (one in a corner, whose robot reaches a flyway): its
    Process point set, relative to its base, so that it is at (x, y) mm in the table's frame."""
    import math
    where = module.parameters.parameter["Location"]
    bx, by = float(where.x.parameter.value), float(where.y.parameter.value)
    yaw = math.radians(float(where.yaw.parameter.value or 0.0))
    dx, dy = x - bx, y - by
    point = module.variables.Measurements.value["Coordinates"].coordinate["Process"]
    point.X = CoordinateX(value=str(round(dx * math.cos(yaw) + dy * math.sin(yaw), 6)))
    point.Y = CoordinateY(value=str(round(-dx * math.sin(yaw) + dy * math.cos(yaw), 6)))
    return module


PROCESS_POINT_TRANSFORMATION = """function aimc_main(sources)
  local base, point = sources.ModuleBase, sources.Process
  local yaw = math.rad(tonumber(base.Yaw) or 0)
  local x, y = tonumber(point.X) or 0, tonumber(point.Y) or 0
  local turned = (tonumber(base.Yaw) or 0) + (tonumber(point.Yaw) or 0)
  return {
    ProcessX = (tonumber(base.X) or 0) + x * math.cos(yaw) - y * math.sin(yaw),
    ProcessY = (tonumber(base.Y) or 0) + x * math.sin(yaw) + y * math.cos(yaw),
    ProcessYaw = 180 - (180 - turned) % 360,
  }
end
"""


def locate(module: AtAProcessingPoint) -> AtAProcessingPoint:
    """The module's base where its Parameters/Location says it stands (``place``), relative to the table's base, and the mapping
    that puts its processing point's pose in the line's frame into the state store (static sources, read again
    when one changes), as the filling module's Fill mapping."""
    from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SinksItem, SourcesItem
    from aas_model.submodel_templates import AimcMappingConfiguration
    where = module.parameters.parameter["Location"]
    measured = module.variables.Measurements.value
    measured.setdefault("Coordinates", Coordinates(coordinate=module.coordinates()))   # an instance that set its own
    base = measured["Coordinates"].coordinate["ModuleBase"]
    for field, cls, given in (("X", CoordinateX, where.x), ("Y", CoordinateY, where.y), ("Yaw", CoordinateYaw, where.yaw)):
        setattr(base, field, cls(value=str(float(given.parameter.value or 0.0))))
    base.RelativeTo = CoordinateRelativeTo(value=coordinate_ref("TableBase", TABLE))
    mappings = module.asset_interfaces_mapping_configuration.MappingConfigurations.value
    if not any(m.id_short == "Process" for m in mappings):
        mappings.append(AimcMappingConfiguration(
            id_short="Process", DefaultPollingInterval="0.0",
            Sources=[SourcesItem(SourceId=name, Source=coordinate_ref(name)) for name in ("Process", "ModuleBase")],
            Sinks=[SinksItem(SinkId=f"Process{axis}", Sink=state_variable_ref(f"Process{axis}")) for axis in ("X", "Y", "Yaw")],
            Transformation=PROCESS_POINT_TRANSFORMATION))
    return module


def at_the_point(capability: str, capability_set: str = OFFERED_CAPABILITIES) -> dict:
    """The unit on the shuttle, and the shuttle at this module's processing point: that for as long as the module works there, also
    where it takes the unit off or puts it on."""
    return {
        "unit": condition(f"{LAB}HeldBy", subject_ref(capability_set, capability, "Unit"), "eq",
                          subject_ref(capability_set, capability, "Shuttle"), description="Unit on the shuttle"),
        "point": condition(f"{LAB}Location", subject_ref(capability_set, capability, "Shuttle"), "eq",
                           coordinate_ref("Process"), description="Shuttle at the processing point"),
    }


def handing_on(**control: ModuleCapabilityContainer) -> ModuleControlCapabilities:
    """Module control of a module the unit leaves on its shuttle: as every module's, but released only once the shuttle has
    left its processing point (D86; the next shuttle would find it taken). ``control``: what else differs."""
    return ModuleControlCapabilities(id_short=MODULE_CONTROL, CapabilityContainer={
        **ModuleControlCapabilities(id_short=MODULE_CONTROL).CapabilityContainer,
        "Releasing": releasing(coordinate_ref("Process")), **control})


def set_down(shuttle, landed: bool = True) -> dict:
    """The shuttle landed (still switched on), or levitated (D81)."""
    return condition(f"{LAB}Landed", shuttle, "eq", _boolean(landed), description="Shuttle landed" if landed else "Shuttle levitated")


def required_component(capability: str) -> RequirementSubject:
    """The entry of the unit's bill of material that the step puts into it (D91): what a term calls it, the product says."""
    return RequirementSubject.of(f"{LAB}Component", display_name={"en": "What the step puts in"})


def put_in(capability: str) -> tuple[dict, dict]:
    """The step's component is not in the unit yet, and it is in it afterwards (D91; the product's bill of material says what goes
    in, not the module): the condition and the effect. So the same capability serves a unit as often as its product has something
    for it to put in, each once."""
    unit, component = (subject_ref(OFFERED_CAPABILITIES, capability, s) for s in ("Unit", "RequiredComponent"))
    return (condition(f"{LAB}Incorporated", unit, "notin", component, description="Not in the unit yet"),
            effect(f"{LAB}Incorporated", unit, "add", component, description="In the unit"))


def _closing(name: str, meaning: str, unit_text: str, pre: list, done: str, done_text: str,
             seconds: float, outcomes: OneOfEffects | None = None, landed: bool = False,
             uses: str = "", closes: bool = False) -> ModuleCapabilityContainer:
    """A module's closing step on the unit a shuttle brought to its processing point (custody stays at the shuttle: no
    processing module takes a unit off, 12-15): the conditions ``pre`` (each (property, op, value, text) on the unit),
    then ``done`` true of the unit; a nominal duration in seconds. While it runs the unit is on the shuttle at the point
    and the module serves the task (the Invariant, as the filling module's Filling). Subjects: the module, the unit (a
    liquid product: what is read of it, LiquidProduct declares), the task it serves (D50), the shuttle holding the unit.
    ``landed``: the module needs the shuttle set down, which takes its force (D81). ``uses``: the part one of which it puts on
    the unit (a stopper, a cap), from what the module is loaded with (``stock``), an entry of the unit's bill of material
    (``put_in``). ``closes``: the product's step says whether the container is closed then: of two stoppers only the last closes it."""
    unit = subject_ref(OFFERED_CAPABILITIES, name, "Unit")
    terms = {}
    for i, (prop, op, value, text) in enumerate(pre):
        terms[f"Term_{i:02d}"] = condition(f"{LAB}{prop}", unit, op, value, description=text)
    start = None
    if uses:
        module = subject_ref(OFFERED_CAPABILITIES, name, "Resource")
        terms[f"Term_{len(terms):02d}"] = material_left(module, ONE, f"A {uses} left")
        start = StartTerms(term={"Term_00": material_used(module, ONE, f"One {uses} used")})
    end = [effect(f"{LAB}{done}", unit, "assign", TermValue(value="true", value_type="xs:boolean"), description=done_text)]
    if uses:
        not_yet, then = put_in(name)
        terms[f"Term_{len(terms):02d}"] = not_yet
        end.append(then)
    if closes:
        end.append(effect(f"{LAB}Closed", unit, "assign", subject_ref(OFFERED_CAPABILITIES, name, "RequiredCloses"),
                          description="Unit closed, where the step says so"))
    if outcomes is not None:
        end.append(outcomes)
    there = at_the_point(name)
    invariant = {"Term_00": there["unit"], "Term_01": there["point"],
                 "Term_02": condition(f"{LAB}OccupiedBy", subject_ref(OFFERED_CAPABILITIES, name, "Resource"), "eq",
                                      subject_ref(OFFERED_CAPABILITIES, name, "Task"), description="Serves the task")}
    if landed:
        invariant["Term_03"] = set_down(subject_ref(OFFERED_CAPABILITIES, name, "Shuttle"))
    return ModuleCapabilityContainer(
        Capability=Capability(semantic_id=f"{CSSX}#{name}", supplemental_semantic_ids=[meaning]),
        SubjectSet=SubjectSet.of(
            Resource=SelfSubject(display_name={"en": "This module"}),
            Unit=UnitSubject.of_type("LiquidProduct", display_name={"en": unit_text}),
            Task=OccupantSubject(display_name={"en": "Task served"}),
            Shuttle=CarrierSubject(display_name={"en": "Shuttle holding it"}),
            **({"RequiredComponent": required_component(name)} if uses else {}),
            **({"RequiredCloses": RequirementSubject.of(f"{LAB}Closes", display_name={"en": "Whether it closes the unit"})} if closes else {}),
        ),
        CapabilityRelations=ModuleCapabilityRelations(
            ConditionSet=ConditionSet(Pre=PreTerms(term=terms) if terms else None,
                                      Invariant=InvariantTerms(term=invariant)),
            EffectSet=EffectSet(Start=start, End=EndTerms(term={f"Term_{i:02d}": term for i, term in enumerate(end)})),
            Duration=ExecutionDuration(Value=TermValue(value=str(seconds), value_type="xs:double")),   # nominal, s
        ),
    )


def _boolean(value: bool) -> TermValue:
    return TermValue(value=str(value).lower(), value_type="xs:boolean")


class StopperingModule(AtAProcessingPoint):
    """Presses a stopper into the filled unit it holds (the lab's Stoppering, whose vocabulary pre is a container with
    content): the unit is stoppered, and the module has one stopper less (``stock``). The SkillInvocation is the
    instance's, whose Operation it is."""
    asset_type: str = f"{MODULE_TYPE}/StopperingModule"
    derived_from: str = f"{TYPE_AAS}StopperingModule"
    parameters: ResourceParameters = loadable()

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        return {**super().knowledge(), **stock()}

    capability_description: ModuleCapabilityDescription = OperationalCapabilityDescription(
        id_short="CapabilityDescription",
        CapabilitySet={
            OFFERED_CAPABILITIES: ModuleCapabilitySet(CapabilityContainer={
                "Stoppering": _closing(
                    "Stoppering", f"{LAB}Stoppering", "Unit stoppered",
                    [("ContentVolume", "gt", TermValue(value="0.0", value_type="xs:double"), "Unit filled"),
                     ("Closed", "eq", _boolean(False), "Unit open")],
                    "Stoppered", "Unit stoppered", 5.0, landed=True, uses="stopper", closes=True),
            }),
            MODULE_CONTROL: handing_on(),
        },
    )


class CappingModule(AtAProcessingPoint):
    """Crimps a cap onto the stoppered unit it holds (the lab's Capping, whose vocabulary pre is a stoppered container): the
    unit is capped, and the module has one cap less (``stock``). The SkillInvocation is the instance's, whose Operation
    it is."""
    asset_type: str = f"{MODULE_TYPE}/CappingModule"
    derived_from: str = f"{TYPE_AAS}CappingModule"
    parameters: ResourceParameters = loadable()

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        return {**super().knowledge(), **stock()}

    capability_description: ModuleCapabilityDescription = OperationalCapabilityDescription(
        id_short="CapabilityDescription",
        CapabilitySet={
            OFFERED_CAPABILITIES: ModuleCapabilitySet(CapabilityContainer={
                "Capping": _closing(
                    "Capping", f"{LAB}Capping", "Unit capped",
                    [("Stoppered", "eq", _boolean(True), "Unit stoppered"), ("Closed", "eq", _boolean(True), "Unit closed"),
                     ("Capped", "eq", _boolean(False), "Unit not capped")],
                    "Capped", "Unit capped", 5.0, uses="cap"),
            }),
            MODULE_CONTROL: handing_on(),
        },
    )


class FillingModule(AtAProcessingPoint):
    """Fills the open unit it holds (the lab's Filling) with the volume the unit's product requires, and has that much less of the
    liquid it is loaded with (``stock``), counted when the call starts. The shuttle is set down at its processing point (D81). What a
    module measures of the fill (the weight, in tolerance or not, the liquid used as weighed: ``liquid_measured``) is the instance's,
    as is the SkillInvocation, whose Operation it is: a module without a scale fills too. Its offered capability is named Filling,
    as the lab's filling module (modreg) names the one it derives: the module is a dispensing module and conforms to this type."""
    asset_type: str = f"{MODULE_TYPE}/FillingModule"
    derived_from: str = f"{TYPE_AAS}FillingModule"
    parameters: ResourceParameters = loadable("mL")

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        return {**super().knowledge(), **stock()}

    capability_description: ModuleCapabilityDescription = OperationalCapabilityDescription(
        id_short="CapabilityDescription",
        CapabilitySet={
            OFFERED_CAPABILITIES: ModuleCapabilitySet(CapabilityContainer={
                "Filling": ModuleCapabilityContainer(
                    Capability=Capability(
                        semantic_id=f"{CSSX}#Filling", supplemental_semantic_ids=[f"{LAB}Filling"],
                    ),
                    SubjectSet=SubjectSet.of(
                        Resource=SelfSubject(display_name={"en": "This module"}),
                        Unit=UnitSubject.of_type("LiquidProduct", display_name={"en": "Unit being filled"}),
                        RequiredFillVolume=RequirementSubject.of(f"{LAB}FillVolume", display_name={"en": "Required fill volume"}),
                        Task=OccupantSubject(display_name={"en": "Task served"}),
                        Shuttle=CarrierSubject(display_name={"en": "Shuttle holding it"}),
                        RequiredComponent=required_component("Filling"),
                    ),
                    CapabilityRelations=ModuleCapabilityRelations(
                        ConditionSet=ConditionSet(Pre=PreTerms(term={"Term_00": condition(
                            f"{LAB}Closed", subject_ref(OFFERED_CAPABILITIES, "Filling", "Unit"), "eq",
                            _boolean(False), description="Unit open"),
                            "Term_01": material_left(
                                subject_ref(OFFERED_CAPABILITIES, "Filling", "Resource"),
                                subject_ref(OFFERED_CAPABILITIES, "Filling", "RequiredFillVolume"), "Enough liquid left"),
                            "Term_02": put_in("Filling")[0]}),
                            Invariant=InvariantTerms(term={
                                "Term_00": at_the_point("Filling")["unit"],
                                "Term_01": at_the_point("Filling")["point"],
                                "Term_02": condition(f"{LAB}OccupiedBy", subject_ref(OFFERED_CAPABILITIES, "Filling", "Resource"), "eq",
                                                     subject_ref(OFFERED_CAPABILITIES, "Filling", "Task"), description="Serves the task"),
                                "Term_03": set_down(subject_ref(OFFERED_CAPABILITIES, "Filling", "Shuttle"))})),
                        EffectSet=EffectSet(Start=StartTerms(term={
                            "Term_00": material_used(subject_ref(OFFERED_CAPABILITIES, "Filling", "Resource"),
                                                     subject_ref(OFFERED_CAPABILITIES, "Filling", "RequiredFillVolume"), "Liquid used"),
                        }), End=EndTerms(term={
                            "Term_00": effect(f"{LAB}ContentVolume", subject_ref(OFFERED_CAPABILITIES, "Filling", "Unit"), "assign",
                                              subject_ref(OFFERED_CAPABILITIES, "Filling", "RequiredFillVolume"),
                                              description="Unit holds the fill volume"),
                            "Term_01": put_in("Filling")[1],
                        })),
                        Duration=ExecutionDuration(Value=TermValue(value="10.0", value_type="xs:double")),   # nominal, s
                    ),
                ),
            }),
            MODULE_CONTROL: handing_on(),
        },
    )


def nest_subject(text: str) -> ExecutionSubject:
    """A nest, known only at run time: one mounted at the module (its MountedAt), which the planner chooses (D51 (2))."""
    return ExecutionSubject(value=type_reference("Nest"), display_name={"en": text})


def _mounted_here(capability: str, capability_set: str = OFFERED_CAPABILITIES, holder: str = "Nest") -> dict:
    return condition(f"{LAB}MountedAt", subject_ref(capability_set, capability, holder), "eq",
                     subject_ref(capability_set, capability, "Resource"), description=f"{holder} mounted here")


def _nest_for(capability: str, purpose: str, text: str, capability_set: str = OFFERED_CAPABILITIES) -> dict:
    """The nest is for ``purpose`` (lab:Supply, lab:Delivery; vocabulary 0.24): a module takes units from
    and puts them into the nests mounted at it, each for its purpose; no order names a nest (plan D57)."""
    return condition(f"{LAB}NestPurpose", subject_ref(capability_set, capability, "Nest"), "eq", individual(f"{LAB}{purpose}"),
                     description=text)


class LoadingModule(AtAProcessingPoint):
    """Where a unit enters the line (the lab's robot cell, its skills PickFromTray and PlaceOnShuttle). Its Occupying and
    Releasing only let a task use it, as every module's (nothing happens physically; its Occupy queues the shuttle to the
    module, as every module's does). Loading takes the unit from a nest mounted here and puts it on the shuttle the task
    occupies, standing at its processing point (custody from the nest to the shuttle, until the unloading module's
    Unloading or the rejecting module's Rejecting takes it off; plan D51 (2)). Loading is auxiliary (vocabulary 0.22): the planner inserts it where a
    step needs the unit on a shuttle. **The module is loaded with what the units are made from** (its empty containers), as any
    module with what it uses up (``stock``, D89): Loading needs one and takes one, and that one is the unit from then on. So
    where a unit starts follows from this capability, the nest Loading takes it from. The SkillInvocation is the instance's,
    whose Operation it is."""
    asset_type: str = f"{MODULE_TYPE}/LoadingModule"
    derived_from: str = f"{TYPE_AAS}LoadingModule"
    parameters: ResourceParameters = loadable(capacity=NEST)

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        return {**super().knowledge(), **stock()}

    capability_description: ModuleCapabilityDescription = OperationalCapabilityDescription(
        id_short="CapabilityDescription",
        CapabilitySet={
            MODULE_CONTROL: handing_on(
                Occupying=occupying_without_handover("This module"),
                Releasing=releasing_without_handover("This module", "Unit released", coordinate_ref("Process"))),
            OFFERED_CAPABILITIES: ModuleCapabilitySet(CapabilityContainer={
                "Loading": ModuleCapabilityContainer(
                    Capability=Capability(semantic_id=f"{CSSX}#Loading", supplemental_semantic_ids=[f"{LAB}Loading"]),
                    SubjectSet=SubjectSet.of(
                        Resource=SelfSubject(display_name={"en": "This module"}),
                        Unit=UnitSubject(display_name={"en": "Unit loaded"}),
                        Task=OccupantSubject(display_name={"en": "Task served"}),
                        Shuttle=CarrierSubject(display_name={"en": "Receiving shuttle"}),
                        Nest=nest_subject("Nest it is taken from"),
                    ),
                    CapabilityRelations=ModuleCapabilityRelations(
                        ConditionSet=ConditionSet(Pre=PreTerms(term={
                            "Term_00": condition(f"{LAB}HeldBy", subject_ref(OFFERED_CAPABILITIES, "Loading", "Unit"), "eq",
                                                 subject_ref(OFFERED_CAPABILITIES, "Loading", "Nest"), description="Unit in the nest"),
                            "Term_01": _mounted_here("Loading"),
                            "Term_02": _nest_for("Loading", "Supply", "A supply nest"),
                            "Term_03": condition(f"{LAB}OccupiedBy", subject_ref(OFFERED_CAPABILITIES, "Loading", "Shuttle"), "eq",
                                                 subject_ref(OFFERED_CAPABILITIES, "Loading", "Task"),
                                                 description="The shuttle serves the task"),
                            "Term_04": material_left(subject_ref(OFFERED_CAPABILITIES, "Loading", "Resource"), ONE, "A container left"),
                            "Term_05": at_the_point("Loading")["point"],            # before the container counts as used
                        }), Invariant=InvariantTerms(term={"Term_00": at_the_point("Loading")["point"]})),
                        EffectSet=EffectSet(Start=StartTerms(term={
                            "Term_00": material_used(subject_ref(OFFERED_CAPABILITIES, "Loading", "Resource"), ONE, "One container used"),
                        }), End=EndTerms(term={
                            "Term_00": effect(f"{LAB}HeldBy", subject_ref(OFFERED_CAPABILITIES, "Loading", "Unit"), "assign",
                                              subject_ref(OFFERED_CAPABILITIES, "Loading", "Shuttle"), description="Unit on the shuttle"),
                            "Term_01": effect(f"{LAB}Occupancy", subject_ref(OFFERED_CAPABILITIES, "Loading", "Shuttle"), "increase",
                                              TermValue(value="1", value_type="xs:double"), description="One more on the shuttle"),
                        })),
                        Duration=ExecutionDuration(Value=TermValue(value="5.0", value_type="xs:double")),  # nominal, s
                    ),
                ),
            }),
        },
    )


class UnloadingModule(AtAProcessingPoint):
    """Where a unit leaves the line (the lab's robot cell, its skills PickFromShuttle and PlaceInTray). Its Occupying and
    Releasing only let a task use it, as every module's (nothing happens physically). Unloading takes a finished unit
    off the shuttle standing at its processing point and puts it into a delivery nest mounted here, marking it delivered
    (lab:Delivered; custody from the shuttle to the nest, plan D51 (2)). The nests are the module's own, by their purpose
    (plan D57), so no order names them. So a good unit's plan ends here (a failed one's at the ``RejectingModule``), and the
    shuttle is released once Unloading has taken the unit off it. **The nest's places are counted** (``places_taken``, plan D92):
    Unloading needs one and takes one, and only a person makes them free again. The SkillInvocation is the instance's, whose
    Operation it is."""
    asset_type: str = f"{MODULE_TYPE}/UnloadingModule"
    derived_from: str = f"{TYPE_AAS}UnloadingModule"
    parameters: ResourceParameters = with_nest()

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        return {**super().knowledge(), **places_taken()}

    capability_description: ModuleCapabilityDescription = OperationalCapabilityDescription(
        id_short="CapabilityDescription",
        CapabilitySet={
            MODULE_CONTROL: ModuleControlCapabilities(id_short=MODULE_CONTROL, CapabilityContainer={
                "Occupying": occupying_without_handover("This module"),
                "Releasing": releasing_without_handover("This device", "Unit released"),
            }),
            OFFERED_CAPABILITIES: ModuleCapabilitySet(CapabilityContainer={
                "Unloading": ModuleCapabilityContainer(
                    Capability=Capability(
                        semantic_id=f"{CSSX}#Unloading", supplemental_semantic_ids=[f"{LAB}Unloading"],
                    ),
                    SubjectSet=SubjectSet.of(
                        Resource=SelfSubject(display_name={"en": "This module"}),
                        Unit=UnitSubject(display_name={"en": "Unit unloaded"}),
                        Task=OccupantSubject(display_name={"en": "Task served"}),
                        Nest=nest_subject("Nest it is put into"),
                        Shuttle=CarrierSubject(display_name={"en": "Delivering shuttle"}),
                    ),
                    CapabilityRelations=ModuleCapabilityRelations(
                        ConditionSet=ConditionSet(Pre=PreTerms(term={
                            "Term_00": at_the_point("Unloading")["unit"],
                            "Term_01": _mounted_here("Unloading"),
                            "Term_02": _nest_for("Unloading", "Delivery", "A delivery nest"),
                            "Term_03": place_free(subject_ref(OFFERED_CAPABILITIES, "Unloading", "Resource")),
                            "Term_04": at_the_point("Unloading")["point"]}),        # before the place counts as taken
                            Invariant=InvariantTerms(term={"Term_00": at_the_point("Unloading")["point"]})),
                        EffectSet=EffectSet(Start=StartTerms(term={
                            "Term_00": place_used(subject_ref(OFFERED_CAPABILITIES, "Unloading", "Resource")),
                        }), End=EndTerms(term={
                            "Term_00": effect(f"{LAB}HeldBy", subject_ref(OFFERED_CAPABILITIES, "Unloading", "Unit"), "assign",
                                              subject_ref(OFFERED_CAPABILITIES, "Unloading", "Nest"), description="Unit in the nest"),
                            "Term_02": effect(f"{LAB}Occupancy", subject_ref(OFFERED_CAPABILITIES, "Unloading", "Shuttle"), "decrease",
                                              TermValue(value="1", value_type="xs:double"), description="One fewer on the shuttle"),
                            "Term_01": effect(f"{LAB}Delivered", subject_ref(OFFERED_CAPABILITIES, "Unloading", "Unit"), "assign",
                                              TermValue(value="true", value_type="xs:boolean"), description="Unit delivered"),
                        })),
                        Duration=ExecutionDuration(Value=TermValue(value="2.0", value_type="xs:double")),  # nominal, s
                    ),
                ),
            }),
        },
    )


class RejectingModule(AtAProcessingPoint):
    """Where a unit that failed leaves the line (vocabulary 0.40): a robot cell like the unloading module, but its robot drops
    the unit into the bin mounted here. Rejecting takes the unit off the shuttle standing at its processing point into the bin
    (its HeldBy) and marks it rejected (lab:Rejected). A bin has no slots and nothing is taken out of it by the line. Only physics
    here: which unit is to be rejected is the product's (its disposition, plan D49 (4)), and the planner adds it. The
    SkillInvocation is the instance's, whose Operation it is."""
    asset_type: str = f"{MODULE_TYPE}/RejectingModule"
    derived_from: str = f"{TYPE_AAS}RejectingModule"
    capability_description: ModuleCapabilityDescription = OperationalCapabilityDescription(
        id_short="CapabilityDescription",
        CapabilitySet={
            MODULE_CONTROL: ModuleControlCapabilities(id_short=MODULE_CONTROL, CapabilityContainer={
                "Occupying": occupying_without_handover("This module"),
                "Releasing": releasing_without_handover("This device", "Unit released"),
            }),
            OFFERED_CAPABILITIES: ModuleCapabilitySet(CapabilityContainer={
                "Rejecting": ModuleCapabilityContainer(
                    Capability=Capability(semantic_id=f"{CSSX}#Rejecting", supplemental_semantic_ids=[f"{LAB}Rejecting"]),
                    SubjectSet=SubjectSet.of(
                        Resource=SelfSubject(display_name={"en": "This module"}),
                        Unit=UnitSubject(display_name={"en": "Unit rejected"}),
                        Task=OccupantSubject(display_name={"en": "Task served"}),
                        Bin=ExecutionSubject(value=type_reference("Bin"), display_name={"en": "Bin it is dropped into"}),
                        Shuttle=CarrierSubject(display_name={"en": "Delivering shuttle"}),
                    ),
                    CapabilityRelations=ModuleCapabilityRelations(
                        ConditionSet=ConditionSet(Pre=PreTerms(term={
                            "Term_00": at_the_point("Rejecting")["unit"],
                            "Term_01": _mounted_here("Rejecting", holder="Bin"),
                            "Term_02": at_the_point("Rejecting")["point"],
                        }), Invariant=InvariantTerms(term={"Term_00": at_the_point("Rejecting")["point"]})),
                        EffectSet=EffectSet(End=EndTerms(term={
                            "Term_00": effect(f"{LAB}HeldBy", subject_ref(OFFERED_CAPABILITIES, "Rejecting", "Unit"), "assign",
                                              subject_ref(OFFERED_CAPABILITIES, "Rejecting", "Bin"), description="Unit in the bin"),
                            "Term_01": effect(f"{LAB}Rejected", subject_ref(OFFERED_CAPABILITIES, "Rejecting", "Unit"), "assign",
                                              TermValue(value="true", value_type="xs:boolean"), description="Unit rejected"),
                            "Term_02": effect(f"{LAB}Occupancy", subject_ref(OFFERED_CAPABILITIES, "Rejecting", "Shuttle"), "decrease",
                                              TermValue(value="1", value_type="xs:double"), description="One fewer on the shuttle"),
                        })),
                        Duration=ExecutionDuration(Value=TermValue(value="2.0", value_type="xs:double")),  # nominal, s
                    ),
                ),
            }),
        },
    )


def _verdict(name: str) -> OneOfEffects:
    """The inspection's two outcomes, told apart by the verdict the module answers, which the instance's End effect writes
    to the unit's InspectionResult (its DMP mapping translates the module's answer: Ok is Passed, anything else Failed).
    Each outcome restates its value, so the planner, which cannot know the answer, has an effect per branch; a unit normally
    passes (D77 (3))."""
    unit = subject_ref(OFFERED_CAPABILITIES, name, "Unit")
    return OneOfEffects(description="Unit judged", outcome={
        result: Outcome(supplemental_semantic_ids=[f"{LAB}{result}"],
                        qualifiers=[expected_outcome()] if result == "Passed" else [],
                        Condition=OutcomeCondition(term={"Term_00": condition(
                            f"{LAB}InspectionResult", unit, "eq", individual(f"{LAB}{result}"), description=text)}),
                        term={"Term_00": effect(f"{LAB}InspectionResult", unit, "assign", individual(f"{LAB}{result}"),
                                                description=text)})
        for result, text in (("Passed", "Inspection passed"), ("Failed", "Inspection failed"))})


class InspectionModule(AtAProcessingPoint):
    """Inspects the unit it holds as it is programmed to (the lab's Inspection): the unit is inspected, and passed or failed
    by the module's own verdict; the product's requirements are not the module's (a resource never reads them). The
    SkillInvocation and the End effect that writes the verdict are the instance's, whose Operation it is."""
    asset_type: str = f"{MODULE_TYPE}/InspectionModule"
    derived_from: str = f"{TYPE_AAS}InspectionModule"
    capability_description: ModuleCapabilityDescription = OperationalCapabilityDescription(
        id_short="CapabilityDescription",
        CapabilitySet={
            OFFERED_CAPABILITIES: ModuleCapabilitySet(CapabilityContainer={
                "Inspection": _closing(
                    "Inspection", f"{LAB}Inspection", "Unit inspected",
                    [("Inspected", "eq", _boolean(False), "Unit not inspected")],
                    "Inspected", "Unit inspected", 3.0, outcomes=_verdict("Inspection")),
            }),
            MODULE_CONTROL: handing_on(),
        },
    )


# ── Shuttles ─────────────────────────────────────────────────────────────────────────────────────────────────────────

class Nest(Resource):
    """A passive carrier with slots, mounted at a module whose robot loads from it or unloads into it (vocabulary 0.22,
    plan D51's nest): the units in it are held by it (their HeldBy). The module owns it (plan D57): where it is mounted
    (MountedAt) and what it is for there (NestPurpose: Supply or Delivery) are asserted, its instance's Initials; an
    order names no nest. It is a place, as a shuttle's holder is: what stands in a supply nest, how many and of which lot is what
    its module is loaded with (D89). No module control: it is no device. How many slots it has (Parameters' Slots) is the
    scheduler's (D51 (5)), not the planner's."""
    asset_type: str = NEST_TYPE
    derived_from: str = f"{TYPE_AAS}Nest"
    capability_description: Optional[ModuleCapabilityDescription] = None
    variables: Variables = Variables(id_short="Variables")

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        return {"MountedAt": StateVariable.own(f"{LAB}MountedAt"),
                "NestPurpose": StateVariable.own(f"{LAB}NestPurpose")}


class Bin(Resource):
    """What a rejecting module drops failed units into (vocabulary 0.40): a holder without slots, mounted at the module
    (MountedAt, asserted, its instance's Initial), so the units in it are held by it (their HeldBy) and can be counted. No
    module control: it is no device, and the line takes nothing out of it."""
    asset_type: str = BIN_TYPE
    derived_from: str = f"{TYPE_AAS}Bin"
    capability_description: Optional[ModuleCapabilityDescription] = None
    variables: Variables = Variables(id_short="Variables")

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        return {"MountedAt": StateVariable.own(f"{LAB}MountedAt")}


# How near a place a carrier has to stand to be at it, in mm along X and along Y (plan D36, D82 (2)).
AT_A_PLACE = 5


def _where_it_stands() -> Derivation:
    """Which place a carrier is at (draft 27, D82 (2)): the one whose projected position is within ``AT_A_PLACE`` of its own,
    along X and along Y, both in the line's root frame. Stated by the carrier, since this is what being at a place means
    for a thing that reports a position; a resource that reports which place it is at states another."""
    carrier, place = (derivation_subject_ref("Location", i) for i in (0, 1))

    def bound(axis: str, op: str, sign: str, text: str):
        meaning = f"{LAB}Absolute{axis}"
        return condition(meaning, carrier, op, FormulaOperand.of(
            f"Place {sign} {AT_A_PLACE}", Place=SubjectElement(place, place, meaning)).typed(meaning, "mm", text))
    return Derivation(
        Subjects=Subjects(value=[
            SelfSubject(display_name={"en": "This carrier"}, description="The carrier whose place it is."),
            ExecutionSubject(display_name={"en": "Place"}, description="A place a carrier can stand at.", value=ExternalReference(
                key=(Key(type_="GlobalReference", value=f"{LAB}CarrierPoint"),)))]),
        Holds=DerivationHolds(term={f"Term_{i:02d}": term for i, term in enumerate(
            bound(axis, op, sign, text) for axis in ("X", "Y")
            for op, sign, text in (("geq", "-", f"Least {axis}"), ("leq", "+", f"Greatest {axis}")))}))


class Shuttle(Resource):
    """A carrier: it holds one unit, under module control (Occupy, Release: module control, ``OperationalCapability
    Description``), and is where its reported pose is. The protocol is the instance's."""
    asset_type: str = SHUTTLE_ASSET_TYPE
    derived_from: str = f"{TYPE_AAS}Shuttle"
    parameters: ResourceParameters = ResourceParameters(id_short="Parameters")
    capability_description: ModuleCapabilityDescription = OperationalCapabilityDescription(
        id_short="CapabilityDescription",
        CapabilitySet={MODULE_CONTROL: CarrierControlCapabilities(id_short=MODULE_CONTROL)},
    )

    # Who the shuttle serves (the head of its process queue), and where it is: its reported position, sunk into the
    # state store by the mapping that writes its Location series (observed, mm in the table's frame), and the
    # place that position is at (Location: derived by query from the places' projected positions, never stored; D36,
    # ``_where_it_stands``).
    # A move's effect on Location is not written; the behaviour tree waits until the reported position confirms it.
    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        return {
            "OccupiedBy": occupied_by(),
            **readiness(),
            "Occupancy": occupancy(),
            "Location": StateVariable.own(f"{LAB}Location", Derivation=_where_it_stands()),
            # Observed: where its mount is (what it carries stands there, not at its centre), which the Location mapping
            # composes from the reported pose and sinks here, beside its series row (D81).
            **{axis: StateVariable.own(f"{LAB}Absolute{axis}") for axis in ("X", "Y", "Yaw")},
            # Set down where it stands, so that what it carries rests on a support (D81); it moves only levitated.
            "Landed": StateVariable.own(f"{LAB}Landed", Initial=StateVariableInitial(value="false", value_type="xs:boolean")),
            # It stays where it was sent, for as long as what sent it there needs it there (D94, ``_dismissing``).
            "KeepsPlace": StateVariable.own(f"{LAB}KeepsPlace", Initial=StateVariableInitial(value="false", value_type="xs:boolean")),
        }

    # Where the shuttle is and where it holds what it carries (D39: a condition reaches a unit's floor through the
    # shuttle's mount). The mover follows the reported position (Knowledge X and Y) relative to its table's base,
    # which the instance names; the mount is the face a container stands on, above the mover (its Z the instance's).
    @classmethod
    def coordinates(cls) -> Dict[str, RelativeCoordinate]:
        return {
            "Mover": RelativeCoordinate(
                id_short="Mover", supplemental_semantic_ids=[f"{LAB}Mover"],
                description="Where the shuttle is: relative to its table's base, X and Y its reported position.",
                source={f"{axis}Source": CoordinateSource(id_short=f"{axis}Source", value=state_variable_ref(axis))
                        for axis in ("X", "Y")}),
            "Mount": RelativeCoordinate(
                id_short="Mount", supplemental_semantic_ids=[f"{LAB}Mount"],
                description="Where the shuttle holds the unit it carries: the face a container stands on, Z above the "
                            "mover's pose.",
                RelativeTo=CoordinateRelativeTo(value=coordinate_ref("Mover"))),
        }


# MoveToPosition's call: the place's pose in the line's frame (its projected AbsoluteX/Y), on behalf of the task the
# shuttle serves (the head of its queue, whose IRI every command it runs for the task carries, D50). The table's frame is
# the line's. The pose is the mount's; the shuttle's mapping turns it into its centre's (D81).
def _move_to_place_call(capability: str):
    shuttle, place = (subject_ref(AUXILIARY_CAPABILITIES, capability, s) for s in ("Resource", "Place"))
    return packml_call("MoveToPosition", {
        "Uuid": fluent(f"{LAB}OccupiedBy", shuttle), "ProductID": fluent(f"{LAB}OccupiedBy", shuttle),
        "X": fluent(f"{LAB}AbsoluteX", place), "Y": fluent(f"{LAB}AbsoluteY", place),
        "Theta": fluent(f"{LAB}AbsoluteYaw", place)}, uuid=())


# How fast a planar shuttle moves (the planar controller's XBOT_SPEED and XBOT_ACCEL, in mm), and what a call takes
# besides the motion: the PropertySet of its MoveToPosition, which its Duration reads; in the units the vocabulary
# gives (mm/s, mm/s², s).
# RotationSpeed is a quarter turn's average, with its ramps (0.82 s at the controller's 3 rad/s and 10 rad/s²), in deg/s.
SHUTTLE_MOTION = {"Speed": "500.0", "Acceleration": "2000.0", "RotationSpeed": "110.0", "CallOverhead": "0.5"}
# What the learner may fit (D65, D69): the call's own time. Speed and Acceleration are commanded, not found out: fitted to
# runs that also hold waiting for other shuttles, the speed came out at 377 mm/s where the drives themselves took 500.
LEARNABLE_MOTION = ("CallOverhead",)


def _move_property(name: str) -> ModelReference:
    return ModelReference(key=(Key(type_="Submodel", value=CAPABILITIES_SUBMODEL_ID),
                               *(Key(type_="SubmodelElementCollection", value=v) for v in
                                 (AUXILIARY_CAPABILITIES, "MoveToPosition", "PropertySet", name)),
                               Key(type_="Property", value="Value")))


# A move takes as long as its distance at the shuttle's speed profile (18 Dec, plan D60): straight from where the shuttle
# is when the call starts (its reported X and Y) to the target place's absolute pose, at top speed after accelerating
# and before braking (d / v + v / a, exact for a move longer than v² / a, 125 mm, as every move between modules is),
# the turn from its heading to the place's, the shorter way round, and the call's own time. The scheduler evaluates it per
# move, from the place the move before it left the shuttle at.
def _move_duration(capability: str) -> dict:
    def subject(name: str, element: Optional[ModelReference], axis: str) -> SubjectElement:
        place = subject_ref(AUXILIARY_CAPABILITIES, capability, name)
        return SubjectElement(place, element or place, f"{LAB}Absolute{axis}")
    shuttle = lambda axis: subject("Resource", type_element("Shuttle", "Variables", "Knowledge", axis), axis)
    return formula_fields(FormulaOperand.of(
        "sqrt((X1 - X0) * (X1 - X0) + (Y1 - Y0) * (Y1 - Y0)) / Speed + Speed / Acceleration"
        " + min(sqrt((Yaw1 - Yaw0) * (Yaw1 - Yaw0)), 360 - sqrt((Yaw1 - Yaw0) * (Yaw1 - Yaw0))) / RotationSpeed"
        " + CallOverhead",
        X0=shuttle("X"), Y0=shuttle("Y"), X1=subject("Place", None, "X"), Y1=subject("Place", None, "Y"),
        Yaw0=shuttle("Yaw"), Yaw1=subject("Place", None, "Yaw"), RotationSpeed=_move_property("RotationSpeed"),
        Speed=_move_property("Speed"), Acceleration=_move_property("Acceleration"),
        CallOverhead=_move_property("CallOverhead"),
    ).typed(name="Travel time"))


def _move_subjects(target: ExecutionSubject) -> SubjectSet:
    """Who takes part in a move: the shuttle, the place ``target`` stands for, the task it is made for."""
    return SubjectSet.of(Resource=SelfSubject(display_name={"en": "This shuttle"}), Place=target,
                         Task=OccupantSubject(display_name={"en": "Task served"}))


def _move(capability: str, pre: tuple = (), post: tuple = ()) -> ModuleCapabilityRelations:
    """A move of the shuttle to its Place (``_move_subjects``), by MoveToPosition, for the task it serves; ``pre``: what
    more it needs of the shuttle; ``post``: what has to hold once it has arrived. Its duration from the distance (D60);
    learned durations replace it (D11)."""
    at = lambda s: subject_ref(AUXILIARY_CAPABILITIES, capability, s)                                # noqa: E731
    terms = (condition(f"{LAB}OccupiedBy", at("Resource"), "eq", at("Task"), description="Serves the task"), *pre,
             set_down(at("Resource"), False))
    return ModuleCapabilityRelations(
        ConditionSet=ConditionSet(Pre=PreTerms(term={f"Term_{i:02d}": t for i, t in enumerate(terms)}),
                                  Post=PostTerms(term={f"Term_{i:02d}": t for i, t in enumerate(post)}) if post else None),
        # It is at no place from when it sets off until it arrives (D86): what waits for the place it leaves (its module's
        # Releasing) goes beside the move, not after it.
        EffectSet=EffectSet(
            Start=StartTerms(term={"Term_00": effect(
                f"{LAB}Location", at("Resource"), "clear", description="Shuttle leaves its place")}),
            End=EndTerms(term={
                "Term_00": effect(f"{LAB}Location", at("Resource"), "assign", at("Place"), description="Shuttle at the target place"),
                "Term_01": effect(f"{LAB}KeepsPlace", at("Resource"), "assign", _boolean(True), description="Shuttle stays there")})),
        Duration=ExecutionDuration(**_move_duration(capability)),
        SkillInvocation=_move_to_place_call(capability),
    )


def _height(name: str, skill: str, meaning: str, landed: bool, text: str) -> ModuleCapabilityContainer:
    """Landing or levitating the shuttle where it stands (D81), by ``skill``, for the task it serves: what a module or a
    move needs of it (``set_down``), so a plan holds it wherever one does and no rule says where. While running, as every
    skill; in either mode, since a shuttle that failed landed has to levitate to reach the service point."""
    at = lambda s: subject_ref(AUXILIARY_CAPABILITIES, name, s)                                      # noqa: E731
    pre = (condition(f"{LAB}OccupiedBy", at("Resource"), "eq", at("Task"), description="Serves the task"),
           condition(f"{LAB}PackMLState", at("Resource"), "eq", individual(f"{LAB}PackMLExecute"), description="Running"),
           set_down(at("Resource"), not landed))
    return ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}{meaning}"]),
        SubjectSet=SubjectSet.of(Resource=SelfSubject(display_name={"en": "This shuttle"}),
                                 Task=OccupantSubject(display_name={"en": "Task served"})),
        CapabilityRelations=ModuleCapabilityRelations(
            ConditionSet=ConditionSet(Pre=PreTerms(term={f"Term_{i:02d}": t for i, t in enumerate(pre)})),
            EffectSet=EffectSet(End=EndTerms(term={"Term_00": effect(
                f"{LAB}Landed", at("Resource"), "assign", _boolean(landed), description=text)})),
            Duration=ExecutionDuration(Value=TermValue(value="1.0", value_type="xs:double")),   # nominal: 0.4 s and the call
            SkillInvocation=packml_call(skill, {"Uuid": at("Task")}, uuid=()),
        ),
    )


def _dismissing() -> ModuleCapabilityContainer:
    """The task needs the shuttle no longer (vocabulary 0.48, D94): it stops keeping its place, and goes out of the others' way by
    itself. No plan of a unit has it: whoever runs a task does it as the task's use of the shuttle ends. Nothing may be on the
    shuttle: it goes where the free ones wait."""
    name = "Dismissing"
    at = lambda s: subject_ref(AUXILIARY_CAPABILITIES, name, s)                                      # noqa: E731
    return ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}Dismissing"]),
        SubjectSet=SubjectSet.of(Resource=SelfSubject(display_name={"en": "This shuttle"}),
                                 Task=OccupantSubject(display_name={"en": "Task served"})),
        CapabilityRelations=ModuleCapabilityRelations(
            ConditionSet=ConditionSet(Pre=PreTerms(term={
                "Term_00": condition(f"{LAB}OccupiedBy", at("Resource"), "eq", at("Task"), description="Serves the task"),
                "Term_01": empty(at("Resource"))})),
            EffectSet=EffectSet(End=EndTerms(term={"Term_00": effect(
                f"{LAB}KeepsPlace", at("Resource"), "assign", _boolean(False), description="Shuttle free to go")})),
            Duration=ExecutionDuration(Value=TermValue(value="0.5", value_type="xs:double")),   # nominal: the call
            SkillInvocation=packml_call("Dismiss", {"Uuid": at("Task")}, uuid=()),
        ),
    )


class PlanarShuttle(Shuttle):
    """A mover of a planar table; the instance binds MoveToPosition and its protocol (MQTT, ``mqtt_contract``).

    Native Position arrays and operation X/Y/Theta use millimetres and radians.
    """
    asset_type: str = f"{SHUTTLE_ASSET_TYPE}/PlanarShuttle"
    derived_from: str = f"{TYPE_AAS}PlanarShuttle"
    # A move takes the shuttle to a place: the shuttle is at that place when it ends. Where a unit it carries is
    # follows from custody (the unit is held by the shuttle). The move is made on behalf of the task the shuttle serves
    # (its SkillInvocation sends that task's IRI, the head of the shuttle's queue), so the shuttle has to serve it: Occupying
    # comes first. The place is a coordinate of the line (a module's ProcessingPoint); the pose the device is sent to is
    # that place's, in the table's frame. In Production only: a shuttle in Maintenance goes to no module (D66 (5)).
    # The place's module has to serve the task when the shuttle has arrived, not when it sets off (a Post, D82 (1)): it
    # waits on its way without standing in anyone's, since the table lets it onto a place only once that is free. A
    # carrier that cannot, a robot with the part in its gripper, states the same as a Pre.
    capability_description: ModuleCapabilityDescription = OperationalCapabilityDescription(
        id_short="CapabilityDescription",
        CapabilitySet={
            MODULE_CONTROL: PlanarCarrierControlCapabilities(id_short=MODULE_CONTROL),
            AUXILIARY_CAPABILITIES: ModuleCapabilitySet(CapabilityContainer={
                "MoveToPosition": ModuleCapabilityContainer(
                    Capability=Capability(
                        semantic_id=f"{CSSX}#MoveToPosition", supplemental_semantic_ids=[f"{LAB}Transporting"],
                    ),
                    PropertySet={"PropertySet": StatedPropertySet(PropertyContainer={
                        name: StatedProperty(PropertyProperty={"Value": PropertyProperty(
                            value=value, value_type="xs:double", supplemental_semantic_ids=[f"{LAB}{name}"],
                            qualifiers=[learnable()] if name in LEARNABLE_MOTION else [])})
                        for name, value in SHUTTLE_MOTION.items()})},
                    SubjectSet=_move_subjects(PlaceSubject(display_name={"en": "Target place"})),
                    CapabilityRelations=_move("MoveToPosition", (
                        condition(f"{LAB}UnitMode", subject_ref(AUXILIARY_CAPABILITIES, "MoveToPosition", "Resource"), "eq",
                                  individual(f"{LAB}ProductionMode"), description="In Production"),), (
                        condition(f"{LAB}OccupiedBy", subject_ref(AUXILIARY_CAPABILITIES, "MoveToPosition", "Place"), "eq",
                                  subject_ref(AUXILIARY_CAPABILITIES, "MoveToPosition", "Task"),
                                  description="The place's module serves the task"),)),
                ),
                "Landing": _height("Landing", "Land", "Landing", True, "Shuttle landed"),
                "Levitating": _height("Levitating", "Levitate", "Levitating", False, "Shuttle levitated"),
                "Dismissing": _dismissing(),
                # What a task that failed stops it by before it takes it to Maintenance (D66 (5)); no plan stops it in
                # Production (``module_command_capabilities``).
                "Stopping": module_command("Stop", "This shuttle", carrier=True, capability_set=AUXILIARY_CAPABILITIES),
                # The same skill, to the line's service point (D66 (4)): in Maintenance only, so no production plan sends
                # a shuttle there, and running: it was stopped or aborted when it failed. How fast it moves is MoveToPosition's.
                "MoveToServicePoint": ModuleCapabilityContainer(
                    Capability=Capability(supplemental_semantic_ids=[f"{LAB}Transporting"]),
                    SubjectSet=_move_subjects(ServicePointSubject(display_name={"en": "Service point"})),
                    CapabilityRelations=_move("MoveToServicePoint", (
                        condition(f"{LAB}UnitMode", subject_ref(AUXILIARY_CAPABILITIES, "MoveToServicePoint", "Resource"), "eq",
                                  individual(f"{LAB}MaintenanceMode"), description="In Maintenance"),
                        condition(f"{LAB}PackMLState", subject_ref(AUXILIARY_CAPABILITIES, "MoveToServicePoint", "Resource"), "eq",
                                  individual(f"{LAB}PackMLExecute"), description="Running"))),
                ),
            }),
        },
    )


# ── Software ─────────────────────────────────────────────────────────────────────────────────────────────────────────

class SoftwareResource(Resource):
    """A program: skills and interfaces, no place on a line. Its protocol is the instance's."""
    asset_type: str = SOFTWARE_TYPE
    derived_from: str = f"{TYPE_AAS}SoftwareResource"


# ── Systems ──────────────────────────────────────────────────────────────────────────────────────────────────────────

class System(Resource):
    """A resource made of resources (ARSO's system AAS): its members, each found by its asset id, in its Hierarchical
    Structures."""

    asset_type: str = SYSTEM_TYPE
    derived_from: str = f"{TYPE_AAS}System"
    hierarchical_structures: HierarchicalStructures


# The name the lab's systems had before the kinds were settled.
CompositeResource = System


class ProductionLine(System):
    """A production line: its modules and the planar table between them."""
    asset_type: str = PRODUCTION_LINE_TYPE
    derived_from: str = f"{TYPE_AAS}ProductionLine"


SERVICE_POINT_TRANSFORMATION = """function aimc_main(sources)
  return { ServiceX = tonumber(sources.Service.X), ServiceY = tonumber(sources.Service.Y),
           ServiceYaw = tonumber(sources.Service.Yaw) or 0 }
end
"""


def service_point(line: ProductionLine, x: float, y: float, table: str = TABLE) -> ProductionLine:
    """The line's service point (vocabulary 0.33, D66 (4)) at (x, y) mm in its table's frame: a coordinate of the line,
    which the web UI's Configurator moves, and the mapping that puts where it is into the state store (static sources, read
    again when one changes), as ``locate`` does for a module's processing point."""
    from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SinksItem, SourcesItem
    from aas_model.submodel_templates import AimcMappingConfiguration
    line.variables.Measurements = MeasurementsGroup(value={"Coordinates": Coordinates(coordinate={
        "Service": RelativeCoordinate(
            id_short="Service", display_name={"en": "Where a person puts a shuttle on the line or takes it out"},
            supplemental_semantic_ids=[f"{LAB}ServicePoint"],
            RelativeTo=CoordinateRelativeTo(value=coordinate_ref("TableBase", table)),
            X=CoordinateX(value=str(float(x))), Y=CoordinateY(value=str(float(y))))})})
    line.variables.Knowledge = Knowledge(variable={
        f"Service{axis}": StateVariable.about(f"{LAB}Absolute{axis}", coordinate_ref("Service")) for axis in ("X", "Y", "Yaw")})
    line.asset_interfaces_mapping_configuration.MappingConfigurations.value.append(AimcMappingConfiguration(
        id_short="Service", DefaultPollingInterval="0.0",
        Sources=[SourcesItem(SourceId="Service", Source=coordinate_ref("Service"))],
        Sinks=[SinksItem(SinkId=f"Service{axis}", Sink=state_variable_ref(f"Service{axis}")) for axis in ("X", "Y", "Yaw")],
        Transformation=SERVICE_POINT_TRANSFORMATION))
    return line


def waiting_area(line: ProductionLine, *slots: Tuple[float, float]) -> ProductionLine:
    """Where the line's free shuttles wait on its table (D71): slot centres (mm) in queue order, the first the next to
    load, every stretch along a row or a column. The planar controller reads it; the web UI's Configurator redraws it."""
    line.parameters.parameter["PlanarRouting"] = PlanarRouting(
        IdleArea=RoutingIdleArea(value=[RoutingPoint.at(x, y) for x, y in slots]))
    return line


def flyways(columns: int, rows: int, side: float = 240.0) -> Dict[str, RelativeCoordinate]:
    """The centre of each flyway of a table without holes, relative to its base: the layout the web UI's Configurator draws
    a line on. As modreg describes a table it reads from its controller (``modreg.planar.table_coordinates``)."""
    return {f"Flyway_{c}_{r}": RelativeCoordinate(
        id_short=f"Flyway_{c}_{r}", supplemental_semantic_ids=[f"{LAB}Flyway"],
        description=f"The centre of the flyway in column {c}, row {r}",
        RelativeTo=CoordinateRelativeTo(value=coordinate_ref("TableBase")),
        X=CoordinateX(value=str((c + 0.5) * side)), Y=CoordinateY(value=str((r + 0.5) * side)))
        for r in range(rows) for c in range(columns)}


class PlanarTable(System):
    """A planar table (magnetic levitation): its shuttles, which it owns; a line owns it."""
    asset_type: str = PLANAR_TABLE_TYPE
    derived_from: str = f"{TYPE_AAS}PlanarTable"
    # Its PackML commands (D64): after a restart the line brings it up, and the shuttles with it.
    capability_description: ModuleCapabilityDescription = ModuleCapabilityDescription(
        id_short="CapabilityDescription",
        CapabilitySet={MODULE_CONTROL: TableControlCapabilities(id_short=MODULE_CONTROL)},
    )

    # Its state and mode (observed, D64), and who it serves (the controller offers its occupation as every module's).
    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        return {"OccupiedBy": occupied_by(), **readiness()}

    # Its base is the root of its line's coordinates: its shuttles' movers are relative to it.
    @classmethod
    def coordinates(cls) -> Dict[str, RelativeCoordinate]:
        return {"TableBase": RelativeCoordinate(
            id_short="TableBase", supplemental_semantic_ids=[f"{LAB}TableBase"],
            description="The table's base, the corner its shuttles' positions are measured from: the root of the "
                        "line's coordinates.")}
