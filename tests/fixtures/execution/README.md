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

- **A, atoms** (a01 to a17): every operand and operator form of one condition or effect: literals, parameters,
  capability properties, subjects, expressions (formulas as trees), sets, unchanged, increase and decrease, measured and clear, Rate,
  During, Duration; since draft 2 `min`/`max` in expressions (a15) and a Cost, as a value and as a formula (a16, a17).
- **B, connectives** (b01 to b07): implicit and explicit And, Or, Not, Exists, ForAll (condition and effect), When, OneOf.
- **C**: every kind of subject (c01), Knowledge of the three kinds (c02), a batch's Goal (c03), a specialization that
  is a complete superset (c04); since draft 2 a Goal's trajectory constraints, preferences and metrics (c05 to c08), a
  Process (c09) and an Event (c10) of a product type's Knowledge, and a Derivation (c11).
- **D, invalid** (d01 to d42, with gaps: d16 to d18 were the codes `formula.syntax`, `formula.alias` and `formula.unused`, gone
  in draft 3): one model per code of section 11's table, named `d<nn>-<code, dots as dashes>[-<variant>]` (d39 is a second one for
  `formula.linear`, `min`/`max` over a changing state in an Invariant; d40 and d41 are `structure.kind` for an Apply of the wrong arity
  and of an unknown operation symbol, d42 for an Operator whose symbol is none of its kind's), each breaking that one rule; `expected.json` is `{"findings": [one finding]}`. `level.derived` has none: it is checked
  from Phase 5 (modplan's compose), and needs a derived capability and its parts.

The reading's keys that draft 2 adds (a capability's `cost`, a goal's `constraints`, `preferences`, `metric` and `features`, a
Knowledge entry's `derivation`, the top level's `dynamics`) are absent where they do not apply, so the fixtures of draft 1
are unchanged.

A finding's path is the idShort path from the submodel of the smallest element the rule is about: the term for
the structure and declaration rules, its `Subject`, `ValueReference`, `Rate`, `Operator`, `Value` or `Expression` element where the rule is about that
(the Apply for a wrong arity, the leaf for `metric.unknown`), the later term for `effect.conflict`, the phase for `level.incomplete`.

## Rebuild and test

    python tests/fixtures/execution/build.py           # rewrites every aas.json
    python -m pytest tests/test_execution_fixtures.py  # aas.json is what build.py writes, reads back with BaSyx,
                                                       # every expected.json is well-formed, group D has one finding each

Add a fixture: a function in `build.py` registered with `@fixture("<nn-name>")`, then its `expected.json` by hand.
