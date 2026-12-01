"""The lab's OpenMath content dictionaries (``docs/cd/*.ocd``) and the symbols the templates use (draft 4 of
``docs/execution-model.md``, 5.4): every symbol of the constants is defined in a dictionary with a role, every definition
has a constant, and every connective of the fixtures carries its symbol beside its structure."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from aas_model import constants as c
from aas_model.submodel_templates.execution import CONDITION_OPERATORS, EFFECT_OPERATORS

ROOT = Path(__file__).resolve().parents[1]
CD_NS = "{http://www.openmath.org/OpenMathCD}"
ROLES = {"application", "binder", "constant", "attribution", "semantic-attribution", "error"}
OWN = {"exec-conditions": {"unchanged"},
       "exec-effects": {"assign", "increase", "decrease", "measured", "clear", "add", "remove", "when", "oneOf"},
       "exec-temporal": {"always", "sometime", "atMostOnce", "sometimeBefore", "sometimeAfter", "within"},
       "exec-metric": {"minimize", "maximize"}}


def _definitions(cd: str) -> dict:
    root = ET.parse(ROOT / "docs" / "cd" / f"{cd}.ocd").getroot()
    assert root.tag == f"{CD_NS}CD" and root.findtext(f"{CD_NS}CDName") == cd
    assert root.findtext(f"{CD_NS}CDBase") == c.CD_BASE
    definitions = {d.findtext(f"{CD_NS}Name"): d for d in root.iter(f"{CD_NS}CDDefinition")}
    for name, definition in definitions.items():
        assert definition.findtext(f"{CD_NS}Role") in ROLES, name
        assert (definition.findtext(f"{CD_NS}Description") or "").strip(), f"{cd}#{name} has no description"
    return definitions


@pytest.mark.parametrize("cd", sorted(OWN))
def test_each_own_dictionary_defines_exactly_its_symbols(cd):
    assert set(_definitions(cd)) == OWN[cd]


def test_the_constants_name_the_symbols_of_the_dictionaries_and_of_openmath():
    own = {f"{c.CD_BASE}/{cd}#{name}" for cd, names in OWN.items() for name in names}
    constants = {v for k, v in vars(c).items() if k.startswith("EXEC_") and isinstance(v, str) and v.startswith(c.CD_BASE)}
    assert constants == own
    assert {c.OM_EQ, c.OM_GEQ, c.OM_IN, c.OM_AND, c.OM_FORALL} == {f"{c.OPENMATH}{x}" for x in (
        "relation1#eq", "relation1#geq", "set1#in", "logic1#and", "quant1#forall")}


@pytest.mark.parametrize("cd", sorted(OWN))
def test_each_own_symbol_gives_its_display_name_word_as_the_table_of_the_constants_has_it(cd):
    for name, definition in _definitions(cd).items():
        word = c.SYMBOL_LABELS[f"{c.CD_BASE}/{cd}#{name}"]
        assert definition.findtext(f"{CD_NS}Description").startswith(f"Display name: {word}. "), f"{cd}#{name}"


def test_the_label_table_covers_every_symbol_the_templates_use():
    from aas_model.submodel_templates.execution import CONDITION_OPERATORS, EFFECT_OPERATORS

    symbols = {*CONDITION_OPERATORS.values(), *EFFECT_OPERATORS.values(), c.OM_AND, c.OM_OR, c.OM_NOT, c.OM_EXISTS, c.OM_FORALL,
               c.EXEC_WHEN, c.EXEC_ONE_OF, c.EXEC_ALWAYS, c.EXEC_SOMETIME, c.EXEC_AT_MOST_ONCE, c.EXEC_SOMETIME_BEFORE,
               c.EXEC_SOMETIME_AFTER, c.EXEC_WITHIN, c.EXEC_MINIMIZE, c.EXEC_MAXIMIZE}
    assert set(c.SYMBOL_LABELS) == symbols
    assert c.SYMBOL_LABELS[c.OM_GEQ] == "GreaterOrEqual" and c.SYMBOL_LABELS[c.EXEC_ONE_OF] == "OneOf"
    assert len(set(c.SYMBOL_LABELS.values())) == len(c.SYMBOL_LABELS)                  # a word names one symbol


def test_every_operator_is_a_symbol_named_as_in_its_dictionary():
    for name, iri in {**CONDITION_OPERATORS, **EFFECT_OPERATORS}.items():
        assert iri.rsplit("#", 1)[1] == name


def _elements(nodes):
    for node in nodes:
        yield node
        yield from _elements(node.get("value") if isinstance(node.get("value"), list) else [])
        if node.get("modelType") == "SubmodelElementCollection":
            yield from _elements(node.get("value", []))


def _semantic(node) -> str | None:
    keys = (node.get("semanticId") or {}).get("keys") or []
    return keys[0]["value"] if keys else None


def test_every_connective_and_constraint_of_the_fixtures_carries_its_symbol():
    symbols = {c.EXECUTION_AND: c.OM_AND, c.EXECUTION_OR: c.OM_OR, c.EXECUTION_NOT: c.OM_NOT, c.EXECUTION_EXISTS: c.OM_EXISTS,
               c.EXECUTION_FOR_ALL: c.OM_FORALL, c.EXECUTION_WHEN: c.EXEC_WHEN, c.EXECUTION_ONE_OF: c.EXEC_ONE_OF,
               c.GOAL_CONSTRAINT_ALWAYS: c.EXEC_ALWAYS, c.GOAL_CONSTRAINT_SOMETIME: c.EXEC_SOMETIME,
               c.GOAL_CONSTRAINT_AT_MOST_ONCE: c.EXEC_AT_MOST_ONCE, c.GOAL_CONSTRAINT_SOMETIME_BEFORE: c.EXEC_SOMETIME_BEFORE,
               c.GOAL_CONSTRAINT_SOMETIME_AFTER: c.EXEC_SOMETIME_AFTER, c.GOAL_CONSTRAINT_WITHIN: c.EXEC_WITHIN}
    seen = set()
    for path in sorted((ROOT / "tests" / "fixtures" / "execution").glob("*/aas.json")):
        environment = json.loads(path.read_text(encoding="utf-8"))
        stack = list(environment["submodels"])
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                symbol = symbols.get(_semantic(node))
                if symbol:
                    seen.add(symbol)
                    carried = [k["value"] for r in node.get("supplementalSemanticIds", []) for k in r["keys"]]
                    assert symbol in carried, f"{path.parent.name}: {node.get('idShort')} lacks {symbol}"
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
    assert seen == set(symbols.values())          # the fixtures use every connective and every constraint


def test_every_objective_of_the_fixtures_carries_minimize_or_maximize_and_both_occur():
    seen = []
    for path in sorted((ROOT / "tests" / "fixtures" / "execution").glob("*/aas.json")):
        stack = list(json.loads(path.read_text(encoding="utf-8"))["submodels"])
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                if _semantic(node) == c.METRIC_OBJECTIVE:
                    carried = [k["value"] for r in node.get("supplementalSemanticIds", []) for k in r["keys"]]
                    assert len(carried) == 1 and carried[0] in (c.EXEC_MINIMIZE, c.EXEC_MAXIMIZE), f"{path.parent.name}"
                    assert node["idShort"] in ("Minimize", "Maximize")
                    seen.append(carried[0])
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
    assert set(seen) == {c.EXEC_MINIMIZE, c.EXEC_MAXIMIZE}
