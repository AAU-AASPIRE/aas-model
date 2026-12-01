# Example AASs

The filling module of the example line, its three components, the 2 mL vial and a batch of it, as AAS JSON (one
AAS environment per file, as BaSyx loads it). They show the execution model on real instances: each component's
capability with what it needs and changes, the module's specializations and module control (Occupying, Releasing),
the offered Filling derived from them, the vial's State Declaration and the batch's product type, quantity and goal (no unit list: D10, D35)
(`docs/lab-aas.md`).

Written by `python scripts/export_examples.py` from `aas_model.resource_instances.modules`,
`aas_model.product_instances` and `aas_model.batch_instances`; do not edit them by hand.
`tests/test_example_line.py` fails when they are not what the script writes.

`types/` holds the Type AASs (D39, `aas_model.types`): one per kind with a type (Resource, Module, the six AP2030
stations, Component, Shuttle, PlanarShuttle, System, ProductionSystem, ProductionLine, PlanarTable, SoftwareResource,
Product, LiquidProduct, Part, Process), of kind Type, `SMT/Cardinality` on every element, derived from the type above
it. Every AAS here names its kind's type as `derivedFrom` and holds what the type marks mandatory at the same path with
the same semanticId (`aas_model.conformance`, `tests/test_types.py`).

Since draft 9 the Always constraint and the Preference hold their terms directly (no `Condition` inside them), the Metric holds one
`Minimize` (an Objective) around the formula, and `lab:InTolerance`, in the batch's preference and the module's OneOf, is a ValueReference with an
ExternalReference to the IRI (display name `InTolerance`).

Since draft 6 a term's display name is generated from it (`Position(Needle axis) ≥ FillPosition`, `Stoppered(The unit)`) and what the
builders wrote as display names is the term's description; the one-line views below keep reading as they did (a condition that
read `S0.Stoppered = true` is the bare Fluent `Stoppered(S0)`).

## The "open time" example (execution model, draft 2)

`Vial2mLOpenTimeAAS`, `StopperingPressAAS` and `OpenTimeBatch0001AAS`: a vial that spoils if it stays open too long, a press
that stoppers it, and a batch that asks for it. They are separate from the example line above (its files and tests are
unchanged) and show in one place what draft 2 of [docs/execution-model.md](../../docs/execution-model.md) adds: `min`/`max`
in formulas (5.5), Cost (5.8), Processes and Events (7.1), Derivations (7.2), a Goal's Constraints, Preferences and
Metric (8.1 to 8.3). Written by the same `python scripts/export_examples.py` from `aas_model.open_time_instances`; the
vocabulary is `lab:` 0.14 (OpenTime, MaxOpenTime, OpenRate, Spoiled, Free, Stroke). One-line view, as the specification's
section 14 writes it:

```
Vial2mLOpenTimeAAS · ProductType · Knowledge of each unit         (item 0 of a Process's or Event's Subjects is the unit)
  Requires   Filling.FillVolume = 2 mL · Stoppering.MaxOpenTime = 600 s · Stoppering.OpenRate = 1 s/s
  State      ContentVolume (0) · HeldBy · FillResult · Stoppered (false) · OpenTime (0) · Spoiled (false)
  Process    OpenClock   [S0 Unit]                                             feature processes, continuous
               while  S0.Stoppered = false                                     (eq false: known false; the state starts false)
               rate   S0.OpenTime increase at Stoppering.OpenRate             (1 s per s; the Rate is the amount, no operand)
  Event      Spoil       [S0 Unit]                                             feature events
               when   S0.OpenTime > Stoppering.MaxOpenTime  and  S0.Stoppered = false     (fires once, as it becomes true)
               then   S0.Spoiled := true

StopperingPressAAS
  Stoppering  (OfferedCapabilities)  [S0 This press · S1 Unit being stoppered → …/aas/types/Product]
    Stroke = 12 mm · Speed = 6 mm/s
    Pre       S1.HeldBy = S0 · S1.Stoppered = false
    End       S1.Stoppered := true
    Duration  max(2, Stroke / Speed)       = 2 s     min/max: at least 2 s, else the stroke time
    Cost      Stroke / Speed + 1           = 3       feature action-costs: the press time and one for the stopper
  State       Free  (lab:Free, derived: never stored)                          feature derived
    Derivation  [S0 This press]
                Holds   Not Exists any unit: unit.HeldBy = S0                  true exactly when no unit is held here

OpenTimeBatch0001AAS · ProductType Vial2mLOpenTime · Quantity 3
  Goal       [S0 The unit → …/aas/types/Product]
    Condition    S0.ContentVolume = Vial2mLOpenTime/RequiredCapabilities/Filling/PropertySet/FillVolume · S0.Stoppered   (hard, at the end; a bare Fluent)
    Constraints  Always  S0.Spoiled = false                                    "Never spoiled": the whole plan, so the unit is stoppered within 600 s
                                                                               (feature trajectory-constraints)
    Preferences  InTolerance  S0.FillResult = lab:InTolerance                  soft goal, no weight: the terms are held directly (feature preferences)
    Metric       Minimize  Time + 10 * Cost + 100 * Violations                  (feature metric; the Objective Minimize wraps Formula and Arguments)
                   Time = total-time (makespan, s)   Cost = total-cost (sum of the Costs)
                   Violations = preference InTolerance: its violation count, the number of units out of tolerance
```

**How the pieces act together.** A unit that is open (not stoppered) has its `OpenTime` grow by the Process. If a plan leaves it
open past `MaxOpenTime`, the Event sets `Spoiled`, which the Constraint forbids: so every plan must reach the press and stopper
the unit within 600 s of opening it (the Process makes that a deadline the planner can compute, which a static condition
cannot). The Preference is a soft goal: a plan may leave a fill out of tolerance, at 100 per violating unit in the Metric's formula (the
preference itself has no weight, and `lab:InTolerance` is a reference to the individual, not a string), which a
planner minimizes together with the makespan and the Costs; Stoppering's `Duration` and `Cost` are what `total-time` and
`total-cost` add up. `Free` of the press is derived from the units' custody, so a line planner can ask for a free press
without anything writing it.

## Draft 10

The filling module's needle is measured against the subjects' elements, read through their types (`types/`): the vial's inner bottom and rim
(LiquidProduct), the mount of the shuttle that holds it (Shuttle, its absolute Z) and the module's own `LinearAxisOrigin`; `NestPosition` is gone,
and the vial stays on its shuttle while the module serves it (Occupying and Releasing no longer move custody). A run-time subject stands for a
Type AAS, every Argument is a RelationshipElement (`first` whose, `second` what), and a Formula is an SMC named after its quantity
(`docs/execution-model.md`, draft 10).
