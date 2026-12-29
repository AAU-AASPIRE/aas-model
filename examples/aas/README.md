# Example AASs

The filling module of the example line, its three components, the 2 mL vial, its parts (`Vial19x65`, `DemoLiquid`,
`RubberStopper13`, `CrimpCap13`) with a lot of each the line is loaded with (`...LotA`), and a batch of the vial, as AAS JSON
(one AAS environment per file, as BaSyx loads it). They show the execution model on real instances: each component's
capability with what it needs and changes, the module's specializations and module control (Occupying, Releasing),
the offered Filling derived from them, the vial's State Declaration and the batch's product type, quantity and goal (no unit list: D10, D35)
(`docs/lab-aas.md`).

Written by `python scripts/export_examples.py` from `aas_model.resource_instances.modules`,
`aas_model.product_instances`, `aas_model.part_instances` and `aas_model.batch_instances`; do not edit them by hand.
`tests/test_example_line.py` fails when they are not what the script writes.

`types/` holds the Type AASs (D39, `aas_model.types`): one per kind with a type (Resource, Module, the line's seven
modules, Nest, Bin, Component, Shuttle, PlanarShuttle, System, ProductionSystem, ProductionLine, PlanarTable, SoftwareResource,
Product, LiquidProduct, Part, Process), of kind Type, `SMT/Cardinality` on every element, derived from the type above
it. Every AAS here names its kind's type as `derivedFrom` (a lot its part, which is what it is one of) and holds what the type marks mandatory at the same path with
the same semanticId (`aas_model.conformance`, `tests/test_types.py`).

Since draft 9 the Always constraint and the Preference hold their terms directly (no `Condition` inside them), the Metric holds one
`Minimize` (an Objective) around the formula, and `lab:InTolerance`, in the batch's preference and the module's OneOf, is a ValueReference with an
ExternalReference to the IRI (display name `InTolerance`).

Since draft 6 a term's display name is generated from it (`Position(Needle axis) ≥ FillPosition`, `Stoppered(The unit)`) and what the
builders wrote as display names is the term's description; the one-line views below keep reading as they did (a condition that
read `S0.Stoppered = true` is the bare Fluent `Stoppered(S0)`).

## Draft 10

The filling module's needle is measured against the subjects' elements, read through their types (`types/`): the vial's inner bottom and rim
(LiquidProduct), the mount of the shuttle that holds it (Shuttle, its absolute Z) and the module's own `LinearAxisOrigin`; `NestPosition` is gone,
and the vial stays on its shuttle while the module serves it (Occupying and Releasing no longer move custody). A run-time subject stands for a
Type AAS, every Argument is a RelationshipElement (`first` whose, `second` what), and a Formula is an SMC named after its quantity
(`docs/execution-model.md`, draft 10).
