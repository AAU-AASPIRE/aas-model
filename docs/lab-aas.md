# The lab's product, process and resource AASs

aas-model's types and submodels for the AASs of the lab's modules, products and processes, beside
the modules (`resource_template.modules`, `resource_instances`). The split follows ISA-88's recipe
levels:

| AAS | ISA-88 | One per | Says | Type |
| --- | --- | --- | --- | --- |
| Product | General recipe | product, and each part with a recipe of its own | what the product is, the processes it needs and the capabilities they require, its recipe; no equipment | `aas_model.product_template.Product` |
| Process | Master recipe | product and line | the recipe bound to one line: per step the resource, the skill and its inputs; whether it fits | `aas_model.process_template.Process` |
| Resource | (equipment) | line, module, component | what it offers and how it is called, what its skills are made of, its live values and where it is | `aas_model.resource_template.modules`: `ProductionSystem`, `Module`, `Component` |

Why three: a reconfiguration of a line changes the resources and at most the process AAS, never the
product; one product on two lines is two process AASs and one product AAS; the product designer, the
line engineer and the vendor each own one AAS.

The resource types follow the resource ontology ARSO (`https://w3id.org/2025/arso`), which
iec61499-mgmt-py keeps (`ontology/ARSO`); the instances of the lab's reference line are built there
too (`cell/examples/example_line.py`).

## The types and their submodels

| Type | Asset kind, asset type | Submodels |
| --- | --- | --- |
| `Module` | Instance, `.../Resource/Module` | Nameplate, Hierarchical Structures (its components), Asset Interfaces Description (one OPC UA server), Asset Interfaces Mapping Configuration, [Skills](lab-submodels/Skills.md), [Variables](#variables-and-coordinates), Capability Description (offered; optional); optional [Control Configuration](lab-submodels/ControlConfiguration.md) and [Parameters](lab-submodels/Parameters.md) |
| `Component` | Instance, `.../Resource/Component/<Kind>` | [Skills](lab-submodels/Skills.md): its primitives, which its module carries out |
| `ProductionSystem` | Instance, `.../Resource/System` | Hierarchical Structures (its modules, each by its asset id); optional [Variables](#variables-and-coordinates) with the coordinates of its own points |
| `Product` | Type, `.../Product` | Nameplate, Hierarchical Structures (its bill of material; a part states its `Quantity` and `QuantityUnit`), [Process Parameters](lab-submodels/ProcessParameters.md), Capability Description (required), [Production Sequence](lab-submodels/ProductionSequence.md); optional [Variables](#variables-and-coordinates) with its Knowledge alone (the state of its units: asserted, observed or derived, D36) |
| `Part` | Type, `.../Part/<Kind>` | Nameplate: what the part is; a product's bill of material names it by its asset |
| `Lot` | Instance, its part's | Nameplate (the lot's number, when it was made), Parameters (`ExpiryDate`), [Variables](#variables-and-coordinates) with its Knowledge alone (`LotStatus`); derived from its part's AAS ([below](#what-a-module-is-loaded-with)) |
| `Batch` | Instance, `.../Batch` | Batch Information (the product type AAS, the quantity), Goal (Subjects and a condition tree every unit is to reach; the planner reads it, D13). Units are not listed: each BT instance mints the IRI of the unit it makes (`urn:uuid:<uuid>`, D10, D35), whose uuid the modules queue |
| `Process` | Type, `.../Process` | [Process Information](lab-submodels/ProcessInformation.md), [Bindings](lab-submodels/Bindings.md), [Validation](lab-submodels/Validation.md) |

`Module`, `Component` and `ProductionSystem` are `Resource`s (through `ArsoResource`); a submodel of
`Resource` a kind does not have is left out (`None`). What changes from IDTA's templates
(`resource_template/modules/submodels.py`):

- **Capability Description (IDTA 02020):** the lab's extension, shared with the modules
  (`submodel_templates.capability_description`): a capability is realized by a skill of the same AAS or a
  component's (`RealizedBySkill`, a model reference where IDTA leaves an external one); a property is
  the variable of the module it is (`SameAs`); a property constraint is a `BasicConstraint` expression. A
  property may list the values a module takes (IDTA's `SubmodelElementList` kind: the containers vial,
  syringe, cartridge). The ConstraintSet is otherwise as IDTA has it; the lab does not use it to say what a
  capability needs and changes. That is in the CapabilityRelations (`submodel_templates.execution`), which the
  planners and the behaviour tree read and the DMP does not:
  - **SubjectSet** (beside the PropertySet): who takes part, each by name (`Resource`, `Unit`, `Shuttle`, `Task`, ...), a
    SubjectContainer with a display name ("Container in the nest") and a ReferenceElement `Subject`; a term references a
    subject by its name. The Subject's value is the AAS it is (Self, a component), or an external reference to the semantic id of what it stands
    for where it is only known at run time (a unit: the products' asset type; a place: a coordinate; a requirement
    of the unit's product, `RequirementSubject`: the meaning of the required property). Who a run-time subject is,
    the behaviour tree binds: a unit is the IRI its tree instance minted (`urn:uuid:<uuid>`), a requirement the
    element of the batch's product type with that meaning. The planar shuttle's move has the
    subjects "This shuttle" and "Target place" and ends with the shuttle at that place; a module's Occupying needs a
    shuttle at its transfer point holding the unit, and moves custody (`HeldBy`) to the module, which Filling needs.
  - **ConditionSet:** what must hold of the subjects, Pre (at the start), Invariant (throughout) and Post (at
    the end).
  - **EffectSet:** what changes, Start, During (definitions while it runs) and End.
  - **Call** (D40; until then a Lua Translation, D34): an operand for each input of the realizing Operation, from
    the subjects, their state and the capability's properties (the unit's uuid for a module's command, the volume
    the product requires, the place's projected pose, the vial's rim the filling needle's depth follows from; what the
    tree cannot evaluate, the planner writes into the plan: where the vial's face is on the needle's axis), and which outputs say that the call succeeded (a PackML
    State SUCCESS) or which of the skill's Errors it failed with (an error code). It writes no state: the outputs
    reach the state through End effects (Filling's FillWeight is the weight the module answers), and each outcome of
    a OneOf holds the Condition that selects it (the weight within the product's required FillWeight, or not). A capability the tree runs is realized by exactly one skill, whose Operation holds only
    what the device's action takes and answers; the DMP maps it to the action and back and reads nothing else. A
    parameter with the `AcceptsReference` qualifier may be sent as a ReferenceElement under its own idShort, which
    the DMP resolves at the call (D27).

  Each holds trees of terms whose kind is their semantic id (Condition, Effect, And, Or, Not, Exists,
  ForAll, When, OneOf), nesting freely; a Condition or Effect names its Subject, and the property as a
  supplemental semantic id. A term's idShort (`Term_00`) only orders it; its display name says what it states.
  A **Duration** (a nominal value, or a formula over the capability's properties and the call's parameters) says
  how long the action takes where no Rate of an End effect does. Whether a state property has one value or a
  set, and its kind of value, is its meaning's: `lab:cardinality` and `lab:valueType` of the lab vocabulary
  (AAU-AASPIRE/ontologies, `Vocabulary/capabilities.ttl` 0.11, with `Location`, `Occupying`, `FillResult`); every state
  property the example line uses has both (`tests/test_vocabulary.py`). They are what the planners, the behaviour tree and the DMP read.
- **Asset Interfaces Description:** one OPC UA interface (`ModuleInterfaces`).
- **Hierarchical Structures:** parts that have parts in turn (`LocatedNode`). Where a part is, is a
  coordinate, not a statement of the node.
- **Nameplate:** the lab's (`LabNameplate`), for each instance to state its own values in.

## Submodels that are the lab's own

| Submodel | Semantic id | Template | Classes | Description |
| --- | --- | --- | --- | --- |
| Skills | `https://smartproductionlab.aau.dk/ARSO/Skills/1/0/Submodel` | `templates/arso/Skills.json` | `submodel_templates.arso.skills` | [Skills](lab-submodels/Skills.md) |
| Parameters | `https://smartproductionlab.aau.dk/ARSO/Parameters/1/0/Submodel` | `templates/arso/Parameters.json` | `submodel_templates.arso.parameters` | [Parameters](lab-submodels/Parameters.md) |
| Control Configuration | `https://smartproductionlab.aau.dk/ARSO/ControlConfiguration/1/0/Submodel` | `templates/arso/ControlConfiguration.json` | `submodel_templates.arso.control_configuration` | [Control Configuration](lab-submodels/ControlConfiguration.md) |
| Process Parameters (IDTA 02031-1, extended) | `https://admin-shell-io/idta/SubmodelTemplate/ProcessParameters/1/0` | `templates/product/ProcessParameters.json` | `submodel_templates.product.process_parameters` | [Process Parameters](lab-submodels/ProcessParameters.md) |
| Production Sequence | `https://smartproductionlab.aau.dk/SubmodelTemplate/ProductionSequence/2/0` | `templates/product/ProductionSequence.json` | `submodel_templates.product.production_sequence` | [Production Sequence](lab-submodels/ProductionSequence.md) |
| Process Information | `https://smartproductionlab.aau.dk/ProcessInformation/1/0/Submodel` | `templates/process/ProcessInformation.json` | `submodel_templates.process.process_information` | [Process Information](lab-submodels/ProcessInformation.md) |
| Bindings | `https://smartproductionlab.aau.dk/ProcessBindings/1/0/Submodel` | `templates/process/Bindings.json` | `submodel_templates.process.bindings` | [Bindings](lab-submodels/Bindings.md) |
| Validation | `https://smartproductionlab.aau.dk/ProcessValidation/1/0/Submodel` | `templates/process/Validation.json` | `submodel_templates.process.validation` | [Validation](lab-submodels/Validation.md) |
| Variables, with Coordinates and Knowledge | `https://smartproductionlab.aau.dk/submodels/Variables/1/0` | none (hand-written classes) | `submodel_templates.variables`, `submodel_templates.coordinates`, `submodel_templates.knowledge` | [below](#variables-and-coordinates) |

**How they are made:**

```
ontology ARSO --modreg generate (iec61499-mgmt-py)--> templates/arso/*.json
templates/{arso,product,process}/*.json --scripts/lab_generate.py--> submodel_templates/{arso,product,process}/*.py
templates/... + docs/lab-submodels/*.md --scripts/lab_docs.py--> the element tables of the descriptions
```

The templates of the product and the process are kept as files: the planner's Production Sequence,
IDTA 02031-1 with the lab's extension, and the process AAS's three (written by hand until the process
ontology is remade). `tests/test_lab_templates.py` fails when the classes or the descriptions are not
those of the templates.

**Class names:** aas_pydantic reads an element back as the class its dump names, among all classes
of the package. A generated class named like another one with other fields gets a name of its own
(`lab_generate.RENAMED`, `READABLE`): `FlowCondition`, `ProcessStepBinding`, `InputBinding`,
`ProcessParameterGroup`; the product's part is a `ProductPart`; the coordinates' classes are `RelativeCoordinate`, `CoordinateX`, ...

## Variables and Coordinates

A module's values and where it is: aas-model's `Variables` submodel
(`submodel_templates/variables.py`), used by every module. The modules
keep no live value in the AAS: their values are fields of time series (`State/Module`,
`State/<Skill>`, `State/Procedures`, `Measurements/<Item>`), whose rows a mapping writes to the
time series database and whose segment says where they are; a reader asks the database for the
latest value or a span.

```
Variables
├── State                         time series of discrete status (PackML state, occupation)
├── Measurements                  time series of measured values; a value that is not a series is a
│                                 VariableProp in its group (its meaning a supplemental semantic id); and:
│   └── Coordinates               where the asset and its points are
│       └── {coordinate}          RelativeCoordinate; its meaning a supplemental semantic id
│           ├── RelativeTo        the coordinate it is relative to, in this AAS or another
│           ├── X, Y, Z           mm, along the parent's axes          (IDTA 02075 x/y/zframe)
│           ├── Roll, Pitch, Yaw  degrees, about the parent's fixed X, then Y, then Z axis
│           └── {value}Source     the variable a moving value is (ZSource)
├── Log                           time series of what is logged (skill calls)
└── Knowledge                     the asset's state as the knowledge graph keeps it
    ├── {variable}                StateVariable; its meaning (the lab vocabulary) a supplemental semantic id
    │   ├── Subject               who it is about: the AAS, or an element of it (a place); none on a product type
    │   ├── ValueType, Cardinality  the meaning's, from the vocabulary
    │   └── Initial               what a new subject starts with
    └── Target                    SparqlTarget: the state store (Endpoint, Graph) the values are written to
```

| Element | Class | Semantic id |
| --- | --- | --- |
| `Measurements/Coordinates` | `Coordinates` | `https://smartproductionlab.aau.dk/variables/Coordinates/1/0` |
| `.../{coordinate}` | `RelativeCoordinate` | `https://smartproductionlab.aau.dk/variables/Coordinate/1/0` |
| `.../{coordinate}/RelativeTo` | `CoordinateRelativeTo` | `https://smartproductionlab.aau.dk/variables/Coordinate/RelativeTo/1/0` |
| `.../{coordinate}/X`, `Y`, `Z` | `CoordinateX`, `CoordinateY`, `CoordinateZ` | `https://admin-shell.io/idta/cds/xframe/1`, `yframe`, `zframe` (xs:double, mm) |
| `.../{coordinate}/Roll`, `Pitch`, `Yaw` | `CoordinateRoll`, `CoordinatePitch`, `CoordinateYaw` | `https://admin-shell.io/idta/cds/rxframe/1`, `ryframe`, `rzframe` (xs:double, deg) |
| `.../{coordinate}/{value}Source` | `CoordinateSource` | `https://smartproductionlab.aau.dk/variables/Coordinate/Source/1/0` |
| `Knowledge` | `Knowledge` | `https://smartproductionlab.aau.dk/variables/Knowledge/1/0` |
| `Knowledge/{variable}` | `StateVariable` | `https://smartproductionlab.aau.dk/state/StateVariable/1/0` |
| `Knowledge/{variable}/Subject`, `ValueType`, `Cardinality`, `Initial` | `StateVariableSubject`, ... | `https://smartproductionlab.aau.dk/state/StateVariable/<Member>/1/0` |
| `Knowledge/Target` | `SparqlTarget` | `https://smartproductionlab.aau.dk/state/SparqlTarget/1/0` (`Endpoint`, `Graph`) |

- **Knowledge is kept as a time series is.** A series states the fields of its rows and the database its
  segment is in; the Knowledge states the statements kept about the asset (each variable a predicate of the
  lab vocabulary about its subject) and the state store they are in. A mapping sinks into a variable as into
  a series segment (`Variables/Knowledge/<variable>`): such a variable is *observed*, as a module's
  `OccupiedBy` is the head of its process queue; one no mapping sinks into is *asserted* by the behaviour
  tree's effects; one whose meaning is `lab:derived` is computed by query (D36). A product type's Variables
  hold its Knowledge alone: the state of each of its units.

- **A tree of transforms across AASs,** rooted at one coordinate without `RelativeTo` (in the lab, the
  planar table's base): a module's base is relative to it, the module's points and mounts to its
  base, an end effector to its mount, a shuttle to the table's base, a product to the shuttle it
  rides. Where a point is in the root's frame is composed along the references (R = Rz(Yaw)
  Ry(Pitch) Rx(Roll), as ROS's RPY), never stored.
- **Measurements,** because the modules will report where they are themselves (RFID): even a fixed
  pose is measured.
- **A part that moves is two coordinates:** a fixed mount, and the moving part relative to it, whose
  moving values are each one variable (`ZSource`). A record of its history is then that variable's.
- **Meanings** come from the lab's vocabulary (`https://smartproductionlab.aau.dk/semantics/...`):
  TableBase, ModuleBase, Mount, EndEffector, Mover, Flyway, TransferPoint, ProcessingPoint,
  PickPoint, PlacePoint.

## What a module is loaded with

A module that uses up a material (stoppers, caps, liquid, and the empty vials the units are made from) states what it was loaded
with and declares how much is left:

```
StopperingModule
├── Parameters
│   └── MaterialLoad              changes only when somebody loads the module
│       ├── Material              the part: its asset, as a product's bill of material names it
│       ├── Lot                   the lot's AAS
│       ├── Amount, Unit          how much was loaded (piece, mL)
│       ├── Capacity              how much fits in, where it is known: the places of a nest, of a magazine
│       └── LoadedAt, LoadedBy    when and by whom
└── Variables/Knowledge
    ├── Material                  observed: the mapping `MaterialLoad` puts it into the state store
    ├── MaterialLot               observed, by the same mapping
    └── MaterialAmount            asserted: what is left; its `Initial` is the amount loaded
```

- **What was loaded is in the AAS, what is left only in the state store.** The first changes at a refill, the second with
  every unit, and the AAS holds no live values. The mapping goes one way, so each value has one writer: who loads the module
  writes `MaterialLoad`, the effects of the capabilities lower `MaterialAmount`.
- **The capability says what it uses.** `Stoppering`, `Capping` and `Loading` need `MaterialAmount ≥ 1` (Pre) and lower it by 1;
  `Filling` needs `RequiredFillVolume` and lowers it by the volume its call is given. They do so when the call starts (Start),
  so a call that fails is counted too: the count is then rather too low than too high.
- **A module that measures what it used corrects the count.** `Filling` weighs the unit, so its End effect replaces the volume
  ordered by the volume weighed: `MaterialAmount −= Weight / Density − Volume`, the density as the product states it. Nothing
  measures a stopper or a cap; if their count is wrong too often, the module needs a sensor.
- **A module's program does not know its stock; its type does.** modreg, which describes a module from its spec, takes from the type what
  the capability needs and changes, stock included, and gives the module an empty `MaterialLoad` for a person to fill in. Until somebody
  says what is in it, no order is made with it. What the lab's modules are loaded with at first, deploy's
  `slice/generate_modules.py` takes from the modules here.
- **What a module measures of its material is not its type's** (`liquid_measured`): modreg adds it where the module's program answers
  the weight of the fill. A module without a scale fills by volume and is counted by volume.
- **The empty vials are the loading module's load, as the stoppers are the stoppering module's.** The nest they stand in is only a
  place: it says where it is mounted and what it is for, not what is in it. A unit is made from one of the pieces; where it starts
  follows from the capability that takes it in (execution model, 8.4).
- **How much fits in limits an order** (`Capacity`): a module is filled up between orders only, so an order that needs more is refused.

The unloading module is the other end: its nest fills up. Its type states `Parameters/NestPlaces/Capacity` (25) and counts
`PlacesTaken` (asserted; not known until a person has counted or emptied it once, since a nest nobody has looked at may hold something). `Unloading` needs `PlacesTaken < Capacity` and raises it by 1 when the call starts, so a call
that fails leaves its place out rather than have the next container put onto it. Only a person makes the places free again
(`EmptyNest`). Both nests are filled and emptied in turn, so the counts also say which place a call is about, once it has counted its own:
`Capacity − MaterialAmount` at the loading module, `PlacesTaken` at the unloading module. A module whose skill takes a `Slot`
is sent it (modreg). The first holds only if a nest is put in full, so the order manager takes no other refill of one.
  A nest has 5 x 5 places for every primary packaging, so the line makes 25 units at a time; with two nests at each robot it would be 50.
- **An order needs what its units take, no reserve.** Only a fill may be off, by the error the capability states.
- **A lot is an AAS of its own** (`Lot`, kind Instance), derived from its part (`Part`, kind Type). Whether it may be used is
  state (`LotStatus`: quarantined, released, rejected); until when is fixed (`Parameters/ExpiryDate`). The order manager
  reads both before it releases an order.
- **Not in the module's Hierarchical Structures:** what a module holds for use is not a part of it, and those structures are
  also how a line's members are found, so a lot named in two modules would join them. IDTA's `BulkCount` is a whole number without a unit, and only for assets of kind Type, so it
  fits neither a liquid nor a lot.
- `aas_model.resource_template.resources`: `stock()` declares the variables, `loadable()` the Parameters, `load(module, ...)`
  loads an instance. The parts and lots of the example line are in `aas_model.part_instances`.

## Where a module stands, and who changes the line over

A module that can be moved states at which place of the line it is; the line states its places, each the pose a module's base has there:

```
StopperingModule
├── Parameters/Installation       changes only when somebody moves the module
│   ├── Place                     `<the line's Variables>#Measurements.Coordinates.Place_N1`, or `…Storage`
│   └── PlacedAt, PlacedBy        when and by whom
└── Variables/Knowledge
    ├── InstalledAt               observed: the mapping `Installation` puts it into the state store
    └── AmountWanted              asserted: how much it is to hold for the order to come, set by who plans the changeover
AAUFillingLine
└── Variables/Measurements/Coordinates
    ├── Place_W2, Place_W3, …     `ModulePlace`: X, Y and Yaw of a module's base there, from the table's base
    └── Storage                   `StoragePlace`: where the modules are that are not on the line; no pose
```

- **`Installation` and the base go together.** Who moves a module writes both: the order manager when an operator confirms it, the
  lab's registration from the switch port the module is plugged into, the web UI's Configurator. A module without power still
  stands where it is, so the registration does not take its place from it.
- **A robot's module is bolted down** and has no `Installation`.
- **An operator changes the line over**, by four skills in the set `ChangeoverCapabilities`: `MountModule` (from the storage to a place where no
  module stands), `DismountModule` (one that serves no task, to the storage), `Replenish` (from one lot, at least `AmountWanted`;
  the operator answers which lot and how much is in it now) and `RemoveMaterial`. A module that changes places goes by way of the
  storage: two can only change places if one makes room. How long each takes (300, 180, 120, 120 s) is a guess.
- **A line configuration** (`aas_model.configuration_template`) is an AAS of its own: which module at which place. It changes nothing by itself; an
  order names it, and the changeover to it is planned. A module it does not name goes into the storage.
- **The changeover is a task** (`aas_model.task_template.changeover_task`) whose Goal is the whole line as it is to be: each module at its place,
  each with its material and at least the amount wanted.

## Authoring and building

Write an instance with the classes, element by element, and build the AAS:

```python
from aas_model import Product, build_from_model
from aas_model.submodel_templates.product import production_sequence as ps

vial = Product(id_short="Vial2mL", id="https://smartproductionlab.aau.dk/aas/Vial2mL",
               production_sequence=ps.ProductionSequence(...))
store = build_from_model(vial)          # a BaSyx object store: the shell and its submodels
```

Two of them are written out here too, with the execution model: the filling module and its three components
(`aas_model.resource_instances.modules`: each component offers its capability in its own AAS, in
`AuxiliaryCapabilities`; the module states what holds of each within it, a specialization of the
component's (GeneralizedBy across the AASs), and the offered Filling derived from them) the 2 mL vial (`aas_model.product_instances`, with the Knowledge
of its units), a batch of three of them with its goal (`aas_model.batch_instances`), and an order of ten of them,
every third sampled (`aas_model.order_instances`: the Order AAS, its OrderInformation with its order lines and its
OrderStatus, the order manager's record; plan D56, 4.16 gap 1); `tests/test_example_line.py` builds them as one line and resolves every reference across them. Their AAS JSON is checked in under `examples/aas/`
(`scripts/export_examples.py`).

The lab's reference instances, written out in full, are in iec61499-mgmt-py: the products
(`cell/examples/products`), the processes (`cell/examples/processes`), and the modules, the line, the
planar table and its shuttles built from their specs by `modreg` (`cell/examples/example_line.py`,
which writes every AAS and can publish them to an AAS server).
