"""A reference evaluation of a capability's SkillInvocation (D40, docs/execution-model.md section 9): what the behaviour tree sends
the realizing Operation, and how it reads the answer. The behaviour tree (bt-controller) does the same; this is how the
tests check that each SkillInvocation of the lab's resources means what its comments say.

``subjects`` as the tree binds them, in the order of Subjects: ``{"id": IRI, "value": the bound element's value (a
number, a Range as {"min", "max"}) or absent, "state": {meaning IRI: value}}``. ``outputs`` by the Operation's idShorts.
"""
from __future__ import annotations

import math
import re

from basyx.aas import model

from aas_model.constants import EXEC_ASSIGN, EXECUTION_SKILL_INVOCATION_UUID, OM_IN, OM_NOTIN


class Unknown(Exception):
    """An operand the state does not give: the call cannot be made (or the outcome not decided)."""


def _sids(element) -> list[str]:
    return [k.value for r in element.supplemental_semantic_id for k in r.key]


def _child(element, id_short):
    return next((c for c in element.value if c.id_short == id_short), None)


def _typed(prop: model.Property):
    value = prop.value
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value


def _subject_index(reference, store) -> int | None:
    keys = reference.key
    if len(keys) >= 2 and keys[-2].value == "Subjects" and keys[-1].value.isdigit():
        return int(keys[-1].value)
    if len(keys) >= 2 and keys[-2].value == "SubjectSet":                   # by name (D75): its place in the set
        return [s.id_short for s in reference.resolve(store).parent.value].index(keys[-1].value)
    return None


def subject_references(container) -> list:
    """The ReferenceElements of a capability's subjects, in order: of its SubjectSet (D75), or its relations' Subjects."""
    named = _child(container, "SubjectSet")
    if named is not None:
        return [s.get_referable("Subject") for s in named.value]
    return list(container.get_referable(["CapabilityRelations", "Subjects"]).value)


class Evaluation:
    def __init__(self, relations, store, subjects: list[dict], outputs: dict | None = None, planned: dict | None = None):
        """``planned``: the values the plan gives inputs (by the Operation's idShorts), sent as given: what the planner resolved
        and the tree cannot (a coordinate's absolute position), or an output handed on through the blackboard."""
        self.relations, self.store, self.subjects, self.outputs = relations, store, subjects, outputs or {}
        self.planned = planned or {}
        self.state = [dict(s.get("state") or {}) for s in subjects]

    # ── operands ──
    def reference(self, reference):
        if isinstance(reference, model.ExternalReference):
            return reference.key[0].value                                   # an individual's IRI
        index = _subject_index(reference, self.store)
        if index is not None:
            subject = self.subjects[index]
            return subject["value"] if "value" in subject else subject["id"]
        if reference.key[-2].type == model.KeyTypes.OPERATION if len(reference.key) > 1 else False:
            name = reference.key[-1].value
            if name not in self.outputs:
                raise Unknown(f"the output {name} is not answered")
            return self.outputs[name]
        element = reference.resolve(self.store)
        if isinstance(element, model.Range):
            return {"min": float(element.min), "max": float(element.max)}
        return _typed(element)

    def fluent(self, fluent):
        index = _subject_index(_child(fluent, "Subject").value, self.store)
        meaning = _sids(fluent)[0]
        if meaning not in self.state[index]:
            raise Unknown(f"subject {index} has no {meaning}")
        return self.state[index][meaning]

    def formula(self, formula):
        arguments = _child(formula, "Arguments")
        values = []
        for argument in (arguments.value if arguments is not None else []):
            index = _subject_index(argument.first, self.store) if isinstance(argument.first, model.ModelReference) else None
            if index is not None:                                        # a subject's element, by its meaning
                meaning = (_sids(argument) or [None])[0]
                if meaning not in self.state[index]:
                    raise Unknown(f"subject {index} has no {meaning}")
                values.append(self.state[index][meaning])
            else:
                values.append(self.reference(argument.second))
        text = re.sub(r"\$(\d+)", lambda m: f"({float(values[int(m.group(1))])!r})", _child(formula, "Text").value)
        return float(eval(text, {"__builtins__": {}}, {"min": min, "max": max, "sqrt": math.sqrt, "pi": math.pi}))

    def operand(self, holder, names=("Value", "ValueReference", "Formula", "Fluent", "Term_01")):
        for name in names:
            element = _child(holder, name)
            if element is None:
                continue
            if isinstance(element, model.Property):
                return _typed(element)
            if isinstance(element, model.ReferenceElement):
                return self.reference(element.value)
            if _child(element, "Text") is not None:
                return self.formula(element)
            return self.fluent(element)
        raise AssertionError(f"{holder.id_short}: no operand")

    # ── the call ──
    def call(self) -> dict:
        """The inputs the call sends, by the Operation's idShorts."""
        sent = {}
        inputs = _child(_child(self.relations, "SkillInvocation"), "Inputs")
        for item in (inputs.value if inputs is not None else []):
            name = _child(item, "Variable").value.key[-1].value
            if name in self.planned:
                sent[name] = self.planned[name]
                continue
            value = self.operand(item)
            if EXECUTION_SKILL_INVOCATION_UUID in _sids(item):
                match = re.match(r"^urn:uuid:(.+)$", str(value))
                if not match:
                    raise Unknown(f"not a unit IRI: {value}")
                value = match.group(1)
            sent[_child(item, "Variable").value.key[-1].value] = value
        return sent

    def reply(self, errors: dict[str, str]) -> dict:
        """{"ok": True, "outcome"?: ...} or {"ok": False, "error"?: ...}; ``errors`` the skill's: code -> idShort."""
        call = _child(self.relations, "SkillInvocation")
        code = _child(call, "ErrorCode")
        if code is not None:
            answered = self.outputs.get(code.value.key[-1].value, 0)
            if int(answered) != 0:
                return {"ok": False, **({"error": errors[str(int(answered))]} if str(int(answered)) in errors else {})}
        success = _child(call, "Success")
        if success is not None and self.outputs.get(_child(success, "Output").value.key[-1].value) != \
                _typed(_child(success, "Value")):
            return {"ok": False}
        outcomes = self.end()
        if not outcomes:
            return {"ok": True}
        held = [o.id_short for o in outcomes if all(self.holds(t) for t in _child(o, "Condition").value)]
        if len(held) != 1:
            raise AssertionError(f"{len(held)} outcomes hold: {held}")
        return {"ok": True, "outcome": held[0]}

    def end(self) -> list:
        """Apply the End effects that assign (the outputs reach the state); the Outcomes of a OneOf among them."""
        outcomes = []
        end = _child(_child(self.relations, "EffectSet"), "End")
        for term in (end.value if end is not None else []):
            if _child(term, "Term_00") is None:
                outcomes.extend(o for o in term.value)                     # a OneOf
                continue
            if _sids(term)[0] == EXEC_ASSIGN and _child(term, "Term_01") is not None:
                fluent = _child(term, "Term_00")
                index = _subject_index(_child(fluent, "Subject").value, self.store)
                try:
                    self.state[index][_sids(fluent)[0]] = self.operand(term, ("Term_01",))
                except Unknown:
                    pass
        return outcomes

    def holds(self, relation) -> bool:
        op = _sids(relation)[0]
        left, right = self.fluent(_child(relation, "Term_00")), self.operand(relation, ("Term_01",))
        if op in (OM_IN, OM_NOTIN):
            # A Range operand (a requirement bound to one): the Fluent's value lies within it; else the Fluent is the set.
            inside = right["min"] <= left <= right["max"] if isinstance(right, dict) else right in left
            return inside if op == OM_IN else not inside
        if isinstance(right, dict):                         # draft 13: below a Range's min, above its max
            return {"lt": left < right["min"], "gt": left > right["max"]}[op.rsplit("#", 1)[1]]
        return {"eq": left == right, "neq": left != right, "lt": left < right, "leq": left <= right,
                "gt": left > right, "geq": left >= right}[op.rsplit("#", 1)[1]]
