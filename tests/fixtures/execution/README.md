# The shared execution fixtures

Small AAS environments and what a reader of the execution model must read from each, so that the Python package now and
other readers later are tested against the same files. The contract is section 15 ("The canonical reading") of
[docs/execution-model.md](../../../docs/execution-model.md); the terms are those of its sections 4 to 12.

| File | Content |
|---|---|
| `aas.json` | the AAS environment, written by `build.py` from aas-model's classes (never edited by hand) |
| `expected.json` | the reading, or for group D the one finding: **written by hand and normative**; when it and a reader differ, the reader is wrong (or the spec is: say so) |
| `vocabulary.ttl` | only where the fixture needs a term the lab vocabulary lacks (a07: a set-valued property), in `urn:fixture:` |

## Groups

- **A, relations and effects** (a01 to a17; since draft 6 a relation or effect applies its operator to a Fluent and an operand): every operand and operator form of one condition or effect: literals, parameters,
  capability properties, subjects, formulas and their positional Arguments (`$i`), sets, unchanged, increase and decrease, measured and clear, Rate,
  During, Duration; since draft 2 `min`/`max` in formulas (a15) and a Cost, as a value and as a formula (a16, a17); since draft 10 a formula
  that reads its subjects' elements through their types and says what its result is (a18); since draft 22 a capability's subjects by
  name, in its SubjectSet (a20: a06's capability, read the same). The other fixtures keep the Subjects by index, which readers still take.
- **B, connectives** (b01 to b08): implicit and explicit And, Or, Not, Exists, ForAll (condition and effect), When, OneOf; since draft 25 a
  OneOf that says which Outcome is the expected one (b08).
- **C**: every kind of subject (c01), Knowledge of the three kinds (c02), a batch's Goal (c03), a specialization that
  is a complete superset (c04); since draft 2 a Goal's trajectory constraints, preferences and metrics (c05 to c08, and c12, since draft 9 a metric of one reference), a
  Process (c09) and an Event (c10) of a product type's Knowledge, and a Derivation (c11); since draft 27 one
  whose value is a reference (c13).
- **D, invalid** (d01 to d47, with gaps: d40 and d41, the `structure.kind` fixtures of draft 3's Apply, are gone, and d37, draft 2's `preference.weight`, since draft 9): one model per code of section 11's table, named `d<nn>-<code, dots as dashes>[-<variant>]` (d39 is a second one for
  `formula.linear`, `min`/`max` over a changing state in an Invariant; since draft 10 d48 `reference.type-element`, d49 `reference.meaning` and d50
  `declaration.type`; since D40 d26 `call.realized-by`, d27 `call.coverage` and d51 `call.range`; since draft 25 d52 `structure.expected-outcome`; d42 is `structure.kind` for a relation whose operator symbol is none of its kind's; d43, draft 6's `fluent.not-boolean` (a bare Fluent on a number), is gone since draft 8, which has no bare Fluent; since draft 6 d44 is a second `structure.operand`, a unary operator with an operand, and d45 a second `operand.type`, a Fluent operand of another type; since draft 7 d17 is `formula.argument` and d46 `formula.argument-name`; since draft 9 d47 is a third `operand.type`, an `xs:anyURI` Value on a reference-valued property), each breaking that one rule; `expected.json` is `{"findings": [one finding]}`. `level.derived` has none: it is checked
  from Phase 5 (modplan's compose), and needs a derived capability and its parts.

- **G, process graphs** (section 17; since draft 11, flat since draft 18, in ProcessStructures since draft 24): a Process AAS with one structure, Main,
  read as section 17.9 says: Occupying and Releasing as processes and outcome guards (g01), a condition guard (g02), a
  binding with subjects and inputs to roles restricted to instances (g05), a Join (g06), edges with a Relation (g07, draft 26); and one invalid graph per code the graph's
  reader reports (g11 to g19, `g<nn>-graph-<code>[-<variant>]`, `{"findings": [one finding]}`; g14 has both an Outcome
  and a Condition, which the template refuses, so its JSON is changed after it is built; g18 binds to a role the graph
  lacks). Draft 12's g03 (Repeat), g04 (Alternatives, OnlyIf) and g16 (`graph.alternatives`) are gone until groups
  return (D54); g16 is `graph.relation` since draft 26. The check that needs the resources (`graph.guard-outcome` against the bound capability's outcomes) has
  none: it is tested in aaspire-tools (`tests/test_modplan_bound.py`), on the slice with its resources.

Since draft 11 the reader adds the implied occupancy (D45) as the last term of the Invariant of every capability but
Occupying of a resource that offers Occupying, with its own AAS and a unit among its subjects, which makes it `durative`
(a19). The other fixtures offer no Occupying beside their capability, so their readings are unchanged.

The reading's keys that draft 2 adds (a capability's `cost`, a goal's `constraints`, `preferences`, `metric` and `features`, a
Knowledge entry's `derivation`, the top level's `dynamics`) are absent where they do not apply, so the fixtures of draft 1
are unchanged.

A finding's path is the idShort path from the submodel of the smallest element the rule is about: the term for
the structure rules, the relation or effect for its operator (draft 6: the operator is its supplemental semanticId, so there is no
`Operator` element), the Fluent (`Term_00/Term_00` in a relation) for its meaning and for the declaration it names, its `Subject`, the operand
`Term_01` (a `Value`, `ValueReference`, `Formula` or Fluent), the `Rate` where the rule is about that
(an Arguments entry for `formula.unused`), the later term for `effect.conflict`, the phase for `level.incomplete`.

Since draft 8 a boolean condition is always `eq`: `Equals(Fluent, True)` in the `aas.json` and `{"condition": {"op": "eq", "args":
[{"fluent": …}, {"boolean": true}]}}` in the reading (draft 6 had a bare Fluent, `{"fluent": …}` as a term; the checker refuses one now); a
`Not` is `Not` of that relation, and `= false` is `eq` with `false` (known false, where `Not(… = true)` also holds for an unknown value).
Since draft 9 a vocabulary individual (`lab:InTolerance`) is a `ValueReference` with an ExternalReference to its IRI (a02, b06, b07, c06, c07, d06), read as `{"iri": …}` as before; a preference has no weight and no `Condition` wrapper, a constraint holds its terms directly, and a metric holds its Objective (`Minimize`/`Maximize`) wrapping the formula (c07, c08) or one reference (c12); the reading's keys are unchanged, but a preference has no `weight` and a metric's operand may be `{"metric": "total-time"}` alone.
Display names in an `aas.json` are each node's own name (`Equals`, `Held`, `Unit`, `True`; 5.9); they are not in the reading.

## Rebuild and test

    python tests/fixtures/execution/build.py           # rewrites every aas.json
    python -m pytest tests/test_execution_fixtures.py  # aas.json is what build.py writes, reads back with BaSyx,
                                                       # every expected.json is well-formed, group D has one finding each

Add a fixture: a function in `build.py` registered with `@fixture("<nn-name>")`, then its `expected.json` by hand.

Since draft 10 a run-time subject stands for a Type AAS (`standsFor` is `…/aas/types/LiquidProduct` for every unit of a fixture, `…/aas/types/Shuttle` for a
carrier), every Argument is a RelationshipElement (`first` whose value it is, `second` the element read: in the subject's Type AAS, or in this AAS), and a
Formula is an SMC holding its `Text` and `Arguments`, so the paths of `formula.unused`, `formula.argument-name` and `metric.unknown` run through it
(`…/Term_01/Arguments/1`, `Goal/Metric/Minimize/Formula/Arguments/0`). The reading's `state` Arguments gain the `element` read, `static` is new (an
element that is no state, read from the AASs), an element of the AAS read with a meaning is `{"element": …, "property": …}`, and a formula may carry
`meaning` and `unit`. A reader resolves no Type AAS to read; the validator does, to check `reference.type-element`, `reference.meaning` and
`declaration.type` (aas-model's `examples/aas/types/`, or `aas_model.types`).
