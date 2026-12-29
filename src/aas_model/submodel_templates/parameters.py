"""
Parameters submodel — Pydantic model for asset parameter definitions.

The Parameters submodel defines hierarchical key-value parameters with
semantic identifiers. Parameters are similar to Variables but represent
static or configurable values (e.g., physical location, calibration data)
rather than live telemetry.

This is a custom (non-IDTA) submodel. It follows the same structural
pattern as generated aas_pydantic templates.

Structure::

    Parameters
    └── parameter[]            (ParamProp — a plain Property, OR
                                ParameterItem — a group of them)

A parameter is a **plain Property** by default: a leaf parameter is addressed
directly as ``Parameters/<name>``. Nest it in a ``ParameterItem`` only when
the parameter genuinely groups several children (e.g. ``Location`` with its
x/y/yaw coordinates), in which case the group is an SMC addressed as
``Parameters/<name>``.

Both forms live in the same ``parameter`` map, so a submodel can mix them::

    Parameters
    ├── Parameter              (Property)
    └── Location               (SMC)
        └── x                  (SMC)
            └── parameter      (Property)
"""

from __future__ import annotations

from typing import ClassVar, Dict, List, Optional, TypeAlias, Union

from pydantic import model_validator
from aas_pydantic import (
    Submodel, SubmodelElementCollection, SubmodelElementList,
    Property, ReferenceElement, ModelReference, Key, Qualifier
)

from aas_model.constants import AID_SUBMODEL_ID, BASE_URL, LAB

SM_PARAMETERS = f"{BASE_URL}/submodels/Parameters/1/0"

PARAM_ITEM = f"{BASE_URL}/parameters/ParameterItem/1/0"
PARAM_SEMANTIC_ID = f"{BASE_URL}/aparameters/ParameterSemanticId/1/0"
PARAM_INTERFACE_REF = f"{BASE_URL}/aparameters/InterfaceReference/1/0"


"""Generic Template Definition"""

class ParamReference(ReferenceElement):
    semantic_id: str = PARAM_INTERFACE_REF
    description: str = "Reference to the AID interface that provides a live connection to this parameter."
    value: ModelReference = ModelReference(key=(Key(type_="Submodel", value=AID_SUBMODEL_ID),
                                                Key(type_="SubmodelElementCollection", value="InterfaceMQTT"),
                                                Key(type_="SubmodelElementCollection", value="InteractionMetadata"),
                                                Key(type_="SubmodelElementCollection", value="properties"),
                                                ))

class ParamProp(Property):
    semantic_id: str = PARAM_SEMANTIC_ID
    description: str = "A description of this Parameter"
    value_type: str = "xs:float"
    value: str = "0.0"


class ParameterItem(SubmodelElementCollection):
    """
    A parameter GROUP — use when several children belong together (e.g. a
    position with x/y/yaw).

    A single (leaf) parameter needs no wrapper: declare it as a plain
    ``ParamProp`` in the ``Parameters.parameter`` map and address it as
    ``Parameters/<name>``. ``semantic_id`` is used (SMC-level) for ontology
    alignment on the group.
    """
    model_config = {"validate_default": True}
    semantic_id: str = PARAM_ITEM
    description: str = "A group of parameter values that belong together."

    parameter: Optional[ParamProp] = None
    interface_reference: Optional[ParamReference] = None

    # Keys are child id_shorts → a plain ParamProp child, or a nested
    # ParameterItem when the child itself groups further children.
    value: Dict[str, "ParameterEntry"] = {}

# A parameter entry is EITHER a plain Property (the normal case) OR a
# ParameterItem group. Both forms are accepted in the same map, so a submodel
# can mix flat parameters with logically grouped ones.
ParameterEntry = Union[ParamProp, ParameterItem]

class Parameters(Submodel):
    """
    Parameters submodel — hierarchical asset parameter definitions.

    Contains static/configurable parameters with semantic identifiers.
    Supports recursive nesting (e.g., Location → Position → {X, Y, Yaw}).
    """
    semantic_id: str = SM_PARAMETERS
    description: str = "Hierarchical asset parameter definitions with semantic identifiers."
    VERSION: ClassVar[str] = "1"
    REVISION: ClassVar[str] = "0"

    # Keys are parameter id_shorts → a plain ParamProp, or a ParameterItem
    # when the parameter groups several children.
    parameter: Dict[str, ParameterEntry] = {}


# ── The lab's parameters ──────────────────────────────────────────────────────

PARAM_POSITION = f"{BASE_URL}/parameters/Position/1/0"
PARAM_POSITION_COORDINATE = f"{BASE_URL}/parameters/Position/Coordinate/1/0"
PARAM_COORDINATE = f"{BASE_URL}/parameters/Coordinate/1/0"


class CoordinateProp(Property):
    """Typed Property for a single position coordinate (value_type=xs:float).

    Instantiate with the axis and value: ``CoordinateProp("x", 480.0)``.
    (The ``id_short`` is only a model-side convenience — the converter stamps
    the child's id_short from its field name, so no Literal constraint.)
    """
    semantic_id: str = PARAM_POSITION_COORDINATE
    description: str = "The value of one coordinate part of a position"
    value_type: str = "xs:float"
    value: float = 0.0

    #Convenience Constructor
    def __init__(self, axis: str = "x", value: float = 0.0, **data):
        data.setdefault("id_short", axis)
        data.setdefault("value", value)
        super().__init__(**data)


class CoordinateRef(ParamReference):
    """Reference to the AID interface for a single coordinate (x/y/yaw)."""
    description: str = "A Reference to the interface of the coordinate"

    #Convenience Constructor
    def __init__(self, axis: str = "x", **data):
        data.setdefault(
            "value",
            ModelReference(
                key=ParamReference.model_fields["value"].default.key
                + (Key(type_="SubmodelElementCollection", value=axis),)
            ),
        )
        super().__init__(**data)


class Coordinate(ParameterItem):
    """A position coordinate with an optional live AID interface reference.

    A leaf ParameterItem — ``parameter`` and ``interface_reference`` are direct
    children (no extra wrapper).  Carries its own semantic id (distinct from
    the generic ``ParameterItem``) so back-conversion resolves the concrete
    type. Static/home coordinates do not advertise a nonexistent interface.
    Instantiate with the axis and value: ``Coordinate("x", 480.0)``.
    """
    semantic_id: str = PARAM_COORDINATE
    parameter: CoordinateProp = CoordinateProp()
    interface_reference: Optional[CoordinateRef] = None

    #Convenience Constructor
    def __init__(self, axis: str = "x", val: float = 0.0, **data):
        data.setdefault("id_short", axis)
        data.setdefault("parameter", CoordinateProp(axis, val))
        super().__init__(**data)

    @model_validator(mode="before")
    @classmethod
    def _axis_from_container_key(cls, data):
        """Stamp the inner parameter's id_short from the container key.

        The container key (x/y/yaw) is stamped as ``id_short`` before
        validation, so a config like ``{"y": {"parameter": {"value":
        "0.0"}}}`` gets ``parameter.id_short="y"`` without repeating the
        axis inside each coordinate. Any explicitly authored interface
        reference is preserved in exported model JSON.
        """
        if not isinstance(data, dict):
            return data
        axis = data.get("id_short")
        if axis not in ("x", "y", "yaw"):
            return data
        out = dict(data)
        param = out.get("parameter")
        if isinstance(param, dict) and "id_short" not in param:
            out["parameter"] = {**param, "id_short": axis}
        return out


class Position(ParameterItem):
    """2D position and orientation.

    Children are DIRECT named fields with x, y, yaw defaults (no ``value``
    wrapper).
    """
    semantic_id: str = PARAM_POSITION
    id_short: str = "Location"
    description: str = "2D position with X, Y coordinates and Yaw orientation."

    x: Coordinate = Coordinate("x", 480.0)
    y: Coordinate = Coordinate("y", 120.0)
    yaw: Coordinate = Coordinate("yaw", 0.0)

class ResourceParameters(Parameters):
    """
        The parameter SM for a generic Resource
    """
    id_short: str = "Parameters"
    parameter: Dict[str, ParameterEntry] = {
        "Location": Position()
    }


# ── How much of the table a carrier covers ───────────────────────────────────

FOOTPRINT = f"{BASE_URL}/parameters/Footprint"


class FootprintX(Property):
    id_short: str = "X"
    semantic_id: str = f"{FOOTPRINT}/X/1/0"
    description: str = "Along its own X, in mm."
    value_type: str = "xs:double"


class FootprintY(Property):
    id_short: str = "Y"
    semantic_id: str = f"{FOOTPRINT}/Y/1/0"
    description: str = "Along its own Y, in mm."
    value_type: str = "xs:double"


class Footprint(ParameterItem):
    """How much room a carrier takes, seen from above: whether one that stands somewhere is in another's way follows from it."""
    id_short: str = "Footprint"
    semantic_id: str = f"{FOOTPRINT}/1/0"
    description: str = "The rectangle the carrier covers around its own centre, which need not be where it holds a unit."
    X: FootprintX = FootprintX()
    Y: FootprintY = FootprintY()

    @classmethod
    def of(cls, x: float, y: float) -> "Footprint":
        return cls(X=FootprintX(value=str(float(x))), Y=FootprintY(value=str(float(y))))


# ── What a module is loaded with ─────────────────────────────────────────────

MATERIAL_LOAD = f"{BASE_URL}/parameters/MaterialLoad"


class LoadedMaterial(Property):
    id_short: str = "Material"
    semantic_id: str = f"{MATERIAL_LOAD}/Material/1/0"
    supplemental_semantic_ids: List[str] = [f"{LAB}Material"]
    description: str = "The part it is loaded with: its asset, as a product's bill of material names it. Empty: nothing."
    value_type: str = "xs:anyURI"


class LoadedLot(Property):
    id_short: str = "Lot"
    semantic_id: str = f"{MATERIAL_LOAD}/Lot/1/0"
    supplemental_semantic_ids: List[str] = [f"{LAB}MaterialLot"]
    description: str = "The lot it is loaded with: the lot's AAS. Empty: nothing."
    value_type: str = "xs:anyURI"


class LoadedAmount(Property):
    id_short: str = "Amount"
    semantic_id: str = f"{MATERIAL_LOAD}/Amount/1/0"
    description: str = "How much was loaded, in its Unit. What is left is state (Variables/Knowledge/MaterialAmount)."
    value_type: str = "xs:double"


class LoadedUnit(Property):
    id_short: str = "Unit"
    semantic_id: str = f"{MATERIAL_LOAD}/Unit/1/0"
    description: str = "The unit of the amount, as the bill of material's QuantityUnit: piece, mL."


class LoadCapacity(Property):
    id_short: str = "Capacity"
    semantic_id: str = f"{MATERIAL_LOAD}/Capacity/1/0"
    description: str = "The most the module takes at once, in the same Unit. Left out where nobody has measured it."
    value_type: str = "xs:double"


class LoadedAt(Property):
    id_short: str = "LoadedAt"
    semantic_id: str = f"{MATERIAL_LOAD}/LoadedAt/1/0"
    description: str = "When it was loaded."
    value_type: str = "xs:dateTime"


class LoadedBy(Property):
    id_short: str = "LoadedBy"
    semantic_id: str = f"{MATERIAL_LOAD}/LoadedBy/1/0"
    description: str = "Who loaded it."


LoadedAt_t: TypeAlias = LoadedAt  # a field may share the class's id_short
LoadedBy_t: TypeAlias = LoadedBy


class MaterialLoad(ParameterItem):
    """What a module was last loaded with: a part, the lot of it, how much. It changes only when somebody loads the
    module, so the AAS holds it, and a mapping puts the part and the lot into the state store; how much is left changes
    with every unit made, so that is state (Variables/Knowledge/MaterialAmount) and never written here."""
    id_short: str = "MaterialLoad"
    semantic_id: str = f"{MATERIAL_LOAD}/1/0"
    description: str = ("What the module was last loaded with. How much of it is left is state: "
                        "Variables/Knowledge/MaterialAmount.")
    Material: LoadedMaterial = LoadedMaterial()
    Lot: LoadedLot = LoadedLot()
    Amount: LoadedAmount = LoadedAmount()
    Unit: LoadedUnit = LoadedUnit()
    Capacity: Optional[LoadCapacity] = None
    LoadedAt: LoadedAt_t = LoadedAt()
    LoadedBy: LoadedBy_t = LoadedBy()

    @classmethod
    def of(cls, material: str, lot: str, amount: float, unit: str) -> "MaterialLoad":
        """A load of ``amount`` (in ``unit``) of the part ``material`` (its asset) from the lot ``lot`` (its AAS)."""
        return cls(Material=LoadedMaterial(value=material), Lot=LoadedLot(value=lot),
                   Amount=LoadedAmount(value=str(float(amount))), Unit=LoadedUnit(value=unit))


# ── What a module puts into a nest ───────────────────────────────────────────

NEST_PLACES = f"{BASE_URL}/parameters/NestPlaces"


class NestCapacity(Property):
    id_short: str = "Capacity"
    semantic_id: str = f"{NEST_PLACES}/Capacity/1/0"
    description: str = "How many containers the nest has places for."
    value_type: str = "xs:double"


class NestPlaces(ParameterItem):
    """The nest a module puts containers into: how many it has places for. How many are taken changes with every one, so
    that is state (Variables/Knowledge/PlacesTaken) and never written here."""
    id_short: str = "NestPlaces"
    semantic_id: str = f"{NEST_PLACES}/1/0"
    description: str = "The places of the nest the module puts containers into. How many are taken is state: Variables/Knowledge/PlacesTaken."
    Capacity: NestCapacity = NestCapacity()


# ── Where a module is ────────────────────────────────────────────────────────

INSTALLATION = f"{BASE_URL}/parameters/Installation"


class InstalledPlace(Property):
    id_short: str = "Place"
    semantic_id: str = f"{INSTALLATION}/Place/1/0"
    supplemental_semantic_ids: List[str] = [f"{LAB}InstalledAt"]
    description: str = ("Where the module is: a place of its line, or where it is kept meanwhile (the element of the line's "
                        "AAS, as the state store names it: <submodel id>#<idShortPath>).")
    value_type: str = "xs:anyURI"


class PlacedAt(Property):
    id_short: str = "PlacedAt"
    semantic_id: str = f"{INSTALLATION}/PlacedAt/1/0"
    description: str = "When it was put there."
    value_type: str = "xs:dateTime"


class PlacedBy(Property):
    id_short: str = "PlacedBy"
    semantic_id: str = f"{INSTALLATION}/PlacedBy/1/0"
    description: str = "Who put it there, or what found it there (its switch port)."


PlacedAt_t: TypeAlias = PlacedAt
PlacedBy_t: TypeAlias = PlacedBy


class Installation(ParameterItem):
    """Where a module that can be moved is: at a place of its line, or in storage. It changes only when somebody moves the
    module, so the AAS holds it, and a mapping puts it into the state store (Variables/Knowledge/InstalledAt). Its pose
    there is its ModuleBase, set with it. A module that is bolted down has none."""
    id_short: str = "Installation"
    semantic_id: str = f"{INSTALLATION}/1/0"
    description: str = "Where the module is: at a place of its line or in storage."
    Place: InstalledPlace = InstalledPlace()
    PlacedAt: PlacedAt_t = PlacedAt()
    PlacedBy: PlacedBy_t = PlacedBy()


class ExpiryDate(ParamProp):
    """The last day a lot may be used."""
    id_short: str = "ExpiryDate"
    semantic_id: str = f"{BASE_URL}/parameters/ExpiryDate/1/0"
    description: str = "The last day it may be used."
    value_type: str = "xs:date"
    value: str = ""


# ── How big a container is ───────────────────────────────────────────────────

DIMENSIONS = f"{BASE_URL}/parameters/Dimensions"


class Dimensions(ParameterItem):
    """How big a part is, each length a number in mm. A length that a product's state or requirements name too
    (``lab:RimHeight``, ``lab:GraspDiameter``) has that meaning beside its own."""
    id_short: str = "Dimensions"
    semantic_id: str = f"{DIMENSIONS}/1/0"
    description: str = "How big the part is, in mm; heights from the face it stands on."

    @classmethod
    def of(cls, lengths: Dict[str, tuple[float, str, Optional[str]]]) -> "Dimensions":
        """From each length's name: its value in mm, what it is, and what it means in the lab vocabulary (None: nothing there)."""
        return cls(value={name: ParamProp(
            id_short=name, semantic_id=f"{DIMENSIONS}/{name}/1/0", description=text, value=str(float(length)), value_type="xs:double",
            supplemental_semantic_ids=[f"{LAB}{meaning}"] if meaning else [],
            qualifiers=[Qualifier(type_="Unit", value="mm", kind="ConceptQualifier")])
            for name, (length, text, meaning) in lengths.items()})


# ── A line's routing on its planar table ──────────────────────────────────────

PLANAR_ROUTING = f"{LAB}PlanarRouting"
_IN_MM = " Each point is an X and a Y in mm in the planar table's coordinates."


class RoutingX(Property):
    id_short: str = "X"
    semantic_id: str = ""
    value_type: str = "xs:double"


class RoutingY(Property):
    id_short: str = "Y"
    semantic_id: str = ""
    value_type: str = "xs:double"


class RoutingPoint(SubmodelElementCollection):
    """A point on the planar table (mm), an item of a list."""
    semantic_id: str = f"{PLANAR_ROUTING}/Point"
    X: RoutingX
    Y: RoutingY

    @classmethod
    def at(cls, x: float, y: float) -> "RoutingPoint":
        return cls(X=RoutingX(value=f"{x:g}"), Y=RoutingY(value=f"{y:g}"))


class _RoutingPoints(SubmodelElementList):
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = f"{PLANAR_ROUTING}/Point"
    order_relevant: bool = True
    semantic_id: str = ""
    item_type: ClassVar = RoutingPoint
    value: List[RoutingPoint] = []


class LanePoints(_RoutingPoints):
    id_short: str = "Points"
    description: str = ("Slot centres the lane goes through, each stretch along a row or a column; a one-way lane is "
                        "driven from the first to the last." + _IN_MM)


class RoutingTurnSpots(_RoutingPoints):
    id_short: str = "TurnSpots"
    description: str = "Where the shuttles turn: a flyway's centre, or where four flyways meet." + _IN_MM


class RoutingIdleArea(_RoutingPoints):
    id_short: str = "IdleArea"
    description: str = "The loading queue in order, its first point the loading position." + _IN_MM


class LaneName(Property):
    id_short: str = "Name"
    semantic_id: str = ""
    value_type: str = "xs:string"


class LaneOneWay(Property):
    id_short: str = "OneWay"
    semantic_id: str = ""
    value_type: str = "xs:boolean"


class Lane(SubmodelElementCollection):
    semantic_id: str = f"{PLANAR_ROUTING}/Lane"
    Name: LaneName
    OneWay: LaneOneWay
    Points: LanePoints


class RoutingLanes(SubmodelElementList):
    id_short: str = "Lanes"
    semantic_id: str = ""
    description: str = "The lanes the shuttles travel on; none: anywhere on the table."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = f"{PLANAR_ROUTING}/Lane"
    order_relevant: bool = True
    item_type: ClassVar = Lane
    value: List[Lane] = []


class PlanarRouting(ParameterItem):
    """How a line's shuttles travel on its planar table (D71): the form the web UI's Configurator draws and the planar
    controller reads (its LINE_LAYOUT). With lanes they keep to them; without, they travel anywhere. The shuttles nobody
    holds wait in the idle area."""
    id_short: str = "PlanarRouting"
    semantic_id: str = PLANAR_ROUTING
    description: str = ("The planar table's routing: lanes and turn spots (line mode), and the idle area where free "
                        "shuttles wait. Without lanes the shuttles travel anywhere. The planar controller reads its "
                        "value (LINE_LAYOUT).")
    Lanes: RoutingLanes = RoutingLanes()
    TurnSpots: RoutingTurnSpots = RoutingTurnSpots()
    IdleArea: RoutingIdleArea = RoutingIdleArea()
