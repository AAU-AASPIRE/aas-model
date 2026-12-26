"""
Execution semantics — what a capability needs and changes (plans/kg-planning-execution-PLAN.md, 4.2).

Three SMCs in a CapabilityContainer's CapabilityRelations, beside IDTA 02020's relations (RealizedBy, ComposedOf,
GeneralizedBy) and its ConstraintSet, which the lab leaves as IDTA has it and does not use
(``capability_description`` composes them)::

    CapabilityRelations
    ├── CapabilityRealizedBy, ComposedOfSet, GeneralizedBySet     02020
    ├── ConstraintSet                                             02020, as IDTA has it
    ├── Subjects                 who takes part, one ReferenceElement each
    ├── ConditionSet
    │   ├── Pre                  terms, all of which hold at the start
    │   ├── Invariant            ... throughout
    │   └── Post                 ... at the end
    ├── EffectSet
    │   ├── Start                effect terms applied when the action starts
    │   ├── During               definitions that hold while it runs (assign only)
    │   └── End                  effect terms applied when it ends
    └── SkillInvocation          how the behaviour tree calls the realizing skill and reads its answer (D40)
        ├── Inputs               one operand per input of the realizing Operation
        ├── Success              the output, and what it answers when the call succeeded
        └── ErrorCode            the output whose code, unless 0, names the skill's error

**Subjects** is a list (SML) of ReferenceElements, in order, each with a display name saying who it is (its items
have no idShort; a term references a subject by its index). The value says what the subject is: a ModelReference
to the AAS or element it is where it is one particular asset or place (Self, the resource's own AAS; a component's
AAS; a module's own transfer point), or an ExternalReference to the semantic id of what it stands for where it is
only known at run time (a unit: the asset type of products; the occupant: ``lab:Task``, the task that occupies a
resource, D50; a carrier: the asset type of shuttles; a place: a transfer point; a requirement of the unit's product,
``RequirementSubject``). Who a run-time subject is in a call is the behaviour tree's: the planner chose it, and the
tree binds it (a unit is the IRI its BT instance minted, ``urn:uuid:<uuid>``; the occupant the instance's task,
``<process AAS id>/tasks/<uuid>``; a requirement is the element of the batch's product type with that meaning). Bind a subject
to the narrowest element the call needs, never a whole AAS where one element will do.

**SkillInvocation** (D40, replacing D34's Lua Translation) is what the behaviour tree does around the call; the DMP never reads
it. Each of its ``Inputs`` names an input (or InOut) variable of the realizing Operation (the one ``RealizedBy`` names;
a capability the tree executes has exactly one) and its operand, as the terms have them: a ``Value``, a
``ValueReference`` (a subject: the value of the element it is bound to, else its IRI; a property of the capability;
an element of this AAS), a ``Formula`` over Arguments, or a ``Fluent`` (a subject's state before the call). An input
with the supplemental semantic id ``EXECUTION_SKILL_INVOCATION_UUID`` is sent the uuid of the IRI its operand gives (a unit's
claim on a module, D35). The answer: ``Success`` names an output and the value it answers when the call succeeded,
``ErrorCode`` the output whose code, unless 0, is the value of one of the skill's ``SkillError``s (the call failed
with it); with neither, the call succeeded when the Operation completed. Nothing in the SkillInvocation writes state: the
outputs reach the state as operands of End effects (``FillWeight(unit) := Weight``), and where the End effects hold a
``OneOf``, the outcome that happened is the one whose ``Condition`` holds on the state after the action, its other End
effects applied. No script: the validator checks the SkillInvocation against the Operation, and the tree evaluates operands and
terms it needs anyway.

**Duration**, in the CapabilityRelations beside them, says how long the action takes where no Rate of an End
effect does: a nominal value, or a formula over the capability's properties and the call's parameters. **Cost**
beside it says what the action costs, in the unit of the goal's metric (the same two forms). A formula may use
``min(a, b, ...)`` and ``max(a, b, ...)`` (``max(2, Stroke / Speed)``).

**Terms.** A term is an SMC whose semantic id says what it is:

- ``Fluent``: one property of one subject and nothing else: the property rides as a supplemental semantic id (the lab
  vocabulary), ``Subject`` references an item of Subjects, or the Variable of an enclosing quantifier. It is never a
  term of its own: a boolean condition is ``Equals(Fluent, True)`` (draft 8).
- ``StateRelation`` (a condition) and ``StateEffect`` (an effect) are nodes whose kind is their operator: the operator
  is the IRI of a symbol as the node's supplemental semantic id (``CONDITION_OPERATORS``, ``EFFECT_OPERATORS``; OpenMath's
  relation1 and set1, the lab's exec-conditions and exec-effects: docs/cd/). Children are positional: ``Term_00`` the Fluent,
  ``Term_01`` the operand (none for ``unchanged``, ``measured``, ``clear``): a ``Value`` (a literal), a ``ValueReference`` (a
  parameter, a property of the capability, a subject), a ``Formula`` (its ``Text`` and ``Arguments``, below) or another
  Fluent. An End effect may carry a ``Rate``: the change runs continuously at that rate until the end.
- ``And``, ``Or``, ``Not``, ``Exists``, ``ForAll`` combine conditions (each carries its symbol, logic1 or quant1, as a supplemental
  semantic id; ``When`` and ``OneOf`` the lab's exec-effects); ``And``, ``ForAll``, ``When`` and
  ``OneOf`` combine effects; they nest freely. Several terms directly under Pre, End, ... all hold (an implicit
  And). A quantifier declares its own ``Variable``: a ReferenceElement inside it whose value is the semantic id of
  what it ranges over, with a display name; the Fluents in its ``Body`` name it as their ``Subject`` (or in an Argument) by a
  model reference to that element, and nowhere outside the quantifier.

The classes are named apart from other templates' (``StateRelation``, ``PreTerms``): aas_pydantic reads an
element back as the class its dump names. The idShorts of terms (``Term_00``) carry no meaning and keep them in
order; a node's display name is its own name, generated (``generate_display_names``: "GreaterOrEqual", "Position", "Unit"), never
authored, a view no consumer reads; what an author says in words is the term's description ("Needle at fill depth"). A formula's ``Arguments`` is a list, as Subjects is: the formula's text refers to its items by
position (``$0``, ``$1``, ...), and each item says in its display name what it is. The formula is the only text: infix
arithmetic over ``$i``, numbers, ``pi`` and ``min``/``max`` (the names of OpenMath's nums1 and minmax1 symbols). The display name of the
``Formula`` is "Formula". Everything else is a
reference or a vocabulary id, so nothing is matched by name. What a consumer can evaluate is checked by the validator of the
shared execution package, not here.
"""

from __future__ import annotations

import re
from typing import ClassVar, Dict, Iterator, List, NamedTuple, Optional, Tuple, TypeAlias, Union

from aas_pydantic import (
    Blob, ExternalReference, Key, ModelReference, Property, Qualifier, ReferenceElement, RelationshipElement,
    SubmodelElementCollection, SubmodelElementList,
)
from pydantic import model_validator

from aas_model.constants import (
    EXECUTION_AND, EXECUTION_BODY, EXECUTION_CONDITION_SET, EXECUTION_DURING, EXECUTION_EFFECT, EXECUTION_EFFECT_SET,
    EXECUTION_END, EXECUTION_EXISTS, EXECUTION_EXPECTED_OUTCOME, EXECUTION_FLUENT, EXECUTION_FOR_ALL, EXECUTION_RELATION, EXECUTION_FORMULA_ARGUMENT, EXECUTION_FORMULA_ARGUMENTS, EXECUTION_INVARIANT,
    EXECUTION_NOT, EXECUTION_ONE_OF, EXECUTION_OR, EXECUTION_OUTCOME, EXECUTION_POST, EXECUTION_PRE,
    EXECUTION_QUANTIFIED_VARIABLE, EXECUTION_RATE, EXECUTION_START, EXECUTION_SUBJECT, EXECUTION_SUBJECTS,
    EXECUTION_SUBJECT_CONTAINER, EXECUTION_SUBJECT_SET,
    EXECUTION_TERM_FORMULA, EXECUTION_FORMULA_TEXT, EXECUTION_TERM_SUBJECT, EXECUTION_TERM_VALUE,
    EXECUTION_TERM_VALUE_REFERENCE, EXECUTION_WHEN, EXECUTION_WHEN_CONDITION, EXECUTION_WHEN_THEN, LAB,
    TYPE_AAS, EXECUTION_DURATION, EXECUTION_SUBJECT_REQUIREMENT, EXECUTION_SKILL_INVOCATION, EXECUTION_SKILL_INVOCATION_ERROR_CODE,
    EXECUTION_SKILL_INVOCATION_INPUT, EXECUTION_SKILL_INVOCATION_INPUTS, EXECUTION_SKILL_INVOCATION_OUTPUT, EXECUTION_SKILL_INVOCATION_SUCCESS, EXECUTION_SKILL_INVOCATION_UUID,
    EXECUTION_SKILL_INVOCATION_VARIABLE, EXECUTION_OUTCOME_CONDITION, EXECUTION_COST, SYMBOL_LABELS,
    EXEC_ADD, EXEC_ASSIGN, EXEC_CLEAR, EXEC_DECREASE, EXEC_INCREASE, EXEC_MEASURED, EXEC_ONE_OF, EXEC_REMOVE,
    EXEC_UNCHANGED, EXEC_WHEN, OM_AND, OM_EQ, OM_EXISTS, OM_FORALL, OM_GEQ, OM_GT, OM_IN, OM_LEQ, OM_LT, OM_NEQ,
    OM_NOT, OM_NOTIN, OM_OR,
)


# ── Subjects ─────────────────────────────────────────────────────────────────

class ExecutionSubject(ReferenceElement):
    """Who takes part: an AAS (a ModelReference), or the semantic id of what it stands for (an ExternalReference)."""
    semantic_id: str = EXECUTION_SUBJECT
    description: str = "A subject of the capability."


class SelfSubject(ExecutionSubject):
    """The resource owning the capability, and so the invoked Operation: its own AAS."""
    description: str = "The resource offering the capability."
    value: ModelReference = ModelReference(key=(Key(type_="AssetAdministrationShell", value="{aas_id}"),))


def type_reference(name: str) -> ExternalReference:
    """What a run-time subject stands for (draft 10, D39): the Type AAS of its kind, by id (``<TYPE_AAS><name>``). An AAS
    derived from that type, or from one below it, can be bound to it."""
    return ExternalReference(key=(Key(type_="GlobalReference", value=f"{TYPE_AAS}{name}"),))


class UnitSubject(ExecutionSubject):
    """A unit of a product, known only at run time: what it stands for is a product type (the Product type, or the type
    of a kind below it whose elements a term reads: ``UnitSubject.of_type("LiquidProduct")``); which unit it is, is the
    IRI its behaviour tree instance minted."""
    description: str = "A unit of a product."
    value: ExternalReference = type_reference("Product")

    @classmethod
    def of_type(cls, name: str, **kwargs) -> "UnitSubject":
        return cls(value=type_reference(name), **kwargs)


class OccupantSubject(ExecutionSubject):
    """Who occupies the resource (D50, vocabulary 0.21): the task, a run of a process graph for one unit or one session
    (a changeover), known only at run time; what it stands for is ``lab:Task``; which task it is, the behaviour tree
    binds: its IRI, ``<process AAS id>/tasks/<uuid>``, which every call it makes sends as the Session. It is what
    ``OccupiedBy`` holds; the product the task serves is a ``UnitSubject`` beside it."""
    description: str = "The task occupying the resource."
    value: ExternalReference = ExternalReference(key=(Key(type_="GlobalReference", value=f"{LAB}Task"),))


class CarrierSubject(ExecutionSubject):
    """A carrier, known only at run time (the shuttle that brings or takes a unit): what it stands for is the Shuttle
    type; which shuttle it is, the behaviour tree binds as the planner chose."""
    description: str = "A carrier."
    value: ExternalReference = type_reference("Shuttle")


class PlaceSubject(ExecutionSubject):
    """A place a shuttle is sent to, known only at run time: what it stands for is a processing point
    (``lab:ProcessingPoint``, the meaning of such a coordinate in a module's Coordinates: where the module's process acts
    on the container), so a module's base or mount is no place to send a shuttle to; which point it is, the behaviour tree
    binds as the planner chose. A transfer point is no target since vocabulary 0.17: the planar table queues the moves to
    a module's points itself."""
    description: str = "A processing point."
    value: ExternalReference = ExternalReference(key=(Key(type_="GlobalReference", value=f"{LAB}ProcessingPoint"),))


class ServicePointSubject(ExecutionSubject):
    """The line's service point (``lab:ServicePoint``), where a person reaches a carrier; a kind of its own, so no move of
    production is planned to it."""
    description: str = "A service point."
    value: ExternalReference = ExternalReference(key=(Key(type_="GlobalReference", value=f"{LAB}ServicePoint"),))


class ModulePlaceSubject(ExecutionSubject):
    """A place of the line where a module can stand (``lab:ModulePlace``), known only at run time; no point a carrier goes to."""
    description: str = "A place for a module."
    value: ExternalReference = ExternalReference(key=(Key(type_="GlobalReference", value=f"{LAB}ModulePlace"),))


class StoragePlaceSubject(ExecutionSubject):
    """Where the line's modules are kept while they are off it (``lab:StoragePlace``)."""
    description: str = "Where modules are kept."
    value: ExternalReference = ExternalReference(key=(Key(type_="GlobalReference", value=f"{LAB}StoragePlace"),))


class RequirementSubject(ExecutionSubject):
    """What the unit's product requires: a property of one of its required capabilities, whose meaning is the
    reference's (the vial's required ``lab:FillWeight``). Known once the batch is: the behaviour tree binds it, when it
    is built, to the element of the batch's product type with that meaning. A script reads its value (a Range:
    ``{min, max}``)."""
    description: str = "A requirement of the unit's product."
    supplemental_semantic_ids: List[str] = [EXECUTION_SUBJECT_REQUIREMENT]

    @classmethod
    def of(cls, meaning: str, **kwargs) -> "RequirementSubject":
        return cls(value=ExternalReference(key=(Key(type_="GlobalReference", value=meaning),)), **kwargs)


class Subjects(SubmodelElementList):
    """Who takes part, in order; each item says in its display name who it is ("Container in the nest")."""
    id_short: str = "Subjects"
    semantic_id: str = EXECUTION_SUBJECTS
    description: str = "Who takes part, in order."
    type_value_list_element: str = "ReferenceElement"
    semantic_id_list_element: str = EXECUTION_SUBJECT
    item_type: ClassVar = ExecutionSubject
    value: List[Union[SelfSubject, UnitSubject, OccupantSubject, CarrierSubject, PlaceSubject, ServicePointSubject,
                      ModulePlaceSubject, StoragePlaceSubject, RequirementSubject,
                      ExecutionSubject]] = []

Subjects_t: TypeAlias = Subjects  # a field may share the class's id_short

ExecutionSubject_t: TypeAlias = Union[SelfSubject, UnitSubject, OccupantSubject, CarrierSubject, PlaceSubject,
                                      ServicePointSubject, ModulePlaceSubject, StoragePlaceSubject, RequirementSubject, ExecutionSubject]


class SubjectContainer(SubmodelElementCollection):
    """One subject of a capability, as 02020's PropertyContainer is one property: who takes part. A term names it by a reference to
    this container; its display name says who it is ("Shuttle holding it")."""
    semantic_id: str = EXECUTION_SUBJECT_CONTAINER
    description: str = "One subject of the capability."
    Subject: ExecutionSubject_t

SubjectContainer_t: TypeAlias = SubjectContainer  # a field may share the class's id_short


class SubjectSet(SubmodelElementCollection):
    """Who takes part in a capability, each by name, beside its PropertySet (D75)."""
    id_short: str = "SubjectSet"
    semantic_id: str = EXECUTION_SUBJECT_SET
    description: str = "Who takes part in the capability."
    SubjectContainer: Dict[str, SubjectContainer_t] = {}

    @classmethod
    def of(cls, **subjects: ExecutionSubject) -> "SubjectSet":
        """The subjects by name; a subject's display name becomes its container's."""
        return cls(SubjectContainer={name: SubjectContainer(
            display_name=subject.display_name,
            Subject=subject.model_copy(update={"id_short": "Subject", "display_name": None}))
            for name, subject in subjects.items()})


# ── Terms: Fluent, relation, effect ──────────────────────────────────────────

class TermSubject(ReferenceElement):
    id_short: str = "Subject"
    semantic_id: str = EXECUTION_TERM_SUBJECT
    description: str = "The subject whose property the Fluent is about: an item of Subjects."

TermSubject_t: TypeAlias = TermSubject  # a field may share the class's id_short


# The operators of relations and effects, by the name the symbol has in its content dictionary (the reading's "op",
# section 15). A relation or effect carries the symbol's IRI as its supplemental semantic id; `of` takes the name.
CONDITION_OPERATORS = {"eq": OM_EQ, "neq": OM_NEQ, "lt": OM_LT, "leq": OM_LEQ, "gt": OM_GT, "geq": OM_GEQ,
                       "in": OM_IN, "notin": OM_NOTIN, "unchanged": EXEC_UNCHANGED}
EFFECT_OPERATORS = {"assign": EXEC_ASSIGN, "increase": EXEC_INCREASE, "decrease": EXEC_DECREASE,
                    "measured": EXEC_MEASURED, "clear": EXEC_CLEAR, "add": EXEC_ADD, "remove": EXEC_REMOVE}
# the name each operator symbol has in its dictionary: the reading's "op" (section 15 of docs/execution-model.md)
SYMBOL_NAMES = {iri: name for names in (CONDITION_OPERATORS, EFFECT_OPERATORS) for name, iri in names.items()}
# operators with no operand: the node has only its Fluent
UNARY_OPERATORS = frozenset({"unchanged", "measured", "clear"})


class TermValue(Property):
    """A literal operand, in the unit of the property; its valueType is the property's: a number (``xs:double``), a boolean or a
    string. Never ``xs:anyURI`` (draft 9): a vocabulary individual is a ``ValueReference`` to its IRI (``individual``)."""
    id_short: str = "Value"
    semantic_id: str = EXECUTION_TERM_VALUE

TermValue_t: TypeAlias = TermValue  # a field may share the class's id_short


class TermValueReference(ReferenceElement):
    """An operand that is a reference: an element (a ModelReference to an Operation variable, a property of the capability, a
    subject), or a vocabulary individual (draft 9: an ExternalReference with a GlobalReference key holding the IRI, its display
    name the individual's local name: ``lab:InTolerance``, see ``individual``)."""
    id_short: str = "ValueReference"
    semantic_id: str = EXECUTION_TERM_VALUE_REFERENCE

TermValueReference_t: TypeAlias = TermValueReference  # a field may share the class's id_short


# This AAS itself, as the ``first`` of an Argument that reads one of its own elements (resolved when it is built).
THIS_AAS = ModelReference(key=(Key(type_="AssetAdministrationShell", value="{aas_id}"),))


class FormulaArgument(RelationshipElement):
    """One argument of the formula, by position (``$i``) (draft 10): ``first`` whose value it is, ``second`` the element
    read. A subject's element: ``first`` the item of Subjects (or a quantifier's Variable), ``second`` the element in the
    subject's type, mandatory there (``Variables/Knowledge/InnerBottomHeight`` of the LiquidProduct type; a coordinate,
    its absolute pose by the meaning), its meaning as supplemental semantic id. One of this AAS's own (a property of the
    capability, an Operation variable, a step's binding; in a Metric a preference or a total): ``first`` this AAS
    (``THIS_AAS``), ``second`` the element or IRI. Its display name says what it is ("Inner bottom height")."""
    semantic_id: str = EXECUTION_FORMULA_ARGUMENT


class FormulaArguments(SubmodelElementList):
    """The arguments of the formula in order, as Subjects lists the subjects: the formula's ``$0`` is the first item.
    Every item is a RelationshipElement (AASd-108: a list's items are of one model type)."""
    id_short: str = "Arguments"
    semantic_id: str = EXECUTION_FORMULA_ARGUMENTS
    description: str = "What the formula's $0, $1, ... stand for, in order."
    type_value_list_element: str = "RelationshipElement"
    semantic_id_list_element: str = EXECUTION_FORMULA_ARGUMENT
    item_type: ClassVar = FormulaArgument
    value: List[FormulaArgument] = []

FormulaArguments_t: TypeAlias = FormulaArguments  # a field may share the class's id_short


class FormulaText(Property):
    """The formula: infix text over numbers, ``pi``, + - * /, brackets, ``min(...)``, ``max(...)``, ``sqrt(...)`` and ``$i``, the i-th (from
    0) item of the formula's Arguments."""
    id_short: str = "Text"
    semantic_id: str = EXECUTION_FORMULA_TEXT
    value_type: str = "xs:string"

FormulaText_t: TypeAlias = FormulaText  # a field may share the class's id_short


class TermFormula(SubmodelElementCollection):
    """An arithmetic operand (draft 10: a typed quantity): its ``Text`` and its ``Arguments``; what the result is, its
    meaning as supplemental semantic id (``lab:Position``), its unit a ``Unit`` qualifier (``mm``), and its display name
    the quantity's, authored ("Lowest needle position"; "Formula" where the author gave none)."""
    id_short: str = "Formula"
    semantic_id: str = EXECUTION_TERM_FORMULA
    Text: FormulaText_t = FormulaText()
    Arguments: Optional[FormulaArguments_t] = None

TermFormula_t: TypeAlias = TermFormula  # a field may share the class's id_short


class Rate(ReferenceElement):
    """The rate the End effect's change runs at until the end (a FlowRate for a ContentVolume): an Operation
    variable or a property of the capability."""
    id_short: str = "Rate"
    semantic_id: str = EXECUTION_RATE

Rate_t: TypeAlias = Rate  # a field may share the class's id_short


class Fluent(SubmodelElementCollection):
    """A state variable as a term: one property of one subject, the property's meaning its supplemental semantic id
    and the Subject an item of Subjects (or an enclosing quantifier's Variable). It says nothing else. It is the first
    child of a relation or an effect (what the operator applies to) or the operand of one (the other side of the
    comparison), never a condition on its own: a boolean condition is ``Equals(Fluent, True)``. Its display name is the
    property's label (``generate_display_names``), never authored."""
    semantic_id: str = EXECUTION_FLUENT
    Subject: TermSubject_t = TermSubject()


# What a relation or effect applies its operator to besides the Fluent: one operand, in the child ``Term_01``.
Operand = Union[TermValue, TermValueReference, TermFormula, Fluent]


class StateRelation(SubmodelElementCollection):
    """A condition on a Fluent: its operator is the supplemental semantic id (a symbol of OpenMath's relation1 or set1,
    or the lab's ``unchanged``), its children are positional: ``Term_00`` the Fluent and, unless the operator is
    unary (``unchanged``), ``Term_01`` the operand: a ``Value``, a ``ValueReference``, a ``Formula`` (with its
    ``Text`` and ``Arguments``) or another Fluent. For ``in`` and ``notin`` the Fluent is the set and the operand the
    element; where the operand is a requirement subject (bound to a Range), the Fluent is a number within it (D40)."""
    semantic_id: str = EXECUTION_RELATION
    Term_00: Fluent = Fluent()
    Term_01: Optional[Operand] = None

    @classmethod
    def of(cls, op: str, fluent: Fluent, operand=None, **kwargs) -> "StateRelation":
        """The relation by the name its symbol has in its dictionary (``geq``), with an operand (see ``operand_fields``)."""
        return cls(supplemental_semantic_ids=[CONDITION_OPERATORS[op]], Term_00=fluent, **operand_fields(operand), **kwargs)


class StateEffect(SubmodelElementCollection):
    """A change of a Fluent: its operator is the supplemental semantic id (a symbol of the lab's exec-effects),
    its children positional as a relation's: ``Term_00`` the Fluent, ``Term_01`` the operand unless the operator is
    unary (``measured``, ``clear``). An End effect may carry a ``Rate``: the change runs continuously at that rate until the end."""
    semantic_id: str = EXECUTION_EFFECT
    Term_00: Fluent = Fluent()
    Term_01: Optional[Operand] = None
    Rate: Optional[Rate_t] = None

    @classmethod
    def of(cls, op: str, fluent: Fluent, operand=None, rate: Optional[ModelReference] = None, **kwargs) -> "StateEffect":
        return cls(supplemental_semantic_ids=[EFFECT_OPERATORS[op]], Term_00=fluent, **operand_fields(operand),
                   Rate=Rate(value=rate) if rate else None, **kwargs)


_FORMULA_NAME = re.compile(r"(?<![0-9A-Za-z_.$])[A-Za-z_][A-Za-z0-9_]*")
FORMULA_RESERVED = frozenset({"pi", "min", "max", "sqrt"})   # nums1#pi, minmax1#min, minmax1#max, arith1#root


def type_element(type_name: str, *path: str, leaf: str = "SubmodelElementCollection") -> ModelReference:
    """An element of a Type AAS by its idShortPath (``type_element("LiquidProduct", "Variables", "Knowledge",
    "InnerBottomHeight")``): the first segment is the submodel; the last key's type is ``leaf`` (a StateVariable and a
    coordinate are collections)."""
    submodel, *inner = path
    keys = [Key(type_="Submodel", value=f"{TYPE_AAS}{type_name}/submodels/{submodel}")]
    keys += [Key(type_="SubmodelElementCollection", value=name) for name in inner[:-1]]
    if inner:
        keys.append(Key(type_=leaf, value=inner[-1]))
    return ModelReference(key=tuple(keys))


class SubjectElement(NamedTuple):
    """An Argument that reads an element of a subject (draft 10, D39): ``subject`` a reference to the item of Subjects (or a
    quantifier's Variable; ``THIS_AAS`` for an element of the capability's own AAS read with a meaning, such as a
    coordinate's absolute Z), ``element`` the element in the subject's type (``type_element``) or in this AAS, ``meaning``
    what is read: the element's own meaning, or for a coordinate the component of its absolute pose (``lab:AbsoluteZ``)."""
    subject: ModelReference
    element: ModelReference
    meaning: str


class IndexedFormula(NamedTuple):
    """An arithmetic operand as stored: text over ``$0``, ``$1``, ..., the arguments in order (each a (display name,
    reference) pair or a (display name, SubjectElement) pair), and what the result is: its meaning, unit and name."""
    text: str
    arguments: list
    meaning: Optional[str] = None
    unit: Optional[str] = None
    name: Optional[str] = None


class FormulaOperand(NamedTuple):
    """An arithmetic operand as an author writes it: its text over names, and what each name stands for (a reference to
    an element of this AAS, or a ``SubjectElement``). The i-th name of ``arguments`` becomes ``$i`` and its display
    name. ``FormulaOperand.of("2 * Position / Speed", Position=ref, Speed=ref)`` is the same; ``.typed(meaning, unit,
    name)`` says what the result is (draft 10)."""
    text: str
    arguments: dict
    meaning: Optional[str] = None
    unit: Optional[str] = None
    name: Optional[str] = None

    @classmethod
    def of(cls, text: str, **arguments) -> "FormulaOperand":
        return cls(text, arguments)

    def typed(self, meaning: Optional[str] = None, unit: Optional[str] = None, name: Optional[str] = None) -> "FormulaOperand":
        return self._replace(meaning=meaning, unit=unit, name=name)

    def indexed(self) -> IndexedFormula:
        names = list(self.arguments)

        def index(match):
            name = match.group(0)
            if name in FORMULA_RESERVED:
                return name
            if name not in self.arguments:
                raise ValueError(f"{name!r} in {self.text!r} is no argument ({names})")
            return f"${names.index(name)}"

        for name, ref in self.arguments.items():
            if isinstance(ref, tuple) and not isinstance(ref, SubjectElement):
                raise ValueError(f"{name!r}: a subject's property is read through its type (draft 10): a SubjectElement")
        return IndexedFormula(_FORMULA_NAME.sub(index, self.text), list(self.arguments.items()),
                              self.meaning, self.unit, self.name)


def formula_argument(name: str, ref) -> FormulaArgument:
    """One Argument: a SubjectElement, or a reference to an element (or an IRI) of this AAS."""
    if isinstance(ref, SubjectElement):
        return FormulaArgument(display_name={"en": _fit(name)}, first=ref.subject.model_copy(deep=True), second=ref.element,
                               supplemental_semantic_ids=[ref.meaning])
    # A copy: an AAS's ids are resolved in place, and the constant is every AAS's.
    return FormulaArgument(display_name={"en": _fit(name)}, first=THIS_AAS.model_copy(deep=True), second=ref)


def formula_arguments(operand: Union[IndexedFormula, FormulaOperand]) -> FormulaArguments:
    """``Arguments`` of a formula operand: one FormulaArgument for each, with its display name."""
    if isinstance(operand, FormulaOperand):
        operand = operand.indexed()
    return FormulaArguments(value=[formula_argument(name, ref) for name, ref in operand.arguments])


def formula_term(operand: Union[IndexedFormula, FormulaOperand]) -> TermFormula:
    """The Formula SMC of a formula operand: its Text, Arguments, and what the result is."""
    if isinstance(operand, FormulaOperand):
        operand = operand.indexed()
    kwargs = {}
    if operand.meaning:
        kwargs["supplemental_semantic_ids"] = [operand.meaning]
    if operand.unit:
        kwargs["qualifiers"] = [Qualifier(type_="Unit", value=operand.unit, kind="ConceptQualifier")]
    if operand.name:
        kwargs["display_name"] = {"en": _fit(operand.name)}
    return TermFormula(Text=FormulaText(value=operand.text),
                       Arguments=formula_arguments(operand) if operand.arguments else None, **kwargs)


def formula_fields(operand: Union[IndexedFormula, FormulaOperand], formula_key: str = "Formula") -> dict:
    """``{"Formula": TermFormula}`` of a formula operand (a Duration, a Cost, a Metric's objective)."""
    return {formula_key: formula_term(operand)}


def operand_fields(operand) -> dict:
    """The children of a relation or effect for an operand: a TermValue, a reference (to an element or a subject, or to an
    individual's IRI), a FormulaOperand or a Fluent become ``Term_01``; None adds none."""
    if operand is None:
        return {}
    if isinstance(operand, (TermValue, TermValueReference, TermFormula, Fluent)):
        return {"Term_01": operand}
    if isinstance(operand, (ModelReference, ExternalReference)):
        return {"Term_01": TermValueReference(value=operand)}
    return {"Term_01": formula_term(operand)}


def individual(iri: str, **kwargs) -> TermValueReference:
    """A vocabulary individual as an operand (``lab:InTolerance``): a ValueReference holding an ExternalReference to its IRI,
    named by its local name."""
    return TermValueReference(value=ExternalReference(key=(Key(type_="GlobalReference", value=iri),)),
                              display_name={"en": _fit(local_name(iri))}, **kwargs)


def fluent(meaning: Optional[str], subject: ModelReference, **kwargs) -> Fluent:
    """The property ``meaning`` of the subject ``subject`` (a reference to an item of Subjects or a quantifier's Variable)."""
    return Fluent(supplemental_semantic_ids=[meaning] if meaning else [], Subject=TermSubject(value=subject), **kwargs)


def condition(meaning: Optional[str], subject: ModelReference, op: str, operand=None, **kwargs) -> StateRelation:
    """``op`` (the name of a condition operator) applied to the Fluent of ``meaning`` and ``subject``, and the operand."""
    return StateRelation.of(op, fluent(meaning, subject), operand, **kwargs)


def effect(meaning: Optional[str], subject: ModelReference, op: str, operand=None, rate: Optional[ModelReference] = None,
           **kwargs) -> StateEffect:
    return StateEffect.of(op, fluent(meaning, subject), operand, rate=rate, **kwargs)


# ── Connectives ──────────────────────────────────────────────────────────────

class And(SubmodelElementCollection):
    semantic_id: str = EXECUTION_AND
    supplemental_semantic_ids: List[str] = [OM_AND]
    description: str = "All of its terms hold."
    term: Dict[str, "ConditionTerm"] = {}


class Or(SubmodelElementCollection):
    semantic_id: str = EXECUTION_OR
    supplemental_semantic_ids: List[str] = [OM_OR]
    description: str = "At least one of its terms holds."
    term: Dict[str, "ConditionTerm"] = {}


class Not(SubmodelElementCollection):
    semantic_id: str = EXECUTION_NOT
    supplemental_semantic_ids: List[str] = [OM_NOT]
    description: str = "Its one term does not hold."
    term: Dict[str, "ConditionTerm"] = {}


class QuantifiedVariable(ReferenceElement):
    """What a quantifier ranges over, declared by the quantifier itself: an ExternalReference to the semantic id of
    the objects of that kind (as a run-time subject's), with a display name saying which ("Any vial on the tray").
    Atoms in the Body name this element as their Subject, or in an Argument, by a ModelReference to it; it is out of scope
    outside the quantifier. It ranges over the objects of that kind in the problem; the behaviour tree never binds it."""
    id_short: str = "Variable"
    semantic_id: str = EXECUTION_QUANTIFIED_VARIABLE
    description: str = "What the quantifier ranges over: the semantic id of the objects of that kind."
    value: ExternalReference = ExternalReference()

    @classmethod
    def over(cls, meaning: str, **kwargs) -> "QuantifiedVariable":
        return cls(value=ExternalReference(key=(Key(type_="GlobalReference", value=meaning),)), **kwargs)

QuantifiedVariable_t: TypeAlias = QuantifiedVariable  # a field may share the class's id_short


class Body(SubmodelElementCollection):
    id_short: str = "Body"
    semantic_id: str = EXECUTION_BODY
    term: Dict[str, "ConditionTerm"] = {}

Body_t: TypeAlias = Body  # a field may share the class's id_short


class Exists(SubmodelElementCollection):
    """The Body holds for at least one value of the Variable."""
    semantic_id: str = EXECUTION_EXISTS
    supplemental_semantic_ids: List[str] = [OM_EXISTS]
    Variable: QuantifiedVariable_t
    Body: Body_t


class ForAll(SubmodelElementCollection):
    """The Body holds for every value of the Variable."""
    semantic_id: str = EXECUTION_FOR_ALL
    supplemental_semantic_ids: List[str] = [OM_FORALL]
    Variable: QuantifiedVariable_t
    Body: Body_t


ConditionTerm = Union[StateRelation, And, Or, Not, Exists, ForAll]


class EffectAnd(SubmodelElementCollection):
    semantic_id: str = EXECUTION_AND
    supplemental_semantic_ids: List[str] = [OM_AND]
    description: str = "All of its effects apply."
    term: Dict[str, "EffectTerm"] = {}


class EffectBody(SubmodelElementCollection):
    id_short: str = "Body"
    semantic_id: str = EXECUTION_BODY
    term: Dict[str, "EffectTerm"] = {}

EffectBody_t: TypeAlias = EffectBody  # a field may share the class's id_short


class EffectForAll(SubmodelElementCollection):
    """The Body's effects apply for every value of the Variable."""
    semantic_id: str = EXECUTION_FOR_ALL
    supplemental_semantic_ids: List[str] = [OM_FORALL]
    Variable: QuantifiedVariable_t
    Body: EffectBody_t


class WhenCondition(SubmodelElementCollection):
    id_short: str = "Condition"
    semantic_id: str = EXECUTION_WHEN_CONDITION
    term: Dict[str, ConditionTerm] = {}

WhenCondition_t: TypeAlias = WhenCondition  # a field may share the class's id_short


class WhenThen(SubmodelElementCollection):
    id_short: str = "Then"
    semantic_id: str = EXECUTION_WHEN_THEN
    term: Dict[str, "EffectTerm"] = {}

WhenThen_t: TypeAlias = WhenThen  # a field may share the class's id_short


class When(SubmodelElementCollection):
    """A conditional effect: Then applies where Condition holds when the effect applies."""
    semantic_id: str = EXECUTION_WHEN
    supplemental_semantic_ids: List[str] = [EXEC_WHEN]
    Condition: WhenCondition_t
    Then: WhenThen_t


class OutcomeCondition(SubmodelElementCollection):
    """What selects the outcome (D40): conditions on the state after the action, its other End effects applied (the
    Operation's outputs among them). Exactly one outcome's Condition holds."""
    id_short: str = "Condition"
    semantic_id: str = EXECUTION_OUTCOME_CONDITION
    description: str = "What holds after the action where this outcome happened."
    term: Dict[str, ConditionTerm] = {}

OutcomeCondition_t: TypeAlias = OutcomeCondition  # a field may share the class's id_short


def expected_outcome() -> Qualifier:
    """The qualifier of the Outcome that normally happens (D77 (3)): what a plan and a schedule count on until the call has
    answered. It changes nothing when the capability runs."""
    return Qualifier(type_="ExpectedOutcome", value="true", value_type="xs:boolean", kind="ConceptQualifier",
                     semantic_id=EXECUTION_EXPECTED_OUTCOME)


class Outcome(SubmodelElementCollection):
    """One possible outcome and its effects; what it means (in tolerance, out of tolerance) rides as a
    supplemental semantic id. Its ``Condition`` says when it is the one that happened (D40); the qualifier
    ``expected_outcome()`` that it is the one that normally does."""
    semantic_id: str = EXECUTION_OUTCOME
    Condition: Optional[OutcomeCondition_t] = None
    term: Dict[str, "EffectTerm"] = {}

    @property
    def expected(self) -> bool:
        return any(q.semantic_id == EXECUTION_EXPECTED_OUTCOME and q.value == "true" for q in self.qualifiers or ())


class OneOfEffects(SubmodelElementCollection):
    """Exactly one of its outcomes happens; which is known only once the action has ended (FOND oneof). At most one is the
    expected one."""
    semantic_id: str = EXECUTION_ONE_OF
    supplemental_semantic_ids: List[str] = [EXEC_ONE_OF]
    outcome: Dict[str, Outcome] = {}

    @model_validator(mode="after")
    def _one_expected(self):
        if len(expected := [name for name, o in self.outcome.items() if o.expected]) > 1:
            raise ValueError(f"at most one Outcome of a OneOf is the expected one, not {', '.join(expected)}")
        return self


EffectTerm = Union[StateEffect, EffectAnd, EffectForAll, When, OneOfEffects]


# ── Duration ─────────────────────────────────────────────────────────────────

class ExecutionDuration(SubmodelElementCollection):
    """How long the action takes, in seconds: a nominal ``Value``, or a ``Formula`` (its ``Text`` over its ``Arguments``:
    the capability's properties, the call's parameters). Stated where no Rate of an End effect says it; a learned
    duration from the TSDB replaces a nominal one later (D11)."""
    id_short: str = "Duration"
    semantic_id: str = EXECUTION_DURATION
    description: str = "How long the action takes, in seconds."
    Value: Optional[TermValue_t] = None
    Formula: Optional[TermFormula_t] = None

ExecutionDuration_t: TypeAlias = ExecutionDuration  # a field may share the class's id_short


class ExecutionCost(SubmodelElementCollection):
    """What the action costs, in the unit of the goal's metric (draft 2, feature ``action-costs``): a nominal
    ``Value``, or a ``Formula`` over its ``Arguments`` (as Duration's). The goal's Metric sums the Costs of the plan's
    actions through ``total-cost``."""
    id_short: str = "Cost"
    semantic_id: str = EXECUTION_COST
    description: str = "What the action costs, in the unit of the metric."
    Value: Optional[TermValue_t] = None
    Formula: Optional[TermFormula_t] = None

ExecutionCost_t: TypeAlias = ExecutionCost  # a field may share the class's id_short


# ── SkillInvocation ─────────────────────────────────────────────────────────────────────

class CallVariable(ReferenceElement):
    """The input (or InOut) variable of the realizing Operation the operand is sent to."""
    id_short: str = "Variable"
    semantic_id: str = EXECUTION_SKILL_INVOCATION_VARIABLE

CallVariable_t: TypeAlias = CallVariable  # a field may share the class's id_short


class CallInput(SubmodelElementCollection):
    """One input of the call: the Operation's ``Variable`` and its operand, named as a Duration's: a ``Value``, a
    ``ValueReference`` (a subject: its bound value, or its IRI where it is bound to none; a property of the capability;
    an element of this AAS), a ``Formula`` over Arguments, or a ``Fluent`` (the subject's state before the call). With
    the supplemental semantic id ``EXECUTION_SKILL_INVOCATION_UUID`` the input is sent the uuid of the IRI the operand gives."""
    semantic_id: str = EXECUTION_SKILL_INVOCATION_INPUT
    Variable: CallVariable_t
    Value: Optional[TermValue_t] = None
    ValueReference: Optional[TermValueReference] = None
    Formula: Optional[TermFormula_t] = None
    Fluent: Optional["CallFluent"] = None


class CallFluent(Fluent):
    id_short: str = "Fluent"


class CallInputs(SubmodelElementList):
    """The call's inputs, one per input of the realizing Operation, in no order."""
    id_short: str = "Inputs"
    semantic_id: str = EXECUTION_SKILL_INVOCATION_INPUTS
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = EXECUTION_SKILL_INVOCATION_INPUT
    item_type: ClassVar = CallInput
    value: List[CallInput] = []

CallInputs_t: TypeAlias = CallInputs  # a field may share the class's id_short


class CallOutput(ReferenceElement):
    """An output variable of the realizing Operation."""
    id_short: str = "Output"
    semantic_id: str = EXECUTION_SKILL_INVOCATION_OUTPUT

CallOutput_t: TypeAlias = CallOutput  # a field may share the class's id_short


class CallSuccess(SubmodelElementCollection):
    """The call succeeded where the ``Output`` answered the ``Value`` (a PackML command's State ``SUCCESS``)."""
    id_short: str = "Success"
    semantic_id: str = EXECUTION_SKILL_INVOCATION_SUCCESS
    Output: CallOutput_t
    Value: TermValue_t

CallSuccess_t: TypeAlias = CallSuccess  # a field may share the class's id_short


class CallErrorCode(ReferenceElement):
    """The output that answers an error code: 0 is none; any other is the skill's ``SkillError`` with that code (its
    value), and the call failed."""
    id_short: str = "ErrorCode"
    semantic_id: str = EXECUTION_SKILL_INVOCATION_ERROR_CODE

CallErrorCode_t: TypeAlias = CallErrorCode  # a field may share the class's id_short


class SkillInvocation(SubmodelElementCollection):
    """How the behaviour tree calls the realizing skill (D40, replacing D34's Lua Translation): an operand for every input
    of the realizing Operation, and which outputs say whether it succeeded. Without ``Success`` and ``ErrorCode`` the call
    succeeded when the Operation completed. The outputs reach the state through the End effects whose operands they are;
    an Outcome's Condition says which outcome happened."""
    id_short: str = "SkillInvocation"
    semantic_id: str = EXECUTION_SKILL_INVOCATION
    description: str = "How the behaviour tree calls the realizing skill and reads its answer."
    Inputs: Optional[CallInputs_t] = None
    Success: Optional[CallSuccess_t] = None
    ErrorCode: Optional[CallErrorCode_t] = None

    @classmethod
    def of(cls, inputs: Optional[list] = None, success: Optional[tuple] = None, error_code: Optional[ModelReference] = None
           ) -> "SkillInvocation":
        """``inputs``: (the Operation variable's reference, its operand: a TermValue, a reference, a FormulaOperand or a
        Fluent) or, for an input sent the uuid of its operand's IRI, (reference, operand, True); ``success``: (the output's
        reference, the TermValue it answers on success); ``error_code``: the output with the error code."""
        items = [CallInput(Variable=CallVariable(value=variable), **call_operand(operand),
                           supplemental_semantic_ids=[EXECUTION_SKILL_INVOCATION_UUID] if uuid else [])
                 for variable, operand, *flag in (inputs or []) for uuid in [bool(flag and flag[0])]]
        return cls(Inputs=CallInputs(value=items) if items else None,
                   Success=CallSuccess(Output=CallOutput(value=success[0]), Value=success[1]) if success else None,
                   ErrorCode=CallErrorCode(value=error_code) if error_code is not None else None)

SkillInvocation_t: TypeAlias = SkillInvocation  # a field may share the class's id_short


def call_operand(operand) -> dict:
    """The operand of a call's input as its field: ``Value``, ``ValueReference``, ``Formula`` or ``Fluent``."""
    if isinstance(operand, TermValue):
        return {"Value": operand}
    if isinstance(operand, TermValueReference):
        return {"ValueReference": operand}
    if isinstance(operand, (ModelReference, ExternalReference)):
        return {"ValueReference": TermValueReference(value=operand)}
    if isinstance(operand, Fluent):
        return {"Fluent": CallFluent(**{k: getattr(operand, k) for k in ("supplemental_semantic_ids", "Subject")})}
    if isinstance(operand, TermFormula):
        return {"Formula": operand}
    return {"Formula": formula_term(operand)}


# ── Time points ──────────────────────────────────────────────────────────────

class PreTerms(SubmodelElementCollection):
    id_short: str = "Pre"
    semantic_id: str = EXECUTION_PRE
    description: str = "What holds when the action starts."
    term: Dict[str, ConditionTerm] = {}

PreTerms_t: TypeAlias = PreTerms  # a field may share the class's id_short


class InvariantTerms(SubmodelElementCollection):
    id_short: str = "Invariant"
    semantic_id: str = EXECUTION_INVARIANT
    description: str = "What holds while the action runs."
    term: Dict[str, ConditionTerm] = {}

InvariantTerms_t: TypeAlias = InvariantTerms  # a field may share the class's id_short


class PostTerms(SubmodelElementCollection):
    id_short: str = "Post"
    semantic_id: str = EXECUTION_POST
    description: str = "What holds when the action has ended."
    term: Dict[str, ConditionTerm] = {}

PostTerms_t: TypeAlias = PostTerms  # a field may share the class's id_short


class ConditionSet(SubmodelElementCollection):
    id_short: str = "ConditionSet"
    semantic_id: str = EXECUTION_CONDITION_SET
    description: str = "What must hold of the subjects: at the start, throughout, at the end."
    Pre: Optional[PreTerms_t] = None
    Invariant: Optional[InvariantTerms_t] = None
    Post: Optional[PostTerms_t] = None

ConditionSet_t: TypeAlias = ConditionSet  # a field may share the class's id_short


class StartTerms(SubmodelElementCollection):
    id_short: str = "Start"
    semantic_id: str = EXECUTION_START
    description: str = "What changes when the action starts."
    term: Dict[str, EffectTerm] = {}

StartTerms_t: TypeAlias = StartTerms  # a field may share the class's id_short


class DuringTerms(SubmodelElementCollection):
    id_short: str = "During"
    semantic_id: str = EXECUTION_DURING
    description: str = "What is defined while the action runs (assign only)."
    term: Dict[str, EffectTerm] = {}

DuringTerms_t: TypeAlias = DuringTerms  # a field may share the class's id_short


class EndTerms(SubmodelElementCollection):
    id_short: str = "End"
    semantic_id: str = EXECUTION_END
    description: str = "What changes when the action ends."
    term: Dict[str, EffectTerm] = {}

EndTerms_t: TypeAlias = EndTerms  # a field may share the class's id_short


class EffectSet(SubmodelElementCollection):
    id_short: str = "EffectSet"
    semantic_id: str = EXECUTION_EFFECT_SET
    description: str = "What the action changes: as it starts, while it runs, as it ends."
    Start: Optional[StartTerms_t] = None
    During: Optional[DuringTerms_t] = None
    End: Optional[EndTerms_t] = None

EffectSet_t: TypeAlias = EffectSet  # a field may share the class's id_short


# ── Resolve forward references (the term tree is recursive) ──
for _model in (CallInput, SkillInvocation, Subjects, SubjectContainer, SubjectSet, TermFormula, Fluent, StateRelation, StateEffect, And, Or, Not, Body, Exists, ForAll, EffectAnd, EffectBody,
               EffectForAll, WhenCondition, WhenThen, When, OutcomeCondition, Outcome, OneOfEffects, PreTerms, InvariantTerms, PostTerms,
               ConditionSet, StartTerms, DuringTerms, EndTerms, EffectSet):
    _model.model_rebuild()


# ── Display names ────────────────────────────────────────────────────────────
# Draft 8 (section 5.9 of docs/execution-model.md): every node's display name is its own name, generated by the builders,
# never authored and never read by a consumer: a relation, effect, connective or trajectory constraint its symbol as a word
# (``SYMBOL_LABELS``), a Fluent its property's label, a reference the display name of what it references, a literal its value as
# text, a formula "Formula", a structural child (Body, Then, ...) its role. What an author says about a term in words is its
# ``description``. Subjects, quantifier Variables and formula Arguments are named by their author and keep their names.


def local_name(iri: str) -> str:
    """The part of an IRI after its last ``/``, ``#`` or ``:`` (``lab:Stoppered`` is ``Stoppered``)."""
    return iri.rstrip("/#:").replace("#", "/").replace(":", "/").rsplit("/", 1)[-1]


def operator_name(term) -> Optional[str]:
    """The name of the operator symbol a relation or effect carries as a supplemental semantic id."""
    return next((SYMBOL_NAMES[i] for i in term.supplemental_semantic_ids if i in SYMBOL_NAMES), None)


def symbol_label(node) -> Optional[str]:
    """The word of the symbol a node carries as a supplemental semantic id (``Equals``, ``And``, ``Within``)."""
    return next((SYMBOL_LABELS[i] for i in node.supplemental_semantic_ids if i in SYMBOL_LABELS), None)


def _is_formula(operand) -> bool:
    return isinstance(operand, TermFormula)


def name_formula(formula: TermFormula) -> None:
    """A formula keeps the name of its quantity its author gave (draft 10), else "Formula"; its Text and Arguments are named
    by their role, each Argument keeps its author's name."""
    if not (formula.display_name or {}).get("en"):
        _name(formula, "Formula")
    _name(formula.Text, "Text")
    if formula.Arguments is not None:
        _name(formula.Arguments, "Arguments")


def literal_text(literal) -> str:
    """A literal's value as text: ``True``, ``False``, ``0.0``."""
    value = str(literal.value)
    if literal.value_type == "xs:boolean":
        return "True" if value.lower() in ("true", "1") else "False"
    return value


def _fit(name: str) -> str:
    """A display name is at most 128 characters (an AAS name type): a longer one ends in an ellipsis."""
    return name if len(name) <= 128 else name[:127] + "…"


def _name(element, text: str) -> None:
    element.display_name = {"en": _fit(text)}


def name_operands(container) -> None:
    """Name the operand elements of a Duration, a Cost or a Metric (``Value``, ``Formula``); the Arguments' own names stay."""
    if container is None:
        return
    if getattr(container, "Value", None) is not None:
        _name(container.Value, literal_text(container.Value))
    reference = getattr(container, "ValueReference", None)
    if reference is not None and isinstance(reference.value, ExternalReference):      # a Metric's total-time, total-cost
        _name(reference, local_name(reference.value.key[-1].value))
    if getattr(container, "Formula", None) is not None:
        name_formula(container.Formula)


class _Namer:
    """Writes the display names of the terms below one capability, goal, process, event or derivation. ``subjects`` are
    its Subjects; ``roots`` map the idShort path of each group of terms (``("ConditionSet", "Pre")``) to its terms."""

    def __init__(self, subjects: Optional[Subjects], roots: Dict[tuple, Dict[str, object]]):
        self.subjects, self.roots = subjects, roots
        self.variables: Dict[tuple, str] = {}

    # structure ----
    def children(self, term, path: tuple) -> Iterator[tuple]:
        if isinstance(term, (And, Or, Not, EffectAnd)):
            yield from ((t, path + (k,)) for k, t in term.term.items())
        elif isinstance(term, (Exists, ForAll, EffectForAll)):
            yield from ((t, path + ("Body", k)) for k, t in term.Body.term.items())
        elif isinstance(term, When):
            yield from ((t, path + ("Condition", k)) for k, t in term.Condition.term.items())
            yield from ((t, path + ("Then", k)) for k, t in term.Then.term.items())
        elif isinstance(term, OneOfEffects):
            for outcome_id, outcome in term.outcome.items():
                yield from ((t, path + (outcome_id, k)) for k, t in outcome.term.items())

    def walk(self) -> Iterator[tuple]:
        stack = [(t, prefix + (k,)) for prefix, terms in self.roots.items() for k, t in terms.items()]
        while stack:
            term, path = stack.pop()
            yield term, path
            stack.extend(self.children(term, path))

    # what a reference names ----
    def subject_name(self, reference: ModelReference) -> str:
        keys = [k.value for k in reference.key]
        for path in sorted(self.variables, key=len, reverse=True):
            if tuple(keys[-len(path):]) == path:
                return self.variables[path]
        if len(keys) >= 2 and keys[-2] == "SubjectSet" and isinstance(self.subjects, SubjectSet):
            held = self.subjects.SubjectContainer.get(keys[-1])
            return ((held.display_name or {}).get("en") if held else None) or keys[-1]
        if len(keys) >= 2 and keys[-2] == "Subjects" and not isinstance(self.subjects, SubjectSet) and keys[-1].isdigit() and self.subjects is not None:
            index = int(keys[-1])
            if index < len(self.subjects.value):
                item = self.subjects.value[index]
                return (item.display_name or {}).get("en") or f"Subject {index}"
        return keys[-1] if keys else "?"

    def reference_name(self, reference: ModelReference) -> str:
        """A subject's (or a Variable's) display name; else the idShort of the element: a PropertySet value is its property's."""
        keys = [k.value for k in reference.key]
        name = self.subject_name(reference)
        if name != (keys[-1] if keys else "?"):
            return name
        return keys[-2] if keys[-1] == "Value" and len(keys) > 1 else keys[-1]

    # naming ----
    def name_fluent(self, fluent_: Fluent) -> None:
        meaning = fluent_.supplemental_semantic_ids[0] if fluent_.supplemental_semantic_ids else None
        _name(fluent_, local_name(meaning) if meaning else "?")
        if fluent_.Subject.value is not None:
            _name(fluent_.Subject, self.subject_name(fluent_.Subject.value))

    def name_operand(self, term) -> None:
        operand = term.Term_01
        if isinstance(operand, Fluent):
            self.name_fluent(operand)
        elif _is_formula(operand):
            name_formula(operand)
        elif isinstance(operand, TermValueReference):
            if isinstance(operand.value, ExternalReference):                  # an individual: its local name
                _name(operand, local_name(operand.value.key[-1].value))
            elif operand.value is not None:
                _name(operand, self.reference_name(operand.value))
        elif isinstance(operand, TermValue):
            _name(operand, literal_text(operand))

    def name_term(self, term) -> None:
        if isinstance(term, (StateRelation, StateEffect)):
            _name(term, symbol_label(term) or "?")
            self.name_fluent(term.Term_00)
            self.name_operand(term)
            if isinstance(term, StateEffect) and term.Rate is not None and term.Rate.value is not None:
                _name(term.Rate, self.reference_name(term.Rate.value))
            return
        label = symbol_label(term)
        if label:
            _name(term, label)
        if isinstance(term, (Exists, ForAll, EffectForAll)):
            if not term.Variable.display_name:
                _name(term.Variable, "Variable")
            _name(term.Body, "Body")
        elif isinstance(term, When):
            _name(term.Condition, "Condition")
            _name(term.Then, "Then")
        elif isinstance(term, OneOfEffects):
            for outcome in term.outcome.values():
                _name(outcome, local_name(outcome.supplemental_semantic_ids[0]) if outcome.supplemental_semantic_ids else "Outcome")

    def run(self) -> None:
        for term, path in self.walk():                                    # the variables first: a Fluent names them
            if isinstance(term, (Exists, ForAll, EffectForAll)):
                self.variables[path + ("Variable",)] = (term.Variable.display_name or {}).get("en", "Variable")
        for term, _ in self.walk():
            self.name_term(term)


def generate_display_names(subjects: Optional[Subjects], roots: Dict[tuple, Optional[Dict[str, object]]]) -> None:
    """Write the display name of every node below the groups of terms ``roots`` (idShort path of the group -> its ``term``
    dict): the terms, the Fluents, references and operands inside relations and effects, the structural children of
    connectives; the subjects' names being ``subjects``'. Idempotent."""
    _Namer(subjects, {path: terms for path, terms in roots.items() if terms}).run()


def capability_term_groups(relations) -> Dict[tuple, Dict[str, object]]:
    """The groups of terms of a capability's CapabilityRelations by their idShort path."""
    groups: Dict[tuple, Dict[str, object]] = {}
    for set_, phases in ((relations.ConditionSet, ("Pre", "Invariant", "Post")),
                         (relations.EffectSet, ("Start", "During", "End"))):
        for phase in phases:
            terms = getattr(set_, phase, None) if set_ is not None else None
            if terms is not None:
                groups[(set_.id_short, phase)] = terms.term
    return groups


def name_capability_terms(relations, subjects: Optional["SubjectSet"] = None) -> None:
    """Generate the display names of a capability's terms, Duration and Cost (called when its CapabilityRelations is built,
    and again with the ``subjects`` beside it when its container is)."""
    generate_display_names(subjects or relations.Subjects, capability_term_groups(relations))
    name_operands(relations.Duration)
    name_operands(relations.Cost)
