"""The shared execution fixtures (``tests/fixtures/execution/``, section 15 of ``docs/execution-model.md``): every one has
the AAS ``build.py`` writes and the reading (or the findings) written by hand, and the reading is well-formed. The reader
and validator that the fixtures test come later; nothing here reads an AAS but BaSyx."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest
from basyx.aas import model
from basyx.aas.adapter.json import read_aas_json_file

FIXTURES = Path(__file__).parent / "fixtures" / "execution"
SPEC = Path(__file__).resolve().parents[1] / "docs" / "execution-model.md"
NAMES = sorted(p.name for p in FIXTURES.iterdir() if p.is_dir() and p.name != "__pycache__")
LAB, FIXTURE_NS = "https://smartproductionlab.aau.dk/semantics/", "urn:fixture:"


def _build_module():
    spec = importlib.util.spec_from_file_location("execution_fixtures_build", FIXTURES / "build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _spec_section(heading: str) -> str:
    text = SPEC.read_text(encoding="utf-8")
    start = text.index(heading)
    end = text.find("\n## ", start + 1)
    return text[start:end if end > 0 else None]


def _finding_codes() -> dict[str, str]:
    """Section 11's table: each code and its severity (the first word of its column)."""
    rows = re.findall(r"^\| `([a-z]+\.[a-z-]+)` \| (error|warning)", _spec_section("## 11. Validation rules"), re.M)
    return dict(rows)


def _graph_codes() -> dict[str, str]:
    """Section 17.8's table: each code of the process graph and its severity."""
    section = _spec_section("## 17. The process graph")
    return dict(re.findall(r"^\| `(graph\.[a-z-]+)` \| (error|warning)", section.split("### 17.8")[1], re.M))


# The graph's codes the reader reports; the others need the resources (17.8).
READER_GRAPH_CODES = {"graph.leaf", "graph.precedes", "graph.cycle", "graph.guard", "graph.guard-condition",
                      "graph.binding", "graph.join", "graph.relation"}


def _features() -> set[str]:
    """Section 12's first table: the features, in its first column."""
    table = _spec_section("## 12. Features and consumer profiles").split("| Consumer |")[0]
    return {name for row in re.findall(r"^\|([^|]+)\|", table, re.M) for name in re.findall(r"`([a-z-]+)`", row)}


def _load(name: str, file: str):
    return json.loads((FIXTURES / name / file).read_text(encoding="utf-8"))


# ── aas.json ─────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_build_script_writes_every_checked_in_aas_json_again(tmp_path):
    build = _build_module()
    written = build.write(tmp_path)
    assert sorted(p.parent.name for p in written) == [n for n in NAMES], "a fixture without a builder, or the reverse"
    for path in written:
        assert path.read_text(encoding="utf-8") == (FIXTURES / path.parent.name / "aas.json").read_text(encoding="utf-8"), (
            f"{path.parent.name}/aas.json is not what build.py writes: run python tests/fixtures/execution/build.py")


@pytest.mark.parametrize("name", NAMES)
def test_every_aas_json_reads_back_with_the_basyx_deserializer(name):
    with (FIXTURES / name / "aas.json").open(encoding="utf-8") as f:
        store = read_aas_json_file(f, failsafe=False)
    shells = [o for o in store if isinstance(o, model.AssetAdministrationShell)]
    assert shells and all(s.id.startswith(f"https://smartproductionlab.aau.dk/aas/fixtures/{name}") for s in shells)
    for shell in shells:
        for reference in shell.submodel:
            assert reference.resolve(store) is not None


# ── the files each fixture holds ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("name", NAMES)
def test_every_fixture_has_its_aas_and_its_expected_reading(name):
    assert (FIXTURES / name / "aas.json").is_file() and (FIXTURES / name / "expected.json").is_file()
    assert re.fullmatch(r"[a-dg]\d\d-[a-z0-9-]+", name)


def _code_of(name: str) -> str:
    """The code a group D fixture is named after: ``d<nn>-<code, dots as dashes>[-<variant>]``, found among the codes."""
    rest = name.split("-", 1)[1]
    found = [code for code in _finding_codes() if rest == code.replace(".", "-") or rest.startswith(code.replace(".", "-") + "-")]
    assert found, f"{name} is named after no code of section 11"
    return max(found, key=len)


def test_the_groups_are_there():
    groups = {name[0] for name in NAMES}
    assert groups == {"a", "b", "c", "d", "g"}
    graph = {name.split("-", 2)[2] for name in NAMES if re.fullmatch(r"g1\d-.*", name)}
    graph = {rest.removesuffix("-reference") for rest in graph}                      # g18 a variant of graph.binding
    assert {f"graph.{rest}" for rest in graph} == READER_GRAPH_CODES <= set(_graph_codes())
    covered = {_code_of(name) for name in NAMES if name.startswith("d")}
    assert covered == set(_finding_codes()) - {"level.derived"}                          # every code but level.derived


def test_duration_cost_and_metric_carry_a_semantic_id_of_their_own():
    from aas_model import constants as c

    def semantic_ids(fixture: str) -> dict:
        found, stack = {}, list(_load(fixture, "aas.json")["submodels"])
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                if node.get("modelType") == "SubmodelElementCollection" and (node.get("semanticId") or {}).get("keys"):
                    found[node["idShort"]] = node["semanticId"]["keys"][0]["value"]
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
        return found

    assert semantic_ids("a13-duration-value")["Duration"] == c.EXECUTION_DURATION
    assert semantic_ids("a16-cost-value")["Cost"] == c.EXECUTION_COST
    assert semantic_ids("c07-goal-metric")["Metric"] == c.GOAL_METRIC


def test_the_codes_and_features_are_read_from_the_specification():
    # draft 10 adds reference.type-element, reference.meaning and declaration.type (a warning); draft 25 structure.expected-outcome
    assert len(_finding_codes()) == 44 and _finding_codes()["level.incomplete"] == "warning"
    assert _finding_codes()["declaration.type"] == "warning" and _finding_codes()["reference.type-element"] == "error"
    assert len(_features()) == 19 and {"non-deterministic", "action-costs", "trajectory-constraints", "preferences", "metric",
                                       "processes", "events", "derived"} <= _features()


@pytest.mark.parametrize("name", [n for n in NAMES if n.startswith("d")])
def test_an_invalid_fixture_states_exactly_one_finding_named_after_its_code(name):
    expected = _load(name, "expected.json")
    assert set(expected) == {"findings"} and len(expected["findings"]) == 1
    (finding,) = expected["findings"]
    assert _code_of(name) == finding["code"]
    assert _finding_codes()[finding["code"]] == finding["severity"]


@pytest.mark.parametrize("name", NAMES)
def test_a_fixture_with_its_own_vocabulary_has_it_in_the_fixture_namespace(name):
    uses_fixture_terms = FIXTURE_NS.replace("urn:", "") in (FIXTURES / name / "expected.json").read_text(encoding="utf-8")
    vocabulary = FIXTURES / name / "vocabulary.ttl"
    assert vocabulary.is_file() == uses_fixture_terms
    if vocabulary.is_file():
        rdflib = pytest.importorskip("rdflib")
        graph = rdflib.Graph().parse(vocabulary)
        lab = rdflib.Namespace(LAB)
        subjects = {s for s in graph.subjects(lab.cardinality, None)}
        assert subjects and all(str(s).startswith(FIXTURE_NS) for s in subjects)
        assert all((s, lab.valueType, None) in graph for s in subjects)


# ── expected.json: the canonical reading of section 15 ──────────────────────────────────────────────────────

CONDITION_OPERATORS = {"eq", "neq", "lt", "leq", "gt", "geq", "in", "notin", "unchanged"}   # the names in the dictionaries
EFFECT_OPERATORS = {"assign", "increase", "decrease", "measured", "clear", "add", "remove"}
NO_OPERAND = {"unchanged", "measured", "clear"}
KINDS = {"observed", "asserted", "derived"}
CAPABILITY_KEYS = {"aas", "meaning", "subjects", "pre", "invariant", "post", "start", "during", "end", "duration",
                   "features"}
CAPABILITY_OPTIONAL = {"cost"}                                                 # draft 2: absent where none is stated
GOAL_KEYS, GOAL_OPTIONAL = {"aas", "subjects", "condition"}, {"constraints", "preferences", "metric", "features"}
CONSTRAINT_KINDS = {"always": {"condition"}, "sometime": {"condition"}, "atMostOnce": {"condition"},
                    "sometimeBefore": {"trigger", "witness"}, "sometimeAfter": {"trigger", "witness"},
                    "within": {"time", "condition"}}
DYNAMICS_KEYS = {"aas", "kind", "subjects", "condition", "effects", "features"}
METRIC_USES = {"metric": {"total-time", "total-cost"}}
KNOWLEDGE_KEYS = {"aas", "subject", "property", "valueType", "cardinality", "initial", "kind"}
OPERATORS_OF_AST = {"+", "-", "*", "/"}
FUNCTIONS_OF_AST = {"min", "max", "sqrt"}


class Malformed(AssertionError):
    pass


def _check(condition: bool, message: str):
    if not condition:
        raise Malformed(message)


def _iri(value, where: str):
    _check(isinstance(value, str) and value, f"{where}: an IRI is a non-empty string")
    _check(not value.startswith((LAB, FIXTURE_NS)), f"{where}: write {value} with its prefix (lab:, fixture:)")


def _one_key(value, allowed: set, where: str) -> tuple:
    _check(isinstance(value, dict) and len(value) == 1 and set(value) <= allowed,
           f"{where}: one of {sorted(allowed)}, not {value!r}")
    return next(iter(value.items()))


def _ast(value, used: set, where: str):
    key, body = _one_key(value, {"number", "pi", "argument", "neg"} | OPERATORS_OF_AST | FUNCTIONS_OF_AST, where)
    if key in FUNCTIONS_OF_AST:
        if key == "sqrt":
            _check(isinstance(body, list) and len(body) == 1, f"{where}: sqrt has one argument")
        else:
            _check(isinstance(body, list) and len(body) >= 2, f"{where}: {key} has two arguments or more")
        for part in body:
            _ast(part, used, where)
    elif key == "number":
        _check(isinstance(body, float), f"{where}: a number is a float")
    elif key == "pi":
        _check(body is True, f"{where}: pi is true")
    elif key == "argument":
        _check(isinstance(body, int) and not isinstance(body, bool) and body >= 0, f"{where}: an argument is an index")
        used.add(body)
    elif key == "neg":
        _ast(body, used, where)
    else:
        _check(isinstance(body, list) and len(body) == 2, f"{where}: {key} has two operands")
        for part in body:
            _ast(part, used, where)


def _operand(value, where: str, subjects: int, variables: set, uses: bool = False, metric: bool = False,
             fluent: bool = False):
    if uses and isinstance(value, dict) and set(value) == {"element", "property"}:
        # draft 10: an element of this AAS read with a meaning (a coordinate's absolute Z)
        _check(isinstance(value["element"], str) and value["element"], f"{where}: an element path")
        _iri(value["property"], where)
        return
    key, body = _one_key(value, {"number", "boolean", "string", "iri", "subject", "variable", "parameter", "element",
                                 "state", "static", "formula", "metric", "violations", "fluent"}, where) \
        if "formula" not in value else ("formula", None)
    if key == "formula":
        # draft 10: a formula may say what its result is (its meaning, its unit)
        _check({"formula", "arguments"} <= set(value) <= {"formula", "arguments", "meaning", "unit"},
               f"{where}: a formula has its arguments")
        if "meaning" in value:
            _iri(value["meaning"], where)
        _check(isinstance(value.get("unit", ""), str), f"{where}: a unit")
        used: set = set()
        _ast(value["formula"], used, where)
        _check(isinstance(value["arguments"], list) and used == set(range(len(value["arguments"]))),
               f"{where}: the {len(value['arguments'])} arguments are not the indexes {sorted(used)} the formula uses")
        for index, use in enumerate(value["arguments"]):
            _check("formula" not in use, f"{where}: an argument is no formula")
            _operand(use, f"{where}/{index}", subjects, variables, uses=True, metric=metric)
        return
    {"fluent": lambda: (_check(fluent, f"{where}: a fluent operand is for a relation's or effect's second argument"),
                        _fluent(value, where, subjects, variables)),
     "number": lambda: _check(isinstance(body, float), f"{where}: a number is a float"),
     "boolean": lambda: _check(isinstance(body, bool), f"{where}: a boolean"),
     "string": lambda: _check(isinstance(body, str), f"{where}: a string"),
     "iri": lambda: _iri(body, where),
     "subject": lambda: _check(isinstance(body, int) and not isinstance(body, bool) and 0 <= body < subjects,
                               f"{where}: subject {body!r} is not one of the {subjects} subjects"),
     "variable": lambda: _check(body in variables, f"{where}: variable {body!r} is not in scope"),
     "parameter": lambda: _check(isinstance(body, dict) and set(body) == {"operation", "variable"}
                                 and all(isinstance(x, str) for x in body.values()), f"{where}: a parameter"),
     "element": lambda: _check(isinstance(body, str) and body, f"{where}: an element path"),
     "state": lambda: _subject_element(body, where, subjects, uses),
     "static": lambda: _subject_element(body, where, subjects, uses),
     "metric": lambda: _check(metric and body in METRIC_USES["metric"], f"{where}: total-time or total-cost, in a metric"),
     "violations": lambda: _check(metric and isinstance(body, str) and body, f"{where}: a preference's name, in a metric")}[key]()


def _subject_element(body, where: str, subjects: int, uses: bool):
    """A subject's element an Argument reads (draft 10): its subject, its meaning, and its path in the subject's type (or,
    for a fixed subject, in its AAS); ``state`` read from the store, ``static`` from the AASs."""
    _check(uses, f"{where}: a state operand is for formulas only")
    _check(isinstance(body, dict) and set(body) == {"subject", "property", "element"}
           and isinstance(body["subject"], int) and 0 <= body["subject"] < subjects
           and isinstance(body["element"], str) and body["element"], f"{where}: a state operand")
    _iri(body["property"], where)


def _reference(value, where: str, subjects: int, variables: set):
    key, body = _one_key(value, {"subject", "variable"}, where)
    if key == "subject":
        _check(isinstance(body, int) and 0 <= body < subjects, f"{where}: no such subject {body!r}")
    else:
        _check(body in variables, f"{where}: variable {body!r} is not in scope")


def _fluent(value, where: str, subjects: int, variables: set):
    """A Fluent (draft 6): ``{"fluent": {"subject": reference, "property": IRI}}``, nothing else."""
    body = _one_key(value, {"fluent"}, where)[1]
    _check(isinstance(body, dict) and set(body) == {"subject", "property"}, f"{where}: a fluent has its subject and its property")
    _reference(body["subject"], where, subjects, variables)
    _iri(body["property"], where)


class _Terms:
    """Checks the terms of one capability (or goal): subjects in range, variables numbered in document order."""

    def __init__(self, subjects: int, process: bool = False):
        self.subjects, self.declared, self.process = subjects, 0, process

    def terms(self, values, kind: str, where: str, variables: frozenset = frozenset()):
        _check(isinstance(values, list), f"{where}: a list of terms")
        for i, value in enumerate(values):
            self.term(value, kind, f"{where}[{i}]", variables)

    def term(self, value, kind: str, where: str, variables: frozenset):
        names = {"condition", "and", "or", "not", "exists", "forall"} if kind == "condition" else {
            "effect", "and", "forall", "when", "oneOf"}
        key, body = _one_key(value, names, where)
        if key in ("condition", "effect"):                                      # no bare Fluent (draft 8): a boolean is eq
            self.atom(key, body, where, variables)
        elif key in ("and", "or"):
            self.terms(body, kind, where, variables)
            _check(key == "and" or len(body) >= 2, f"{where}: an or has two terms or more")
        elif key == "not":
            self.term(body, kind, where, variables)
        elif key in ("exists", "forall"):
            _check(isinstance(body, dict) and set(body) == {"variable", "body"}, f"{where}: a quantifier")
            var = body["variable"]
            _check(isinstance(var, dict) and set(var) == {"id", "name", "standsFor"}, f"{where}: a variable")
            _check(var["id"] == f"v{self.declared}", f"{where}: variables are numbered v0, v1 ... in document order")
            self.declared += 1
            _check(isinstance(var["name"], str) and var["name"], f"{where}: a variable has its name")
            _iri(var["standsFor"], where)
            self.terms(body["body"], kind, where, variables | {var["id"]})
        elif key == "when":
            _check(isinstance(body, dict) and set(body) == {"if", "then"}, f"{where}: a when")
            self.terms(body["if"], "condition", f"{where}/if", variables)
            self.terms(body["then"], "effect", f"{where}/then", variables)
        else:
            _check(isinstance(body, dict) and set(body) == {"meaning", "outcomes"}, f"{where}: a oneOf")
            _iri(body["meaning"], where)
            _check(len(body["outcomes"]) >= 2, f"{where}: a oneOf has two outcomes or more")
            _check(sum("expected" in o for o in body["outcomes"]) <= 1, f"{where}: one expected outcome at most")
            for outcome in body["outcomes"]:
                # D40: an outcome may carry the conditions that select it; draft 25: one may be the expected one.
                _check({"id", "meaning", "effects"} <= set(outcome) <= {"id", "meaning", "expected", "condition", "effects"}
                       and outcome.get("expected", True) is True, f"{where}: an outcome")
                _iri(outcome["meaning"], where)
                if "condition" in outcome:
                    self.terms(outcome["condition"], "condition", f"{where}/{outcome['id']}/condition", variables)
                self.terms(outcome["effects"], "effect", f"{where}/{outcome['id']}", variables)

    def atom(self, kind: str, body, where: str, variables: frozenset):
        """A relation (a condition) or an effect: its operator by name and its arguments, the Fluent first."""
        allowed = {"op", "args"} | ({"rate"} if kind == "effect" else set())
        _check(isinstance(body, dict) and {"op", "args"} <= set(body) <= allowed, f"{where}: a {kind} has op and args")
        operators = CONDITION_OPERATORS if kind == "condition" else EFFECT_OPERATORS
        _check(body["op"] in operators, f"{where}: {body['op']!r} is not an operator of a {kind}")
        args = body["args"]
        _check(isinstance(args, list) and args, f"{where}: a list of arguments, the Fluent first")
        _fluent(args[0], f"{where}/args[0]", self.subjects, variables)
        if self.process and kind == "effect":
            _check(body["op"] in ("increase", "decrease") and len(args) == 1 and "rate" in body,
                   f"{where}: a process's effect increases or decreases at a rate, with no operand")
        else:
            _check(len(args) == (1 if body["op"] in NO_OPERAND else 2), f"{where}: an operand exactly where the operator has one")
        if len(args) == 2:
            _operand(args[1], f"{where}/args[1]", self.subjects, variables, fluent=True)
        if "rate" in body:
            _operand(body["rate"], f"{where}/rate", self.subjects, variables)


def _subjects(values, where: str):
    _check(isinstance(values, list), f"{where}: a list of subjects")
    for subject in values:
        _check(isinstance(subject.get("name"), str) and subject["name"], f"{where}: a subject has its name")
        _check(set(subject) in ({"name", "fixed"}, {"name", "standsFor"}, {"name", "requirement"}), f"{where}: {subject}")
        _iri(subject.get("fixed") or subject.get("standsFor") or subject.get("requirement"), where)


def _sorted_features(values, where: str, features: set):
    _check(values == sorted(set(values)) and set(values) <= features, f"{where}: features are sorted names of section 12")


def _goal(goal: dict, features: set):
    """A goal (draft 2): its condition, then its constraints, preferences and metric, variables numbered across them."""
    terms = _Terms(len(goal["subjects"]))
    terms.terms(goal["condition"], "condition", "goal/condition")
    constraints = goal.get("constraints", [])
    _check(isinstance(constraints, list) and ("constraints" not in goal or constraints), "goal/constraints: a list, absent where empty")
    for constraint in constraints:
        kind, where = constraint.get("kind"), f"goal/constraints/{constraint.get('id')}"
        _check(kind in CONSTRAINT_KINDS and set(constraint) == {"id", "kind"} | CONSTRAINT_KINDS[kind], f"{where}: a constraint")
        for part in ("condition", "trigger", "witness"):
            if part in constraint:
                terms.terms(constraint[part], "condition", f"{where}/{part}")
        _check("time" not in constraint or (isinstance(constraint["time"], float) and constraint["time"] > 0),
               f"{where}: a time is a positive float")
    _check([c["id"] for c in constraints] == sorted(c["id"] for c in constraints), "constraints are in idShort order")
    for preference in goal.get("preferences", []):
        where = f"goal/preferences/{preference.get('id')}"
        _check(set(preference) == {"id", "condition"}, f"{where}: a preference has no weight (draft 9: the metric's formula has the coefficients)")
        terms.terms(preference["condition"], "condition", f"{where}/condition")
    if "metric" in goal:
        metric = goal["metric"]
        _check(set(metric) == {"direction", "operand"} and metric["direction"] in ("minimize", "maximize"), "goal/metric: a metric")
        operand = metric["operand"]
        _check("formula" in operand or set(operand) == {"metric"}, "goal/metric: a formula, or total-time or total-cost alone")
        _operand(operand, "goal/metric", len(goal["subjects"]), set(), metric=True)
        names = {p["id"] for p in goal.get("preferences", [])}
        for use in operand.get("arguments", []):
            _check("violations" not in use or use["violations"] in names, "goal/metric: a preference of the goal")
    if "features" in goal:
        _check(goal["features"], "goal/features: absent where empty")
        _sorted_features(goal["features"], "goal", features)


def _dynamics(path: str, entry: dict, features: set):
    where = f"dynamics/{path}"
    _check(re.fullmatch(r"Variables/Knowledge/(Processes|Events)/[A-Za-z0-9_]+", path.split("#")[-1]), f"{where}: an idShort path")
    _check(set(entry) == DYNAMICS_KEYS and entry["kind"] in ("process", "event"), f"{where}: keys {sorted(entry)}")
    _subjects(entry["subjects"], where)
    terms = _Terms(len(entry["subjects"]), process=entry["kind"] == "process")
    terms.terms(entry["condition"], "condition", f"{where}/condition")
    terms.terms(entry["effects"], "effect", f"{where}/effects")
    _check(entry["effects"], f"{where}: a process or event has effects")
    _sorted_features(entry["features"], where, features)
    _check(("processes" in entry["features"]) == (entry["kind"] == "process")
           and ("events" in entry["features"]) == (entry["kind"] == "event"), f"{where}: the feature of its kind")


def _derivation(entry: dict, features: set):
    derivation, where = entry["derivation"], "knowledge/derivation"
    _check(set(derivation) == {"subjects", "holds", "features"} and entry["kind"] == "derived", f"{where}: keys")
    _subjects(derivation["subjects"], where)
    _Terms(len(derivation["subjects"])).terms(derivation["holds"], "condition", f"{where}/holds")
    _sorted_features(derivation["features"], where, features)
    _check("derived" in derivation["features"], f"{where}: a derivation has the feature derived")


def _finding(finding, where: str, codes: dict):
    _check(set(finding) == {"code", "severity", "path"}, f"{where}: a finding")
    _check(finding["code"] in codes, f"{where}: {finding['code']!r} is no code of section 11")
    _check(finding["severity"] in ("error", "warning"), f"{where}: a severity")
    _check(isinstance(finding["path"], str) and finding["path"], f"{where}: a path")


def check_reading(reading: dict, valid: bool):
    """Raise Malformed unless ``reading`` is a reading as section 15 states it; ``valid``: a fixture of groups A to C,
    which states every part of it (an invalid one may leave the rest out)."""
    top, optional = {"capabilities", "goal", "knowledge", "findings"}, {"dynamics"}
    _check(set(reading) <= top | optional and (not valid or top <= set(reading)), f"top-level keys {sorted(reading)}")
    codes, features = _finding_codes(), _features()
    findings = reading.get("findings", [])
    _check(not valid or findings == [], "a valid fixture has no findings")
    for i, finding in enumerate(findings):
        _finding(finding, f"findings[{i}]", codes)
    _check(findings == sorted(findings, key=lambda f: (f["path"], f["code"])), "findings are sorted by path, then code")
    for path, capability in reading.get("capabilities", {}).items():
        where = f"capabilities/{path}"
        _check(re.fullmatch(r"CapabilityDescription(/[A-Za-z0-9_]+)+", path), f"{where}: an idShort path")
        _check(CAPABILITY_KEYS <= set(capability) <= CAPABILITY_KEYS | CAPABILITY_OPTIONAL, f"{where}: keys {sorted(capability)}")
        _iri(capability["meaning"], where)
        _subjects(capability["subjects"], where)
        terms = _Terms(len(capability["subjects"]))
        for phase in ("pre", "invariant", "post"):
            terms.terms(capability[phase], "condition", f"{where}/{phase}")
        for phase in ("start", "during", "end"):
            terms.terms(capability[phase], "effect", f"{where}/{phase}")
        if capability["duration"] is not None:
            _operand(capability["duration"], f"{where}/duration", len(capability["subjects"]), set())
        if "cost" in capability:
            _operand(capability["cost"], f"{where}/cost", len(capability["subjects"]), set())
        _check(capability["features"] == sorted(set(capability["features"])) and set(capability["features"]) <= features,
               f"{where}: features are sorted names of section 12")
    goal = reading.get("goal")
    if goal is not None:
        _check(GOAL_KEYS <= set(goal) <= GOAL_KEYS | GOAL_OPTIONAL, "goal: keys")
        _subjects(goal["subjects"], "goal")
        _goal(goal, features)
    for path, entry in reading.get("dynamics", {}).items():
        _dynamics(path, entry, features)
    knowledge = reading.get("knowledge", [])
    for entry in knowledge:
        _check(KNOWLEDGE_KEYS <= set(entry) <= KNOWLEDGE_KEYS | {"derivation"}, f"knowledge: keys {sorted(entry)}")
        _check(entry["kind"] in KINDS and entry["valueType"] in {"number", "boolean", "string", "reference"}
               and entry["cardinality"] in {"single", "set"}, f"knowledge: {entry}")
        _iri(entry["property"], "knowledge")
        if entry["initial"] is not None:
            _operand(entry["initial"], "knowledge/initial", 0, set())
        if "derivation" in entry:
            _derivation(entry, features)
    _check(knowledge == sorted(knowledge, key=lambda e: (e["aas"], e["subject"] or "", e["property"])),
           "knowledge is sorted by aas, subject, property")


@pytest.mark.parametrize("name", [n for n in NAMES if not n.startswith("g")])
def test_every_expected_json_is_well_formed(name):
    check_reading(_load(name, "expected.json"), valid=not name.startswith("d"))


PROCESS_KEYS = {"capability", "binding", "refines", "join"}


def check_graph_reading(reading: dict, valid: bool):
    """Raise Malformed unless ``reading`` is a reading of a graph as section 17.9 states it."""
    _check(set(reading) == ({"graphs", "findings"} if valid else {"findings"}), f"top-level keys {sorted(reading)}")
    codes = {**_finding_codes(), **_graph_codes()}
    for i, finding in enumerate(reading["findings"]):
        _finding(finding, f"findings[{i}]", codes)
    _check(not valid or reading["findings"] == [], "a valid fixture has no findings")
    for name, graph in reading.get("graphs", {}).items():
        _check({"aas", "processes", "precedes"} <= set(graph) <= {"aas", "processes", "precedes", "guards", "roles"},
               f"graphs/{name}: keys {sorted(graph)}")
        roles = graph.get("roles", {})
        _check(list(roles) == sorted(roles), f"graphs/{name}: roles sorted by name")
        for role, given in roles.items():
            _check(set(given) <= {"type", "only", "distinctFrom"} and ("type" in given or given.get("only")),
                   f"graphs/{name}/roles/{role}: a type or the instances it is restricted to")
            _check(all(r in roles for r in given.get("distinctFrom", [])), f"graphs/{name}/roles/{role}: distinctFrom")
        processes, guards = graph["processes"], graph.get("guards", {})
        _check(list(processes) == sorted(processes), f"graphs/{name}: processes sorted by path")
        _check(list(guards) == sorted(guards), f"graphs/{name}: guards sorted by path")
        for path, guard in guards.items():
            _check(path.startswith(f"{name}/Guards/") and set(guard) == {"subjects", "terms"}, f"graphs/{name}/{path}")
        edges = graph["precedes"]
        _check(edges == sorted(edges, key=lambda e: (e["first"], e["second"])), f"graphs/{name}: precedes sorted")
        for edge in edges:
            _check(set(edge) in ({"first", "second"}, {"first", "second", "outcome"}, {"first", "second", "condition"}, {"first", "second", "relation"})
                   and edge.get("relation", "EndToEnd") in ("StartToStart", "EndToEnd"),
                   f"graphs/{name}: edge keys {sorted(edge)}")
            _check(edge["first"] in processes and edge["second"] in processes, f"graphs/{name}: edge {edge}")
            _check(edge.get("condition", next(iter(guards), None)) in guards or "condition" not in edge,
                   f"graphs/{name}: edge condition")
            if "outcome" in edge:
                _iri(edge["outcome"], name)
        for path, process in processes.items():
            where = f"graphs/{name}/{path}"
            _check(re.fullmatch(rf"{name}/Processes/[A-Za-z0-9_]+", path), f"{where}: a path in Processes")
            _check(set(process) <= PROCESS_KEYS, f"{where}: keys {sorted(process)}")
            if "capability" in process:
                _iri(process["capability"], where)
            _check(process.get("join", "Any") in ("Any", "All"), f"{where}: join")
            if "binding" in process:
                binding = process["binding"]
                _check("role" in binding and set(binding) <= {"role", "subjects", "inputs"}, f"{where}: binding")
                _check(all(k.isdigit() and "role" in v and set(v) <= {"role", "path"}
                           for k, v in binding.get("subjects", {}).items()), f"{where}: binding subjects")
                for item in binding.get("inputs", []):
                    _check({"name", "variable"} <= set(item) <= {"name", "variable", "value", "source"},
                           f"{where}: binding inputs")


@pytest.mark.parametrize("name", [n for n in NAMES if n.startswith("g")])
def test_every_graph_reading_is_well_formed(name):
    check_graph_reading(_load(name, "expected.json"), valid=not name.startswith("g1"))


@pytest.mark.parametrize("name", [n for n in NAMES if re.fullmatch(r"g1\d-.*", n)])
def test_an_invalid_graph_states_exactly_one_finding_named_after_its_code(name):
    (finding,) = _load(name, "expected.json")["findings"]
    code = "graph." + name.split("-", 2)[2]
    assert code == finding["code"] or code.startswith(finding["code"] + "-")          # g<nn>-graph-<code>[-<variant>]
    assert _graph_codes()[finding["code"]] == finding["severity"]


def test_the_checker_refuses_what_section_15_does_not_allow():
    reading = _load("a01-literal-number", "expected.json")
    check_reading(reading, valid=True)
    for damage in (
        lambda r: r["capabilities"][next(iter(r["capabilities"]))]["pre"][0]["condition"].update(op="assign"),
        lambda r: r["capabilities"][next(iter(r["capabilities"]))]["pre"][0]["condition"]["args"].pop(),      # no operand
        lambda r: r["capabilities"][next(iter(r["capabilities"]))]["pre"][0]["condition"].update(op="equal"),   # draft 3's word
        lambda r: r["capabilities"][next(iter(r["capabilities"]))]["pre"][0]["condition"]["args"][0].update(
            fluent={"subject": {"subject": 0}}),                                            # a Fluent has its property
        lambda r: r["capabilities"][next(iter(r["capabilities"]))]["pre"][0]["condition"].update(
            op="unchanged"),                                                               # unary, with an operand
        lambda r: r["capabilities"][next(iter(r["capabilities"]))]["pre"][0]["condition"]["args"].__setitem__(
            0, {"number": 1.0}),                                                           # the first argument is a Fluent
        lambda r: r["capabilities"][next(iter(r["capabilities"]))].update(features=["numerical"]),
        lambda r: r["capabilities"][next(iter(r["capabilities"]))]["pre"][0]["condition"]["args"][0]["fluent"].update(
            subject={"subject": 7}),
        lambda r: r.update(findings=[{"code": "made.up", "severity": "error", "path": "x"}]),
        lambda r: r.pop("knowledge"),
        lambda r: r["capabilities"][next(iter(r["capabilities"]))].update(cost={"min": [{"number": 1.0}]}),
        lambda r: r["capabilities"][next(iter(r["capabilities"]))]["pre"].__setitem__(
            0, r["capabilities"][next(iter(r["capabilities"]))]["pre"][0]["condition"]["args"][0]),   # a bare Fluent (draft 6)
    ):
        broken = json.loads(json.dumps(reading))
        damage(broken)
        with pytest.raises(Malformed):
            check_reading(broken, valid=True)
