"""The filling module of the example line and its components, with what each capability needs and changes.

The module (``cell/modules/filling.yaml`` in iec61499-mgmt-py) fills a liquid into the container under its
needle and weighs it. It is built from three components, each an AAS of its own: a linear axis that moves the
needle (MoveAxis, Home), a pump (Dispense) and a scale (Tare, Weigh). Its composite skill Dispensing runs them:
needle down to the fill position, dispense the volume, needle up, weigh.

Who says what:

- **Each component** offers its capability in its own Capability Description (``AuxiliaryCapabilities``),
  realized by its primitive, with what holds wherever it is built in: the axis ends where it was
  sent, at its speed; the pump adds the volume it was given to the unit, at the flow rate; the scale makes the
  unit's weight known.
- **The module** states, per component capability, what holds in this station (its own
  ``AuxiliaryCapabilities``): each generalized by the component's (``CapabilityGeneralizedBy``, into the
  component's AAS), with the station's values (fill position, insert depth, clearance) and the
  conditions they set: where the needle has to be, how deep it is in the liquid while dosing,
  and that nothing moves it while the scale weighs. These relate the components to one another and to the
  container under the needle, which stands on the shuttle's mount, which is why they are the module's. Since draft
  10 the needle is measured against the subjects' elements, read through their types (D39): the container's inner
  bottom and rim (LiquidProduct), the face it stands on (the Shuttle type's Mount, its absolute Z), and the module's
  own LinearAxisOrigin. Each is a specialization of the component's: carried
  out by the same primitive, it inherits the component's properties, conditions and effects, narrows their values
  and adds conditions, never widens or contradicts them (``tests/test_example_line.py`` checks this).
- **Module control**: the module starts serving the unit on a shuttle (Occupying, realized by Occupy) and stops
  (Releasing, by Release). Custody (HeldBy) stays at the shuttle: the container stands on its mount under the needle
  (D39). Where the shuttle waits is the planar controller's (it queues them); Filling needs it at the Fill point, so a
  shuttle's move there, Occupying and Filling chain: each one's preconditions are what the one before made true.
- **What the module offers**, Filling, realized by Dispensing and composed of the module's three capabilities,
  with conditions and effects **derived** from theirs and the composite's steps: the net effect, and as
  preconditions what no step provides. modplan's compose is to write it; here it is written out by hand.

Who takes part, what must hold of them and what changes sit in each capability's CapabilityRelations
(Subjects, ConditionSet, EffectSet). The subjects are the axis (its AAS) and the container, the unit in the
module, known only at run time: what it holds and how it is shaped is declared by its product
(``aas_model.product_instances.vial_2ml``, Variables/Knowledge). Where the needle is, is observed: the linear axis
declares its position, and the module's Variables record it.

IDTA 02020 relations between capabilities (ComposedOf, GeneralizedBy) relate elements of Capability Description
submodels (§1.8.1); nothing in it keeps them to one submodel, so the module's capabilities name the components'
across their AASs.

Values follow the module spec, where the fill position and the axis origin are placeholders until the station is
measured.
"""

from aas_pydantic import Capability, Key, ModelReference, Property
from aas_pydantic.submodel_templates.capability_description import (
    CapabilityComposedOf, CapabilityGeneralizedBy, ComposedOfContainer, ComposedOfSet, GeneralizedBySet,
    PropertyProperty, PropertyRange, PropertySubmodelList,
)
from aas_pydantic.submodel_templates.time_series import Name

from aas_model.constants import BASE_URL, COMPONENT_TYPE, LAB, MODULE_TYPE
from aas_model.resource_template.modules import (
    Component, LocatedEntryNode, LocatedNode, LocatedStructures, Module, ModuleSkill, ModuleSkills, lab_nameplate,
)
from aas_model.submodel_templates.arso import skills as s
from aas_model.submodel_templates.capability_description import (
    AUXILIARY_CAPABILITIES, MODULE_CONTROL_CAPABILITIES, OFFERED_CAPABILITIES,
    ModuleCapabilityContainer, ModuleCapabilityDescription, ModuleCapabilityRelations, ModuleCapabilitySet,
    RealizedBySkill, StatedProperty, StatedPropertySet,
)
from aas_model.submodel_templates.control_component_instance import AcceptsReference, ParameterVariable
from aas_model.submodel_templates.skills import SkillConditions, SkillTimeout, skill_subject
from aas_model.submodel_templates.execution import (
    CarrierSubject, condition, ConditionSet, DuringTerms, effect, EffectSet, EndTerms, ExecutionDuration,
    ExecutionSubject, FormulaOperand, formula_fields, InvariantTerms, OneOfEffects, Outcome, PostTerms, PreTerms,
    RequirementSubject, SelfSubject, SubjectElement, Subjects, TermValue, THIS_AAS, Call, OutcomeCondition,
    UnitSubject, formula_term, individual, type_element,
)
from aas_model.submodel_templates import Aimc, AimcMappingConfiguration, AimcMappingConfigurations
from aas_pydantic.submodel_templates.asset_interfaces_mapping_configuration import SinksItem, SourcesItem
from aas_model.submodel_templates.knowledge import Knowledge, StateVariable
from aas_model.submodel_templates.time_series import (
    DmpLinkedSegment, InfluxDb2Target, RecordField, TimeSeriesCollection, TimeSeriesMetadata, TimeSeriesRecord,
    TimeSeriesSegments,
)
from aas_model.submodel_templates.coordinates import (
    CoordinateRelativeTo, Coordinates, CoordinateX, CoordinateY, CoordinateYaw, CoordinateZ, RelativeCoordinate,
)
from aas_model.submodel_templates.variables import MeasurementsGroup, Variables

SKILL = f"{BASE_URL}/skill"                 # a skill's commands and kinds (iec61499-mgmt-py, commands.ttl)
SKILL_TYPE = f"{BASE_URL}/skills"           # what a skill does (skills.ttl)
SMC = "SubmodelElementCollection"
AUXILIARY = AUXILIARY_CAPABILITIES          # the CapabilitySet of the capabilities no product asks for directly

MODULE = f"{BASE_URL}/aas/FillingModuleAAS"
LINEAR_AXIS = f"{BASE_URL}/aas/FillingLinearAxisAAS"
PUMP = f"{BASE_URL}/aas/FillingPumpAAS"
SCALE = f"{BASE_URL}/aas/FillingScaleAAS"

# ── What the references below name ───────────────────────────────────────────────────────────────────────────

MODULE_SKILLS = Key(type_="Submodel", value=f"{MODULE}/submodels/Skills")
MODULE_CAPABILITIES = Key(type_="Submodel", value=f"{MODULE}/submodels/CapabilityDescription")
MODULE_VARIABLES = Key(type_="Submodel", value=f"{MODULE}/submodels/Variables")
CAPABILITY = Key(type_="Capability", value="Capability")
PROPERTY_SET = Key(type_=SMC, value="PropertySet")
SUBJECTS = (Key(type_=SMC, value="CapabilityRelations"), Key(type_="SubmodelElementList", value="Subjects"))

# The components' primitives and the inputs of their Start.
MOVE_AXIS = (Key(type_="Submodel", value=f"{LINEAR_AXIS}/submodels/Skills"), Key(type_=SMC, value="MoveAxis"))
DISPENSE = (Key(type_="Submodel", value=f"{PUMP}/submodels/Skills"), Key(type_=SMC, value="Dispense"))
WEIGH = (Key(type_="Submodel", value=f"{SCALE}/submodels/Skills"), Key(type_=SMC, value="Weigh"))
HOME = (Key(type_="Submodel", value=f"{LINEAR_AXIS}/submodels/Skills"), Key(type_=SMC, value="Home"))
MOVE_AXIS_START = (*MOVE_AXIS, Key(type_=SMC, value="Start"), Key(type_="Operation", value="Start"))
AXIS_SKILLS = f"{LINEAR_AXIS}/submodels/Skills"
DISPENSE_START = (*DISPENSE, Key(type_=SMC, value="Start"), Key(type_="Operation", value="Start"))

# The components' own capabilities, in their AASs.
AXIS_POSITIONING = (Key(type_="Submodel", value=f"{LINEAR_AXIS}/submodels/CapabilityDescription"),
                    Key(type_=SMC, value=AUXILIARY), Key(type_=SMC, value="Positioning"))
PUMP_DOSING = (Key(type_="Submodel", value=f"{PUMP}/submodels/CapabilityDescription"),
               Key(type_=SMC, value=AUXILIARY), Key(type_=SMC, value="Dosing"))
SCALE_WEIGHING = (Key(type_="Submodel", value=f"{SCALE}/submodels/CapabilityDescription"),
                  Key(type_=SMC, value=AUXILIARY), Key(type_=SMC, value="Weighing"))

# The module's control skills (take a unit off a shuttle, put it back), and their capabilities.
OCCUPY = (MODULE_SKILLS, Key(type_=SMC, value="Occupy"))
RELEASE = (MODULE_SKILLS, Key(type_=SMC, value="Release"))
MODULE_CONTROL = MODULE_CONTROL_CAPABILITIES
OCCUPYING = (MODULE_CAPABILITIES, Key(type_=SMC, value=MODULE_CONTROL), Key(type_=SMC, value="Occupying"))
RELEASING = (MODULE_CAPABILITIES, Key(type_=SMC, value=MODULE_CONTROL), Key(type_=SMC, value="Releasing"))

# The composite, its Operation and its steps.
DISPENSING = (MODULE_SKILLS, Key(type_=SMC, value="Dispensing"))
DISPENSING_START = (*DISPENSING, Key(type_=SMC, value="Start"), Key(type_="Operation", value="Start"))
DISPENSING_STEPS = (*DISPENSING, Key(type_=SMC, value="Start"), Key(type_=SMC, value="Steps"))

# The module's capabilities: what holds of each component's in this station, and what the module offers.
POSITIONING = (MODULE_CAPABILITIES, Key(type_=SMC, value=AUXILIARY), Key(type_=SMC, value="Positioning"))
DOSING = (MODULE_CAPABILITIES, Key(type_=SMC, value=AUXILIARY), Key(type_=SMC, value="Dosing"))
WEIGHING = (MODULE_CAPABILITIES, Key(type_=SMC, value=AUXILIARY), Key(type_=SMC, value="Weighing"))
FILLING = (MODULE_CAPABILITIES, Key(type_=SMC, value=OFFERED_CAPABILITIES), Key(type_=SMC, value="Filling"))
TOPPING_UP = (MODULE_CAPABILITIES, Key(type_=SMC, value=OFFERED_CAPABILITIES), Key(type_=SMC, value="ToppingUp"))

# The errors the module's answer can carry (its ErrorID): each is an outcome a FOND plan branches on, beside success
# (D23). Codes as the module's program reports them in Dispensing's ErrorID (Filling's Call, D40).
ERRORS = (
    ("NoContainer", "1", "No container in the nest"),
    ("AxisFault", "2", "The needle axis did not reach its position"),
    ("PumpFault", "3", "The pump did not deliver the volume"),
    ("ScaleUnstable", "4", "The scale did not settle"),
)

# The axis as a part of the module, and the record of where it is.
# The module's state, and the Lua that composes its fill point into the line's frame (the base's pose, then the
# point relative to it; yaw in degrees).
MODULE_KNOWLEDGE = (MODULE_VARIABLES, Key(type_=SMC, value="Knowledge"))
FILL_POINT_TRANSFORMATION = """function aimc_main(sources)
  local base, point = sources.ModuleBase, sources.Fill
  local yaw = math.rad(tonumber(base.Yaw) or 0)
  local x, y = tonumber(point.X) or 0, tonumber(point.Y) or 0
  return {
    FillX = (tonumber(base.X) or 0) + x * math.cos(yaw) - y * math.sin(yaw),
    FillY = (tonumber(base.Y) or 0) + x * math.sin(yaw) + y * math.cos(yaw),
  }
end
"""

# The module's coordinates: its base, and the point a shuttle is sent to for filling (a processing point).
COORDINATES = (MODULE_VARIABLES, Key(type_=SMC, value="Measurements"), Key(type_=SMC, value="Coordinates"))
MODULE_BASE = (*COORDINATES, Key(type_=SMC, value="ModuleBase"))
FILL_POINT = (*COORDINATES, Key(type_=SMC, value="Fill"))
# Where the needle's axis is fixed, at its zero (the limit switch): the needle's tip is Position mm below it.
AXIS_ORIGIN = (*COORDINATES, Key(type_=SMC, value="LinearAxisOrigin"))
AXIS_KNOWLEDGE = (Key(type_="Submodel", value=f"{LINEAR_AXIS}/submodels/Variables"), Key(type_=SMC, value="Knowledge"))
AXIS_POSITION_FIELD = (MODULE_VARIABLES, Key(type_=SMC, value="Measurements"), Key(type_=SMC, value="LinearAxis"),
                       Key(type_=SMC, value="Metadata"), Key(type_=SMC, value="Record"),
                       Key(type_="Property", value="Position"))

def _property(capability: tuple, name: str, kind: str = "Property") -> ModelReference:
    """The value of a capability's property ``name`` (its PropertyContainer of that name); ``kind`` is the value's
    element type (a Range where the property is a range)."""
    return ModelReference(key=(*capability, PROPERTY_SET, Key(type_=SMC, value=name), Key(type_=kind, value="Value")))


def start(name: str) -> ModelReference:
    """A variable of Dispensing's Start Operation."""
    return ModelReference(key=(*DISPENSING_START, Key(type_="Property", value=name)))


def _subject(capability: tuple, index: int) -> ModelReference:
    """A capability's subject, by its place in Subjects."""
    return ModelReference(key=(*capability, *SUBJECTS, Key(type_="ReferenceElement", value=str(index))))


def _this_axis() -> Subjects:
    """The Subjects of an axis skill's Conditions: the axis itself."""
    return Subjects(value=[SelfSubject(description="The resource whose skill it is.", display_name={"en": "This axis"})])


def _move_target(text: str) -> FormulaOperand:
    """A formula over MoveAxis's target position (its Start's input Position), in mm."""
    return FormulaOperand.of(text, Position=ModelReference(key=(*MOVE_AXIS_START, Key(type_="Property", value="Position")))).typed(
        unit="mm")


def _seconds(kind, value: float):
    """A primitive's Duration or Timeout of a number of seconds (ARSO 0.15)."""
    return kind(Value=TermValue(value=repr(float(value)), value_type="xs:double"))


def _station_value(value: str, meaning: str) -> StatedProperty:
    return StatedProperty(PropertyProperty={"Value": PropertyProperty(
        value=value, value_type="xs:double", supplemental_semantic_ids=[meaning])})


# ── The components: their primitives, their own capabilities, and the axis's own state ───────────────────────

def filling_linear_axis() -> Component:
    """The needle lift: a stepper motor with a limit switch at the top. Its position is observed: the module
    records it (``Variables/Measurements/LinearAxis``)."""
    return Component(
        id_short="FillingLinearAxisAAS", id=LINEAR_AXIS, asset_type=f"{COMPONENT_TYPE}/LinearAxis",
        skills=ModuleSkills(Skill={
            "Home": ModuleSkill(
                supplemental_semantic_ids=[f"{SKILL}/Primitive"],
                SemanticId=s.SemanticId(value=f"{SKILL_TYPE}/Home"),
                Start=s.Start(semantic_id=f"{SKILL}/Start", SkillOperation={"Start": s.SkillOperation(
                    id_short="Start", semantic_id=f"{SKILL}/Start")}),
                # It has succeeded when the limit switch is pressed (ARSO 0.16: Conditions as terms over the axis's state).
                Conditions=SkillConditions(Subjects=_this_axis(), Post=PostTerms(term={"Term_00": condition(
                    f"{LAB}AtHome", skill_subject(AXIS_SKILLS, "Home"), "eq", TermValue(value="true", value_type="xs:boolean"),
                    description="At the limit switch")})),
                Timeout=_seconds(SkillTimeout, 60.0),
            ),
            "MoveAxis": ModuleSkill(
                supplemental_semantic_ids=[f"{SKILL}/Primitive"],
                SemanticId=s.SemanticId(value=f"{SKILL_TYPE}/MoveAxis"),
                Start=s.Start(semantic_id=f"{SKILL}/Start", SkillOperation={"Start": s.SkillOperation(
                    id_short="Start", semantic_id=f"{SKILL}/Start", input_variable=[
                        ParameterVariable(id_short="Position", value="0.0", value_type="xs:double",
                                          supplemental_semantic_ids=[f"{LAB}Position"],
                                          description="Where to move to, in mm down from the limit switch"),
                    ])}),
                # The device contract the module's program checks (D21), in the notation of the capability: the position is
                # known before it starts, and it has succeeded when the axis has stopped within 0.001 mm of where it was sent.
                Conditions=SkillConditions(
                    Subjects=_this_axis(),
                    Pre=PreTerms(term={"Term_00": condition(
                        f"{LAB}Referenced", skill_subject(AXIS_SKILLS, "MoveAxis"), "eq",
                        TermValue(value="true", value_type="xs:boolean"), description="Position known")}),
                    Post=PostTerms(term={
                        "Term_00": condition(f"{LAB}Moving", skill_subject(AXIS_SKILLS, "MoveAxis"), "eq",
                                             TermValue(value="false", value_type="xs:boolean"), description="Stopped"),
                        "Term_01": condition(f"{LAB}Position", skill_subject(AXIS_SKILLS, "MoveAxis"), "gt",
                                             _move_target("Position - 0.001"), description="Not short of the target"),
                        "Term_02": condition(f"{LAB}Position", skill_subject(AXIS_SKILLS, "MoveAxis"), "lt",
                                             _move_target("Position + 0.001"), description="Not past the target"),
                    }),
                ),
                Timeout=_seconds(SkillTimeout, 30.0),
            ),
        }),
        # What is known of the axis: where it is. Observed once the module's interface is mapped: the mapping that
        # writes the module's LinearAxis series (AXIS_POSITION_FIELD) sinks the position here too.
        variables=Variables(id_short="Variables", Knowledge=Knowledge(variable={
            "Position": StateVariable.own(f"{LAB}Position"),
            # What its skills' Conditions read beside it: the position is known, the axis is on its way, the switch is pressed.
            "Referenced": StateVariable.own(f"{LAB}Referenced"),
            "Moving": StateVariable.own(f"{LAB}Moving"),
            "AtHome": StateVariable.own(f"{LAB}AtHome"),
        })),
        # What the axis does wherever it is built in: it ends where it was sent, at its speed.
        capability_description=ModuleCapabilityDescription(id_short="CapabilityDescription", CapabilitySet={
            AUXILIARY: ModuleCapabilitySet(CapabilityContainer={"Positioning": ModuleCapabilityContainer(
                Capability=Capability(supplemental_semantic_ids=[f"{LAB}Positioning"]),
                PropertySet={"PropertySet": StatedPropertySet(PropertyContainer={
                    "Position": StatedProperty(PropertyRange={"Value": PropertyRange(
                        min="0.0", max="60.0", value_type="xs:double", supplemental_semantic_ids=[f"{LAB}Position"])}),
                    "Speed": StatedProperty(PropertyProperty={"Value": PropertyProperty(
                        value="12.5", value_type="xs:double", supplemental_semantic_ids=[f"{LAB}Speed"])}),
                })},
                CapabilityRelations=ModuleCapabilityRelations(
                    CapabilityRealizedBy={"RealizedBy": RealizedBySkill(
                        first=ModelReference(key=(*AXIS_POSITIONING, CAPABILITY)),
                        second=ModelReference(key=MOVE_AXIS))},
                    Subjects=Subjects(value=[SelfSubject(display_name={"en": "This axis"})]),
                    EffectSet=EffectSet(End=EndTerms(term={"Term_00": effect(
                        f"{LAB}Position", _subject(AXIS_POSITIONING, 0), "assign",
                        ModelReference(key=(*MOVE_AXIS_START, Key(type_="Property", value="Position"))),
                        description="Axis ends at the target", rate=_property(AXIS_POSITIONING, "Speed"))})),
                ),
            )}),
        }),
    )


def filling_pump() -> Component:
    """The filling pump. None is wired yet: dispensing is a time at the flow rate (After)."""
    return Component(
        id_short="FillingPumpAAS", id=PUMP, asset_type=f"{COMPONENT_TYPE}/FillingPump",
        skills=ModuleSkills(Skill={
            "Dispense": ModuleSkill(
                supplemental_semantic_ids=[f"{SKILL}/Primitive"],
                SemanticId=s.SemanticId(value=f"{SKILL_TYPE}/Dispense"),
                Start=s.Start(semantic_id=f"{SKILL}/Start", SkillOperation={"Start": s.SkillOperation(
                    id_short="Start", semantic_id=f"{SKILL}/Start", input_variable=[
                        ParameterVariable(id_short="Volume", value="1.0", value_type="xs:double",
                                          supplemental_semantic_ids=[f"{LAB}FillVolume"],
                                          description="Volume to dispense, mL"),
                        ParameterVariable(id_short="FlowRate", value="1.0", value_type="xs:double",
                                          supplemental_semantic_ids=[f"{LAB}FlowRate"],
                                          description="How fast the pump doses, mL/s"),
                    ])}),
                # It runs as long as the volume takes at the flow rate (ARSO 0.15: a Duration over its Start's inputs).
                Duration=ExecutionDuration(**formula_fields(FormulaOperand.of(
                    "Volume / FlowRate",
                    Volume=ModelReference(key=(*DISPENSE_START, Key(type_="Property", value="Volume"))),
                    FlowRate=ModelReference(key=(*DISPENSE_START, Key(type_="Property", value="FlowRate"))),
                ).typed(unit="s", name="Dosing time"))),
            ),
        }),
        # What the pump does wherever it is built in: it adds the volume it was given to the unit it doses into,
        # at the flow rate. Which unit that is, is the module's to say (the composite's Unit).
        capability_description=ModuleCapabilityDescription(id_short="CapabilityDescription", CapabilitySet={
            AUXILIARY: ModuleCapabilitySet(CapabilityContainer={"Dosing": ModuleCapabilityContainer(
                Capability=Capability(supplemental_semantic_ids=[f"{LAB}Dosing"]),
                PropertySet={"PropertySet": StatedPropertySet(PropertyContainer={
                    "Volume": StatedProperty(PropertyRange={"Value": PropertyRange(
                        min="0.5", max="10.0", value_type="xs:double",
                        supplemental_semantic_ids=[f"{LAB}FillVolume"])}),
                    "FlowRate": StatedProperty(PropertyRange={"Value": PropertyRange(
                        min="0.1", max="5.0", value_type="xs:double", supplemental_semantic_ids=[f"{LAB}FlowRate"])}),
                })},
                CapabilityRelations=ModuleCapabilityRelations(
                    CapabilityRealizedBy={"RealizedBy": RealizedBySkill(
                        first=ModelReference(key=(*PUMP_DOSING, CAPABILITY)), second=ModelReference(key=DISPENSE))},
                    Subjects=Subjects(value=[SelfSubject(display_name={"en": "This pump"}),
                                             UnitSubject.of_type("LiquidProduct", display_name={"en": "Unit dosed into"})]),
                    EffectSet=EffectSet(End=EndTerms(term={
                        "Term_00": effect(
                            f"{LAB}ContentVolume", _subject(PUMP_DOSING, 1), "increase",
                            ModelReference(key=(*DISPENSE_START, Key(type_="Property", value="Volume"))),
                            description="Unit holds the dosed volume",
                            rate=ModelReference(key=(*DISPENSE_START, Key(type_="Property", value="FlowRate")))),
                        "Term_01": effect(f"{LAB}Weighed", _subject(PUMP_DOSING, 1), "assign",
                                          TermValue(value="false", value_type="xs:boolean"),
                                          description="Unit no longer weighed"),
                    })),
                ),
            )}),
        }),
    )


def filling_scale() -> Component:
    """The scale under the nest (simulated: the hardware has none)."""
    return Component(
        id_short="FillingScaleAAS", id=SCALE, asset_type=f"{COMPONENT_TYPE}/Scale",
        skills=ModuleSkills(Skill={
            "Tare": ModuleSkill(
                supplemental_semantic_ids=[f"{SKILL}/Primitive"],
                SemanticId=s.SemanticId(value=f"{SKILL_TYPE}/Tare"),
                Start=s.Start(semantic_id=f"{SKILL}/Start", SkillOperation={"Start": s.SkillOperation(
                    id_short="Start", semantic_id=f"{SKILL}/Start")}),
                Duration=_seconds(ExecutionDuration, 2.0),
            ),
            "Weigh": ModuleSkill(
                supplemental_semantic_ids=[f"{SKILL}/Primitive"],
                SemanticId=s.SemanticId(value=f"{SKILL_TYPE}/Weigh"),
                Start=s.Start(semantic_id=f"{SKILL}/Start", SkillOperation={"Start": s.SkillOperation(
                    id_short="Start", semantic_id=f"{SKILL}/Start", output_variable=[
                        Property(id_short="Weight", value_type="xs:double",
                                 supplemental_semantic_ids=[f"{LAB}Weight"], description="What it weighed, g"),
                    ])}),
                Duration=_seconds(ExecutionDuration, 0.2),
            ),
        }),
        # What the scale does wherever it is built in: the weight of the unit on it becomes known.
        capability_description=ModuleCapabilityDescription(id_short="CapabilityDescription", CapabilitySet={
            AUXILIARY: ModuleCapabilitySet(CapabilityContainer={"Weighing": ModuleCapabilityContainer(
                Capability=Capability(supplemental_semantic_ids=[f"{LAB}Weighing"]),
                CapabilityRelations=ModuleCapabilityRelations(
                    CapabilityRealizedBy={"RealizedBy": RealizedBySkill(
                        first=ModelReference(key=(*SCALE_WEIGHING, CAPABILITY)), second=ModelReference(key=WEIGH))},
                    Subjects=Subjects(value=[SelfSubject(display_name={"en": "This scale"}),
                                             UnitSubject.of_type("LiquidProduct", display_name={"en": "Unit on the scale"})]),
                    EffectSet=EffectSet(End=EndTerms(term={
                        "Term_00": effect(f"{LAB}Weighed", _subject(SCALE_WEIGHING, 1), "assign",
                                          TermValue(value="true", value_type="xs:boolean"),
                                          description="Unit weighed"),
                        "Term_01": effect(f"{LAB}FillWeight", _subject(SCALE_WEIGHING, 1), "measured",
                                          description="Unit's weight known"),
                    })),
                    # The weighing itself: the skill's open-loop time (its Duration).
                    Duration=ExecutionDuration(Value=TermValue(value="0.2", value_type="xs:double")),
                ),
            )}),
        }),
    )


# ── The module ───────────────────────────────────────────────────────────────────────────────────────────────

def filling_module() -> Module:
    # ── Capability Description ──────────────────────────────────────────────────────────────────────────────
    # Per component capability, what holds of it in this station: generalized by the component's own (in its AAS,
    # with what the component does anywhere), it adds the station's values and the conditions they set. A
    # property of a subject in a formula is an Argument referencing the subject, its meaning the property's.
    axis = ExecutionSubject(display_name={"en": "Needle axis"},
                            value=ModelReference(key=(Key(type_="AssetAdministrationShell", value=LINEAR_AXIS),)))
    container = UnitSubject.of_type("LiquidProduct", display_name={"en": "Container under the needle"})
    shuttle = CarrierSubject(display_name={"en": "Shuttle holding it"})

    # Draft 10 (D39): what the needle is measured against is no copy in the PropertySet (the old NestPosition) but the
    # elements of the subjects: the vial's inner bottom and rim through its type (LiquidProduct), the face it stands on
    # through the type of the shuttle that holds it (its Mount, its absolute Z), and the axis's zero, the module's own
    # coordinate. Custody stays at the shuttle: the vial stands on it under the needle.
    def origin_z() -> SubjectElement:
        return SubjectElement(THIS_AAS, ModelReference(key=AXIS_ORIGIN), f"{LAB}AbsoluteZ")

    def mount_z(capability: tuple, carrier: int = 2) -> SubjectElement:
        return SubjectElement(_subject(capability, carrier), type_element(
            "Shuttle", "Variables", "Measurements", "Coordinates", "Mount"), f"{LAB}AbsoluteZ")

    def vial(capability: tuple, name: str) -> SubjectElement:
        return SubjectElement(_subject(capability, 1), type_element(
            "LiquidProduct", "Variables", "Knowledge", name), f"{LAB}{name}")

    def on_the_shuttle(capability: tuple) -> dict:
        return {
            "Term_01": condition(f"{LAB}HeldBy", _subject(capability, 1), "eq", _subject(capability, 2),
                                 description="Container on the shuttle"),
            "Term_02": condition(f"{LAB}Location", _subject(capability, 2), "eq", ModelReference(key=FILL_POINT),
                                 description="Shuttle under the needle"),
        }

    # Positioning: the needle's tip stays BottomClearance above the inner bottom of the container under it: its tip,
    # Position below the axis's zero, is no lower than the face the container stands on plus its inner bottom height.
    positioning = ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}Positioning"]),
        PropertySet={"PropertySet": StatedPropertySet(PropertyContainer={
            "BottomClearance": _station_value("1.0", f"{LAB}BottomClearance"),
        })},
        CapabilityRelations=ModuleCapabilityRelations(
            CapabilityRealizedBy={"RealizedBy": RealizedBySkill(first=ModelReference(key=(*POSITIONING, CAPABILITY)),
                                                                second=ModelReference(key=MOVE_AXIS))},
            GeneralizedBySet={"GeneralizedBySet": GeneralizedBySet(CapabilityGeneralizedBy={
                "GeneralizedBy": CapabilityGeneralizedBy(first=ModelReference(key=(*POSITIONING, CAPABILITY)),
                                                         second=ModelReference(key=(*AXIS_POSITIONING, CAPABILITY)))})},
            Subjects=Subjects(value=[axis, container, shuttle]),
            ConditionSet=ConditionSet(Invariant=InvariantTerms(term={
                "Term_00": condition(
                    f"{LAB}Position", _subject(POSITIONING, 0), "leq",
                    FormulaOperand.of(
                        "AxisOrigin - Mount - InnerBottomHeight - BottomClearance",
                        AxisOrigin=origin_z(), Mount=mount_z(POSITIONING),
                        InnerBottomHeight=vial(POSITIONING, "InnerBottomHeight"),
                        BottomClearance=_property(POSITIONING, "BottomClearance"),
                    ).typed(f"{LAB}Position", "mm", "Lowest needle position"),
                    description="Needle above the bottom"),
                **on_the_shuttle(POSITIONING),
            })),
        ),
    )

    # Dosing: the pump doses through the needle on the axis, so a dose starts with the needle at the fill position
    # or deeper, and the needle stays InsertDepth below the rim meanwhile. While it doses, how deep the needle's tip
    # is in the liquid (OutletImmersion) follows from where the axis is, the container's geometry and its content.
    dose_axis, dose_unit = _subject(DOSING, 0), _subject(DOSING, 1)
    dosing = ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}Dosing"]),
        PropertySet={"PropertySet": StatedPropertySet(PropertyContainer={
            "FillPosition": _station_value("40.0", f"{LAB}FillPosition"),
            "InsertDepth": _station_value("5.0", f"{LAB}InsertDepth"),
        })},
        CapabilityRelations=ModuleCapabilityRelations(
            CapabilityRealizedBy={"RealizedBy": RealizedBySkill(first=ModelReference(key=(*DOSING, CAPABILITY)),
                                                                second=ModelReference(key=DISPENSE))},
            GeneralizedBySet={"GeneralizedBySet": GeneralizedBySet(CapabilityGeneralizedBy={
                "GeneralizedBy": CapabilityGeneralizedBy(first=ModelReference(key=(*DOSING, CAPABILITY)),
                                                         second=ModelReference(key=(*PUMP_DOSING, CAPABILITY)))})},
            Subjects=Subjects(value=[axis, container, shuttle]),
            ConditionSet=ConditionSet(
                Pre=PreTerms(term={"Term_00": condition(f"{LAB}Position", dose_axis, "geq",
                                                        _property(DOSING, "FillPosition"),
                                                        description="Needle at fill depth")}),
                Invariant=InvariantTerms(term={
                    "Term_00": condition(
                        f"{LAB}Position", dose_axis, "geq", FormulaOperand.of(
                            "AxisOrigin - Mount - RimHeight + InsertDepth", AxisOrigin=origin_z(), Mount=mount_z(DOSING),
                            RimHeight=vial(DOSING, "RimHeight"), InsertDepth=_property(DOSING, "InsertDepth"),
                        ).typed(f"{LAB}Position", "mm", "Highest needle position in the container"),
                        description="Needle inside the rim"),
                    **on_the_shuttle(DOSING),
                }),
            ),
            EffectSet=EffectSet(During=DuringTerms(term={"Term_00": effect(
                f"{LAB}OutletImmersion", dose_unit, "assign",
                FormulaOperand(
                    "Position - AxisOrigin + Mount + InnerBottomHeight"
                    " + 1000 * ContentVolume / (pi * InnerDiameter * InnerDiameter / 4)",
                    {"Position": SubjectElement(dose_axis, ModelReference(key=(*AXIS_KNOWLEDGE, Key(
                        type_=SMC, value="Position"))), f"{LAB}Position"),
                     "AxisOrigin": origin_z(), "Mount": mount_z(DOSING),
                     **{name: vial(DOSING, name) for name in ("InnerBottomHeight", "ContentVolume", "InnerDiameter")}},
                ).typed(f"{LAB}OutletImmersion", "mm", "Outlet immersion"),
                description="Outlet immersion")})),
        ),
    )

    # Weighing: the scale weighs the container under the needle with the needle out of it, and nothing may move
    # the needle meanwhile (the lock).
    weigh_axis = _subject(WEIGHING, 0)
    weighing = ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}Weighing"]),
        CapabilityRelations=ModuleCapabilityRelations(
            CapabilityRealizedBy={"RealizedBy": RealizedBySkill(first=ModelReference(key=(*WEIGHING, CAPABILITY)),
                                                                second=ModelReference(key=WEIGH))},
            GeneralizedBySet={"GeneralizedBySet": GeneralizedBySet(CapabilityGeneralizedBy={
                "GeneralizedBy": CapabilityGeneralizedBy(first=ModelReference(key=(*WEIGHING, CAPABILITY)),
                                                         second=ModelReference(key=(*SCALE_WEIGHING, CAPABILITY)))})},
            Subjects=Subjects(value=[axis]),
            ConditionSet=ConditionSet(
                Pre=PreTerms(term={"Term_00": condition(f"{LAB}Position", weigh_axis, "eq",
                                                        TermValue(value="0.0", value_type="xs:double"),
                                                        description="Needle up")}),
                Invariant=InvariantTerms(term={"Term_00": condition(f"{LAB}Position", weigh_axis, "unchanged",
                                                                    description="Needle still")}),
            ),
        ),
    )

    # What the module offers: Filling, realized by Dispensing and composed of the three capabilities above. What
    # it needs and changes is derived from theirs (and so from the components' they specialize) and from the steps:
    # what they add up to for the unit, the components' state hidden (every cycle starts and ends at rest): the
    # unit empty and in the module's custody, then holding the volume it was given, dosed at the station's flow
    # rate (the step's constant), and its weight known, which classifies the fill against what the product requires
    # (the outcomes: in or out of tolerance, each with the Condition that selects it). Written by hand until modplan's
    # compose derives it; the validator re-derives it from the parts (ComposedOf) and the steps (RealizedBy) and
    # compares. The volume and the weight the product requires are subjects, bound when the behaviour tree is built.
    fill_unit = _subject(FILLING, 1)
    filling = ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}Filling"]),
        PropertySet={"PropertySet": StatedPropertySet(PropertyContainer={
            "FillVolume": StatedProperty(PropertyRange={"Value": PropertyRange(
                min="0.5", max="10.0", value_type="xs:double", supplemental_semantic_ids=[f"{LAB}FillVolume"])}),
            "ContainerType": StatedProperty(PropertySubmodelList={"Value": PropertySubmodelList(
                supplemental_semantic_ids=[f"{LAB}ContainerType"], type_value_list_element="Property",
                value_type_list_element="xs:string",
                value=[Property(value=kind) for kind in ("vial", "syringe", "cartridge")])}),
            "GraspDiameter": StatedProperty(PropertyRange={"Value": PropertyRange(
                min="6.0", max="30.0", value_type="xs:double", supplemental_semantic_ids=[f"{LAB}GraspDiameter"])}),
            "AbsoluteFillError": StatedProperty(PropertyProperty={"Value": PropertyProperty(
                value="0.05", value_type="xs:double", supplemental_semantic_ids=[f"{LAB}AbsoluteFillError"])}),
        })},
        CapabilityRelations=ModuleCapabilityRelations(
            CapabilityRealizedBy={"RealizedBy": RealizedBySkill(
                first=ModelReference(key=(*FILLING, CAPABILITY)),
                second=ModelReference(key=DISPENSING))},
            ComposedOfSet=ComposedOfSet(ComposedOfContainer={"ComposedOf": ComposedOfContainer(CapabilityComposedOf={
                part: CapabilityComposedOf(first=ModelReference(key=(*FILLING, CAPABILITY)),
                                           second=ModelReference(key=(*path, CAPABILITY)))
                for part, path in (("Positioning", POSITIONING), ("Dosing", DOSING), ("Weighing", WEIGHING))
            })}),
            Subjects=Subjects(value=[
                SelfSubject(display_name={"en": "This module"}),
                UnitSubject.of_type("LiquidProduct", display_name={"en": "Unit being filled"}),
                RequirementSubject.of(f"{LAB}FillVolume", display_name={"en": "Required fill volume"}),
                RequirementSubject.of(f"{LAB}FillWeight", display_name={"en": "Required fill weight"}),
                CarrierSubject(display_name={"en": "Shuttle holding it"}),
            ]),
            ConditionSet=ConditionSet(
                Pre=PreTerms(term={"Term_00": condition(f"{LAB}ContentVolume", fill_unit, "eq",
                                                        TermValue(value="0.0", value_type="xs:double"),
                                                        description="Unit empty")}),
                # The unit stays on the shuttle under the needle, and the module serves it (D39: custody at the carrier).
                Invariant=InvariantTerms(term={
                    "Term_00": condition(f"{LAB}HeldBy", fill_unit, "eq", _subject(FILLING, 4),
                                         description="Unit on the shuttle"),
                    "Term_01": condition(f"{LAB}Location", _subject(FILLING, 4), "eq",
                                         ModelReference(key=FILL_POINT), description="Shuttle under the needle"),
                    "Term_02": condition(f"{LAB}OccupiedBy", _subject(FILLING, 0), "eq", fill_unit,
                                         description="Serves the unit"),
                }),
            ),
            EffectSet=EffectSet(End=EndTerms(term={
                "Term_00": effect(
                    f"{LAB}ContentVolume", fill_unit, "increase",
                    ModelReference(key=(*DISPENSING_START, Key(type_="Property", value="Volume"))),
                    description="Unit holds the fill volume",
                    rate=ModelReference(key=(*DISPENSING_STEPS, Key(type_=SMC, value="Step_0001"),
                                             Key(type_=SMC, value="Bindings"), Key(type_=SMC, value="Binding_0001"),
                                             Key(type_="Property", value="Value")))),
                "Term_02": effect(f"{LAB}Weighed", fill_unit, "assign",
                                  TermValue(value="true", value_type="xs:boolean"), description="Unit weighed"),
                # The weight the module answers (D40: an output reaches the state as an End effect's operand).
                "Term_01": effect(f"{LAB}FillWeight", fill_unit, "assign",
                                  ModelReference(key=(*DISPENSING_START, Key(type_="Property", value="Weight"))),
                                  description="Unit's weight known"),
                # In tolerance where the weight lies within the Range the product requires; below it the unit is
                # underfilled (ToppingUp doses the shortfall once); above it, out of tolerance (rejected).
                "Term_03": OneOfEffects(description="Fill classified", outcome={
                    result: Outcome(supplemental_semantic_ids=[f"{LAB}{result}"],
                                    Condition=OutcomeCondition(term={"Term_00": condition(
                                        f"{LAB}FillWeight", fill_unit, op, _subject(FILLING, 3), description=text)}),
                                    term={"Term_00": effect(
                        f"{LAB}FillResult", fill_unit, "assign",
                        individual(f"{LAB}{result}"), description=text)})
                    for result, op, text in (("InTolerance", "in", "Fill in tolerance"),
                                             ("Underfilled", "lt", "Fill below tolerance"),
                                             ("OutOfTolerance", "gt", "Fill above tolerance"))
                }),
            })),
            # The steps one after the other: the needle down InsertDepth below the unit's rim and up again at the axis's
            # speed, the dose at the station's flow rate, the weighing.
            Duration=ExecutionDuration(**formula_fields(FormulaOperand.of(
                "2 * (AxisOrigin - Mount - RimHeight + InsertDepth) / Speed + Volume / FlowRate + Weighing",
                AxisOrigin=origin_z(), Mount=mount_z(FILLING, 4), RimHeight=vial(FILLING, "RimHeight"),
                InsertDepth=_property(DOSING, "InsertDepth"),
                Speed=_property(AXIS_POSITIONING, "Speed"),
                Volume=ModelReference(key=(*DISPENSING_START, Key(type_="Property", value="Volume"))),
                FlowRate=ModelReference(key=(
                    *DISPENSING_STEPS, Key(type_=SMC, value="Step_0001"), Key(type_=SMC, value="Bindings"),
                    Key(type_=SMC, value="Binding_0001"), Key(type_="Property", value="Value"))),
                Weighing=ModelReference(key=(
                    *SCALE_WEIGHING, Key(type_=SMC, value="CapabilityRelations"),
                    Key(type_=SMC, value="Duration"), Key(type_="Property", value="Value"))))),
            ),
            # The module is sent the volume the unit's product requires and what the needle's depth follows from: the
            # face the unit stands on (the axis's zero less the Mount of the shuttle that holds it), the unit's rim, the
            # station's insert depth (D40: determined, determined, a station constant). It fails where it answers an
            # error code.
            Call=Call.of([(start("Volume"), _subject(FILLING, 2)),
                          (start("NestPosition"), FormulaOperand.of("AxisOrigin - Mount", AxisOrigin=origin_z(),
                                                                    Mount=mount_z(FILLING, 4))),
                          (start("RimHeight"), FormulaOperand.of("RimHeight", RimHeight=vial(FILLING, "RimHeight"))),
                          (start("InsertDepth"), _property(DOSING, "InsertDepth"))],
                         error_code=start("ErrorID")),
        ),
    )

    # Topping up: an underfilled unit, still under the needle, gets the shortfall (the required volume less what its
    # weight says it holds) from the same composite, and is weighed again: within the range now, or out of tolerance.
    # Only an Underfilled unit is topped up, and topping up never leaves one Underfilled: once at most. The planner
    # keeps ContentVolume at the required volume (Filling's), so topping up changes no volume it plans with.
    topping_up_unit = _subject(TOPPING_UP, 1)
    topping_up = ModuleCapabilityContainer(
        Capability=Capability(supplemental_semantic_ids=[f"{LAB}ToppingUp"]),
        CapabilityRelations=ModuleCapabilityRelations(
            CapabilityRealizedBy={"RealizedBy": RealizedBySkill(
                first=ModelReference(key=(*TOPPING_UP, CAPABILITY)), second=ModelReference(key=DISPENSING))},
            Subjects=Subjects(value=[
                SelfSubject(display_name={"en": "This module"}),
                UnitSubject.of_type("LiquidProduct", display_name={"en": "Unit topped up"}),
                RequirementSubject.of(f"{LAB}FillVolume", display_name={"en": "Required fill volume"}),
                RequirementSubject.of(f"{LAB}FillWeight", display_name={"en": "Required fill weight"}),
                CarrierSubject(display_name={"en": "Shuttle holding it"}),
                RequirementSubject.of(f"{LAB}Density", display_name={"en": "Density of the liquid"}),
            ]),
            ConditionSet=ConditionSet(
                Pre=PreTerms(term={"Term_00": condition(f"{LAB}FillResult", topping_up_unit, "eq",
                                                        individual(f"{LAB}Underfilled"), description="Unit underfilled")}),
                Invariant=InvariantTerms(term={
                    "Term_00": condition(f"{LAB}HeldBy", topping_up_unit, "eq", _subject(TOPPING_UP, 4),
                                         description="Unit on the shuttle"),
                    "Term_01": condition(f"{LAB}Location", _subject(TOPPING_UP, 4), "eq",
                                         ModelReference(key=FILL_POINT), description="Shuttle under the needle"),
                    "Term_02": condition(f"{LAB}OccupiedBy", _subject(TOPPING_UP, 0), "eq", topping_up_unit,
                                         description="Serves the unit"),
                }),
            ),
            EffectSet=EffectSet(End=EndTerms(term={
                "Term_00": effect(f"{LAB}FillWeight", topping_up_unit, "assign",
                                  ModelReference(key=(*DISPENSING_START, Key(type_="Property", value="Weight"))),
                                  description="Unit's weight known again"),
                "Term_01": OneOfEffects(description="Fill classified again", outcome={
                    result: Outcome(supplemental_semantic_ids=[f"{LAB}{result}"],
                                    Condition=OutcomeCondition(term={"Term_00": condition(
                                        f"{LAB}FillWeight", topping_up_unit, op, _subject(TOPPING_UP, 3),
                                        description=text)}),
                                    term={"Term_00": effect(f"{LAB}FillResult", topping_up_unit, "assign",
                                                            individual(f"{LAB}{result}"), description=text)})
                    for result, op, text in (("InTolerance", "in", "Fill in tolerance"),
                                             ("OutOfTolerance", "notin", "Fill out of tolerance"))
                }),
            })),
            Duration=ExecutionDuration(Value=TermValue(value="5.0", value_type="xs:double")),   # nominal, s
            Call=Call.of([(start("Volume"), FormulaOperand.of(
                              "Volume - Weight / Density", Volume=_subject(TOPPING_UP, 2),
                              Weight=SubjectElement(topping_up_unit, type_element(
                                  "LiquidProduct", "Variables", "Knowledge", "FillWeight"), f"{LAB}FillWeight"),
                              Density=_subject(TOPPING_UP, 5))),
                          (start("NestPosition"), FormulaOperand.of("AxisOrigin - Mount", AxisOrigin=origin_z(),
                                                                    Mount=mount_z(TOPPING_UP, 4))),
                          (start("RimHeight"), FormulaOperand.of("RimHeight", RimHeight=vial(TOPPING_UP, "RimHeight"))),
                          (start("InsertDepth"), _property(DOSING, "InsertDepth"))],
                         error_code=start("ErrorID")),
        ),
    )

    # Module control: the module starts serving the unit on the shuttle (Occupying) and stops (Releasing). Custody stays
    # at the shuttle (D39: the vial stands on it under the needle); the module serves one unit at a time. Where the
    # shuttle stands is not its condition: the planar controller queues the shuttles, and Filling needs the shuttle at
    # the Fill point. Who the shuttle and the unit are, the behaviour tree binds as the planner chose. The module's
    # Occupy and Release take and answer nothing.

    def handover(capability: tuple, skill: tuple, carrier: str, unit: str, pre: dict, end: dict,
                 meaning: str) -> ModuleCapabilityContainer:
        return ModuleCapabilityContainer(
            Capability=Capability(supplemental_semantic_ids=[meaning]),
            CapabilityRelations=ModuleCapabilityRelations(
                CapabilityRealizedBy={"RealizedBy": RealizedBySkill(first=ModelReference(key=(*capability, CAPABILITY)),
                                                                    second=ModelReference(key=skill))},
                Subjects=Subjects(value=[SelfSubject(display_name={"en": "This module"}),
                                         CarrierSubject(display_name={"en": carrier}),
                                         UnitSubject(display_name={"en": unit})]),
                ConditionSet=ConditionSet(Pre=PreTerms(term=pre)),
                EffectSet=EffectSet(End=EndTerms(term=end)),
                Duration=ExecutionDuration(Value=TermValue(value="2.0", value_type="xs:double")),   # nominal, s
                Call=Call(),               # takes nothing; succeeded when it completed
            ),
        )

    occupying = handover(
        OCCUPYING, OCCUPY, "Delivering shuttle", "Unit received", meaning=f"{LAB}Occupying",
        pre={
            "Term_00": condition(f"{LAB}HeldBy", _subject(OCCUPYING, 2), "eq", _subject(OCCUPYING, 1),
                                 description="Unit on the shuttle"),
        },
        end={
            "Term_00": effect(f"{LAB}OccupiedBy", _subject(OCCUPYING, 0), "assign", _subject(OCCUPYING, 2),
                              description="Serves the unit"),
        },
    )
    releasing = handover(
        RELEASING, RELEASE, "Collecting shuttle", "Unit released", meaning=f"{LAB}Releasing",
        pre={
            "Term_00": condition(f"{LAB}HeldBy", _subject(RELEASING, 2), "eq", _subject(RELEASING, 1),
                                 description="Unit on the shuttle"),
            "Term_01": condition(f"{LAB}OccupiedBy", _subject(RELEASING, 0), "eq", _subject(RELEASING, 2),
                                 description="Serves the unit"),
        },
        end={
            "Term_00": effect(f"{LAB}OccupiedBy", _subject(RELEASING, 0), "clear", description="Free again"),
        },
    )

    return Module(
        id_short="FillingModuleAAS", id=MODULE, asset_type=f"{MODULE_TYPE}/FillingModule",
        nameplate=lab_nameplate("Filling module of the AP2030 filling line"),
        # The fill point's position in the line's frame, into the state store: the coordinate and the base it is
        # relative to are the mapping's sources (static elements, read again when one changes), composed in its Lua.
        asset_interfaces_mapping_configuration=Aimc(
            id_short="AssetInterfacesMappingConfiguration", MappingConfigurations=AimcMappingConfigurations(value=[
                AimcMappingConfiguration(
                    id_short="Fill", DefaultPollingInterval="0.0",
                    Sources=[SourcesItem(SourceId="Fill", Source=ModelReference(key=FILL_POINT)),
                             SourcesItem(SourceId="ModuleBase", Source=ModelReference(key=MODULE_BASE))],
                    Sinks=[SinksItem(SinkId=f"Fill{axis}", Sink=ModelReference(key=(
                        *MODULE_KNOWLEDGE, Key(type_=SMC, value=f"Fill{axis}")))) for axis in ("X", "Y")],
                    Transformation=FILL_POINT_TRANSFORMATION,
                ),
            ])),
        hierarchical_structures=LocatedStructures(EntryNode=LocatedEntryNode(Node={
            "LinearAxis": LocatedNode(global_asset_id=LINEAR_AXIS),
            "Pump": LocatedNode(global_asset_id=PUMP),
            "Scale": LocatedNode(global_asset_id=SCALE),
        })),

        # ── Skills: the composite the module offers ──────────────────────────────────────────────────────────
        # Needle down to the fill position, dispense the volume at the station's flow rate, needle up (by
        # homing, so every cycle starts from the switch), weigh. The unit is not sent to the module: the behaviour
        # tree applies the effects of Filling to it. The errors its answer can carry are ERRORS.
        skills=ModuleSkills(Errors=s.Errors(SkillError={
            name: s.SkillError(value=code, description=text) for name, code, text in ERRORS}), Skill={
            **{name: ModuleSkill(
                supplemental_semantic_ids=[f"{SKILL}/ModuleControl"],
                SemanticId=s.SemanticId(value=f"{SKILL_TYPE}/{name}"),
                Start=s.Start(semantic_id=f"{SKILL}/Start", SkillOperation={"Start": s.SkillOperation(
                    id_short="Start", semantic_id=f"{SKILL}/Start")}),
            ) for name in ("Occupy", "Release")},
            "Dispensing": ModuleSkill(
            supplemental_semantic_ids=[f"{SKILL}/Composite"],
            SemanticId=s.SemanticId(value=f"{SKILL_TYPE}/Dispensing"),
            Start=s.Start(
                semantic_id=f"{SKILL}/Start",
                SkillOperation={"Start": s.SkillOperation(
                    id_short="Start", semantic_id=f"{SKILL}/Start", input_variable=[
                        ParameterVariable(id_short="Volume", value="1.0", value_type="xs:double",
                                          supplemental_semantic_ids=[f"{LAB}FillVolume"],
                                          qualifiers=[AcceptsReference()], description="Fill volume, mL"),
                        # What the needle's depth follows from (D40): where the face the container stands on is on
                        # the axis, the container's rim above it, and how far below the rim the needle goes.
                        ParameterVariable(id_short="NestPosition", value="70.0", value_type="xs:double",
                                          supplemental_semantic_ids=[f"{LAB}NestPosition"],
                                          description="Where the face the container stands on is along the axis, mm"),
                        ParameterVariable(id_short="RimHeight", value="35.0", value_type="xs:double",
                                          supplemental_semantic_ids=[f"{LAB}RimHeight"],
                                          description="Height of the container's rim above that face, mm"),
                        ParameterVariable(id_short="InsertDepth", value="5.0", value_type="xs:double",
                                          supplemental_semantic_ids=[f"{LAB}InsertDepth"],
                                          description="How far below the rim the needle goes, mm"),
                    ], output_variable=[
                        # The module's answer: its error code (0, or one of its Errors) and what the unit weighed,
                        # which becomes the unit's FillWeight and classifies the fill (D23, D40).
                        Property(id_short="ErrorID", value_type="xs:int",
                                 description="0, or the code of one of the module's Errors"),
                        Property(id_short="Weight", value_type="xs:double", supplemental_semantic_ids=[f"{LAB}Weight"],
                                 description="What the unit weighed after filling, g"),
                    ])},
                Steps=s.Steps(SkillStep={
                    "Step_0000": s.SkillStep(
                        NodeId=s.NodeId(value="NeedleDown"), Kind=s.Kind(value="step"), Name=s.Name(value="MoveAxis"),
                        Order=s.Order(value="0"),
                        Skill=s.Skill_production_sequence(value=ModelReference(key=MOVE_AXIS)),
                        # InsertDepth below the container's rim (D40: 40 mm for the 2 mL vial, where it was a constant).
                        Bindings=s.Bindings(StepBinding={"Binding_0000": s.StepBinding(
                            Name=s.Name(value="Position"), Formula=formula_term(FormulaOperand.of(
                                "NestPosition - RimHeight + InsertDepth",
                                **{name: ModelReference(key=(*DISPENSING_START, Key(type_="Property", value=name)))
                                   for name in ("NestPosition", "RimHeight", "InsertDepth")})))})),
                    "Step_0001": s.SkillStep(
                        NodeId=s.NodeId(value="Dispense"), Kind=s.Kind(value="step"), Name=s.Name(value="Dispense"),
                        Order=s.Order(value="1"),
                        Skill=s.Skill_production_sequence(value=ModelReference(key=DISPENSE)),
                        Bindings=s.Bindings(StepBinding={
                            "Binding_0000": s.StepBinding(
                                Name=s.Name(value="Volume"),
                                SourceElement=s.SourceElement(value=ModelReference(
                                    key=(*DISPENSING_START, Key(type_="Property", value="Volume"))))),
                            "Binding_0001": s.StepBinding(Name=s.Name(value="FlowRate"), Value=s.Value(value="1.0")),
                        })),
                    "Step_0002": s.SkillStep(
                        NodeId=s.NodeId(value="NeedleUp"), Kind=s.Kind(value="step"), Name=s.Name(value="Home"),
                        Order=s.Order(value="2"),
                        Skill=s.Skill_production_sequence(value=ModelReference(key=HOME))),
                    "Step_0003": s.SkillStep(
                        NodeId=s.NodeId(value="Weigh"), Kind=s.Kind(value="step"), Name=s.Name(value="Weigh"),
                        Order=s.Order(value="3"),
                        Skill=s.Skill_production_sequence(value=ModelReference(key=WEIGH))),
                }),
            ),
        )}),

        # ── Variables: where the needle is, what the scale weighs, and what is known of the module ───────────
        variables=Variables(id_short="Variables", Measurements=MeasurementsGroup(value={
            # Where the module and its fill point are. The base is to be relative to the planar table's base once
            # the table declares one (the line's root); the values are placeholders until the station is measured.
            # Fill is the place a shuttle is sent to (the Target place of its MoveToPosition): a processing point, where the
            # vial stands under the needle.
            "Coordinates": Coordinates(coordinate={
                "ModuleBase": RelativeCoordinate(
                    id_short="ModuleBase", supplemental_semantic_ids=[f"{LAB}ModuleBase"],
                    X=CoordinateX(value="240.0"), Y=CoordinateY(value="720.0"), Yaw=CoordinateYaw(value="180.0")),
                "Fill": RelativeCoordinate(
                    id_short="Fill", display_name={"en": "Where a shuttle stands for filling"},
                    supplemental_semantic_ids=[f"{LAB}ProcessingPoint"],
                    RelativeTo=CoordinateRelativeTo(value=ModelReference(key=MODULE_BASE)),
                    Y=CoordinateY(value="60.0")),
                # Where the needle's axis is fixed, at its zero (the limit switch), above the fill point: the
                # needle's tip is Position mm below it (a placeholder until the station is measured): 100 mm above
                # the table, so 70 mm above the face the container stands on (a shuttle's Mount, 30 mm), the old
                # NestPosition.
                "LinearAxisOrigin": RelativeCoordinate(
                    id_short="LinearAxisOrigin", display_name={"en": "Needle axis origin"},
                    supplemental_semantic_ids=[f"{LAB}AxisOrigin"],
                    RelativeTo=CoordinateRelativeTo(value=ModelReference(key=FILL_POINT)),
                    Z=CoordinateZ(value="100.0")),
            }),
            "LinearAxis": TimeSeriesCollection(
                Metadata=TimeSeriesMetadata(Name=Name(value={"en": "Needle position"}), Record=TimeSeriesRecord(
                    field={"Position": RecordField(value_type="xs:double", supplemental_semantic_ids=[f"{LAB}Position"],
                                                   description="mm down from the limit switch")})),
                Segments=TimeSeriesSegments(LinkedSegment={
                    "Live": DmpLinkedSegment(InfluxDb2Target=InfluxDb2Target(Measurement="filling_axis"))}),
            ),
            "Scale": TimeSeriesCollection(
                Metadata=TimeSeriesMetadata(Name=Name(value={"en": "Weight"}), Record=TimeSeriesRecord(
                    field={"Weight": RecordField(value_type="xs:double", supplemental_semantic_ids=[f"{LAB}Weight"],
                                                 description="g")})),
                Segments=TimeSeriesSegments(LinkedSegment={
                    "Live": DmpLinkedSegment(InfluxDb2Target=InfluxDb2Target(Measurement="filling_weight"))}),
            ),
        }), Knowledge=Knowledge(variable={
            # What is known of the module: who it serves, and where its fill point is in the line's frame
            # (observed: the Fill mapping above sinks it, so a query can tell whether a shuttle is at it;
            # D36). The module reports no process queue, so who it serves is asserted by the tree that occupies it
            # until it does (plan, open question 24).
            "OccupiedBy": StateVariable.own(f"{LAB}OccupiedBy"),
            **{f"Fill{axis}": StateVariable.about(f"{LAB}Absolute{axis}", ModelReference(key=FILL_POINT))
               for axis in ("X", "Y")},
        })),

        capability_description=ModuleCapabilityDescription(id_short="CapabilityDescription", CapabilitySet={
            OFFERED_CAPABILITIES: ModuleCapabilitySet(CapabilityContainer={"Filling": filling, "ToppingUp": topping_up}),
            AUXILIARY: ModuleCapabilitySet(CapabilityContainer={
                "Positioning": positioning, "Dosing": dosing, "Weighing": weighing}),
            MODULE_CONTROL: ModuleCapabilitySet(CapabilityContainer={"Occupying": occupying, "Releasing": releasing}),
        }),
    )
