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
    └── Translation              how the behaviour tree calls the realizing skill and reads its answer
        ├── Call                 Lua: call(subjects, properties) -> the Operation's inputs
        └── Reply                Lua: reply(outputs, subjects, properties) -> success or failure, and the outcome

**Subjects** is a list (SML) of ReferenceElements, in order, each with a display name saying who it is (its items
have no idShort; a term references a subject by its index). The value says what the subject is: a ModelReference
to the AAS or element it is where it is one particular asset or place (Self, the resource's own AAS; a component's
AAS; a module's own transfer point), or an ExternalReference to the semantic id of what it stands for where it is
only known at run time (a unit: the asset type of products; a carrier: the asset type of shuttles; a place: a
transfer point; a requirement of the unit's product, ``RequirementSubject``). Who a run-time subject is in a call is
the behaviour tree's: the planner chose it, and the tree binds it (a unit is the IRI its BT instance minted,
``urn:uuid:<uuid>``; a requirement is the element of the batch's product type with that meaning). Bind a subject
to the narrowest element a script needs, never a whole AAS where one element will do.

**Translation** (D34) is what the behaviour tree runs around the call; the DMP never reads it. ``Call`` builds the
inputs of the realizing Operation (the one ``RealizedBy`` names; a capability the tree executes has exactly one)
from the subjects and the capability's properties; ``Reply`` reads the Operation's outputs and says whether the
action succeeded and, where the effects hold a ``OneOf``, which of its outcomes happened. Neither script writes
state: the tree applies the effects the capability declares, for the outcome the reply chose. The scripts are pure
functions in the lab's Lua profile (Lua 5.2, the DMP's sandbox: base functions, ``math``, ``string``, ``table``,
no I/O), over tables the host fills:

- ``subjects[i]``, in this list's order: ``id`` (the bound IRI, or the AAS id or reference of the bound element),
  ``value`` (the value-only form of the bound element where it is a SubmodelElement: a Range is ``{min, max}``),
  ``state`` (the subject's state variables in the store, keyed by meaning IRI; references are IRIs);
- ``properties``: the capability's PropertySet, keyed by meaning IRI (a Range is ``{min, max}``);
- ``outputs``: the Operation's output and InOut variables, keyed by idShort.

``call`` returns a value for every input and InOut it sends, keyed by the Operation's idShorts (a slot with
``AcceptsReference`` may take ``{reference = "<key path>"}`` instead, resolved by the DMP, D27); ``reply`` returns
``{ok = true, outcome = "<Outcome idShort>"}`` (``outcome`` only where there is a OneOf) or
``{ok = false, error = "<SkillError idShort>"}`` (``error`` where the skill's Errors name the failure).

**Duration**, in the CapabilityRelations beside them, says how long the action takes where no Rate of an End
effect does: a nominal value, or an Expression over the capability's properties and the call's parameters. **Cost**
beside it says what the action costs, in the unit of the goal's metric (the same two forms). An Expression may use
min and max (``max(2, Stroke / Speed)``).

**Terms.** A term is an SMC whose semantic id says what it is:

- ``Condition`` / ``Effect``: one property of one subject. The property rides as a supplemental semantic id
  (the lab vocabulary); ``Subject`` references an item of Subjects, or the Variable of an enclosing quantifier; ``Operator`` is the IRI of an operator symbol (``CONDITION_OPERATORS``, ``EFFECT_OPERATORS``; OpenMath's relation1 and set1, the lab's exec-conditions and exec-effects: docs/cd/); the operand is exactly one of ``Value`` (a literal), ``ValueReference`` (a parameter, a property of
  the capability, a subject) or ``Expression`` (below). An End effect may carry a ``Rate``: the change
  runs continuously at that rate until the end.
- ``And``, ``Or``, ``Not``, ``Exists``, ``ForAll`` combine conditions (each carries its symbol, logic1 or quant1, as a supplemental
  semantic id; ``When`` and ``OneOf`` the lab's exec-effects); ``And``, ``ForAll``, ``When`` and
  ``OneOf`` combine effects; they nest freely. Several terms directly under Pre, End, ... all hold (an implicit
  And). A quantifier declares its own ``Variable``: a ReferenceElement inside it whose value is the semantic id of
  what it ranges over, with a display name; atoms in its ``Body`` name it as their ``Subject`` (or as a reference in an Expression) by a
  model reference to that element, and nowhere outside the quantifier.

The classes are named apart from other templates' (``StateCondition``, ``PreTerms``): aas_pydantic reads an
element back as the class its dump names. The idShorts of terms (``Term_00``) carry no meaning and keep them in
order; a term's display name says in words what it states ("Needle at fill depth"). Everything is a reference or a
vocabulary id, so nothing is matched by name, and no text is read: an **Expression** is a tree after MathML Content
(``Apply`` = ``<apply>``, ``Value`` = ``<cn>``, a reference = ``<ci>``, ``Symbol`` = ``<csymbol>``), the operation an OpenMath symbol
(arith1, minmax1, nums1) in the Apply's supplemental semantic id, the arguments its children in order. Its display
name may carry the formula as text for people (generated, never read). What a consumer can evaluate is checked by the
validator of the shared execution package, not here.
"""

from __future__ import annotations

import re
from typing import ClassVar, Dict, List, Optional, TypeAlias, Union

from aas_pydantic import (
    Blob, ExternalReference, Key, ModelReference, Property, ReferenceElement, SubmodelElementCollection,
    SubmodelElementList,
)

from aas_model.constants import (
    EXECUTION_AND, EXECUTION_BODY, EXECUTION_CONDITION, EXECUTION_CONDITION_OPERATOR, EXECUTION_CONDITION_SET,
    EXECUTION_DURING, EXECUTION_EFFECT, EXECUTION_EFFECT_OPERATOR, EXECUTION_EFFECT_SET, EXECUTION_END,
    EXECUTION_EXISTS, EXECUTION_FOR_ALL, EXECUTION_INVARIANT,
    EXECUTION_NOT, EXECUTION_ONE_OF, EXECUTION_OR, EXECUTION_OUTCOME, EXECUTION_POST, EXECUTION_PRE,
    EXECUTION_QUANTIFIED_VARIABLE, EXECUTION_RATE, EXECUTION_START, EXECUTION_SUBJECT, EXECUTION_SUBJECTS,
    EXECUTION_APPLY, EXECUTION_EXPRESSION, EXECUTION_SYMBOL, OM_DIVIDE, OM_MAX, OM_MIN, OM_MINUS, OM_PI, OM_PLUS,
    OM_TIMES, OM_UNARY_MINUS, EXECUTION_TERM_SUBJECT, EXECUTION_TERM_VALUE,
    EXECUTION_TERM_VALUE_REFERENCE, EXECUTION_WHEN, EXECUTION_WHEN_CONDITION, EXECUTION_WHEN_THEN, LAB,
    PRODUCT_ASSET_TYPE, SHUTTLE_ASSET_TYPE, EXECUTION_DURATION, EXECUTION_SUBJECT_REQUIREMENT, EXECUTION_TRANSLATION,
    EXECUTION_TRANSLATION_CALL, EXECUTION_TRANSLATION_REPLY, EXECUTION_COST,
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


class UnitSubject(ExecutionSubject):
    """A unit of a product, known only at run time: what it stands for is the asset type of products; which unit it
    is, is the IRI its behaviour tree instance minted."""
    description: str = "A unit of a product."
    value: ExternalReference = ExternalReference(key=(Key(type_="GlobalReference", value=PRODUCT_ASSET_TYPE),))


class CarrierSubject(ExecutionSubject):
    """A carrier, known only at run time (the shuttle that brings or takes a unit): what it stands for is the asset
    type of shuttles; which shuttle it is, the behaviour tree binds as the planner chose."""
    description: str = "A carrier."
    value: ExternalReference = ExternalReference(key=(Key(type_="GlobalReference", value=SHUTTLE_ASSET_TYPE),))


class PlaceSubject(ExecutionSubject):
    """A place a shuttle stops at to hand a container over, known only at run time: what it stands for is a
    transfer point (``lab:TransferPoint``, the meaning of such a coordinate in a module's Coordinates), so a module's
    base or mount is no place to send a shuttle to; which transfer point it is, the behaviour tree binds as the
    planner chose."""
    description: str = "A transfer point."
    value: ExternalReference = ExternalReference(key=(Key(type_="GlobalReference", value=f"{LAB}TransferPoint"),))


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
    value: List[Union[SelfSubject, UnitSubject, CarrierSubject, PlaceSubject, RequirementSubject, ExecutionSubject]] = []

Subjects_t: TypeAlias = Subjects  # a field may share the class's id_short


# ── Atoms ────────────────────────────────────────────────────────────────────

class TermSubject(ReferenceElement):
    id_short: str = "Subject"
    semantic_id: str = EXECUTION_TERM_SUBJECT
    description: str = "The subject whose property the term is about: an item of Subjects."

TermSubject_t: TypeAlias = TermSubject  # a field may share the class's id_short


# The operators of atoms, by the name the symbol has in its content dictionary (the reading's "op", section 15). The
# Operator's value is the symbol's IRI; `of` takes the name.
CONDITION_OPERATORS = {"eq": OM_EQ, "neq": OM_NEQ, "lt": OM_LT, "leq": OM_LEQ, "gt": OM_GT, "geq": OM_GEQ,
                       "in": OM_IN, "notin": OM_NOTIN, "unchanged": EXEC_UNCHANGED}
EFFECT_OPERATORS = {"assign": EXEC_ASSIGN, "increase": EXEC_INCREASE, "decrease": EXEC_DECREASE,
                    "measured": EXEC_MEASURED, "clear": EXEC_CLEAR, "add": EXEC_ADD, "remove": EXEC_REMOVE}
# the name each operator symbol has in its dictionary: the reading's "op" (section 15 of docs/execution-model.md)
SYMBOL_NAMES = {iri: name for names in (CONDITION_OPERATORS, EFFECT_OPERATORS) for name, iri in names.items()}


class ConditionOperator(Property):
    """How the property compares with the operand: a symbol IRI of OpenMath's relation1 (eq, neq, lt, leq, gt, geq) or
    set1 (in, notin), or the lab's `unchanged` (Invariant only: a lock, nothing else may change the value while the
    action runs). For `in` and `notin` the property is the set and the operand the element: `operand in property`."""
    id_short: str = "Operator"
    semantic_id: str = EXECUTION_CONDITION_OPERATOR
    value_type: str = "xs:anyURI"
    FORM_CHOICES = tuple(CONDITION_OPERATORS.values())

    @classmethod
    def of(cls, name: str, **kwargs) -> "ConditionOperator":
        """The operator by the name its symbol has in its dictionary (``geq``)."""
        return cls(value=CONDITION_OPERATORS[name], **kwargs)

ConditionOperator_t: TypeAlias = ConditionOperator  # a field may share the class's id_short


class EffectOperator(Property):
    """What the effect does to the property: a symbol IRI of the lab's exec-effects dictionary. ``measured``: the value
    becomes known (no operand); ``clear``: the property has no value afterwards (no operand: a station no longer
    occupied); add and remove are for set-valued properties."""
    id_short: str = "Operator"
    semantic_id: str = EXECUTION_EFFECT_OPERATOR
    value_type: str = "xs:anyURI"
    FORM_CHOICES = tuple(EFFECT_OPERATORS.values())

    @classmethod
    def of(cls, name: str, **kwargs) -> "EffectOperator":
        return cls(value=EFFECT_OPERATORS[name], **kwargs)

EffectOperator_t: TypeAlias = EffectOperator  # a field may share the class's id_short


class TermValue(Property):
    """A literal operand, in the unit of the property; its valueType is the property's."""
    id_short: str = "Value"
    semantic_id: str = EXECUTION_TERM_VALUE

TermValue_t: TypeAlias = TermValue  # a field may share the class's id_short


class TermValueReference(ReferenceElement):
    """An operand that is an element: an Operation variable (a parameter), a property of the capability, a
    subject."""
    id_short: str = "ValueReference"
    semantic_id: str = EXECUTION_TERM_VALUE_REFERENCE

TermValueReference_t: TypeAlias = TermValueReference  # a field may share the class's id_short


# ── Expressions ──────────────────────────────────────────────────────────────

class ExprValue(Property):
    """A number in an expression (MathML ``<cn>``), in the unit of the property the term is about."""
    semantic_id: str = EXECUTION_TERM_VALUE
    value_type: str = "xs:double"


class ExprReference(ReferenceElement):
    """A name bound to what it stands for (MathML ``<ci>``: the reference is the binding): an element (a property of
    the capability, a step binding, another capability's Duration), an Operation variable, or a property of a
    subject, referenced as the item of Subjects (or the quantifier's Variable) with the property's meaning as
    supplemental semantic id (the unit's ``lab:InnerBottomHeight``). In a Metric also an ExternalReference to
    ``METRIC_TOTAL_TIME`` or ``METRIC_TOTAL_COST``, or a ModelReference to a Preference."""
    semantic_id: str = EXECUTION_TERM_VALUE_REFERENCE


class ExprSymbol(SubmodelElementCollection):
    """A constant (MathML ``<csymbol>``): no children; which one rides as the supplemental semantic id (``pi``)."""
    semantic_id: str = EXECUTION_SYMBOL

    @classmethod
    def pi(cls) -> "ExprSymbol":
        return cls(supplemental_semantic_ids=[OM_PI])


class ExprApply(SubmodelElementCollection):
    """An operation applied to its arguments (MathML ``<apply>``). The operation is the supplemental semantic id, an
    OpenMath symbol (``OPERATIONS``); the arguments are the children, in order of their idShorts (``Term_00``, ...):
    two or more for plus, times, min and max; exactly two for minus (minuend, subtrahend) and divide (numerator,
    denominator); exactly one for unary_minus. Any argument is an Apply, a Value, a Symbol or a reference."""
    semantic_id: str = EXECUTION_APPLY
    term: Dict[str, "ExprNode"] = {}

    @classmethod
    def of(cls, operation: str, *arguments) -> "ExprApply":
        return cls(supplemental_semantic_ids=[operation], term={f"Term_{i:02d}": a for i, a in enumerate(arguments)})


ExprNode = Union[ExprApply, ExprValue, ExprSymbol, ExprReference]

# the operations (OpenMath symbols) and the key of the canonical reading (section 15 of docs/execution-model.md) for each
OPERATIONS = {OM_PLUS: "+", OM_MINUS: "-", OM_TIMES: "*", OM_DIVIDE: "/", OM_UNARY_MINUS: "neg", OM_MIN: "min", OM_MAX: "max"}


class Expression(SubmodelElementCollection):
    """An arithmetic operand: exactly one node (``Term_00``), the root of a tree of Apply, Value, Symbol and
    references. Its display name may state the formula as text (``NestPosition − RimHeight + InsertDepth``): a generated
    view for people, never read by a consumer. ``from_text`` builds the tree, and that text, at authoring time."""
    id_short: str = "Expression"
    semantic_id: str = EXECUTION_EXPRESSION
    description: str = "An arithmetic operand: one node of a tree."
    term: Dict[str, ExprNode] = {}

    @classmethod
    def from_text(cls, text: str, names: Dict[str, object]) -> "Expression":
        """Authoring only (nothing that reads an AAS parses text): build the tree of ``text`` (numbers, ``pi``, names,
        + - * /, brackets, unary minus, ``min(a, b, ...)`` and ``max(...)``) with each name standing for what ``names``
        gives: a reference, or a (reference, meaning) pair for a property of a subject. Every name must be given and
        used. The display name is the text, tidied."""
        tree, used = _parse(text), set()
        node = _build(tree, names, used)
        if used != set(names):
            raise ValueError(f"names not used in {text!r}: {sorted(set(names) - used)}")
        return cls(display_name={"en": _render(tree)}, term={"Term_00": node})


Expression_t: TypeAlias = Expression  # a field may share the class's id_short


_TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|([A-Za-z_][A-Za-z0-9_]*)|(.))")


def _parse(text: str):
    tokens = [(m.group(1) or m.group(2) or m.group(3), "num" if m.group(1) else "name" if m.group(2) else "op")
              for m in _TOKEN.finditer(text) if (m.group(1) or m.group(2) or m.group(3))]
    pos = [0]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else (None, None)

    def take(expected=None):
        token = peek()
        if token[0] is None or (expected and token[0] != expected):
            raise ValueError(f"formula {text!r}: expected {expected or 'more'} at token {pos[0]}")
        pos[0] += 1
        return token

    def chain(operand, plus: str, minus: str, op_plus: str, op_minus: str):
        left, open_ = operand(), False                 # open_: left is a flat plus/times of this chain
        while peek()[0] in (plus, minus):
            sign = take()[0]
            right = operand()
            if sign == plus:
                if open_:
                    left[1].append(right)
                else:
                    left, open_ = (op_plus, [left, right]), True
            else:
                left, open_ = (op_minus, [left, right]), False
        return left

    def formula():
        return chain(term, "+", "-", "+", "-")

    def term():
        return chain(factor, "*", "/", "*", "/")

    def factor():
        value, kind = take()
        if kind == "num":
            return ("number", float(value))
        if value == "-":
            return ("neg", [factor()])
        if value == "(":
            inner = formula()
            take(")")
            return ("group", inner)
        if kind == "name" and value in ("min", "max") and peek()[0] == "(":
            take("(")
            arguments = [formula()]
            while peek()[0] == ",":
                take()
                arguments.append(formula())
            take(")")
            return (value, arguments)
        if kind == "name":
            return ("pi",) if value == "pi" else ("name", value)
        raise ValueError(f"formula {text!r}: unexpected {value!r}")

    tree = formula()
    if peek()[0] is not None:
        raise ValueError(f"formula {text!r}: unexpected {peek()[0]!r}")
    return tree


_SYMBOLS = {"+": OM_PLUS, "-": OM_MINUS, "*": OM_TIMES, "/": OM_DIVIDE, "neg": OM_UNARY_MINUS, "min": OM_MIN, "max": OM_MAX}


def _build(tree, names: dict, used: set):
    kind = tree[0]
    if kind == "group":
        return _build(tree[1], names, used)
    if kind == "number":
        return ExprValue(value=repr(tree[1]))
    if kind == "pi":
        return ExprSymbol.pi()
    if kind == "name":
        if tree[1] not in names:
            raise ValueError(f"name {tree[1]!r} has no reference")
        used.add(tree[1])
        target = names[tree[1]]
        ref, meaning = target if isinstance(target, tuple) else (target, None)
        return ExprReference(value=ref, supplemental_semantic_ids=[meaning] if meaning else [])
    return ExprApply.of(_SYMBOLS[kind], *(_build(t, names, used) for t in tree[1]))


def _render(tree, parent: int = 0) -> str:
    """The tidied text: − for minus, · for times, π; brackets only where the tree needs them."""
    kind = tree[0]
    if kind == "group":
        return _render(tree[1], parent)
    if kind == "number":
        return f"{tree[1]:g}"
    if kind == "pi":
        return "π"
    if kind == "name":
        return tree[1]
    if kind in ("min", "max"):
        return f"{kind}({', '.join(_render(t) for t in tree[1])})"
    if kind == "neg":
        return "−" + _render(tree[1][0], 3)
    precedence = 1 if kind in ("+", "-") else 2
    symbol = {"+": " + ", "-": " − ", "*": " · ", "/": " / "}[kind]
    # the first argument may be of the same precedence (left-associative); the others must be tighter, or bracketed
    text = symbol.join(_render(t, precedence if i == 0 else precedence + 1) for i, t in enumerate(tree[1]))
    return f"({text})" if precedence < parent else text


class Rate(ReferenceElement):
    """The rate the End effect's change runs at until the end (a FlowRate for a ContentVolume): an Operation
    variable or a property of the capability."""
    id_short: str = "Rate"
    semantic_id: str = EXECUTION_RATE

Rate_t: TypeAlias = Rate  # a field may share the class's id_short


class StateCondition(SubmodelElementCollection):
    """One property of one subject compared with an operand. The property rides as a supplemental semantic id."""
    semantic_id: str = EXECUTION_CONDITION
    Subject: TermSubject_t = TermSubject()
    Operator: ConditionOperator_t = ConditionOperator()
    Value: Optional[TermValue_t] = None
    ValueReference: Optional[TermValueReference_t] = None
    Expression: Optional[Expression_t] = None


class StateEffect(SubmodelElementCollection):
    """One property of one subject changed. The property rides as a supplemental semantic id."""
    semantic_id: str = EXECUTION_EFFECT
    Subject: TermSubject_t = TermSubject()
    Operator: EffectOperator_t = EffectOperator()
    Value: Optional[TermValue_t] = None
    ValueReference: Optional[TermValueReference_t] = None
    Expression: Optional[Expression_t] = None
    Rate: Optional[Rate_t] = None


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
    Atoms in the Body name this element as their Subject, or in a Use, by a ModelReference to it; it is out of scope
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


ConditionTerm = Union[StateCondition, And, Or, Not, Exists, ForAll]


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


class Outcome(SubmodelElementCollection):
    """One possible outcome and its effects; what it means (in tolerance, out of tolerance) rides as a
    supplemental semantic id. The Translation's Reply names the outcome that happened by its idShort."""
    semantic_id: str = EXECUTION_OUTCOME
    term: Dict[str, "EffectTerm"] = {}


class OneOfEffects(SubmodelElementCollection):
    """Exactly one of its outcomes happens; which is known only once the action has ended (FOND oneof)."""
    semantic_id: str = EXECUTION_ONE_OF
    supplemental_semantic_ids: List[str] = [EXEC_ONE_OF]
    outcome: Dict[str, Outcome] = {}


EffectTerm = Union[StateEffect, EffectAnd, EffectForAll, When, OneOfEffects]


# ── Duration ─────────────────────────────────────────────────────────────────

class ExecutionDuration(SubmodelElementCollection):
    """How long the action takes, in seconds: a nominal ``Value``, or an ``Expression`` (over the
    capability's properties, the call's parameters). Stated where no Rate of an End effect says it; a learned
    duration from the TSDB replaces a nominal one later (D11)."""
    id_short: str = "Duration"
    semantic_id: str = EXECUTION_DURATION
    description: str = "How long the action takes, in seconds."
    Value: Optional[TermValue_t] = None
    Expression: Optional[Expression_t] = None

ExecutionDuration_t: TypeAlias = ExecutionDuration  # a field may share the class's id_short


class ExecutionCost(SubmodelElementCollection):
    """What the action costs, in the unit of the goal's metric (draft 2, feature ``action-costs``): a nominal
    ``Value``, or an ``Expression`` (as Duration's). The goal's Metric sums the Costs of the plan's
    actions through ``total-cost``."""
    id_short: str = "Cost"
    semantic_id: str = EXECUTION_COST
    description: str = "What the action costs, in the unit of the metric."
    Value: Optional[TermValue_t] = None
    Expression: Optional[Expression_t] = None

ExecutionCost_t: TypeAlias = ExecutionCost  # a field may share the class's id_short


# ── Translation ──────────────────────────────────────────────────────────────

class TranslationCall(Blob):
    """Lua, ``call(subjects, properties)``: the inputs of the realizing Operation, keyed by its idShorts."""
    id_short: str = "Call"
    semantic_id: str = EXECUTION_TRANSLATION_CALL
    content_type: str = "text/plain"
    description: str = ("How the behaviour tree builds the inputs of the realizing Operation from the subjects and the "
                        "capability's properties. Must contain a \"call(subjects, properties)\" function in Lua.")

TranslationCall_t: TypeAlias = TranslationCall  # a field may share the class's id_short


class TranslationReply(Blob):
    """Lua, ``reply(outputs, subjects, properties)``: success or failure (with the skill error), and the outcome."""
    id_short: str = "Reply"
    semantic_id: str = EXECUTION_TRANSLATION_REPLY
    content_type: str = "text/plain"
    description: str = ("How the behaviour tree reads the realizing Operation's outputs: whether the action succeeded, "
                        "which of its outcomes happened, or which of the skill's errors it failed with. Must contain a "
                        "\"reply(outputs, subjects, properties)\" function in Lua.")

TranslationReply_t: TypeAlias = TranslationReply  # a field may share the class's id_short


class Translation(SubmodelElementCollection):
    """How the behaviour tree calls the realizing skill and reads its answer (D34). Neither script writes state."""
    id_short: str = "Translation"
    semantic_id: str = EXECUTION_TRANSLATION
    description: str = "How the behaviour tree calls the realizing skill and reads its answer."
    Call: TranslationCall_t
    Reply: TranslationReply_t

    @classmethod
    def lua(cls, call: str, reply: str) -> "Translation":
        return cls(Call=TranslationCall(value=call), Reply=TranslationReply(value=reply))

Translation_t: TypeAlias = Translation  # a field may share the class's id_short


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
for _model in (ExprApply, Expression, Translation, Subjects, StateCondition, StateEffect, And, Or, Not, Body, Exists, ForAll, EffectAnd, EffectBody,
               EffectForAll, WhenCondition, WhenThen, When, Outcome, OneOfEffects, PreTerms, InvariantTerms, PostTerms,
               ConditionSet, StartTerms, DuringTerms, EndTerms, EffectSet):
    _model.model_rebuild()
