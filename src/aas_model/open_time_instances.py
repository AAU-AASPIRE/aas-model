"""The "open time" example: a vial that must be stoppered before it has been open too long, a press that stoppers it,
and a batch that asks for it, to show what draft 2 of the execution model adds in one place
(``docs/execution-model.md``, ``examples/aas/README.md``).

Three small AASs, apart from the example line's (whose tests and files stay as they are):

- **Vial2mLOpenTimeAAS**, a product type: the unit's state `OpenTime` and `Spoiled`, a **Process** (while the unit is
  not stoppered, its open time grows by 1 s/s) and an **Event** (once it is open longer than the product's
  `MaxOpenTime`, it is spoiled); its required Filling and Stoppering, which carry the constants.
- **StopperingPressAAS**, a resource: a stoppering capability whose **Duration** is `max(2, Stroke / Speed)` and whose
  **Cost** is `Stroke / Speed + 1`, and the station's state `Free`, **derived**: no unit is held by it.
- **OpenTimeBatch0001AAS**, a batch of the vial: a **Goal** with a trajectory **constraint** (always: not spoiled), a
  **preference** (the fill is in tolerance, weight 100) and a **metric** (minimize time + 10 x cost + the
  preference's penalty).

Every call returns a newly authored instance.
"""

from aas_pydantic import Capability, ExternalReference, Key, ModelReference, Qualifier
from aas_pydantic.submodel_templates.capability_description import PropertyProperty
from aas_pydantic.submodel_templates.nameplate import ManufacturerProductDesignation

from aas_model.batch_template import Batch
from aas_model.constants import BASE_URL, LAB, METRIC_TOTAL_COST, METRIC_TOTAL_TIME, MODULE_TYPE
from aas_model.product_template import Product, ProductNameplate
from aas_model.resource_template.modules.asset import ArsoResource
from aas_model.submodel_templates.batch import (
    AlwaysConstraint, BatchInformation, BatchProductType, BatchQuantity, ConstraintCondition, Goal, GoalCondition,
    GoalConstraints, GoalMetric, GoalPreferences, MetricDirection, Preference, PreferenceCondition, PreferenceWeight,
)
from aas_model.submodel_templates.capability_description import (
    OFFERED_CAPABILITIES, ModuleCapabilityContainer, ModuleCapabilityDescription, ModuleCapabilityRelations,
    ModuleCapabilitySet, StatedProperty, StatedPropertySet,
)
from aas_model.submodel_templates.execution import (
    Body, ConditionOperator, ConditionSet, EffectOperator, EffectSet, EndTerms, ExecutionCost, ExecutionDuration,
    Exists, FormulaArgument, FormulaArguments, Not, PreTerms, QuantifiedVariable, Rate, SelfSubject, StateCondition, StateEffect,
    Subjects, TermFormula, TermSubject, TermValue, TermValueReference, UnitSubject,
)
from aas_model.submodel_templates.knowledge import (
    Derivation, DerivationHolds, DynamicsCondition, DynamicsEffects, Event, Events, Knowledge, Process, Processes,
    StateVariable, StateVariableInitial,
)
from aas_model.submodel_templates.variables import Variables

SMC, SML = "SubmodelElementCollection", "SubmodelElementList"
PRODUCT_ID = f"{BASE_URL}/aas/Vial2mLOpenTimeAAS"
STATION_ID = f"{BASE_URL}/aas/StopperingPressAAS"
BATCH_ID = f"{BASE_URL}/aas/OpenTimeBatch0001AAS"
IDTA_CAPABILITY = "https://admin-shell.io/idta/CapabilityDescription/Capability/1/0"
REQUIRED = "https://admin-shell.io/idta/CapabilityDescription/CapabilityRoleQualifier/Required/1/0"
PRODUCT_ASSET = f"{BASE_URL}/Product"
STOPPERING_PRESS_TYPE = f"{MODULE_TYPE}/StopperingPress"


def _lab(name: str) -> str:
    return f"{LAB}{name}"


def _sm(aas: str, submodel: str) -> Key:
    return Key(type_="Submodel", value=f"{aas}/submodels/{submodel}")


def _ref(aas: str, submodel: str, *path: str, leaf: str = "Property") -> ModelReference:
    """A reference to the element at the idShort ``path`` of a submodel (the last is a ``leaf``; ``Subjects`` a list)."""
    *inner, last = path
    return ModelReference(key=(_sm(aas, submodel), *(Key(type_=SML if p == "Subjects" else SMC, value=p) for p in inner),
                               Key(type_=leaf, value=last)))


def _boolean(x: bool) -> TermValue:
    return TermValue(value="true" if x else "false", value_type="xs:boolean")


def _is(name: str, meaning: str, subject: ModelReference, value: bool) -> StateCondition:
    return StateCondition(display_name={"en": name}, supplemental_semantic_ids=[meaning], Subject=TermSubject(value=subject),
                          Operator=ConditionOperator.of("eq"), Value=_boolean(value))


def _required(meaning: str, **properties) -> ModuleCapabilityContainer:
    """A required capability of the product: its constants, as (value, meaning, unit)."""
    return ModuleCapabilityContainer(
        Capability=Capability(
            semantic_id=IDTA_CAPABILITY, supplemental_semantic_ids=[meaning],
            qualifiers=[Qualifier(type_="CapabilityRoleQualifier/Required", value="true", semantic_id=REQUIRED,
                                  kind="ConceptQualifier")]),
        PropertySet={"PropertySet": StatedPropertySet(PropertyContainer={
            key: StatedProperty(PropertyProperty={"Value": PropertyProperty(
                value=repr(float(value)), value_type="xs:double", supplemental_semantic_ids=[prop],
                qualifiers=[Qualifier(type_="Unit", value=unit, kind="ConceptQualifier")])})
            for key, (value, prop, unit) in properties.items()})})


# ── The product type ─────────────────────────────────────────────────────────

def _constant(capability: str, name: str) -> ModelReference:
    return _ref(PRODUCT_ID, "CapabilityDescription", "RequiredCapabilities", capability, "PropertySet", name, "Value")


def vial_2ml_open_time() -> Product:
    def unit_of(group: str, name: str) -> ModelReference:
        return _ref(PRODUCT_ID, "Variables", "Knowledge", group, name, "Subjects", "0", leaf="ReferenceElement")

    clock, spoil = unit_of("Processes", "OpenClock"), unit_of("Events", "Spoil")
    return Product(
        id_short="Vial2mLOpenTimeAAS", id=PRODUCT_ID, display_name={"en": "Vial 2 mL that must not stay open"},
        description="A 2 mL vial that is filled and stoppered, and spoiled if it stays open too long",
        nameplate=ProductNameplate(ManufacturerProductDesignation=ManufacturerProductDesignation(
            value={"en": "Vial 2 mL, open-time limited"})),
        # What the product requires, with the constants the dynamics use: the longest it may be open, and the clock.
        capability_description=ModuleCapabilityDescription(id_short="CapabilityDescription", CapabilitySet={
            "RequiredCapabilities": ModuleCapabilitySet(CapabilityContainer={
                "Filling": _required(_lab("Filling"), FillVolume=(2.0, _lab("FillVolume"), "mL")),
                "Stoppering": _required(_lab("Stoppering"), MaxOpenTime=(600.0, _lab("MaxOpenTime"), "s"),
                                        OpenRate=(1.0, _lab("OpenRate"), "s/s")),
            })}),
        variables=Variables(id_short="Variables", Knowledge=Knowledge(
            variable={
                "ContentVolume": StateVariable(supplemental_semantic_ids=[_lab("ContentVolume")],
                                               Initial=StateVariableInitial(value="0.0", value_type="xs:double")),
                "HeldBy": StateVariable(supplemental_semantic_ids=[_lab("HeldBy")]),
                "FillResult": StateVariable(supplemental_semantic_ids=[_lab("FillResult")]),
                "Stoppered": StateVariable(supplemental_semantic_ids=[_lab("Stoppered")],
                                           Initial=StateVariableInitial(value="false", value_type="xs:boolean")),
                # How long the unit has been open, and whether that was too long: a process makes the one grow, an
                # event sets the other.
                "OpenTime": StateVariable(supplemental_semantic_ids=[_lab("OpenTime")],
                                          Initial=StateVariableInitial(value="0.0", value_type="xs:double")),
                "Spoiled": StateVariable(supplemental_semantic_ids=[_lab("Spoiled")],
                                         Initial=StateVariableInitial(value="false", value_type="xs:boolean")),
            },
            # While the unit is not stoppered, its open time grows by 1 s per s.
            Processes=Processes(process={"OpenClock": Process(
                display_name={"en": "Open time runs while the unit is not stoppered"},
                Subjects=Subjects(value=[UnitSubject(display_name={"en": "Unit"})]),
                Condition=DynamicsCondition(term={"Term_00": _is("Unit not stoppered", _lab("Stoppered"), clock, False)}),
                Effects=DynamicsEffects(term={"Term_00": StateEffect(
                    display_name={"en": "Open time grows"}, supplemental_semantic_ids=[_lab("OpenTime")],
                    Subject=TermSubject(value=clock), Operator=EffectOperator.of("increase"),
                    Rate=Rate(value=_constant("Stoppering", "OpenRate")))}))}),
            # Once it is open longer than the product allows (and still is), the unit is spoiled.
            Events=Events(event={"Spoil": Event(
                display_name={"en": "The unit is spoiled once open too long"},
                Subjects=Subjects(value=[UnitSubject(display_name={"en": "Unit"})]),
                Condition=DynamicsCondition(term={
                    "Term_00": StateCondition(
                        display_name={"en": "Open longer than allowed"}, supplemental_semantic_ids=[_lab("OpenTime")],
                        Subject=TermSubject(value=spoil), Operator=ConditionOperator.of("gt"),
                        ValueReference=TermValueReference(value=_constant("Stoppering", "MaxOpenTime"))),
                    "Term_01": _is("Unit not stoppered", _lab("Stoppered"), spoil, False)}),
                Effects=DynamicsEffects(term={"Term_00": StateEffect(
                    display_name={"en": "Unit spoiled"}, supplemental_semantic_ids=[_lab("Spoiled")],
                    Subject=TermSubject(value=spoil), Operator=EffectOperator.of("assign"),
                    Value=_boolean(True))}))}),
        )),
    )


# ── The press ────────────────────────────────────────────────────────────────

def stoppering_press() -> ArsoResource:
    capability = (_sm(STATION_ID, "CapabilityDescription"), Key(type_=SMC, value=OFFERED_CAPABILITIES),
                  Key(type_=SMC, value="Stoppering"))

    def subject(i: int) -> ModelReference:
        return ModelReference(key=(*capability, Key(type_=SMC, value="CapabilityRelations"),
                                   Key(type_=SML, value="Subjects"), Key(type_="ReferenceElement", value=str(i))))

    def constant(name: str) -> ModelReference:
        return ModelReference(key=(*capability, Key(type_=SMC, value="PropertySet"), Key(type_=SMC, value=name),
                                   Key(type_="Property", value="Value")))

    def arguments() -> FormulaArguments:
        return FormulaArguments(argument={"Stroke": FormulaArgument(value=constant("Stroke")), "Speed": FormulaArgument(value=constant("Speed"))})

    press, vial = subject(0), subject(1)
    stoppering = ModuleCapabilityContainer(
        Capability=Capability(semantic_id=IDTA_CAPABILITY, supplemental_semantic_ids=[_lab("Stoppering")]),
        PropertySet={"PropertySet": StatedPropertySet(PropertyContainer={
            "Stroke": StatedProperty(PropertyProperty={"Value": PropertyProperty(
                value="12.0", value_type="xs:double", supplemental_semantic_ids=[_lab("Stroke")],
                qualifiers=[Qualifier(type_="Unit", value="mm", kind="ConceptQualifier")])}),
            "Speed": StatedProperty(PropertyProperty={"Value": PropertyProperty(
                value="6.0", value_type="xs:double", supplemental_semantic_ids=[_lab("Speed")],
                qualifiers=[Qualifier(type_="Unit", value="mm/s", kind="ConceptQualifier")])}),
        })},
        CapabilityRelations=ModuleCapabilityRelations(
            Subjects=Subjects(value=[SelfSubject(display_name={"en": "This press"}),
                                     UnitSubject(display_name={"en": "Unit being stoppered"})]),
            ConditionSet=ConditionSet(Pre=PreTerms(term={
                "Term_00": StateCondition(
                    display_name={"en": "Unit held here"}, supplemental_semantic_ids=[_lab("HeldBy")],
                    Subject=TermSubject(value=vial), Operator=ConditionOperator.of("eq"),
                    ValueReference=TermValueReference(value=press)),
                "Term_01": _is("Unit still open", _lab("Stoppered"), vial, False)})),
            EffectSet=EffectSet(End=EndTerms(term={"Term_00": StateEffect(
                display_name={"en": "Unit stoppered"}, supplemental_semantic_ids=[_lab("Stoppered")],
                Subject=TermSubject(value=vial), Operator=EffectOperator.of("assign"), Value=_boolean(True))})),
            # The stroke takes Stroke / Speed, at least 2 s.
            Duration=ExecutionDuration(Formula=TermFormula(value="max(2, Stroke / Speed)"), Arguments=arguments()),
            # What a stoppering costs: the press time and one for the stopper.
            Cost=ExecutionCost(Formula=TermFormula(value="Stroke / Speed + 1"), Arguments=arguments()),
        ))
    free = _ref(STATION_ID, "Variables", "Knowledge", "Free", "Derivation", "Subjects", "0", leaf="ReferenceElement")
    any_unit = _ref(STATION_ID, "Variables", "Knowledge", "Free", "Derivation", "Holds", "Term_00", "Term_00", "Variable",
                    leaf="ReferenceElement")
    return ArsoResource(
        id_short="StopperingPressAAS", id=STATION_ID, display_name={"en": "Stoppering press"},
        asset_type=STOPPERING_PRESS_TYPE,
        capability_description=ModuleCapabilityDescription(id_short="CapabilityDescription", CapabilitySet={
            OFFERED_CAPABILITIES: ModuleCapabilitySet(CapabilityContainer={"Stoppering": stoppering})}),
        # Free is derived, never stored: no unit is held by this press.
        variables=Variables(id_short="Variables", Knowledge=Knowledge(variable={"Free": StateVariable.own(
            _lab("Free"), Derivation=Derivation(
                Subjects=Subjects(value=[SelfSubject(display_name={"en": "This press"})]),
                Holds=DerivationHolds(term={"Term_00": Not(display_name={"en": "No unit is held here"}, term={
                    "Term_00": Exists(
                        display_name={"en": "A unit is held here"},
                        Variable=QuantifiedVariable.over(PRODUCT_ASSET, display_name={"en": "Any unit"}),
                        Body=Body(term={"Term_00": StateCondition(
                            display_name={"en": "Unit held by this press"}, supplemental_semantic_ids=[_lab("HeldBy")],
                            Subject=TermSubject(value=any_unit), Operator=ConditionOperator.of("eq"),
                            ValueReference=TermValueReference(value=free))}))})})))})),
    )


# ── The batch ────────────────────────────────────────────────────────────────

def open_time_batch() -> Batch:
    the_unit = _ref(BATCH_ID, "Goal", "Subjects", "0", leaf="ReferenceElement")
    preference = _ref(BATCH_ID, "Goal", "Preferences", "InTolerance", leaf=SMC)

    def metric(iri: str) -> FormulaArgument:
        return FormulaArgument(value=ExternalReference(key=(Key(type_="GlobalReference", value=iri),)))

    return Batch(
        id_short="OpenTimeBatch0001AAS", id=BATCH_ID, display_name={"en": "Batch 0001 of open-time limited vials"},
        batch_information=BatchInformation(
            ProductType=BatchProductType(value=ModelReference(key=(
                Key(type_="AssetAdministrationShell", value=PRODUCT_ID),))), Quantity=BatchQuantity(value="3")),
        goal=Goal(
            Subjects=Subjects(value=[UnitSubject(display_name={"en": "The unit"})]),
            # Hard, at the end: filled, and stoppered.
            Condition=GoalCondition(term={
                "Term_00": StateCondition(
                    display_name={"en": "Filled with the fill volume"}, supplemental_semantic_ids=[_lab("ContentVolume")],
                    Subject=TermSubject(value=the_unit), Operator=ConditionOperator.of("eq"),
                    ValueReference=TermValueReference(value=_constant("Filling", "FillVolume"))),
                "Term_01": _is("Stoppered", _lab("Stoppered"), the_unit, True)}),
            # Hard, over the whole plan: the unit is never spoiled.
            Constraints=GoalConstraints(constraint={"Constraint_00": AlwaysConstraint(
                display_name={"en": "Never spoiled"},
                Condition=ConstraintCondition(term={"Term_00": _is("Not spoiled", _lab("Spoiled"), the_unit, False)}))}),
            # Soft: the fill is in tolerance, 100 if it is not.
            Preferences=GoalPreferences(preference={"InTolerance": Preference(
                display_name={"en": "Fill in tolerance"},
                Condition=PreferenceCondition(term={"Term_00": StateCondition(
                    display_name={"en": "Fill in tolerance"}, supplemental_semantic_ids=[_lab("FillResult")],
                    Subject=TermSubject(value=the_unit), Operator=ConditionOperator.of("eq"),
                    Value=TermValue(value=_lab("InTolerance"), value_type="xs:anyURI"))}),
                Weight=PreferenceWeight(value="100.0"))}),
            # What the plan is judged by: its time, ten per unit of cost, and the preference's penalty.
            Metric=GoalMetric(Direction=MetricDirection(value="minimize"),
                              Formula=TermFormula(value="Time + 10 * Cost + Penalty"), Arguments=FormulaArguments(argument={
                                  "Time": metric(METRIC_TOTAL_TIME), "Cost": metric(METRIC_TOTAL_COST),
                                  "Penalty": FormulaArgument(value=preference)})),
        ),
    )


OPEN_TIME_FACTORIES = {"vial2mLOpenTime": vial_2ml_open_time, "stopperingPress": stoppering_press,
                       "openTimeBatch": open_time_batch}
