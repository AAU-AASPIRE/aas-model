# The execution model: specification

> **Draft 38, 29 Dec 2026** (plan D94, with Tristan): **who may command a resource is one question, whether it is still needed where it is
> another** (17.4). A run occupies every resource once, a carrier like a module. A resource to which it makes a difference offers to be told
> that it is not needed any more (`lab:Dismissing`, vocabulary 0.48), and whoever runs a task, whatever the task is about, tells it as the
> task's use of it ends. A carrier keeps its place (`lab:KeepsPlace`) from where it was sent until its next move or until it is told.
> A capability that takes a unit off a carrier, or puts one on it, needs the carrier at its place for as long as it works (Invariant).

> **Draft 37, 28 Dec 2026** (plan D93, with Tristan): **whoever commands the whole line may occupy a resource once for all units of its run**
> (17.4): the occupant is then the run, `<process AAS id>/runs/<uuid>`, and which unit uses the resource is settled by the order of the
> uses alone. For what stays where it is; a carrier is still occupied for the unit's task. A resource can be handed to a person during the
> run. A unit's turn at a place comes once the unit before it has got there, not once that one has its turn.

> **Draft 36, 28 Dec 2026** (plan D93, with Tristan): **a product's graph says what is done to a unit, not when each resource is occupied**
> (17.4). That follows from the graph by three rules: a resource is in use while a skill of it runs, a place while something is at it, a
> carrier while it holds something. So a unit is planned without Occupying and Releasing and without a condition on its own occupancy,
> and may come back to a resource it had left. Which unit has a resource when is for whoever orders the units: a schedule over all of
> them, or the agents. A task's graph (a changeover, a recovery) still says it itself.

> **Draft 35, 28 Dec 2026** (plan D92, with Tristan): **what a delivery nest has room for is counted as what a supply nest holds** (8.4):
> `lab:PlacesTaken`, raised by a Start effect, asked by a Pre, set back by a person (vocabulary 0.47). The inputs of a call are read with
> its Start effects written (9), so a count can say which place the call is about.

> **Draft 34, 27 Dec 2026** (plan D91, with Tristan): **what is in a unit follows from its product's bill of material** (8.5), so a product
> may take two steps of one capability (a dual-chamber syringe: two compounds, two stoppers). `lab:Incorporated` is a set of entries of
> that bill, `lab:Component` the one a step puts in, `lab:Closed` whether the container is still open (vocabulary 0.46). A subject may be a
> requirement of any value type, and an outcome is assumed for one step.

> **Draft 33, 27 Dec 2026** (plan D89, with Tristan): **a unit starts where a capability takes it from that uses up a piece of what its
> resource is loaded with** (8.4): that piece is the unit from then on. The empty containers are the loading module's load, as the
> stoppers are the stoppering module's; a supply nest is only the place they stand in and says nothing of its content (vocabulary
> 0.45). No planner or executor looks for a nest.
> **Draft 32, 27 Dec 2026** (plan D88, with Tristan): **a recovery brings the whole line back to where an order starts from** (17.12), not what one
> deviation concerns: every variable that differs from its `Initial`, but what is set up between orders (`lab:setUp`, vocabulary 0.44).
> Two capability sets of its own, `RecoveryCapabilities` and `OnRequestCapabilities`; a person's steps at a module. One approval for all its
> tasks, recorded in the order's `Recoveries`; an interrupted order then goes on.

> **Draft 31, 27 Dec 2026** (plan D87): **a resource's state tells whether it takes the next call** (17.6): after a fault it takes none
> until it is reset, so it does not say Execute then but goes to Aborted by itself, with its error. A recovery brings back what else
> stands still (17.12). *(Amended the same day: the executor brings nothing back by itself, and no count of failures leaves a resource out
> or ends a batch. A fault is put right by a recovery that a person approves, and a person decides when to end an order.)*

> **Draft 30, 26 Dec 2026** (plan D85): **what changes the line over between two orders** is described as everything else is, in a
> capability set of its own, `ChangeoverCapabilities`: a plan of an order's units uses none of it, and a plan of a changeover nothing
> else (with who takes the task and leaves it). The first quantifiers in use, and what their `Body` has to name at run time (5.3). A
> condition may compare a number with another state variable (as much as is wanted). A role's `Only` may name a type AAS: the part a
> module is loaded with (17.1).

> **Draft 29, 26 Dec 2026** (plan D86, with Tristan): **what an action undoes when it starts is a Start effect also where it is
> observed or derived** (5.6): a carrier is at no place from when it sets off until it arrives. Nothing waits for such an effect, neither
> before the call, which is what brings it about, nor at its end. What needs it is a process that may start **with** this one (a StartToStart edge):
> it **waits for its own Pre** while the other runs (17.2). So a module is released once the carrier is off its point, which its
> Releasing says as a Pre, and no planner or controller has a rule about places. That is as the carrier begins to leave, not when
> the place is clear (17.7). After a failure a Releasing's Pre is asked only about
> the resource and the unit (17.4).

> **Draft 28, 25 Dec 2026** (plan D84, with Tristan): a formula may read **what the product requires** (a requirement subject as an
> Argument, 5.1), and an End effect's formula what the call answered: what a module used up is what it measured, over the density
> the product states. What a call uses up is a **Start** effect (5.6), so that one that fails is counted; a measurement corrects it at the End.

> **Draft 27, 25 Dec 2026** (plan D82 (2) and (3), with Tristan): two rules that a controller held about one kind of plant are read
> from the AASs. (2) **A derived variable whose value is a reference has a `Derivation`** as a boolean one has (7.2): its value is
> item 1 of the Derivation's Subjects, exactly when `Holds` does. A carrier's `lab:Location` has one, so that being at a place
> is what the carrier's AAS says it is; section 13's rule and the vocabulary's `lab:placeTolerance` go, `derivation.missing` has no
> exception any more, and `derivation.value-type` takes a reference. (3) **Which instances may fill a role now** follows from the
> Pre of what the role does first (17.5), and so does whether a unit may start towards a resource that another one holds (17.4);
> neither names a unit mode or a count of units any more.

> **Draft 26, 25 Dec 2026** (plan D82 (1), with Tristan): what a step needs only **by its end** is its **`Post`**, also where another
> step brings it about (5.6): a shuttle's move needs the module it goes to when it has arrived, not when it sets off. In the
> graph a Precedes may then have a **`Relation`** (17.1, 17.2): `StartToStart`, second may start once first has started;
> `EndToEnd`, second has ended only once first has. An edge without one is what it was, and a reader that takes one with a
> Relation for a plain edge is stricter, never wrong. When an Occupying has started, and whose `OccupiedBy` a place's is: 17.4.
> New code `graph.relation` (17.8).

> **Draft 25, 23 Dec 2026** (plan D77 (3), with Tristan): one Outcome of a OneOf may carry the qualifier **`ExpectedOutcome`**: the
> one that normally happens (5.6). A plan and a schedule count on it until the call has answered; it changes nothing at run
> time and nothing in the process graph. At most one of a OneOf has it (`structure.expected-outcome`).

> **Draft 24, 23 Dec 2026** (plan D77 (5), with Tristan): a Process AAS holds its graphs in one submodel, **`ProcessStructures`**
> (1.0), each a collection under its own name: a **ProcessStructure** (3.0) with what the submodel of that name held before.
> They are the ways the product can be made on the line; where there is one it is `Main`. Every reference into a graph and
> every path of 17.9 has the structure's name in it (`ProcessStructures/Main/Processes/Filling`). A ProcessStructure 2.0
> submodel is no longer read (`graph.version`): its Process AAS is planned anew.

> **Draft 23, 23 Dec 2026** (with Tristan): a process that several Precedes lead to may state its **`Join`**, Any or All (17.1, 17.2).
> Any stays the rule where none is stated, so every graph of before means what it did; where the outcomes before a process
> can make some of its edges true and others false, it must be stated (new code `graph.join`, 17.8).

> **Draft 22, 23 Dec 2026** (plan D75): a capability's **subjects have names**: a `SubjectSet` beside its PropertySet, a term
> naming one by reference (`…/Filling/SubjectSet/Shuttle`) instead of by a number in `CapabilityRelations/Subjects` (4). `Call` is
> now **`SkillInvocation`** (9), its Inputs the one place that says what the skill is sent: draft 21's trial of
> `PropertyRealizedBy` and `PropertyCalculatedBy` (plan D74) and its code `call.link` are taken back. Goals, Knowledge and a
> skill's Conditions keep their `Subjects`.

> **Draft 19, 21 Dec 2026**: **Occupying and Releasing never move a unit** (17.4, plan D61). They only let a task use a
> resource, at every module; custody changes only in the capabilities that work on the unit. The loading module's
> Loading takes the unit from its supply nest onto the shuttle, the unloading module's Unloading and Rejecting take it off the
> shuttle into a nest; their Occupying no longer does. So the shuttle is released after Unloading or Rejecting, no longer while they run.

> **Draft 18, 15 Dec 2026** makes the process graph **flat** (section 17, plan D54): the ProcessStructure 2.0 is no longer
> an IDTA Hierarchical Structures submodel but holds `Roles`, `Processes` (every one a leaf), `Precedes` (a
> RelationshipElement where unguarded, an AnnotatedRelationshipElement with an Outcome of first's capability or a
> Condition naming one of `Guards` where guarded) and `Guards`. Composites, Repeat, Alternatives and OnlyIf are gone until
> they return as groups; a process that realises a product step says so by `Refines`. New codes `graph.precedes`,
> `graph.guard`, `graph.version`; `graph.precedes-siblings`, `graph.alternatives` and `graph.until` are gone.
>
> **Draft 17, 14 Dec 2026** puts a leaf's binding into the leaf and its resources into **roles** (17.5, plan D53): a leaf's
> `Binding` names a role of the EntryNode's `Roles` and its subjects and inputs (a subject inside a resource as a role and an
> idShort path); a role is a type (`derivedFrom`), optionally restricted to instances and distinct from other roles; its
> candidates are asked of the line, never written. The Bindings submodel, NodeId, ExecutionMode, Skill, Candidates and a
> Resource naming another leaf are gone from a Process AAS with a ProcessStructure.
>
> **Draft 16, 14 Dec 2026** makes the occupant of a resource the **task** (plan D50, vocabulary 0.21): a run of a process
> graph, named under its Process AAS (`<process AAS id>/tasks/<uuid>`), a run-time subject of its own (`OccupantSubject`,
> standing for `lab:Task`, 4). `OccupiedBy` holds it, Occupying, Releasing and the implied Invariant name it (17.4), and the
> calls send it as their Session, as the IRI it is (no `exec:Call/Uuid`); the unit keeps its IRI and its custody
> (`HeldBy`), and `Serves(task)` names it. The trace's records are the task's, and the DMP's log joins them on the Session
> (17.10).
>
> **Draft 15, 14 Dec 2026** adds the goal a product's steps give (8.4, plan D49): each required capability's `Post`, generated
> from the vocabulary's posts, what the step leaves the unit with; a batch without a Goal is planned to the product's.
>
> **Draft 14, 11 Dec 2026** adds what an executor records (17.10, plan D48): its tasks, the graph's nodes, the phases of a
> leaf's call cycle and its condition checks as spans in the TSDB, a false check with the evidence the store held.
>
> **Draft 13, 11 Dec 2026** lets `lt` and `gt` take a Range (a requirement subject) as their operand: below its min, above its
> max (section 9, 5.4), so a fill can be classified as in tolerance, underfilled or above tolerance.
>
> **Draft 12, 11 Dec 2026** drops the claim scopes of section 17 (plan D46 withdraws D43): Occupying and Releasing are leaves
> like any other, ordered as the plan has them, so the resources a unit holds may overlap (a hand-over) instead of nesting;
> the executor releases a failed unit's resources from the store (17.4); a leaf may be bound to another leaf's resource
> (17.5), which replaces the scope's; the claim pass and `graph.claim-cross`, `graph.claim-twice` and `graph.claim-narrow`
> go. Deadlock within one process is no longer settled by nesting (18, question 1).
>
> **Draft 11, 7 Dec 2026** adds the process graph (plan D41 to D45, 4.14 step 1): section 17 (new) says what the Process
> AAS's process map means for an executor, so that the BT_Controller and the agents do the same with it: when a node runs or is
> skipped (dead-path elimination, so no join types), guards on Precedes (an Outcome or a condition, evaluated on the store once
> the source has ended), Repeat with Until, Alternatives (our choice, never an outcome's), claim scopes (every skill runs on a
> resource its occupant has occupied, a condition the reader implies; a scope computed from the bindings and custody and run as a
> decorator, released on failure unless the resource holds the product; scopes nest), open bindings, and failure as distinct
> from an outcome; the filling slice as the example, and the graph's validation codes (17.8). Section 1 changes (the
> BT_Controller now compiles the terms itself, D41); Left open becomes 18.
>
> **Draft 10, 1 Dec 2026** makes conditions address what they read through the subjects' types (plan D39; the Type AASs of
> `aas_model.types`, `examples/aas/types/`). (1) **A run-time subject stands for a Type AAS**: its value is an ExternalReference whose
> `GlobalReference` key is the id of the Type AAS of its kind (`…/aas/types/LiquidProduct`, `…/aas/types/Shuttle`), no longer an asset type
> or the products' `…/Product`; an AAS derived from that type, or from a type below it, can be bound to it (4). A place still stands for a point
> kind (`lab:TransferPoint`) and a requirement for a meaning, as they are no AASs. (2) **An Argument is a RelationshipElement**: `first` whose
> value it is, `second` the element read. A subject's element is read through its type: `first` the Subjects item (or a quantifier's
> Variable), `second` the element in the subject's Type AAS, which must be mandatory there [`reference.type-element`], the meaning beside it as
> supplemental semanticId, which must be the element's [`reference.meaning`]; an element of the capability's own AAS has `first` the AAS
> itself. Every Argument has this form because a list's items are of one model type (AASd-108). An element the type declares in
> `Variables/Knowledge` is read from the state store; any other (a coordinate, read as its absolute pose by the meaning `lab:AbsoluteZ`) from
> the AASs (5.1). (3) **A Formula is a typed quantity**: an SMC holding its `Text` and its `Arguments`, its result's meaning as supplemental
> semanticId, its unit a `Unit` qualifier, and a display name naming the quantity ("Lowest needle position"); the sibling `Arguments` of a
> relation, effect, Duration, Cost and Objective is gone (5.5). (4) A Fluent stays a subject and a meaning; on a capability's run-time subject
> its meaning should be declared by the subject's type [`declaration.type`, warning] (7). (5) **Geometry and state belong to subjects**: a
> capability's PropertySet holds its own characteristics and parameters, not copies of another asset's facts (the filling module's
> NestPosition is gone: the needle is measured against the mount of the shuttle holding the vial and the vial's inner bottom); **custody
> stays at the carrier** (the vial stays `HeldBy` its shuttle while the module fills it), and which item of a collection (a nest, a slot) a
> capability means is bound by a condition (open question 28). Sections 4, 5.1, 5.5, 5.9, 6, 7, 7.1, 8.3, 11, 14, 15 and 16 change. The
> reading changes in its subjects' `standsFor`, its Arguments (`state` and `static` carry the `element` read; an element read with a
> meaning carries `property`) and a formula's `meaning` and `unit`; fixtures a18 and d48 to d50 are new, and the codes are 42.
>
> **Draft 9, 1 Dec 2026** makes individuals references, takes the wrapper collections out of the goal and gives the metric an
> objective. (1) **Vocabulary individuals are references.** The value of a reference-valued property in a term (`lab:InTolerance`, the
> value a `FillResult` takes) is a `ValueReference` (a ReferenceElement) holding an **ExternalReference with one `GlobalReference` key** to
> the individual's IRI, its display name the individual's local name (`InTolerance`); a Property of valueType `xs:anyURI` is no operand any
> more: literals are numbers, booleans and strings. The canonical reading is **unchanged**: `{"iri": "lab:InTolerance"}` means the same, only
> the AAS form differs (15). `operand.type` now also says that a reference-valued property is compared with an individual (an
> ExternalReference) or a Subjects reference, and that an `xs:anyURI` Value is a finding of it (fixture d47). (2) **No wrapper around a
> term list.** `Always`, `Sometime` and `AtMostOnce` hold their terms directly (an implicit And, as a phase does), a `Preference` its terms
> directly, `Within` its `Time` (a named child) beside its terms; `SometimeBefore` and `SometimeAfter` keep their two named roles,
> `Trigger` and `Witness`, because their order matters. The `Condition` SMCs inside constraints and preferences are gone; the Goal's own
> `Condition` stays, the goal's phase-like container (as `Pre` is). (3) **Preferences have no weight.** A Metric Argument that
> references a preference stands for its **violation count** (the number of units that violate it); the coefficients are the formula's
> (PDDL3's `(* w (is-violated p))`: `100 * Violations`). A goal with Preferences and no Metric is read as *minimize the total violations*.
> `Preference.Weight` and `preference.weight` (fixture d37) are gone. (4) **The metric wraps its operand in an Objective**, as a relation
> wraps its terms: `Metric` holds exactly one child, `Minimize` or `Maximize` (an SMC, semanticId `exec:Metric/Objective`, the symbol
> `exec-metric#minimize` or `#maximize` of a new content dictionary as supplemental semanticId, display name `Minimize`/`Maximize`), whose
> children are the operand: `Formula` with `Arguments`, or a single `ValueReference` (`exec:Metric/TotalTime` alone). The `Direction`
> Property is gone. Sections 5.1, 5.4, 5.9, 8 (restored below: draft 8's rewrite had dropped sections 7 to 10 by mistake, and they
> return as draft 7 had them, apart from 8), 11, 15 and 16 change; the reading's shapes do not, except that a metric's operand is also
> `{"metric": "total-time"}` on its own and a preference has no `weight`.
>
> **Draft 8, 1 Dec 2026** gives every node a name of its own and drops the bare Fluent. (1) **Display names** (5.9, rewritten): the
> English displayName of a node is *its own name*, never a whole expression, generated by the builders: a relation or effect its
> operator as a word (`Equals`, `NotEquals`, `Less`, `LessOrEqual`, `Greater`, `GreaterOrEqual`, `In`, `NotIn`, `Unchanged`; `Assign`,
> `Increase`, `Decrease`, `Measured`, `Clear`, `Add`, `Remove`), a connective its symbol's word (`And`, `Or`, `Not`, `Exists`, `ForAll`,
> `When`, `OneOf`; trajectory constraints `Always`, `Sometime`, `AtMostOnce`, `SometimeBefore`, `SometimeAfter`, `Within`), a Fluent its
> property's label (`Held`, `Position`), a reference the displayName of what it references, a literal its value as text (`True`, `0.0`), a
> formula `Formula`, a structural child its role (`Body`, `Then`, `Condition`, `Arguments`, `Variable`). The words are a table
> (`SYMBOL_LABELS` in `constants.py`) that the lab's content dictionaries repeat. Draft 7's substituted view of a formula
> (`2 · Position / Speed`) is gone. Display names are a view: consumers never read them; they make every node readable in viewers that
> show the displayName before the idShort (the BaSyx web UI does), while the idShorts `Term_00` ... keep the order. (2) **No bare
> Fluent**: a boolean condition is always `Equals(Fluent, True|False)`; a Fluent is the child of a relation or effect only, so
> `fluent.not-boolean` is gone (a Fluent in a condition position is `structure.placement`). `Not(Equals(Held(u), True))` stays valid and
> differs from `Equals(Held(u), False)` for an unknown value (5.6, unchanged). (3) Duration, Cost, Metric (and, where it is a formula, an
> Initial) carry a semanticId of their own (5.1). Sections 5, 5.1, 5.2, 5.5, 5.6, 5.9, 6, 11, 14, 15 and 16 change; the canonical reading's
> shapes do not (a boolean atom is `{"condition": {"op": "eq", "args": [FLUENT, {"boolean": true}]}}`, as every relation).
>
> **Draft 7, 1 Dec 2026** makes a formula's arguments positional, in the style of Subjects. `Arguments` is a **SubmodelElementList**
> (semanticIdListElement `exec:Term/Argument`) of ReferenceElements without idShort, each with an English displayName saying what it is
> (`Position`, `Inner bottom height`), and the formula's text refers to them by index: `$0`, `$1`, ... (0-based, the list's index, as a
> term references `Subjects/<i>`). Names in the text are gone; `pi`, `min` and `max` stay. Why: it is consistent with Subjects (a list, a
> displayName authored and required, a reference by index); an idShort of an Argument no longer has to be a valid idShort or avoid the
> reserved `pi`, `min`, `max`; and two formulas merged at the levels of a specialization (section 10) cannot collide by name. The
> displayName of the `Formula` Property was a generated readable view with the arguments' names put in (`2 · Position / Speed + Volume /
> FlowRate + Weighing`); draft 8 replaces it by `Formula`. `formula.alias` is renamed `formula.argument` (an index with no
> argument) and `formula.argument-name` is new. Sections 2, 5.1, 5.5, 5.9, 6, 8.3, 11, 15 and 16 change; formulas in relations and
> effects (`Term_01` with its sibling `Arguments`), a Duration, a Cost, a Metric and an Initial (as 5.1 lets it be a formula) all use the list.
>
> **Draft 6, 30 Nov 2026** moves the operator out of the atom and makes the state variable a term of its own. A **Fluent**
> (`exec:Fluent`) is one property of one subject and nothing else: the `Subject` and, as its supplemental semanticId, the
> property's meaning. A condition is a **relation** (`exec:Relation`) and an effect an **effect** (`exec:Effect`): nodes whose
> kind is their operator, the symbol IRI of draft 4 being their supplemental semanticId, as a connective's already is, with
> positional children `Term_00` (the Fluent) and `Term_01` (the operand: a literal, a reference, a formula with its
> `Arguments`, or another Fluent, so `Position(S0) ≥ Position(S2)` is expressible); `unchanged`, `measured` and `clear` have only the
> Fluent. A **boolean condition is a bare Fluent** (`Stoppered(S1)`) and its negation is `Not`; there is no `= true` (draft 8 reverses this: a
> boolean condition is `Equals(Fluent, True)`). Display names are **generated** and never authored (5.9); what an author says in words is the
> term's description.
> Sections 5.1 to 5.6, 5.9 (new), 7.1, 7.2, 8, 11, 14, 15 and 16 change; the connectives (5.2), formulas (5.5) and the
> operator symbols (5.4) do not, but where the symbol sits does.
>
> **Draft 5, 30 Nov 2026** takes arithmetic back to text, and keeps the typed, shallow logic of draft 4 as it is. A computed
> operand is a `Formula` Property (`xs:string`, infix text) beside an `Arguments` SMC of ReferenceElements whose idShorts are
> the names the formula uses (what draft 2 called `Uses`, renamed); a name binds to nothing else (5.5). The `Expression` tree
> of draft 3 (`Apply`, `Symbol`, the OpenMath arithmetic symbols) is gone, and with it `structure.kind` for arity and for an
> unknown arithmetic symbol; `formula.syntax`, `formula.alias` and `formula.unused` are back (section 11). Why: the tree was
> deep (one SMC per operator and number), nobody reads it, and the binding of a name is local and checked. A formula may be
> shown as MathML by a renderer (a view, for a plugin of the web UI later); it is never stored. Sections 5.1, 5.5, 8.3, 11, 15
> and 16 change; the operators and connectives of draft 4 (5.2 to 5.4) do not.
>
> **Draft 4, 30 Nov 2026** makes every identifier of an operation a standard symbol IRI, and keeps the typed, shallow term
> structure. The operators of atoms (`eq`, `geq`, `in`, `assign`, …), the connectives (`and`, `forall`, `when`, …) and the
> trajectory constraints (`always`, `within`, …) are OpenMath content-dictionary symbols: OpenMath's own (`relation1`,
> `set1`, `logic1`, `quant1`) where it has them, the lab's (`exec-conditions`, `exec-effects`, `exec-temporal`, in
> `docs/cd/`) where it has not. An atom's Operator is a Property holding the symbol's IRI (5.4); a connective carries its symbol
> as a supplemental semanticId (5.2); the reading's `op` is the symbol's name in its dictionary (15). Sections 5.2 to 5.5,
> 8.1, 11, 12, 15, 16 and 17 change; the structure (semanticIds, children, operands) does not.
>
>
> **Draft 3, 30 Nov 2026** made arithmetic a tree (`Expression`, MathML Content); draft 5 supersedes it (16).
>
> **Draft 2, 30 Nov 2026** adds what the earlier AIPlanning model had (PDDL's metrics, processes and events, trajectory
> constraints and preferences) and `min`/`max` in formulas: Cost (5.8), Processes and Events (7.1), Derivations (7.2),
> a Goal's Constraints, Preferences and Metric (8.1 to 8.3); the model is again a superset of the PDDL flavours. The new
> codes and features are in sections 11 and 12, the reading in 15; section 16 lists what it supersedes.
>
> **Draft 1, 26 Nov 2026.** Phase 0 of the execution plan (`aaspire-internal/docs/execution-plan.md`, section 5):
> the contract every consumer's reader (modplan's, the line planner's), modreg's validator and the behaviour tree's
> compiler build against. It restates decisions D1 to D38 and section 4.2 of the plan as rules, and
> states what the plan left open where Phase 1 needs an answer. Answers marked **Provisional** are this draft's (open
> questions 6, 13 and 16); they hold until the ARSO owners agree or change them. aas-model's templates
> (`submodel_templates/execution.py`, `knowledge.py`, `batch.py`) implement the structure; where this text and
> they differ, section 16 lists it.
>
> "Must" is a rule the validator checks (its code in brackets, section 11); "should" is advice it may warn about.

## 1. Scope

The execution model says, for each capability, **who takes part** (Subjects), **what must hold** (ConditionSet) and
**what changes** (EffectSet), over the symbolic state of the world: state variables, each a property of a subject.
One model serves module-level skill planning (modplan), line-level planning (the line planner, in every formalism of
D22) and execution (the behaviour tree and the agents, on the process graph of section 17).

| Reads the term trees | Does not |
|---|---|
| modreg's check (the validator); modplan and the line planner, each with a reader of its own; the line planner's compilers (PDDL, FOND); since D41 the BT controller, which compiles the terms of the process graph into its tree itself (section 17; until then it ran the queries the planner compiled, D24), and the agents | The DMP (D2): it maps skills and writes observed state |

Out of scope: the device contract (Skills `Conditions`, `Completion`; D21), 02020's `ConstraintSet` (D5, used for
matching only), and how the tree is built (Phases 6 and 7).

## 2. Identifiers

- **Structure** (what an element is) is its semanticId. The execution model's are under
  `https://smartproductionlab.aau.dk/execution/` (`exec:` below) with a version suffix: `exec:Condition` is
  `https://smartproductionlab.aau.dk/execution/Condition/1/0`. State declarations use `…/state/` and
  `…/variables/Knowledge/1/0`; goals `…/goal/Condition/1/0`.
- **Meaning** (which property, which outcome, what a requirement is) is a supplemental semanticId from the lab
  vocabulary (`lab:` = `https://smartproductionlab.aau.dk/semantics/`, AAU-AASPIRE/ontologies). Nothing is
  matched by idShort or display name: an idShort like `Term_00` only orders, and a display name is for people.
- **Symbol** (what an operation is: an operator, a connective, a trajectory constraint) is an
  OpenMath symbol IRI `<CDBase>/<cd>#<name>`: with CDBase `http://www.openmath.org/cd` for OpenMath's own dictionaries
  (`relation1#geq`), with CDBase `https://smartproductionlab.aau.dk/cd` for the lab's (`exec-effects#assign`). The rule
  throughout: **the semanticId says the structure, the symbol and the vocabulary term the meaning**. The lab's dictionaries
  are OpenMath 2 CD files (`.ocd`) in `docs/cd/`, each symbol with a description and a role (5.4).
- **Provisional (open question 6).** The `exec:` IRIs stay as they are until the ARSO owners decide between
  `arso:` and `pprl:`; a rename is then a one-to-one table in each reader, not a change of the model.
- **Where the code lives (27 Nov; plan D24, revised).** Each consumer reads the model with a reader of its own, into
  the types its algorithm needs: modplan (`modplan.execution` in aaspire-tools) and the line planner (pddl-planner).
  Code may be copied between them; what keeps them in agreement is that every reader passes the shared fixtures
  (section 15). The validator (section 11) is modreg's check. This document and the fixtures stay in aas-model,
  beside the templates that write the structure they describe.

## 3. Where the model lives

```
CapabilityContainer
├─ Capability · PropertySet                    02020 (PropertySet: the capability's properties)
├─ SubjectSet                                  who takes part, each by name (section 4)
└─ CapabilityRelations
   ├─ RealizedBy · ComposedOfSet · GeneralizedBySet          02020
   ├─ ConstraintSet                            02020, as IDTA has it; not part of this model (D5)
   ├─ ConditionSet   Pre · Invariant · Post    terms (section 5)
   ├─ EffectSet      Start · During · End      terms
   ├─ Duration       Value | Formula + Arguments    seconds (section 5.7)
   ├─ Cost           Value | Formula + Arguments    in the metric's unit (section 5.8)
   └─ SkillInvocation   Inputs · Success · ErrorCode   operands, for the behaviour tree (section 9)
```

Besides capabilities, terms appear in a **Goal** (a submodel of any AAS that states one, e.g. a batch: `Subjects`,
`Condition` and, optionally, `Constraints`, `Preferences` and `Metric`, section 8), and state is declared in the
**Knowledge** of an AAS's Variables (section 7), with, optionally, the `Processes` and `Events` that change it without
an action (7.1) and the `Derivation` of a derived variable (7.2).

A primitive skill's **Conditions** (ARSO 0.16) are terms too: `Subjects`, whose item 0 is the resource whose skill it is
(its own AAS, as a capability's `SelfSubject`), and `Pre`, `Invariant` and `Post`, each holding terms as a ConditionSet's
sections do. A Fluent reads a variable the resource's Knowledge declares (observed from the signal of the device), an operand
is a `Value`, a `ValueReference` to an input of the skill's Start Operation or a `Formula` whose Arguments are those inputs
(first `THIS_AAS`). They are the device contract the resource's program checks as it runs (D21), not a capability's
conditions: no planner reads them, and they say nothing the capability the primitive realizes would have to repeat. A
comparison of a signal within a tolerance of a target, `ABS(ActualPosition - Position) < 0.001` in the program, is two linear
relations (`Position > $0 - 0.001`, `Position < $0 + 0.001`), so the grammar of formulas (5.5) needs no `abs`.

A capability is read **on its own**: everything it means is in its own container (D32). GeneralizedBy and
the class semanticId record where its terms come from; no consumer merges across them (section 10).

## 4. Subjects

A capability has its subjects in a **`SubjectSet`** (`exec:SubjectSet`, an SMC beside the PropertySet; draft 22, plan D75), one
**SubjectContainer** (`exec:SubjectContainer`, an SMC) each. The container's idShort is the subject's **name**, by which terms and
the SkillInvocation refer to it: a ModelReference ending in `<capability>/SubjectSet/<name>`. It holds one ReferenceElement,
`Subject` (`exec:Subject`), and must have an English displayName [`structure.subject-name`] saying who it is ("Unit being filled").
The lab uses the same name for the same part in every capability: `Resource` (whose capability it is), `Unit`, `Shuttle` (`Carrier`
where it may be another), `Task`, `Nest`, `Place`, `Required<Property>` for a requirement. The order in the set has no meaning to
the model; a plan binds a run-time subject as `Subject_<nn>`, nn its place in the set (17.5), so a plan holds for the capability it was made with.

A Goal, a Knowledge element and a primitive skill's Conditions have theirs in **`Subjects`**, an ordered SML
(`semanticIdListElement` `exec:Subject`) of ReferenceElements. Its items have no idShort (AASd-120); terms refer to one by its
**index** (`Subjects/<i>`), and each has the displayName. A reader takes a capability with `Subjects` in its CapabilityRelations
too (until draft 22 the only form); aas-model refuses one with both. In the rest of this document, "the Subjects" of a capability are
those of its SubjectSet, and an example's index is the place in it.

| Kind | Value | Bound by | Example |
|---|---|---|---|
| **Fixed** | ModelReference to an AAS (Self, a component) or to an element of the capability's own AAS (a module's own transfer point) | the model | `This module → FillingModule` |
| **Run-time** | ExternalReference to what it stands for: the id of the **Type AAS** of its kind (draft 10: `…/aas/types/LiquidProduct` for a unit whose container's geometry a term reads, `…/aas/types/Product` for any unit, `…/aas/types/Shuttle` for a carrier), a point kind for a place (`lab:TransferPoint`), or `lab:Task` for the **occupant** (draft 16, `OccupantSubject`: the task the resource serves) | the planner (which one), the behaviour tree (binds it; a unit is the IRI its instance minted, D35; the occupant its task, `<process AAS id>/tasks/<uuid>`, D50) | `Unit being filled → …/aas/types/LiquidProduct`, `Task served → lab:Task` |
| **Requirement** | ExternalReference to a meaning (`lab:FillVolume`); the item carries the supplemental semanticId `exec:Subject/Requirement` | the tree builder: the element of the batch's product type with that meaning (D19) | `Required fill volume → lab:FillVolume` |

- What a run-time subject stands for is matched along `derivedFrom` where it is a Type AAS (draft 10): an AAS can be bound to
  it if it is derived from that type or from a type below it (a planar shuttle, derived from the PlanarShuttle type, which is
  derived from the Shuttle type, for `…/aas/types/Shuttle`); the types' tree is the ontology's kinds (`Vocabulary/types.ttl`), and
  a planner's types are this tree. Where it is a vocabulary class (a point kind), by `rdfs:subClassOf*` and `owl:equivalentClass`
  (either way) (D7; vocabulary 0.11 makes `lab:Occupying` the same class as `lab:Receiving`).
- **What a term may read of a subject** is what its type makes mandatory (D39): an Argument's element must be mandatory in the
  subject's type [`reference.type-element`], and a Fluent's meaning should be declared there [`declaration.type`, warning]. So
  addressing is checked when the AAS is authored, never a search by meaning at run time. Who a run-time subject is, is bound by
  conditions on state: the shuttle holding a unit is `HeldBy(unit) = shuttle`, **custody staying at the carrier**; which item of a
  collection (a nest, a slot) a capability means is bound the same way, custody then pointing at the element (open question 28).
- A subject is bound to the narrowest element a script or term needs, never a whole AAS where one element will do.
- Subjects hold the action's **parameters** only. A quantifier's variable is not a subject (section 5.3).

## 5. Terms

A term is an SMC whose semanticId is its kind [`structure.kind`]. Terms have ordering idShorts (`Term_00`) that
carry no meaning. A node's displayName is its own name, generated (5.9), and the term's description may say in words what it states
("Unit held here"). Several terms directly under a phase (Pre, End, …) or a container (Body, Then, an Outcome) form an
implicit And. Terms nest freely within the rules of 5.2.

### 5.1 Fluents, relations and effects

Three kinds make up what a condition or an effect says about the state:

| Kind | semanticId | Supplemental semanticId | Children | Where |
|---|---|---|---|---|
| **Fluent** | `exec:Fluent` | the property's **meaning**: exactly one, a vocabulary property [`structure.meaning`] | `Subject` (`exec:Term/Subject`): ModelReference to an item of the capability's (or goal's) Subjects, or to the `Variable` of an enclosing quantifier [`reference.subject`]. Nothing else [`structure.kind`] | the first child of a relation or effect; the operand of a relation or effect; never a term of its own (a boolean condition is `Equals(Fluent, True)`, 5.6) |
| **Relation** | `exec:Relation` | the **operator symbol** of a condition (5.4) [`structure.kind`] | `Term_00` a Fluent; `Term_01` the operand, except for `unchanged` (a `Formula` holds its own Arguments, draft 10) | conditions |
| **Effect** | `exec:Effect` | the **operator symbol** of an effect (5.4) [`structure.kind`] | `Term_00` a Fluent; `Term_01` the operand, except for `measured` and `clear` and for a Process's effects; `Rate` (`exec:Effect/Rate`) | effects |

The semanticId says the structure and the supplemental semanticId the meaning, as everywhere (section 2): a Fluent's is a
vocabulary property, a relation's or effect's an operator symbol, told apart by the prefix (a symbol begins with one of the two
CDBases of section 2). A node's children are **positional** (`Term_00`, `Term_01`: the idShorts only order, as ever, and the
kind of `Term_01` is its semanticId): a relation is the application of its operator to two terms, as OpenMath writes
`geq(a, b)`; a unary operator has one. A relation or effect with a different number of children than its operator takes is
`structure.operand`. The `Rate` is a named child beside the positional ones, on an End effect (optional) and on a Process's
effects (required, 7.1) [`structure.rate`]: a reference to the rate the change runs at.

**Relation or effect, not one generic node.** `exec:Relation` and `exec:Effect` are two kinds, not one `Apply`: the semanticId
already says which list the operator must come from and where the node may stand (a relation under an EffectSet phase, an
effect under a ConditionSet phase, is `structure.placement`, 5.2), so that check needs no look at the symbol. One generic
id would move that rule into the symbol's prefix.

**Operands** (`Term_01`; the kind is its semanticId).

| Operand | Form | Resolves to |
|---|---|---|
| `Value` | Property; its valueType matches the Fluent's property's value type (`xs:double` for number, `xs:boolean`, `xs:string`); a reference-valued property has no literal, so an `xs:anyURI` Value is a finding (draft 9) [`operand.type`] | a literal: a number, a boolean or a string |
| `ValueReference` to an individual | ExternalReference with one `GlobalReference` key, the IRI of a vocabulary individual (`lab:InTolerance`); its display name the individual's local name (`InTolerance`); the Fluent's property is reference-valued [`operand.type`] | the individual, an IRI (draft 9: it was an `xs:anyURI` Property) |
| `ValueReference` to a Subjects item | ModelReference ending in `SubjectSet/<name>` (or `Subjects/<i>`) | the subject's bound identity (`HeldBy := This module`) |
| `ValueReference` to an Operation variable | ModelReference passing through an Operation (`Skills/Filling/Start/Start/Volume`) | the value the call sent (input) or the device answered (output); known when the call is made or answered |
| `ValueReference` to another element | ModelReference to a Property or Range of an AAS: a PropertySet `Value`, a step binding of a composite skill, another capability's `Duration/Value` | a constant, read with the model |
| `Formula` | an SMC holding its `Text` and its `Arguments` (draft 10; section 5.5) | a number |
| **Fluent** | a Fluent (`Position(S0) ≥ Position(S2)`, `HeldBy(S1) := Location(S0)`) | the value of that property of that subject **in the state the term is evaluated in** (before the phase, for an effect). Its value type must be the first Fluent's, and it must be single-valued (the operand of `in`, `notin`, `add` and `remove` is one element) [`operand.type`]. Unknown: a relation does not hold (5.6); an effect is a run-time error of the action, as an `increase` of an unknown value is |

**Kinds that name themselves.** `Duration` (`exec:Duration`), `Cost` (`exec:Cost`) and a goal's `Metric` (`…/goal/Metric/1/0`) are SMCs with a semanticId
of their own, and so are their children (`exec:Term/Value`, `exec:Term/Formula` with its `exec:Term/Formula/Text` and `exec:Term/Arguments`; the Metric's one `Minimize` or
`Maximize`, `exec:Metric/Objective`), as an `Initial` is (`…/state/StateVariable/Initial/1/0`; one that is a formula would carry a `Formula`): a viewer that
shows semanticIds shows what each is. Nothing is matched by idShort.

In a relation or effect the `Formula` is itself `Term_01`; in a Duration, a Cost, a Metric's Objective and an Initial the operand keeps the names
`Value` and `Formula` (an Objective also `ValueReference`), as there is nothing to order. A Formula holds its own `Arguments` (draft 10; until draft 9 a sibling).

An `Argument` is an item of the formula's `Arguments` list: a **RelationshipElement** (`exec:Term/Argument`) without idShort, with an English display
name that says what it is and that the formula's text names by its index `$i` (draft 10). `first` says **whose** value it is, `second` **what** is read:

| Argument | `first` | `second` | Supplemental semanticId | Read from |
|---|---|---|---|---|
| an element of this AAS (a PropertySet value, an Operation variable, a step's binding, another capability's `Duration/Value`; in a Metric a Preference) | this AAS (ModelReference to its shell) | the element | none | the AAS, with the model (an Operation variable: when the call is made or answered) |
| an element of this AAS read as a quantity of it (a coordinate's absolute Z) | this AAS | the element (a Coordinate) | what is read (`lab:AbsoluteZ`: the Z composed along `RelativeTo`) | the AASs |
| a **subject's element** | the Subjects item, or a quantifier's `Variable` | the element in the subject's **Type AAS** (`…/aas/types/LiquidProduct/submodels/Variables` · `Knowledge/InnerBottomHeight`), mandatory there [`reference.type-element`]; for a fixed subject, the element in its own AAS | the element's meaning, or for a coordinate the component of its absolute pose; it must agree with the element [`reference.meaning`] | the **state store** where the element is in the type's `Variables/Knowledge` (`state`); otherwise the bound AAS (`static`: the shuttle's `Coordinates/Mount`) |
| what the product requires (draft 28: the density of its liquid) | this AAS | the item of the capability's Subjects, a requirement subject of one value | none | the product, when the tree is built |
| a metric total (8.3) | this AAS | ExternalReference to `exec:Metric/TotalTime` or `TotalCost` | none | the plan |

**A step's Binding is an operand too** (D40). In a composite skill (ARSO Skills 0.17) each `StepBinding` hands an input of the step's skill
a `Value`, a `SourceElement` (an input variable of the composite's Operation, or an `Output` of an earlier step of the same flow) or a
`Formula` whose Arguments are such elements (`min(60.0, max(0.0, $0))` with `$0` the Output that gives `Weigh.Weight`). The Formula is
the one of this section (`exec:Term/Formula`), not a copy. An Output without an `OutputId` is a result only a later step is handed;
one with an OutputId is also a result of the composite's command. modgen computes a Formula in a block of its own before the step
starts, and refuses one whose bounds (interval arithmetic over the inputs' limits) leave what the input takes.

Why one RelationshipElement for all (draft 10, D39): a subject's element is a pair, the subject and an element of its type, and a
RelationshipElement is the AAS's pair of references; the list's items must all be of one model type (AASd-108), so the Arguments that read
the capability's own elements take the same form, with `first` the AAS itself. Why through the type: the element's existence and its place are
then checked when the model is authored (it is mandatory in the type, and every AAS bound to the subject conforms to the type), where a
meaning alone (draft 9's `Subjects/1 · lab:RimHeight`) promised neither. The meaning stays on the Argument so that a consumer reads one capability
without fetching the types (D32); the validator checks that it is the element's.

**Rate** references an Operation variable or a constant: the change runs continuously at that rate (per second, in
the property's unit) from start to end.

### 5.2 Connectives

| Kind | Symbol (supplemental semanticId) | Name in the reading | Children | In conditions | In effects |
|---|---|---|---|---|---|
| `exec:And` | `logic1#and` | `and` | terms | yes | yes |
| `exec:Or` | `logic1#or` | `or` | terms (≥ 2) | yes | no |
| `exec:Not` | `logic1#not` | `not` | exactly one term (a relation or a connective) [`structure.not-arity`] | yes | no |
| `exec:Exists` | `quant1#exists` | `exists` | `Variable`, `Body` (terms) | yes | no |
| `exec:ForAll` | `quant1#forall` | `forall` | `Variable`, `Body` (terms) | yes | yes |
| `exec:When` | `exec-effects#when` | `when` | `Condition` (condition terms), `Then` (effect terms) | no | yes |
| `exec:OneOf` | `exec-effects#oneOf` | `oneOf` | `Outcome`s (≥ 2), each an SMC of effect terms with its meaning as supplemental semanticId and, since D40, the `Condition` that selects it (section 9); one may be the expected one (5.6) | no | End only |

Every connective carries its symbol as a supplemental semanticId, beside its semanticId: the semanticId is what a reader
dispatches on (the structure: the children it has), the symbol is what the term means, in a vocabulary other tools know
(`logic1#and` is MathML's `and`; `quant1#forall` is OpenMath's binder, here with the Variable and Body as its binding
and its scope). A OneOf has two supplemental semanticIds: its symbol and its own meaning (what is decided:
`lab:FillResult`); they are told apart by their prefix (a symbol begins with one of the two CDBases of section 2). A
connective without its symbol, or with another connective's, is a `structure.kind` finding at the term. A reader that
needs only the structure may ignore the symbol; that the two agree is the validator's.

A condition kind (a relation, a connective that is only a condition) under an EffectSet phase (outside a When's
`Condition`), or an effect kind under a ConditionSet phase or a Goal, is an error [`structure.placement`]. A Fluent is the child of a
relation or effect (`Term_00`, or `Term_01` as an operand) and nothing else: a Fluent directly under a phase, a connective, a `Body`, a
`Condition`, a `Then` or an Outcome is `structure.placement` too (draft 8: there is no bare Fluent; the templates cannot hold one, so
there is no fixture). A OneOf must not nest in another OneOf, a When or a ForAll
[`structure.placement`].

### 5.3 Quantifiers (Provisional, open question 16)

A quantifier declares its own variable: `Variable` (`exec:Variable`) is a ReferenceElement **inside the
quantifier** whose value is an ExternalReference to what it ranges over (as a run-time subject's is), with a
displayName ("Any vial on the tray"). The Fluents in its `Body` name it as their `Subject` (or an Argument does) by a
ModelReference to that `Variable` element. Scope is containment: a reference to the Variable of a quantifier that
does not enclose the term is an error [`reference.scope`].

The variable ranges over the objects of that kind **in the problem**: for a planner, the objects of its problem; at
run time, the subjects the state store knows of that kind. The behaviour tree never binds a quantifier's variable;
the compiled query does. The store does not say what kind of thing a subject is, so at run time the `Body` has to name what it
holds of: by a value it has or as the value of another's variable, in a relation other than `NotEquals` (draft 30). The first ones in use are the
changeover's (plan D85): a module goes to a place where *no module* is installed, and is worked on by hand while it serves
*no task*. `ForAll` and `When` are compiled by nobody yet.

This replaces aas-model's current `QuantifiedVariable`, which references an item of Subjects (section 16).

### 5.4 Operators

The operator of a relation or effect is the IRI of a symbol, carried as the node's **supplemental semanticId** (a connective's
symbol is carried the same way, 5.2). Its **name** is the part after the `#`; the reading (15) and this document use the name, and
no name occurs twice in the list. The first column is a relation's or effect's kind, then its children.

| Symbol (`http://www.openmath.org/cd/…`) | Name | Property | Where | Children | Meaning |
|---|---|---|---|---|---|
| `relation1#eq`, `relation1#neq` | `eq`, `neq` | single | conditions | Fluent, any operand | the value equals / differs from the operand |
| `relation1#lt`, `#leq`, `#gt`, `#geq` | `lt`, `leq`, `gt`, `geq` | single, number | conditions | Fluent, number | comparison: `geq` is "the value is at least the operand". Draft 13: with a requirement subject (bound to a Range) as the operand, `lt` is "below its min" and `gt` "above its max" (an Outcome's Condition, section 9) |
| `set1#in`, `set1#notin` | `in`, `notin` | set | conditions | Fluent, one value | membership: the **operand** is (not) a member of the Fluent's set (OpenMath's `in(element, set)`; the relation reads `operand in Fluent`). Since D40, where the operand is a requirement subject (bound to a Range), the Fluent is a single number and the relation reads `Fluent in [min, max]` (an Outcome's Condition, section 9) |
| `exec-conditions#unchanged` (lab) | `unchanged` | single | Invariant only [`operator.unchanged`] | Fluent | a lock: nothing else changes the value while the action runs |
| `exec-effects#assign` (lab) | `assign` | single | effects | Fluent, any operand | the value becomes the operand |
| `exec-effects#increase`, `#decrease` | `increase`, `decrease` | single, number | effects (not During) | Fluent, number | the value changes by the operand |
| `exec-effects#measured` | `measured` | single | End effects | Fluent | the value becomes known; which value is not known before |
| `exec-effects#clear` | `clear` | single | effects (not During) | Fluent | the variable has no value afterwards (a module no longer serves anyone) |
| `exec-effects#add`, `#remove` | `add`, `remove` | set | effects (not During) | Fluent, one value | the value joins / leaves the set |

(The lab's symbols have the CDBase `https://smartproductionlab.aau.dk/cd`: `https://smartproductionlab.aau.dk/cd/exec-effects#assign`.)

**Why the symbol is the node's supplemental semanticId**, not an `Operator` child (drafts 4 and 5). The operator is what a relation
*is*: `geq(Position(S0), FillPosition)` is the OpenMath application of `geq` to two terms, and a node whose kind is its operator needs
no child to say it. It is the mechanism connectives already use (5.2), so a reader dispatches on the semanticId (the structure: which
children) and takes the meaning from the symbol everywhere the same way; an AAS tool shows it as the node's semantics. What the
`Operator` Property bought (a closed choice a form can show with its allowed values) is not lost for the web UI, which can offer the
symbols of the kind's list when it edits the semanticId. The symbol is still the IRI, and a string comparison resolves it.

**The content dictionaries.** The lab's symbols are defined in OpenMath 2 content dictionaries, `docs/cd/exec-conditions.ocd`
(`unchanged`), `exec-effects.ocd` (`assign`, `increase`, `decrease`, `measured`, `clear`, `add`, `remove`, and the
connectives `when`, `oneOf`), `exec-temporal.ocd` (8.1) and `exec-metric.ocd` (`minimize`, `maximize`, 8.3), each `CDDefinition` with its `Name`, `Role` and `Description`. Every
role is `application`: a relation or effect is the application of its operator to the Fluent and the operand, a connective
the application of its symbol to its terms (`forall` and `exists` of `quant1` are OpenMath binders: here the Variable and the
Body are the binding and the scope, not a lambda). aas-model's `constants.py` holds the IRIs; the test
`tests/test_content_dictionaries.py` keeps the files, the constants and the fixtures in step.

The operator must suit the Fluent's property's cardinality and value type in the vocabulary [`operator.cardinality`];
During allows only `assign` [`operator.during`]. A condition on a property that some effect makes `measured`
should not use `eq` [`operator.equal-measured`, warning]: compare with a range, or branch on the classification.
A relation or effect whose operator symbol is not a symbol of its kind's list (an unknown symbol such as `relation1#approx`, an
effect's symbol on a relation, a word like `equal` of draft 3, none at all) is a **`structure.kind`** finding at the node; the
rules of `operator.*` apply to a known symbol only. A reader keys them by the symbol (name `geq`), never by a string compared
with a word.

### 5.5 Formulas

A computed operand is a **`Formula`** (`exec:Term/Formula`), an SMC (draft 10; in a relation or effect it is `Term_01`) holding its **`Text`**
(`exec:Term/Formula/Text`, a Property of `xs:string`: the infix text) and its **`Arguments`** (`exec:Term/Arguments`, an SML as Subjects is) of RelationshipElements
(`exec:Term/Argument`) without idShort. The text refers to an Argument by its **index** in the list, `$0` for the first, and its value is what the
index stands for (5.1: an element of this AAS, a subject's element through its type; in a Metric also the references of 8.3).

**A Formula is a typed quantity** (draft 10). Its supplemental semanticId is the **meaning** of its result (`lab:Position`: the needle's lowest
allowed position) and its `Unit` qualifier (kind `ConceptQualifier`, as the lab's other values carry one) the unit the result is in (`mm`); its
display name names the quantity ("Lowest needle position"), written by its author (5.9). They are for people and checks: the result must suit what
it is compared with or assigned to, which a validator may check against the Fluent's meaning and unit; no consumer computes with them. A formula
should say both [no code yet]; a Duration's is in seconds and a Cost's in the metric's unit (5.7, 5.8) without saying so. The display name of each Argument (English, required [`formula.argument-name`]) says what it is, and
nothing binds by it: **an index binds only to the formula's own Arguments**, as a `Subjects/<i>` reference binds to the capability's
Subjects. Why indexes and not names (draft 7): it is the style of Subjects; there is no idShort to validate and no reserved word to
avoid (`pi`, `min`, `max` were not allowed as names); and merging the formulas of two levels of a specialization cannot make two names
collide. The formula is the only text in the model besides identifiers (W3C EBNF):

```ebnf
Formula    ::= Term ( ( "+" | "-" ) Term )*
Term       ::= Factor ( ( "*" | "/" ) Factor )*
Factor     ::= Number | "pi" | Alias | Function | "(" Formula ")" | "-" Factor
Function   ::= ( "min" | "max" ) "(" Formula ( "," Formula )+ ")"     /* two or more arguments */
             | "sqrt" "(" Formula ")"                                /* one argument */
Number     ::= Digit+ ( "." Digit+ )? ( [eE] [+-]? Digit+ )?
Alias      ::= "$" Digit+                  /* the 0-based index of an item of this formula's Arguments */
```

Whitespace between tokens is ignored; `min`, `max`, `sqrt` and `pi` are the names of OpenMath's `minmax1#min`, `minmax1#max`,
`arith1#root` (of degree 2) and `nums1#pi`. The formula must parse [`formula.syntax`], every index in it must be an Argument [`formula.argument`], every Argument must have an
English display name [`formula.argument-name`], and every Argument should be used [`formula.unused`, warning]. The parse is the reading's AST
(15): `+`, `-`, `*` and `/` binary and left-associative (`a + b + c` is `(a + b) + c`), unary minus `neg`, `min` and `max` of two
or more, `sqrt` of one, numbers as floats. Numbers are in the unit of the property the term is about (its concept description); literals carry no
units, and the author converts (`1000 * ContentVolume` for mL to mm³).

**Linearity** is a rule on the parsed formula. It is linear in every index whose Argument is a state variable some effect in the
domain changes [`formula.linear`]: two such names multiplied, or one divided by another's value, are refused (a `*` node with two
or more of them, or a `/` whose divisor reads one); constants and parameters may multiply and divide freely. `min` and `max`
(draft 2: `max(2, Stroke / Speed)`) are piecewise linear, so a planner that handles a changing state only through linear terms
cannot take them over one: a `min` or `max` over a changing state counts as **non-linear** where the condition is watched over
time (an Invariant, a Process's condition, an Event's condition) [`formula.linear`]. Over constants and parameters it is allowed
anywhere, and over a changing state where the value is read at one instant (a Pre, a Post, an effect's operand, a Duration, a
Cost, a goal's condition and metric). `sqrt` (18 Dec: a distance, `sqrt(($2 - $0) * ($2 - $0) + ($3 - $1) * ($3 - $1))`) is not
linear: over a state some effect changes it counts as a product of two [`formula.linear`]; over constants, parameters and what no
effect changes (a place's position, a shuttle's reported pose) it is a number when it is read.

**No readable view** (draft 8). The displayName of the `Formula` Property is `Formula` (5.9); the text with the arguments' names put in
(draft 7's `2 · Position / Speed`) is not stored. A renderer that wants it substitutes the Arguments' display names itself.

**Views.** A renderer may show a formula as MathML (Presentation, for people; or Content, for tools that want a tree), built from
the parse: a view, for example a plugin of the web UI later, never stored and never read by a consumer. The one-line view of an
effect (`end Unit.ContentVolume += Volume`) is generated for tests, logs and documentation and never stored.

### 5.6 Phases and their meaning

The **state** is a partial function from (subject, property) to a value (single-valued) or a set of values. No value
means **unknown**, not false.

- **Conditions.** `Pre` must hold when the action starts, `Invariant` throughout, `Post` when it has ended: checked, not
  caused. A Post on something the action itself changes says what its effects must have brought about; one on something it
  does not change is another action's to bring about, and that action has ended before this one has (PDDL's `at end`; draft 26).
  So a carrier says when it needs the place it goes to: as a Pre before it sets off (a robot with the part in its gripper), as
  a Post when it has arrived (a shuttle, a vehicle, a pallet, which can wait on the way). A planner that lays actions out one after the
  other takes such a Post for a precondition; an executor waits for that action before it checks the Post (17.2). A Post that does not hold
  then is a failed action. A relation over an unknown value (of either
  of its Fluents) is **false**, whatever its operator (`NotEquals` included). A **boolean condition is always a relation**:
  `Equals(Stoppered(u), True)` holds **iff the value is known to be true** and `Equals(Stoppered(u), False)` **iff it is known to be
  false**; there is no bare Fluent (draft 8; draft 6 had one). `Not` holds where its term does not. So `Not(Equals(ContentVolume(u), 0))`
  holds for a unit whose content is unknown, and `NotEquals(ContentVolume(u), 0)` does not; and likewise
  `Not(Equals(Stoppered(u), True))` holds also where `Stoppered(u)` is **unknown** ("not known to be stoppered") and so **differs from**
  `Equals(Stoppered(u), False)`, which requires the value to be **known false** ("known not to be stoppered"). The author chooses by
  intent: a unit not yet stoppered, whose state is declared with an initial `false`, is the second; a module that must not be known to
  hold anything is the first. Both are valid.
- **Effects.** All effects of one phase are computed from the state before that phase and applied together (as in
  PDDL): Start effects when the action starts, End effects when it ends, each phase as one write (D16). Two effects
  of one phase that assign the same variable different values are an error where the validator can see it
  [`effect.conflict`]. `increase` or `decrease` of an unknown value is a run-time error of the action.
- **Planners** read an unknown value the same way: the condition is false, so it is a goal to establish like any
  other false condition, never assumed to hold (modplan's `holds` answers None for it today and plans it so).
- **During** effects are definitions that hold while the action runs (`OutletImmersion` as a function of position
  and content); they are never written and end with the action.
- **When** applies its `Then` if its `Condition` holds in the state before the phase.
- **OneOf** (End only): exactly one Outcome happens; the capability's `Reply` names which (D34). Its effects apply
  with the other End effects.
- **The expected Outcome** (draft 25, plan D77 (3)). At most one Outcome of a OneOf [`structure.expected-outcome`] carries the
  qualifier `ExpectedOutcome` (semanticId `…/execution/ExpectedOutcome/1/0`, xs:boolean `true`): it is the one that normally
  happens (a filling is in tolerance, an inspection passes). Whoever must count on one Outcome before the call has
  answered counts on this one: a planner that plans one sequence at a time, a scheduler that lays out a unit's work. It is
  the capability's to say, since it is the capability's result; the process graph does not repeat it. It says nothing of how
  likely the others are, it allows no reader to leave them out, and at run time the Condition alone decides (section 9). An
  operator's look at a unit in question has none. Where none is stated a reader may choose by a rule of its own, and a
  specialization may state it where the general capability does not.
- **Failure.** A call that fails (the Reply returns an error) applies no End effects; the Start effects stay
  applied. What a call uses up is therefore a Start effect (draft 28): the stopper a failed Stoppering took is gone, and a count
  that is too low stops a line early, where one too high lets it run empty. A resource that measures what it used corrects the
  count with an End effect: a `decrease` by the measured amount less the one counted. A plan of one unit need not count
  either: what the line's capabilities only lower and only need a minimum of, no step of it could bring more of (plan D84);
  whether it lasts for every unit is the order's and the scheduler's question. A FOND compilation may model each declared
  skill error as an outcome with no End effects (D23).
- **Effects on observed or derived variables** are expectations, never writes (D36, D37): the behaviour tree waits,
  with a timeout, until the store shows them. For a planner they are effects like any other. A **Start** effect of this kind
  shows only once the call is under way (draft 29: the place a carrier has left), so it is not waited for: a process that needs it
  starts with this one and waits for its own Pre (17.2). An End effect on the same variable then says what it is afterwards.
- **ForAll** in effects applies its Body once per object in range.

### 5.7 Duration

The action's duration, in seconds, is, in this order:
1. the `Duration` element of the CapabilityRelations (`Value`, or `Formula` + `Arguments`), if there is one;
2. otherwise, from the End effects with a Rate: `|operand| / rate` for `increase` and `decrease`,
   `|operand − value at start| / rate` for `assign`; the longest of them;
3. otherwise unknown: consumers that need durations refuse the capability by name (feature `durative`, section 12).

### 5.8 Cost

`Cost` (`exec:Cost`), beside `Duration` in the CapabilityRelations, is what one execution of the action costs, in the unit
of the goal's `Metric` (8.3): `Value` or `Formula` + `Arguments`, as a Duration is (`max(2, Stroke / Speed)` is as good a cost as a
duration). A plan's `total-cost` is the sum of the Costs of its actions; an action without a Cost counts 0. Feature
`action-costs`. A consumer without a metric ignores it.

### 5.9 Display names

Every node's English displayName is **its own name**, never a whole expression: aas-model's builders generate it
(`generate_display_names`, run when a capability's CapabilityRelations, a Goal, a Process, an Event or a Derivation is built; for a Duration,
a Cost and a Metric too), an author never writes it and **no consumer reads it** (a reader ignores display names). It is a view: it makes
every node readable in viewers that show the displayName before the idShort (the BaSyx web UI does), while the idShorts `Term_00`, ...
keep the order. What an author says in words about a term is its **description** (`Unit stoppered`, `Needle inside the rim`), kept as it is.
A name longer than 128 characters (an AAS name type) ends in `…`.

| Node | Display name | Example |
|---|---|---|
| Relation | its operator as a word: `Equals`, `NotEquals`, `Less`, `LessOrEqual`, `Greater`, `GreaterOrEqual`, `In`, `NotIn`, `Unchanged` | `GreaterOrEqual` |
| Effect | `Assign`, `Increase`, `Decrease`, `Measured`, `Clear`, `Add`, `Remove` | `Increase` |
| connective | `And`, `Or`, `Not`, `Exists`, `ForAll`, `When`, `OneOf`; an Outcome its own name, the local name of its meaning | `ForAll`, `InTolerance` |
| trajectory constraint (8.1), metric objective (8.3) | `Always`, `Sometime`, `AtMostOnce`, `SometimeBefore`, `SometimeAfter`, `Within`; `Minimize`, `Maximize` | `Within` |
| Fluent | the property's label: the vocabulary's `rdfs:label`, else the local name of the meaning's IRI (after the last `/`, `#` or `:`); the builders, which do not load the vocabulary, write the local name | `Held`, `HeldBy`, `Position` |
| reference: a Fluent's `Subject`, an operand (`ValueReference`), a `Rate`, a quantifier's Variable referenced as a subject | the displayName of the referenced item: a Subjects item's, a Variable's; for a PropertySet value its property's idShort (or label); for an Operation variable its idShort | `Unit`, `FillPosition`, `FlowRate` |
| literal `Value` (a Property) | its value as text: `True`, `False`, a number as stored (`0.0`) | `True`, `0.0` |
| `ValueReference` to an individual | the local name of its IRI | `InTolerance` |
| `Formula` | the quantity's name, **authored** (draft 10: "Lowest needle position"; `Formula` where the author gave none); its `Text` `Text`, its `Arguments` list `Arguments`, each Argument named by its author (a name already authored stays) | `Lowest needle position` |
| a structural child without a name of its own | its role: `Variable` (where the author gave none), `Body`, `Then`, `Condition` (of a `When`), `Arguments`; a Metric's `ValueReference` the local name of its IRI (`TotalTime`) | `Then` |
| named already | a Subjects item, a quantifier's Variable, an Argument, a Formula and a Preference keep the author's name (required, 4, 5.3, 5.5); containers named by their idShort (`Pre`, `End`, `Duration`, `Cost`, `Subjects`, ...) have none | `Unit` |

A relation and its parts, as a viewer shows them (`displayName`, kind):

```
Term_00  Equals          Relation   (relation1#eq)
  Term_00  Held          Fluent     (lab:Held)
    Subject  Unit        ReferenceElement → Subjects/0
  Term_01  True          Value      (xs:boolean)
```

The words are the table `SYMBOL_LABELS` (operator and connective symbol IRI → word) in aas-model's `constants.py`; the lab's own content
dictionaries (`docs/cd/*.ocd`) give each of their symbols the same word, as `Display name: Assign.` at the start of its description. OpenMath's
own symbols (`relation1`, `set1`, `logic1`, `quant1`) are in the table only. A consumer dispatches on the semanticId and the symbol, never on
these words.

## 6. Example (the module's Dosing, as aas-model has it)

```
Dosing  (FillingModule, AuxiliaryCapabilities)        RealizedBy Pump/Skills/Dispense · GeneralizedBy Pump's Dosing
  S0 Needle axis                → FillingLinearAxis                     (fixed)
  S1 Container under the needle → …/aas/types/LiquidProduct                (run-time: a unit)
  S2 Shuttle holding it         → …/aas/types/Shuttle                      (run-time: a carrier)
  Pre        S0.Position ≥ PropertySet/FillPosition                                      "Needle at fill depth"
  Invariant  S0.Position ≥ AxisOrigin − Mount − RimHeight + InsertDepth                  "Needle inside the rim"
               Formula "Highest needle position in the container" (lab:Position, mm), text $0 - $1 - $2 + $3
               $0 "AxisOrigin"  (this AAS)  Coordinates/LinearAxisOrigin         · lab:AbsoluteZ   static
               $1 "Mount"       S2 → Shuttle type   Coordinates/Mount             · lab:AbsoluteZ   static
               $2 "RimHeight"   S1 → LiquidProduct type   Knowledge/RimHeight     · lab:RimHeight   state
               $3 "InsertDepth" (this AAS)  PropertySet/InsertDepth
             S1.HeldBy = S2                                                              "Container on the shuttle"
             S2.Location = Coordinates/TransferPoint                                     "Shuttle under the needle"
  During     S1.OutletImmersion := Position − AxisOrigin + Mount + InnerBottomHeight
                                   + 1000 · ContentVolume / (pi · InnerDiameter² / 4)    "Outlet immersion"
```

The needle's tip is `Position` mm below the axis's origin (its limit switch), whose absolute Z the module's own coordinate gives; the
container stands on the mount of the shuttle that holds it (custody stays at the shuttle). The quoted texts are the terms' descriptions; the
display names are the nodes' own (5.9): the first Invariant is a `GreaterOrEqual` relation over a `Position` Fluent (its `Subject` named
`Needle axis`) and a Formula named after its quantity. The slice written out completely is in section 14.

## 7. State declarations (`Variables/Knowledge`)

The Knowledge (`…/variables/Knowledge/1/0`, an SMC of an AAS's Variables) declares the state variables of a subject,
and where they are kept:

| Child | Content |
|---|---|
| a `StateVariable` per variable (`…/state/StateVariable/1/0`) | its meaning as supplemental semanticId; `Subject` (ModelReference: the AAS itself, or an element of it such as a coordinate; none in a product type, whose variables are about each unit); `ValueType` and `Cardinality` (copied from the vocabulary, must agree with it [`declaration.vocabulary`]); `Initial` (optional) |
| `Target` (`…/state/SparqlTarget/1/0`) | `Endpoint` and `Graph` of the state store |

- **Value types** (`lab:valueType`): `number`, `boolean`, `string`, `reference`. **Cardinality**
  (`lab:cardinality`): `single` or `set`. A property used in a term without both in the vocabulary is an error
  [`declaration.vocabulary`] (D14).
- **Kinds** (D36). A variable is **observed** if exactly one AIMC mapping of the same AAS sinks into it, **derived**
  if its meaning is `lab:derived` in the vocabulary (its `Derivation` says how, 7.2; no mapping, no `Initial`), and **asserted**
  otherwise. Two mappings sinking into one variable, or a mapping sinking into one with a Derivation, is an error
  [`declaration.kind`]. So a variable whose meaning is `lab:derived` is observed all the same where the resource reports it itself.
- **Resolution.** Every (subject, property) a Fluent names must resolve to a declaration [`declaration.missing`]: for a
  fixed subject, a StateVariable of its AAS's Knowledge whose Subject is that AAS or element; for a unit, the product type's
  Knowledge (checked when the batch is known); for a run-time resource subject, the Knowledge of each AAS it may be bound to
  (checked when the planner grounds it). On a **capability's** run-time subject the meaning should also be declared by the
  subject's type, as a mandatory element of its `Variables/Knowledge` [`declaration.type`, warning] (draft 10): a capability does
  not know the product, so it relies on what every AAS of the type holds; a goal and a product type's dynamics know their product
  and are checked against it alone. An Argument reads an element through the subject's type (5.1) [`reference.type-element`]:
  one in the type's `Variables/Knowledge` is state, read from the store; any other is read from the AAS bound to the subject.
- An effect must target a declared state variable [`effect.target`]; a `BasicConstraint` in a ConstraintSet must
  not name a state property [`constraint.state`] (D5).
- What is stored follows D26: a result is declared, and so stored, only where a term or a goal reads it as a number.

### 7.1 Processes and events (draft 2)

Some state changes without any action: a clock runs, a liquid warms, a product spoils once it has been open too long.
The Knowledge says so with two optional collections, `Processes` (`…/state/Processes/1/0`) and `Events`
(`…/state/Events/1/0`), each of named SMCs (`…/state/Process/1/0`, `…/state/Event/1/0`; the idShort is the name) with:

| Child | Content |
|---|---|
| `Subjects` | an SML as in section 4. **Item 0 is the Knowledge's own subject**: the resource (a fixed Self, or an element of it) in a resource's Knowledge, the unit (a run-time subject standing for a product type, `…/aas/types/Product` or one below it, for each of the product type's units) in a product type's. Further items are fixed or run-time subjects the terms need. A product type's Knowledge holds the dynamics of its units |
| `Condition` (`…/state/Dynamics/Condition/1/0`) | condition terms, an implicit And (5.2; `unchanged` is not allowed) |
| `Effects` (`…/state/Dynamics/Effects/1/0`) | effect terms; a Process's and an Event's differ as below |

- **Process (PDDL+ process).** It runs in every state in which its `Condition` holds, whether or not an action runs,
  and stops when it no longer does. Its effects are **continuous**: `increase` or `decrease` of a number, with a
  `Rate` (a reference to a constant of the AAS, per second, in the property's unit) and **no operand** (the effect node holds only its Fluent
  and the Rate) [`dynamics.operator`, `dynamics.rate-missing`, `structure.operand`]. The rates of every running process, and of every
  End effect with a Rate, add up on one variable. A Process cannot hold a OneOf [`structure.placement`].
- **Event (PDDL+ event).** It fires **once, when its `Condition` becomes true** (false in the previous state, true now; true
  in the initial state counts as becoming true at time 0), and its `Effects` apply together at that instant, computed
  from the state before (as a phase's, 5.6), with every operator of an End effect except a Rate
  [`dynamics.event-rate`] and no OneOf. Events are mandatory: no plan may avoid one, and an event fires before an
  action starts at the same instant. To fire again its condition must first become false.
- Every variable a term of a Process or Event reads or changes is declared [`declaration.missing`, `effect.target`];
  references to subjects are by index into its own `Subjects` [`reference.subject`], the path of a reference
  being the one of the item (`…/Knowledge/Processes/OpenClock/Subjects/0`).
- **Who runs them.** A planner or a predictor evaluates them (feature `processes` and `continuous`, or `events`); the
  behaviour tree does not (D24): at run time the world does it, and what it did shows in the store through the
  mappings, so a variable a Process or Event changes should be observed, not asserted. An effect of one on an observed or derived
  variable is an expectation like any other (5.6).
- *Provisional:* simultaneous events are applied in the order of their idShorts, each on the state the previous one
  left. Two events that assign one variable different values in one instant are the author's to avoid; the validator
  does not look for them.

### 7.2 Derivations (draft 2)

A variable whose meaning is `lab:derived` is computed, never stored (D36). It carries a `Derivation`
(`…/state/Derivation/1/0`), an SMC of its StateVariable, with:

| Child | Content |
|---|---|
| `Subjects` | an SML as in section 4; **item 0 is the variable's own subject** (the same AAS or element as the StateVariable's `Subject`, a unit in a product type); for a variable whose value is a reference, **item 1 is its value** (draft 27): a run-time subject, which stands for what the value may be; more items as needed |
| `Holds` (`…/state/Derivation/Holds/1/0`) | condition terms, an implicit And. A boolean variable is **true exactly when they hold, and false otherwise** (never unknown); one whose value is a reference is **item 1 exactly when they hold** for it, and unknown where they hold for nothing |

`Free` of a module (`lab:Free`) holds a derivation: `Not Exists unit: HeldBy(unit) = S0`. **`Location` of a carrier** has one with
the place as its value (draft 27; until then its rule was fixed, with a tolerance per kind of place in the vocabulary):

```
S0  the carrier                          S1  a lab:CarrierPoint (a processing point, the line's service point)
AbsoluteX(S0) ≥ AbsoluteX(S1) - 5        AbsoluteX(S0) ≤ AbsoluteX(S1) + 5
AbsoluteY(S0) ≥ AbsoluteY(S1) - 5        AbsoluteY(S0) ≤ AbsoluteY(S1) + 5
```

So `Location(shuttle) = Fill` holds when these four do with the shuttle as S0 and the filling module's point as S1. Being at a
place is thus the carrier's to say: another carrier may need to be nearer, or a robot may report the place it is at, and then no
Derivation is needed (its `Location` is observed). What reads the variable does not tell the difference.

Only variables whose meaning is `lab:derived` have a Derivation [`derivation.target`], boolean ones and those whose value is a
reference, item 1 a run-time subject [`derivation.value-type`]; each has one, unless the resource reports it [`derivation.missing`]. Derivations do not refer to one
another in a cycle. Consumers expand a derivation: PDDL writes it as `:derived`, or inline where the planner has no derived
predicates; the behaviour tree's compiler writes it as a SPARQL `ASK` / `FILTER (NOT) EXISTS`. Feature `derived`. An effect on a
derived variable is an expectation (5.6): a planner that plans with places takes a move's `Location := S1` as what the move brings
about and need not expand the rule; and where a step leaves a carrier at a place, what a later step reads of the carrier's pose is
the place's (5.7).

## 8. Goals

A Goal (`…/submodels/Goal/1/0`, in a batch AAS or any AAS that states a task) holds `Subjects` (as in section 4;
a batch's has one run-time subject, the unit) and `Condition` (`…/goal/Condition/1/0`): condition terms, an
implicit And, that must hold at the end (the **hard** goal). The Goal's `Condition` is the goal's own phase-like container, as `Pre` is a
capability's: it holds its terms directly, and there is no wrapper inside it. A batch's goal holds for every unit (D10); its operands may reference the
product type's required properties (`ContentVolume = RequiredCapabilities/Filling/PropertySet/FillVolume`).
Draft 2 adds three optional collections, in this order of idShorts: `Constraints`, `Preferences`, `Metric`. Every term in
them is a condition term over the goal's Subjects (a quantifier's Variable as in 5.3), for every unit as the Condition is.

### 8.1 Constraints: trajectory constraints (PDDL3; feature `trajectory-constraints`)

`Constraints` (`…/goal/Constraints/1/0`) holds hard constraints on the **whole plan**, each an SMC whose semantic id is its
kind (`…/goal/Constraint/<Kind>/1/0`) and whose displayName, generated, is that kind's word (5.9; what it states in words is its description). The trajectory is the initial state and
every state after it (after each action starts or ends, each event fires, and, for a Process's variable, at every
time point). The set is PDDL3's, without its `always-within`, `hold-during` and `hold-after` (which a `Within`, an `Always`
over a time-bounded condition or a process can say; add them when a use needs them):

| Kind | Symbol (supplemental semanticId, `exec-temporal#…`) | Children | Holds when |
|---|---|---|---|
| `Always` | `always` | terms (an implicit And) | the terms hold in every state |
| `Sometime` | `sometime` | terms | they hold in at least one state |
| `AtMostOnce` | `atMostOnce` | terms | they hold in at most one stretch: once they were true and then false, they stay false |
| `SometimeBefore` | `sometimeBefore` | `Trigger`, `Witness` (terms each) | whenever the trigger holds, the witness held in a state **strictly before** |
| `SometimeAfter` | `sometimeAfter` | `Trigger`, `Witness` | whenever the trigger holds, the witness holds in that state or a **later** one |
| `Within` | `within` | `Time`, terms | the terms hold in some state at most `Time` seconds from the start; `Time` is a Property, `xs:double`, positive [`goal.time`] |

The symbols are the lab's (`https://smartproductionlab.aau.dk/cd/exec-temporal#always`, …, defined in `docs/cd/exec-temporal.ocd`;
PDDL3 and temporal logics have no OpenMath symbols), carried like a connective's (5.2); the names are those of the reading's
constraint `kind` (15).

**No wrapper** (draft 9). `Always`, `Sometime`, `AtMostOnce` and `Within` hold their condition terms **directly** (`Term_00`, …, an implicit And, as a phase does): the
`Condition` collection that draft 2 to 8 put between the constraint and its terms carried no meaning the constraint's own semanticId did not. `Within`'s `Time`
is a named child beside the terms (nothing else besides its terms, so the terms are every child but `Time`). `SometimeBefore` and `SometimeAfter` keep two named roles,
`Trigger` and `Witness` (`…/goal/Constraint/Trigger|Witness/1/0`, terms, an implicit And), since the order of the two matters.

### 8.2 Preferences: soft goals (feature `preferences`)

`Preferences` (`…/goal/Preferences/1/0`) holds named SMCs (`…/goal/Preference/1/0`; the idShort is the name the Metric refers
to it by, and the display name an author's), each holding its condition terms **directly** (an implicit And; draft 9: no `Condition` wrapper). A preference
is **satisfied** when its terms hold at the end and **violated** otherwise (an end condition only: a preference over the trajectory is a
Constraint the plan may break, not stated in draft 2). A plan may leave a preference violated. A preference has **no weight** (draft 9: `Weight` and the
code `preference.weight` are gone): what a violation costs is the metric's to say (8.3), as PDDL3 says it, `(* w (is-violated p))`.

### 8.3 Metric (feature `metric`)

`Metric` (`…/goal/Metric/1/0`) says what a plan is judged by. It holds **exactly one** child, an **Objective**: `Minimize` or `Maximize` (an SMC, semanticId
`exec:Metric/Objective` = `…/execution/Metric/Objective/1/0`, the symbol `exec-metric#minimize` or `exec-metric#maximize` (`docs/cd/exec-metric.ocd`) as its
supplemental semanticId, display name `Minimize` or `Maximize`), as a relation holds its terms. Neither or both is `structure.kind`. The Objective's
children are the **operand**, in the names of a Duration's: a `Formula` with its `Text` and `Arguments` (5.5; `min` and `max` allowed), or one `ValueReference` (a single
Argument's value with no arithmetic: `minimize total-time`). An Argument (or the ValueReference) stands for one of:

| Argument (its display name says which) | Reference | Value |
|---|---|---|
| `total-time` | ExternalReference to `exec:Metric/TotalTime/1/0` | the plan's makespan, seconds |
| `total-cost` | ExternalReference to `exec:Metric/TotalCost/1/0` | the sum of its actions' Costs (5.8) |
| a preference | ModelReference to a Preference of this Goal | its **violation count**: the number of units that violate it (draft 9; it was weight times that number) |
| state | an Argument whose `first` is a Subjects item and `second` the element in its type (5.1), the meaning as supplemental semantic id | the property's value in the final state; summed over the units where the subject is a unit |

An Argument that is none of these (an unknown external reference, a preference that is not in this Goal) is an error
[`metric.unknown`]. A goal with Preferences and **no Metric** is read as *minimize the total number of violations* (the sum of the violation counts of its
preferences: an implicit metric, which a reader makes and the reading does not write, 15). A preference no Argument refers to adds nothing where a Metric
exists. The units of `total-time` and `total-cost` are not reconciled: the author's formula weighs them, and weighs the violations, for example
`Time + 10 * Cost + 100 * Violations`.

### 8.4 The goal a product's steps give (draft 15, plan D49)

What a step of a product's Bill of Process leaves the unit with is stated on the capability it requires: the product's
required capability (`RequiredCapabilities/<step>`, role Required) has `CapabilityRelations` with one Subject, the unit (a
`UnitSubject`), and a `ConditionSet/Post` of condition terms over it (5). They are generated, not authored: the `=` posts of
the capability class in the lab vocabulary (`pprl:post` of `lab:Filling`: `ContentVolume = FillVolume`, the operand the step's
own requirement property, `RequiredCapabilities/Filling/PropertySet/FillVolume/Value`), and, for each classification the
capability carries (`lab:characterizes`), its conforming value (`lab:conformingValue`: `FillResult = lab:InTolerance`) where the
classification judges a property the requirement states (`lab:classifies lab:FillWeight`, a FillWeight in the PropertySet) or
judges none (`InspectionResult = lab:Passed`). A required capability has no Pre, effects, Duration or SkillInvocation: it is a
requirement, never planned with (only offered, module-control and transport capabilities are). For the 2 mL vial:

```
Filling      ContentVolume = RequiredCapabilities/Filling/PropertySet/FillVolume · Incorporated ∋ …/Filling/PropertySet/Component · FillResult = lab:InTolerance
Stoppering   Stoppered = true · Incorporated ∋ …/Stoppering/PropertySet/Component · Closed = …/Stoppering/PropertySet/Closes
Capping      Capped = true · Incorporated ∋ …/Capping/PropertySet/Component
Inspection   Inspected = true · InspectionResult = lab:Passed
```

**The product's goal** is the state the steps' Posts reach in the Production Sequence's order (a later Post on the same
property replaces an earlier one; on a set, one on the same member), with the unit delivered where the goal ends a unit's run on the line (`Delivered =
true`: Unloading put it into a delivery nest), or the unit rejected (`Rejected = true`: Rejecting dropped it into the rejecting module's bin); a planner plans a batch with no Goal of its own
to it (D13: the product carries a goal). The batch names no nests: a module owns the nests mounted at it, each for its
purpose (`NestPurpose`: Supply, Delivery; D57). **Where a unit starts** (draft 33, D89) follows from the capability that takes it onto
the line: the one that uses up a piece of what its resource is loaded with (`MaterialAmount` of its own resource decreased at its
Start) and hands the unit on (a Pre `HeldBy(unit) = S`, an End effect that assigns `HeldBy(unit)` anew). `S` is the start: the
resource itself, or the holder whose asserted values meet the capability's Pre (the nest mounted there, for supply). A line where
no capability does, or where more than one start is left once the roles are filled, is refused. What the pieces are is not
asked here: a resource loaded with the wrong part, or with too few, stops the order at its release, as with every other material. A
plan is made for one start: a line with two different ways in is refused by the planner. Of several loading resources of one kind each unit
starts at the one its role is filled with, and the role of what it is taken from follows from that. **The order**: a step's actions need the Posts of the steps right before it. A
step whose Post is no different from the state before it is an error.

### 8.5 What is in a unit (draft 34, plan D91)

A unit's state `lab:Incorporated` is a **set**: the entries of its product's bill of material that have been put in, each by its identity
(`<HierarchicalStructures id>#EntryNode.<entry>`). An entry and not a part: a vial filled twice with the same liquid has two entries for it.
`lab:Component` is the entry a step puts in. It is a property of the capability the step requires and is generated from the bill of
process, which already says what the step incorporates (`MaterialUse`, role `incorporated`). `lab:Closes` says whether the container is closed after the
step; of two stoppers only the last closes it. `lab:setBy` in the vocabulary names the step's property a state is left at, so the Posts of 8.4 are
generated for both.

| | Pre | End |
|---|---|---|
| Filling | `Component ∉ Incorporated`, `Closed = false` | `Incorporated += Component`, `ContentVolume := FillVolume` |
| Stoppering | `Component ∉ Incorporated`, `Closed = false`, `ContentVolume > 0` | `Incorporated += Component`, `Stoppered := true`, `Closed := Closes` |
| Capping | `Component ∉ Incorporated`, `Closed = true`, `Stoppered = true`, `Capped = false` | `Incorporated += Component`, `Capped := true` |

- **No step is done twice** because its entry is in already, not because the unit is no longer empty or already has a stopper.
- **The order of the steps is the product's** (its Production Sequence): that the middle stopper goes in before the second compound is in no
  bill of material.
- `ContentVolume`, `FillWeight` and `FillResult` are those of the **last** filling.
- **A requirement subject** is bound to the step the call is for; its value may be a number, a boolean or a reference.
- **A capability that carries out several steps** is planned as an action per step, and which outcome is assumed (`OneOf`) is said per step:
  the first fill out of tolerance says nothing of the second.
- **A module is loaded with one part** (D84), so two steps of one kind with different parts need a module each. An order for which the line has too
  few is refused with the steps, the parts and the modules named. Two steps with the same part are one module's.
- The module's own planner (modplan) leaves `Incorporated` and `Closed` to the line, as it does occupation and stock.

## 9. SkillInvocation (D40; until D40 a Lua Translation, D34 and D38)

A capability the behaviour tree runs is realized by exactly one Operation [`call.realized-by`] and carries a `SkillInvocation`
(`exec:SkillInvocation`): what the tree sends that Operation and how it reads the answer. It holds no script (D40):

- **`Inputs`** (`exec:SkillInvocation/Inputs`), a list of `Input`s (`exec:SkillInvocation/Input`), one for every input and InOut variable of the
  Operation that is not optional, and none for a variable it does not have [`call.coverage`]. An Input holds its
  `Variable` (a ReferenceElement to the Operation's variable) and one operand, named as a Duration's: a `Value`, a
  `ValueReference` (a Subjects item: the value of the element the subject is bound to, a requirement's number or Range,
  else the subject's IRI; a property of the capability; an element of this AAS), a `Formula` over Arguments (5.5), or a
  `Fluent` (the subject's property in the state before the call, with the capability's Start effects written; unknown: the call is not made, a run-time error). An Input
  with the supplemental semanticId `exec:SkillInvocation/Uuid` is sent the uuid of the IRI its operand gives (`urn:uuid:<uuid>`; D35's
  unit claim, which draft 16 replaces: the claim is the occupant's IRI, sent as it is, D50). A slot with `AcceptsReference` (D27) is sent the value all the same.
- **`Success`** (optional): an `Output` (a ReferenceElement to an output variable) and the `Value` it answers when the call
  succeeded (a PackML command's `State` = `SUCCESS`); any other answer is a failure with no error named.
- **`ErrorCode`** (optional): the output variable whose code, unless 0, is the value of one of the skill's `SkillError`s:
  the call failed with that error (a code no SkillError has: failed, no error named). With neither, the call succeeded when
  the Operation completed. `Success` and `ErrorCode` reference output variables of the Operation [`call.coverage`].

**What kind an input is** follows from what its operand links, never from a tag (D40):

| The operand links | Kind | Its value |
|---|---|---|
| nothing: a `Value` | constant | pinned by this capability, or by the type it was written for |
| a unit or carrier subject, its element or its Fluent; a requirement | determined | follows from what the planner binds |
| a property of the capability with one value (a `Property`), an element of an AAS | module constant | changed by reconfiguration |
| a property of the capability that is a `Range` | free | chosen by the planner within the Range |

A Formula is free if one of its Arguments is, else determined if one is, else a module constant if one is, else a
constant. A planner that weighs time or cost may choose a free input where its property appears in a term, the Duration or the Cost;
otherwise, and until a planner does, the Operation input's `Default` is sent. A free input's Range lies within
the Operation input's `Minimum` and `Maximum` (qualifiers) [`call.range`].

An operand the behaviour tree cannot evaluate at run time, as a coordinate's absolute position read through the frame
chain (Filling's `InsertPosition`, `AxisOrigin − Mount − RimHeight + InsertDepth`: the axis's zero less the Mount of the shuttle holding the unit, less the unit's rim, plus the module's insert depth; the rim, a constant of the product, read from the product's AAS),
the planner resolves for the action it plans and writes into the plan as a parameter of the action; the tree sends the
plan's value in place of the operand. An output of one action handed to an input of a later one goes through the tree's
blackboard the same way.

Nothing in the SkillInvocation writes state. The outputs reach the state as **operands of End effects** (a ValueReference to the
output: `FillWeight(S1) := Filling.Weight`); a planner reads such an assign as a value known once the action has run,
as `measured`. Where the End effects hold a `OneOf`, each `Outcome` holds a **`Condition`** (`exec:OneOf/Outcome/Condition`):
terms on the state after the action, its other End effects applied; the outcome that happened is the one whose Condition
holds, and exactly one must. An Outcome's effect may restate what its own Condition says holds (the verdict an End effect
wrote from an output, `InspectionResult(S1) = Passed`): it changes nothing at run time and tells a planner, which cannot know
the output, what the branch leaves; it is no `effect.conflict` with the End effect that wrote it. A requirement bound to a Range may be the operand of `in` and `notin`: the Fluent's number lies
within it (`FillWeight(S1) in S3`; otherwise `in`'s Fluent is the set and the operand the element, 5.4); and of `lt` and
`gt` (draft 13): the number lies below the Range's min, or above its max (`FillWeight(S1) lt S3`: underfilled). The validator
checks the SkillInvocation against the Operation statically (types and units with the operands); the behaviour tree evaluates the
operands and terms it needs anyway for Pre. A capability run only as a step of a composite skill has no SkillInvocation: the
composite's step Bindings say what each step is sent (ARSO Skills 0.17, the same operands). Lua stays where D38 put it, in
the DMP's protocol mappings.

## 10. Levels and specialization (Provisional, open question 13)

Facts are authored once, at the lowest level where they are true (D20); every AAS carries the **generated merge**
(D32): vocabulary class → component capability (GeneralizedBy) → the capability's own terms. Consumers read one
capability and never merge.

The validator checks that a specializing capability **only narrows and adds**:
- **Subjects correspond by identity**, not by position: a general subject corresponds to the specific subject with
  the same reference (the same AAS, or the same semantic id it stands for, the n-th of a kind to the n-th). A
  general Self (the component's own AAS) corresponds to the specific subject that references that component's AAS,
  if there is one. A general subject without a counterpart must be added to the specific's Subjects in the merge.
- **Every general term** has, under the corresponding subjects, an equal or **tighter** term in the same phase:
  a tighter comparison bound (`≥ 5` for `≥ 3`), a subset of allowed values, an added conjunct. A term that widens or
  contradicts is an error [`level.widening`].
- **Completeness:** a general term with no counterpart at all is reported [`level.incomplete`]. **This is a
  warning until Phase 13's generator writes the supersets:** today the filling module's Dosing and Weighing do not
  carry the pump's and scale's End effects, and their subjects differ (the module's Dosing has the needle axis where
  the pump's has the pump).
- A **derived** offered capability (modplan compose) must re-derive from its parts and steps [`level.derived`];
  checked from Phase 5.


## 11. Validation rules

The validator reports every violation it finds (not only the first), each as a code, a severity and the idShort
path of the element. Fixture group D holds one invalid model per code.

| Code | Severity | Rule | Section |
|---|---|---|---|
| `structure.kind` | error | a term's semanticId is a known kind; its children are the kind's (a Fluent has its Subject and nothing else); a connective or trajectory constraint carries its own symbol; a relation or effect carries one symbol of its kind's list (5.4); a Metric has exactly one Objective (`Minimize` or `Maximize`, with its symbol) | 5, 5.1, 5.2, 5.4, 8.1, 8.3 |
| `structure.meaning` | error | a Fluent has exactly one supplemental semanticId, a vocabulary property | 5.1 |
| `structure.operand` | error | a relation or effect has its Fluent (`Term_00`) and exactly one operand (`Term_01`: a Value, a ValueReference, a Formula, or a Fluent), none for `unchanged`, `measured`, `clear` and for a Process's effects | 5.1 |
| `structure.rate` | error | Rate only on End effects and on a Process's effects | 5.1, 7.1 |
| `structure.not-arity` | error | Not has exactly one term | 5.2 |
| `structure.placement` | error | condition kinds (relation) in conditions, effect kinds in effects; a Fluent only as the child of a relation or effect; OneOf at End, not nested | 5.2 |
| `structure.expected-outcome` | error | at most one Outcome of a OneOf is qualified `ExpectedOutcome` | 5.6 |
| `structure.subject-name` | error | every subject (a SubjectContainer, a Subjects item) has an English displayName | 4 |
| `reference.unresolved` | error | every reference resolves | 5.1 |
| `reference.subject` | error | a Fluent's Subject is a subject of its capability (SubjectSet, Subjects) or goal, or an enclosing quantifier's Variable | 5.1 |
| `reference.scope` | error | a quantifier's Variable is used only inside it | 5.3 |
| `reference.type-element` | error | an Argument that reads a run-time subject's element names an element of the subject's Type AAS that the type makes mandatory (`SMT/Cardinality` One or OneToMany, as everything above it) | 4, 5.1 |
| `reference.meaning` | error | an Argument that reads a subject's element carries that element's meaning (a coordinate: a component of its absolute pose, `lab:AbsoluteX`, `Y` or `Z`) | 5.1 |
| `operand.type` | error | a literal's valueType matches the first Fluent's property's value type (`xs:double`, `xs:boolean`, `xs:string`; a reference-valued property has no literal, so an `xs:anyURI` Value is a finding); a reference-valued property is compared with an individual (an ExternalReference) or a Subjects reference, and only that; a Fluent operand has that value type and is single-valued | 5.1 |
| `operator.cardinality` | error | the operator symbol suits the first Fluent's property's cardinality and value type (`set1#in` on a set, or on a number with a requirement subject as the operand; `relation1#lt` on a number) | 5.4 |
| `operator.unchanged` | error | `exec-conditions#unchanged` only in Invariant | 5.4 |
| `operator.during` | error | During only `exec-effects#assign` | 5.4 |
| `operator.equal-measured` | warning | no `relation1#eq` on a measured property | 5.4 |
| `formula.syntax` | error | the formula parses | 5.5 |
| `formula.argument` | error | every index `$i` in the formula is an item of its own `Arguments` | 5.5 |
| `formula.argument-name` | error | every Argument has an English display name | 5.5 |
| `formula.unused` | warning | every Argument is used by the formula | 5.5 |
| `formula.linear` | error | the parsed formula is linear in the states that change; no `min`/`max` over one where it is watched over time | 5.5 |
| `effect.conflict` | error | no two assigns of one variable in one phase | 5.6 |
| `effect.target` | error | an effect targets a declared state variable | 7 |
| `declaration.vocabulary` | error | value type and cardinality come from the vocabulary and agree with it | 7 |
| `declaration.kind` | error | at most one mapping sinks into a variable; none into one with a Derivation | 7 |
| `declaration.missing` | error | every (subject, property) resolves to a declaration | 7 |
| `declaration.type` | warning | a Fluent on a capability's run-time subject names a meaning its Type AAS declares as a mandatory element of its `Variables/Knowledge` | 4, 7 |
| `constraint.state` | error | no BasicConstraint names a state property | 7 |
| `dynamics.rate-missing` | error | a Process's effect has a Rate | 7.1 |
| `dynamics.operator` | error | a Process's effects are `increase` or `decrease` only | 7.1 |
| `dynamics.event-rate` | error | an Event's effect has no Rate | 7.1 |
| `derivation.target` | error | only a variable whose meaning is `lab:derived` has a Derivation | 7.2 |
| `derivation.value-type` | error | a Derivation is on a boolean variable, or on one whose value is a reference, item 1 of its Subjects a run-time subject | 7.2 |
| `derivation.missing` | error | every variable whose meaning is `lab:derived` has a Derivation, unless a mapping sinks into it | 7.2 |
| `goal.time` | error | a `Within`'s Time is a positive number | 8.1 |
| `metric.unknown` | error | every Argument of a Metric (or its single ValueReference) is total-time, total-cost, a preference of the Goal, or a subject's state | 8.3 |
| `call.realized-by` | error | a capability with a SkillInvocation is realized by exactly one Operation | 9 |
| `call.coverage` | error | a SkillInvocation has one Input for every input of the Operation that is not optional and none for a variable it lacks; Success and ErrorCode name its outputs | 9 |
| `call.range` | error | a free Input (a property of the capability that is a Range) lies within the Minimum and Maximum of the Operation input it is sent to | 9 |
| `level.widening` | error | a specialization only narrows and adds | 10 |
| `level.incomplete` | warning (error from Phase 13) | a specialization carries every general term | 10 |
| `level.derived` | error (from Phase 5) | a derived capability re-derives | 10 |

## 12. Features and consumer profiles

The validator records the features each capability uses (rule 7 of the plan's 4.2.8). Each consumer states which it
supports and refuses a capability that uses another, naming the feature (D22: what a compilation relaxes goes to its
LossReport; what it cannot relax safely it refuses).

| Feature | Used by |
|---|---|
| `negative-conditions` | `Not` |
| `disjunctive-conditions` | `Or` |
| `existential-conditions`, `universal-conditions` | `Exists`, `ForAll` in conditions |
| `universal-effects`, `conditional-effects` | `ForAll` in effects, `When` |
| `numeric` | comparisons other than `eq`/`neq` (`lt`, `leq`, `gt`, `geq`), `increase`, `decrease`, formulas over state |
| `durative` | `Invariant`, `During`, `Start` effects, a known duration |
| `continuous` | a `Rate` |
| `non-deterministic` | `OneOf`, `measured` |
| `set-valued` | `in`, `notin`, `add`, `remove` |
| `locks` | `unchanged` |
| `action-costs` | a `Cost` (5.8) |
| `trajectory-constraints` | a Goal's `Constraints` (8.1) |
| `preferences` | a Goal's `Preferences` (8.2) |
| `metric` | a Goal's `Metric` (8.3) |
| `processes` | a `Process` (7.1; with `continuous`, its Rates) |
| `events` | an `Event` (7.1) |
| `derived` | a `Derivation` (7.2) |

| Consumer | Supports | Notes |
|---|---|---|
| modplan | numeric, durative, continuous, locks, negative and conjunctive conditions | refuses `Or` (or `Not` over a comparison) in an Invariant over a state that changes at a rate (its event-based checker is exact only for conjunctions of linear conditions) |
| line planner, FOND | non-deterministic, negative, disjunctive, existential, universal, conditional, set-valued | numeric only where finite (D29); durative relaxed to instants (LossReport) |
| line planner, PDDL 2.1 temporal | numeric, durative, continuous (linear) | non-deterministic refused |
| line planner, PDDL 3 and PDDL+ (to come) | action-costs, metric, preferences, trajectory-constraints, processes, events, derived | the superset of the earlier AIPlanning model: `:metric`, `:preference` and constraints, `:process` and `:event`, `:derived`; `Within` as a timed constraint; a Process's variables only in linear terms (5.5) |
| behaviour-tree compiler | everything a SPARQL ASK or update can express, and `derived` (as SPARQL) | processes, events, constraints, preferences, metric and costs are for planning and are not compiled; `During` is not compiled (definitions for planning only); `unchanged` becomes a monitored Invariant |

## 13. The state store

The store is Oxigraph (execution plan 4.1, chosen 26 Nov), reached with SPARQL 1.1 Protocol and Update.

| Graph | Holds | Written by |
|---|---|---|
| `https://smartproductionlab.aau.dk/state` | the current state: `<subject> <property> value`, the property being the variable's meaning | the DMP (observed), the behaviour tree (asserted) |
| `…/state/provenance` | one provenance record per (subject, property) | the same writers |
| `…/state/vocabulary` | the lab vocabulary, replaced on every start | the state-store loader |

- **Values.** number: `xsd:double`; boolean: `xsd:boolean`; string: `xsd:string`; reference: an IRI. A
  single-valued variable has at most one triple; a set-valued one a triple per member. No triple: unknown. Subjects
  are the AAS id, the element's IRI, or a unit's `urn:uuid:<uuid>` (D35). An element's IRI is
  `<submodel id>#<idShortPath>`, the idShortPath as the AAS API defines it (IDTA-01002, `IdShortPath`, `PathItem`):
  idShorts joined by `.`, an item of a SubmodelElementList as `[n]` (`…/submodels/Variables#Measurements.Coordinates.TransferPoint`,
  `…#Steps[0].Value`); a path within one AAS (`{"element": "Variables/Measurements/…"}`) keeps `/` and starts with the
  submodel's idShort.
- **Provenance record** `urn:dmp:state:<sha-256(subject, newline, property)>` (as the DMP writes it today,
  namespace `https://smartproductionlab.aau.dk/dmp/state#`): `subject`, `property`, `writer`, `source` (the
  mapping, or the call), `session`, `time`. **Provisional:** the behaviour tree writes the same record with writer
  `bt:<instance>` and source the invocation; `owner` (the subject's AAS, or a unit's batch) and the TSDB point of a
  measured result (plan 4.1) are still to be added to both writers.
- **Writes.** A writer replaces a variable's values as a whole, in one update with its provenance; the behaviour
  tree writes one effect phase as one update (D16), so the store never holds half an effect.
- **Derived state** is computed by queries, never stored, as its Derivation says (7.2): `lab:Location` of a carrier from the
  projected positions (`lab:AbsoluteX`, `lab:AbsoluteY`) of the carrier and of the places.
- **Custody** chains are SPARQL property paths over `lab:HeldBy`.
- **Open:** the terms for a unit's product type and batch (open question 3), written when a unit is admitted (D35).

## 14. The slice on paper

The slice is one filling module and one planar shuttle: the filling module with its linear axis, pump and
scale, with components, specializations and a OneOf (until 21 Dec aas-model also modelled the AP2030 dispensing
module, one capability and no components; it is retired, the line has one filling module). One-line view, generated from aas-model's examples (`examples/aas/`, and `PlanarShuttle1` built from
`RESOURCE_FACTORIES`) on 26 Nov:

```
Batch Vial2mLBatch0001 · ProductType Vial2mL · Quantity 3
Goal       [S0 The unit → …/aas/types/Product]
           S0.ContentVolume = Vial2mL/RequiredCapabilities/Filling/PropertySet/FillVolume · S0.Weighed = true

Shuttle1.MoveToPosition         [S0 This shuttle (fixed) · S1 Target place → lab:TransferPoint]
  End        S0.Location := S1                          derived: the tree waits until the store shows it
  Duration   3.0

FillingModule.Occupying         [S0 This module · S1 Transfer point (fixed, its own) · S2 Delivering shuttle → Shuttle type
                                 · S3 Unit received → Product type]
  Pre        S2.Location = S1 · S3.HeldBy = S2
  End        S0.OccupiedBy := S3                        asserted here (no queue reported, open question 24);
                                                        observed at a module with a queue; custody stays at
                                                        the shuttle (draft 10)
  Duration   2.0

FillingModule.Filling           [S0 This module · S1 Unit being filled → LiquidProduct type
                                 · S2 Required fill volume (requirement, lab:FillVolume)
                                 · S3 Required fill weight (requirement, lab:FillWeight)
                                 · S4 Shuttle holding it → Shuttle type]
  Pre        S1.ContentVolume = 0.0
  Invariant  S1.HeldBy = S4 · S4.Location = Coordinates/TransferPoint · S0.OccupiedBy = S1
  End        S1.ContentVolume += Filling.Volume  rate (the dosing step's FlowRate)
             S1.Weighed := true · S1.FillWeight := Filling.Weight
             OneOf lab:FillResult   InTolerance    (S1.FillWeight in S3):    S1.FillResult := lab:InTolerance
                                    OutOfTolerance (S1.FillWeight notin S3): S1.FillResult := lab:OutOfTolerance
  Duration   2 · Position / Speed + Volume / FlowRate + Weighing
  SkillInvocation       Volume := S2 · ErrorCode Filling.ErrorID (≠ 0: the skill's error with that code)

FillingModule.Releasing         [S0 This module · S1 Transfer point · S2 Collecting shuttle · S3 Unit released]
  Pre        S2.Location = S1 · S3.HeldBy = S2 · S0.OccupiedBy = S3
  End        S0.OccupiedBy clear
  Duration   2.0
```

**A plan** for one unit u, from `u.HeldBy = Shuttle1`, `u.ContentVolume = 0` (its initial value):
MoveToPosition(Shuttle1, TP) → Occupying(Module, TP, Shuttle1, u) → Filling(Module, u, FillVolume, FillWeight, Shuttle1)
→ Releasing(Module, TP, Shuttle1, u). The vial stays on Shuttle1 throughout (draft 10): the module serves it, and its needle is measured
against Shuttle1's mount. Each Pre is established by the effects before it; the goal holds after Filling
in both outcomes (the plan does not branch, since the goal does not read FillResult). Features used: numeric,
durative, continuous, non-deterministic.

**The derived offered capability** (Filling, from the module's composite `Filling`: position the needle, dose,
retract, weigh; Phase 5 makes modplan compose write it):

| Filling's term | Derived from |
|---|---|
| End `ContentVolume += Volume` rate FlowRate | the pump's Dosing End effect, with the step's bound FlowRate |
| End `Weighed := true` | Dosing sets false, Weighing sets true afterwards: the later one wins |
| End `FillWeight := Filling.Weight` | the scale's Weighing measures it; the composite's output Weight carries it (D40) |
| Invariant `HeldBy = S4`, `S4.Location = TransferPoint`, `OccupiedBy = S1` | composition rule: the unit stays on the shuttle under the needle, served by the module, throughout (plan 4.2.5; draft 10: custody at the carrier) |
| Duration | the steps in sequence: two needle moves (`Position / Speed` each), dosing (`Volume / FlowRate`), weighing |
| the needle's Pre and Invariants | internal: established and kept by the steps; the needle starts and ends at rest |
| OneOf FillResult | **not derived**: generated at line level from the product's required FillWeight (D23) |
| Pre `ContentVolume = 0` | **not derivable from the parts**: no step needs it. It comes from the class: the vocabulary already states it on `lab:Filling` (`pprl:pre` "= 0.0", with `pprl:post` "= FillVolume"), as an expression string; Phase 13 turns it into structured terms (D32) |

So the slice is expressible end to end, with two findings for Phase 1: the OneOf and Filling's Pre come from levels
other than the module's parts (the line, and the class), and the module's specializations are not yet complete supersets (section 10).

## 15. The canonical reading (fixtures)

The shared fixtures (`aas-model/tests/fixtures/execution/<nn-name>/`) state what a reader must read from an AAS, in a
form no language owns, so every consumer's reader is tested against the same files. Each
fixture holds:

| File | Content |
|---|---|
| `aas.json` | an AAS environment (AAS JSON), built by `build.py` beside the fixtures from aas-model's classes; the test regenerates it and compares, so it never drifts from the templates |
| `expected.json` | the canonical reading below, or the expected findings of the validator |
| `vocabulary.ttl` | optional: terms the fixture needs beyond the lab vocabulary (a set-valued property), in `urn:fixture:` |

**Reading.** One object per capability, keyed by its idShort path from the submodel
(`"CapabilityDescription/OfferedCapabilities/Filling"`), or `"goal"` for a Goal. A fixture's environment keeps
these paths unique across its AASs (a reader of a whole line keys by AAS id and path):

```json
{
  "capabilities": {
    "CapabilityDescription/AuxiliaryCapabilities/Dosing": {
      "aas": "https://smartproductionlab.aau.dk/aas/FixtureAAS",
      "meaning": "lab:Dosing",
      "subjects": [
        {"name": "This module", "fixed": "https://smartproductionlab.aau.dk/aas/FixtureAAS"},
        {"name": "Unit", "standsFor": "https://smartproductionlab.aau.dk/aas/types/LiquidProduct"},
        {"name": "Required fill volume", "requirement": "lab:FillVolume"}
      ],
      "pre": [], "invariant": [], "post": [], "start": [], "during": [], "end": [],
      "duration": null,
      "features": ["numeric"]
    }
  },
  "goal": null,
  "knowledge": [],
  "findings": []
}
```

- **IRIs** are written with the prefixes `lab:` (`https://smartproductionlab.aau.dk/semantics/`), `exec:` (the
  execution model's, without the version suffix) and `fixture:` (`urn:fixture:`); any other IRI in full.
- **The implied occupancy** (draft 11, D45, 17.4): the Invariant of every capability but Occupying of a resource
  that offers Occupying, with the resource's own AAS and a unit among its subjects, ends with `{"condition": {"op": "eq", "args": [{"fluent": {"subject":
  <the resource>, "property": "lab:OccupiedBy"}}, {"subject": <the unit>}]}}`, unless the model wrote that term itself; so
  such a capability is `durative` (section 12). A unit is a run-time subject that stands for the Product type or a kind
  below it.
- **Terms** are in idShort order. A **Fluent** is `{"fluent": {"subject": ref, "property": IRI}}` with the subject a reference
  (`{"subject": i}` or `{"variable": "v0"}`); it is an argument of a relation or effect and never a term of its own (draft 8: a boolean condition is the
  relation `{"condition": {"op": "eq", "args": [{"fluent": …}, {"boolean": true}]}}`, like every relation). A **relation** is
  `{"condition": {"op": name, "args": [FLUENT, OPERAND]}}` and an **effect** `{"effect": {"op": name, "args": [FLUENT, OPERAND],
  "rate": OPERAND}}`: `args` are the node's positional children `Term_00` and `Term_01` (the second absent for `unchanged`,
  `measured`, `clear` and for a Process's effect, whose `rate` is then present), `rate` an operand or absent. The first argument is
  always `{"fluent": …}`, the second an operand of the list below (a literal, an identity, a parameter, an element, a formula, or
  `{"fluent": …}`). Why `args` and not named keys: the AAS has positions and the OpenMath application has arguments, an arity is
  the length of the list, and a reader dispatches on `op` alone. `op` is the **name of the operator's symbol in its content dictionary**
  (draft 4; the table below), not the IRI and no longer draft 3's word. Connectives: `{"and": [terms]}`, `{"or": […]}`, `{"not": term}`,
  `{"exists": {"variable": V, "body": […]}}`, `{"forall": {…}}`, `{"when": {"if": […], "then": […]}}`,
  `{"oneOf": {"meaning": IRI, "outcomes": [{"id": idShort, "meaning": IRI, "expected": true, "condition": […], "effects": […]}]}}` (`condition`, the
  Outcome's Condition as a list of condition terms, only where it has one: D40; `expected` only on the expected Outcome: draft 25). A quantifier's
  `V` is `{"id": "v0", "name": "…", "standsFor": IRI}`, numbered in the reading's order across the capability
  (phases Pre to End, terms by idShort, depth first).
- **Names** (draft 4). The reading never writes an IRI of a symbol: it writes its name in the dictionary, as written there, and the
  names are unique within each use (relations, effects, connectives, constraints). Why the name and not the old words (`equal`, `greaterOrEqual`) or
  the IRI: the name is what the dictionary calls the symbol, so the table is mechanical (the part after `#`), a reader needs no
  second vocabulary, and the keys of connectives and of constraints are the same names they had.

  | For | Name (symbol after `#`) | Dictionary (CDBase `http://www.openmath.org/cd` or the lab's `https://smartproductionlab.aau.dk/cd`) | Draft 3's word |
  |---|---|---|---|
  | relation's `op` | `eq`, `neq`, `lt`, `leq`, `gt`, `geq` | `relation1` | `equal`, `notEqual`, `less`, `lessOrEqual`, `greater`, `greaterOrEqual` |
  | | `in`, `notin` | `set1` | `contains`, `notContains` |
  | | `unchanged` | lab `exec-conditions` | `unchanged` |
  | effect's `op` | `assign`, `increase`, `decrease`, `measured`, `clear`, `add`, `remove` | lab `exec-effects` | the same |
  | connective's key | `and`, `or`, `not` | `logic1` | the same |
  | | `exists`, `forall` | `quant1` | the same |
  | | `when`, `oneOf` | lab `exec-effects` | the same |
  | constraint's `kind` | `always`, `sometime`, `atMostOnce`, `sometimeBefore`, `sometimeAfter`, `within` | lab `exec-temporal` | the same |
  | formula's key (the parse of the text, 5.5) | `+` `*` `-` `/` `neg` `min` `max` `sqrt` `pi` | none in the AAS: the signs of the text; `min`, `max`, `sqrt` and `pi` are the names of `minmax1#min`, `minmax1#max`, `arith1#root` and `nums1#pi` | the same |

- **Operands:** `{"number": 2.0}`, `{"boolean": true}`, `{"string": "…"}` (literals) and `{"iri": "lab:InTolerance"}` (a vocabulary individual; **draft 9 keeps this reading**: the meaning is the same, only the AAS form changed from an `xs:anyURI` Property to a ValueReference with an ExternalReference to the IRI, so a reader maps that ExternalReference to `iri` and an `xs:anyURI` Property is `operand.type`);
  `{"fluent": {"subject": ref, "property": IRI}}` (draft 6: a Fluent as the second argument of a relation or effect, not in a
  formula's `arguments` or a Duration);
  `{"subject": i}` or `{"variable": "v0"}` (an identity); `{"parameter": {"operation": "<idShort path>", "variable":
  "<idShort>"}}` (an Operation variable, its path from the Skills submodel's idShort through the Operation:
  `Skills/Dispense/Start/Start`, the command's collection, then its Operation); `{"element": "<idShort path>"}` (a constant of the same AAS, its path from the
  submodel's idShort; of another AAS `{"element": "<submodel id>#<idShortPath>"}`, the form of section 13), and in Arguments with the meaning it is
  read as `{"element": "<idShort path>", "property": IRI}` (draft 10: a coordinate's absolute Z); `{"state": {"subject": i, "property": IRI,
  "element": "<idShort path>"}}` or `{"state": {"variable": "v0", …}}` (a subject's or a quantifier variable's state variable, read from the store,
  in Arguments only; `element` is its path in the subject's Type AAS, from the submodel's idShort, or for a fixed subject in its AAS: draft 10) and
  `{"static": {"subject": i, "property": IRI, "element": "<idShort path>"}}` (a subject's element that is no state, read from the bound AAS: the
  shuttle's `Variables/Measurements/Coordinates/Mount`); `{"formula": AST, "arguments": [operand, ...]}` (draft 7: the list of the Arguments in order,
  each an operand and none a formula; their display names are not in the reading), with `"meaning": IRI` and `"unit": "…"` where the Formula says what
  its result is (draft 10; its name is not in the reading) with AST `{"number": x}`, `{"pi": true}`, `{"argument": i}` (the index `$i` of the text, an
  index of `arguments`), `{"neg": AST}`, `{"+": [AST, AST]}`, `{"-": [AST, AST]}`, `{"*": [AST, AST]}` and
  `{"/": [AST, AST]}` of exactly two, left-associative as parsed, `{"min": [AST, ...]}` and `{"max": [AST, ...]}` of two or more, `{"sqrt": [AST]}` of one,
  brackets not in the tree.
- **Duration:** an operand, or `null` where none is stated (5.7's rule 2 is an evaluator's, not the reader's).
- **Cost** (draft 2): `"cost": operand`, **absent where none is stated** (the new keys of draft 2 are absent where they do not
  apply, so that a reading of draft 1 is still one of draft 2).
- **Formulas with `min`/`max`:** AST `{"min": [AST, AST, ...]}` and `{"max": [...]}`, every argument listed (not left-associated).
- **Identities** of elements (a fixed subject that is an element, a Knowledge variable's subject) are written as the
  state store names them (section 13): `<submodel id>#<idShortPath>`, the path without the submodel's idShort.
- **Features:** sorted names of section 12 (a Cost adds `action-costs`; a Process `processes` and `continuous`, an Event
  `events`; a Derivation `derived`; a goal `trajectory-constraints`, `preferences`, `metric`; `numeric` also counts a `min`/`max`
  over a state, and `increase`/`decrease` of a Process). `numeric` counts a formula only where an Argument reads a subject's state;
  `durative` counts an explicit Duration, an Invariant, a During or a Start effect, not a duration a Rate implies.
- **Not in the reading:** RealizedBy, GeneralizedBy and ComposedOf (the validator reads them; the rules of
  sections 9 and 10 report through findings). A container without CapabilityRelations (a product's required
  capability) has no entry.
- **Knowledge:** `[{"aas": id, "subject": IRI or null, "property": IRI, "valueType": …, "cardinality": …, "initial":
  operand or null, "kind": "observed" | "asserted" | "derived"}]` for every StateVariable of the environment, sorted by
  aas, subject, property.
- **Goal:** `{"aas": id, "subjects": […], "condition": [terms]}`, and where it has them (draft 2) `"constraints"`,
  `"preferences"`, `"metric"` and `"features"` (sorted, only where not empty: the constraint, preference and metric
  features and those of its terms); a list of them where the environment holds several. Its quantifier variables are
  numbered across its condition, constraints and preferences. Each of
  `constraints` (in idShort order) is `{"id": idShort, "kind": "always" | "sometime" | "atMostOnce" | "sometimeBefore" |
  "sometimeAfter" | "within", …}` with `"condition": [terms]` (always, sometime, atMostOnce, within), `"trigger": [terms]` and
  `"witness": [terms]` (sometimeBefore, sometimeAfter) and `"time": 600.0` (within; a float, seconds). `preferences` is
  `[{"id": idShort, "condition": [terms]}]` (draft 9: no weight; `condition` is the preference's terms, which the AAS holds directly). `constraints`' `condition`, `trigger` and `witness` likewise
  list the terms (the AAS has no `Condition` wrapper, draft 9). `metric` is
  `{"direction": "minimize" | "maximize", "operand": OPERAND}`, with `direction` the name of the Objective's symbol (`exec-metric#minimize`) and OPERAND `{"formula": AST, "arguments": […]}`, whose arguments are operands, or,
  for an Objective with one ValueReference, the operand alone (`{"metric": "total-time"}`). Its operands are `{"metric": "total-time"}`, `{"metric": "total-cost"}`, `{"violations": "<Preference id>"}` (its **violation count**, 8.3) and the state
  operand `{"state": {"subject": i, "property": IRI, "element": …}}` of 5.1. A goal with preferences and no metric has no `metric` key: the implicit *minimize the total violations* is a reader's rule (8.3), not part of the reading.
- **Dynamics** (draft 2): `"dynamics": {"<path>": {"aas": id, "kind": "process" | "event", "subjects": […], "condition": [terms],
  "effects": [terms], "features": […]}}`, absent where the environment has none, keyed by the idShort path from the Variables
  submodel (`Variables/Knowledge/Processes/OpenClock`; `<AAS id>#<path>` where two AASs share one), terms as a capability's
  (a Process's effect has `rate` and no `operand`), variables numbered across its terms.
- **Derivations** (draft 2): a Knowledge entry of a derived variable that has one gains `"derivation": {"subjects": […],
  "holds": [terms], "features": […]}` (always with `"derived"`; absent for any other variable). Capabilities are keyed `<AAS id>#<path>` where two AASs share a path.
- **Findings:** `[{"code": "…", "severity": "error" | "warning", "path": "<idShort path of the element>"}]`, sorted
  by path, then code. The path is that of the smallest element the rule is about (the relation or effect for its operator, the `Fluent`
  for its meaning and for the declaration it names, its `Subject`, the operand `Term_01`, the term); `effect.conflict` names the later term, `level.incomplete` the specialization's phase. `effect.target`
  is reported (at its Fluent) for an effect without a declaration, `declaration.missing` (at the Fluent) for a read; `operand.type` is
  reported at the operand `Term_01`, `structure.operand` at the relation or effect. What breaks a kind's shape and has
  no code of its own (a missing `Variable`, `Body`, `Condition` or `Then`; a relation or effect whose operator symbol is missing or not in the
  kind's list (5.4; reported at the node); a Fluent with a child besides its `Subject`; a connective or constraint without its own symbol; an `Or` or a `OneOf` with fewer than two members; an unknown term semanticId) is `structure.kind`; a missing
  `Subject` is `reference.subject`; `formula.argument` is reported once per formula, at its `Formula` (`Term_01` in a relation or effect), `formula.unused` at the unused `Formula/Arguments/<i>` (`Term_01/Arguments/<i>` in a relation or effect: draft 10, the Arguments are inside the Formula), `formula.argument-name`, `reference.type-element` and `reference.meaning` at the Argument there, `formula.syntax` and `formula.linear` at the `Formula`, `metric.unknown` at the Argument (`Goal/Metric/Minimize/Formula/Arguments/0`, or `Goal/Metric/Minimize/ValueReference` for a single reference), `declaration.type` at the Fluent.
- **Whose findings.** The reader reports the `structure.*`, `reference.*` (but `reference.type-element` and `reference.meaning`, which need the Type AASs and are the validator's) and `formula.syntax`, `formula.argument`, `formula.argument-name` and `formula.unused` codes as it reads, and never raises; the other codes are the validator's, over the reading. A valid fixture has none; an invalid fixture (group D) states exactly its one finding and
  may leave the rest of the reading out.

## 16. Where aas-model differs, and what Phase 1 changes

- **Quantifier variables** (5.3): `QuantifiedVariable` references a Subjects item; it becomes an ExternalReference
  inside the quantifier, with a displayName. No example is affected.
- **`clear`** is implemented in aas-model but was missing from the plan's operator list; it is part of this spec.
- **Specializations** are not complete supersets (section 10); `level.incomplete` stays a warning until Phase 13.
- **The plan's 4.2.3 and 4.2.8** are superseded by this document; the plan points here.
- **Draft 2 supersedes the plan's silence on** metrics, processes and events, trajectory constraints and preferences, which
  the earlier AIPlanning model had and draft 1 dropped (D22 asked for every formalism): Cost (5.8), `min`/`max` (5.5),
  Processes, Events and Derivations (7), Constraints, Preferences and Metric (8). Nothing of draft 1 changes: every
  draft 1 model is a draft 2 model, and its reading is unchanged.
- **Draft 5 supersedes draft 3** (the `Expression` tree, which had superseded plan D19's "the only text is arithmetic in a Formula, every
  name declared in Uses"): arithmetic is text again. aas-model's `TermFormula`, `FormulaArguments` and `FormulaArgument` (semanticIds
  `exec:Term/Formula`, `exec:Term/Arguments`, `exec:Term/Argument`; the last two are draft 2's Uses and Use, renamed) replace `Expression`,
  `ExprApply`, `ExprValue`, `ExprSymbol` and `ExprReference`, and the OpenMath arithmetic constants (`OM_PLUS` ... `OM_PI`) are gone;
  the symbols of operators and connectives stay. Why the tree went: it was deep (one SMC for each operator, number and
  name, so `a - b` was five elements) and nobody read it, where a formula is one string a person can check; and the binding is
  not lost, because a name binds only to its own formula's Arguments and the check is `formula.alias` and `formula.unused`. The reading's
  `uses` is renamed `arguments` (15). Fixtures d16 to d18 are back (`formula.syntax`, `formula.alias`, `formula.unused`); d40 and d41
  (arity and unknown arithmetic symbol) are gone, as nothing is left for them to check; d42 stays.
- **Draft 7 supersedes draft 5's named Arguments** (a Subjects-style list): `FormulaArguments` is a SubmodelElementList (`type_value_list_element`
  ReferenceElement, `semantic_id_list_element` `exec:Term/Argument`) of `FormulaArgument`s without idShort, each with a display name; the text
  uses `$i`; `FormulaOperand.of("2 * Position / Speed", Position=ref, ...)` writes the indexes and the names for authoring. The grammar's Name
  is gone (Alias is `"$" Digit+`). The reading's `arguments` is a list and the AST leaf `{"alias": "X"}` is `{"argument": i}`; the names are not in
  the reading (display names are for people, 5.9). `formula.alias` is `formula.argument`; fixture d17 is renamed `d17-formula-argument`, d46
  (`formula.argument-name`) is new, and a06, a12, a14, a15, a17, c07, c08 and d18 move. **Cost:** an Argument's meaning is no longer visible in
  the text (`$1`), only in its display name; the generated view of the Formula restores it for people.
- **`structure.rate`** now also admits a Process's effects (7.1).
- **Draft 4 supersedes draft 3's operator words** with symbol IRIs (5.4): aas-model's `ConditionOperator` and `EffectOperator` are Properties of
  valueType `xs:anyURI` whose allowed values are the IRIs (`ConditionOperator.of("geq")` builds one from its name), And, Or, Not, Exists,
  ForAll, When, OneOf and the six constraints carry their symbol as a default supplemental semanticId (a OneOf's meaning follows it), and
  the dictionaries are in `docs/cd/`. The reading's `op` changes to the names of the table in 15 (the keys of connectives and
  constraints, and the formula's keys, do not). A draft 3 AAS (`"equal"`) is not a draft 4 AAS: the check reports it (`structure.kind`).
  Fixture d42 is the unknown operator symbol (`structure.kind`, at the Operator).

- **Draft 6 supersedes draft 4's atoms.** `StateCondition` becomes `StateRelation` (`exec:Relation`), `StateEffect` (`exec:Effect`) keeps its
  name and id, and the new `Fluent` (`exec:Fluent`) holds the property and the `Subject`; the `ConditionOperator` and `EffectOperator`
  Properties, their semanticIds (`exec:Condition/Operator`, `exec:Effect/Operator`) and `exec:Condition` are gone, the operator
  symbol being the supplemental semanticId of the relation or effect. A draft 5 AAS is not a draft 6 AAS: the check reports it
  (`structure.kind`). The reading changes as 15 says; fixtures d02, d08, d09, d11 to d17, d19, d21, d24, d32, d39 and d42 move their paths, and d43 to d45 are new
  (`fluent.not-boolean`, `structure.operand` for a unary operator with an operand, `operand.type` for a Fluent operand of another type;
  a bare Fluent among the effects, `structure.placement`, has no fixture: the templates cannot hold one there). Draft 8 takes the bare
  Fluent back out, and with it `fluent.not-boolean` and d43.
  **Why** (with the user, 30 Nov): every node's kind is its operator, as the connectives' already are, so a reader dispatches the same
  way on all of them; **booleans need no special case**: `Stoppered(S1)` is the condition and `Not` its negation, there is no
  `= true` to write or to read; the operands are **symmetric**: a Fluent can stand on either side, so `Position(S0) ≥ Position(S2)`,
  which no operand of draft 5 could say, is one relation; and **one Fluent is reused everywhere**: as a condition, as the first child
  of a relation or effect, as an operand, in Arguments' pair of subject and meaning. **Cost:** one level of nesting for every
  comparison (`Term_00/Term_00/Subject` where draft 5 had `Term_00/Subject`), and a Fluent is an SMC where an Argument stays a
  ReferenceElement with the meaning beside it (two spellings of one pair). A bare Fluent over a non-boolean property is a finding, not
  a coercion; and the old `= true` and `= false` were not the same kind of thing once unknown is not false: `= true` is the bare Fluent
  (an unknown value does not hold either way), but `= false` stays a relation (`eq`, known false) wherever a value is declared with an
  initial `false`, and `Not(Fluent)` is for "not known to be true" (5.6).
- **Draft 8 supersedes draft 6's bare Fluent and drafts 6 and 7's whole-expression display names.** (1) A boolean condition is always
  `Equals(Fluent, True|False)`: the `ConditionTerm` union of the templates no longer holds a `Fluent`, `fluent.not-boolean` and fixture
  d43 are gone, the reading's bare `{"fluent": …}` as a term is gone (every boolean atom is `{"condition": {"op": "eq", "args": [FLUENT,
  {"boolean": true}]}}`; the checker refuses a bare one), and the fixtures that had one (b02 to b04, c03, c05 to c08, and d09, d10, d11) move. The
  unknown semantics of 5.6 are unchanged and now say so with both spellings: `Not(Equals(F, True))` is true for an unknown value,
  `Equals(F, False)` is not. **Why** (with the user, 1 Dec): one shape for every condition (a reader dispatches on relation and
  connective only, and a Fluent in a condition position is an error to report instead of a shortcut to read); **cost:** a boolean is
  three nodes (`Equals`, the Fluent, `True`) where draft 6 had one. (2) Display names (5.9, `generate_display_names`, `SYMBOL_LABELS`)
  are each node's own name; the free texts that builders wrote as display names ("Unit stoppered", "Needle inside the rim", a constraint's
  "Never spoiled") are the terms' descriptions, and a trajectory constraint's display name is its kind. **Why:** a viewer that shows
  displayName before idShort (the BaSyx web UI) then shows `Equals`, `Held`, `Unit`, `True` for the nodes of a condition, where draft 6's
  `Held(Unit) = True` on every level repeated the whole term and drifted from it. **Cost:** the display name of a node no longer says
  what the term says; its children and its description do. (3) `Duration`, `Cost` and `Metric` carry their semanticIds (they did: 5.1 now
  says so); the Formula Property is no longer a readable view, and an `Initial` that is a formula has no template yet (it is a Property).

- **Draft 9 supersedes draft 8's individuals, wrappers, weights and Direction.** (1) `TermValue` is no longer used with `xs:anyURI`: a vocabulary individual is a `TermValueReference`
  holding an `ExternalReference` (`individual("lab:InTolerance")` builds it, display name `InTolerance`); a OneOf's outcomes and the End effects that assign `lab:FillResult`
  (the filling module), the open-time batch's preference and fixtures a02, b06, b07, c06, c07 and d06 move. **The reading keeps `{"iri": …}`**: an operand's meaning did not change, a
  reader maps the new AAS form to it, and no expected.json of a valid fixture changes for that. **Why** (with the user, 1 Dec): an individual is a thing the vocabulary names, so it is
  a reference to it, as a subject's meaning is, and not a string typed `anyURI` that a viewer shows as data. **operand.type or structure.operand** for an `xs:anyURI` Value: `operand.type`
  (fixture d47): the node is still one of the operand kinds (a `Value`), its type is what cannot be the type of a reference-valued property's operand, so the finding is the one about types
  and no new shape rule is needed. (2) `ConstraintCondition` and `PreferenceCondition` and their semanticIds
  (`…/goal/Constraint/Condition/1/0`, `…/goal/Preference/Condition/1/0`) are gone: Always, Sometime, AtMostOnce and Preference hold the `term` dict, Within its `Time` beside it (fixtures c05, c06,
  c07, d36, d38 and the open-time example move). **Why:** the wrapper said nothing its parent's semanticId did not; the Goal's own `Condition` stays, as Pre does.
  (3) `PreferenceWeight`, `GOAL_PREFERENCE_WEIGHT`, `preference.weight` and fixture d37 are gone; a preference Argument is a violation count (8.3), so the open-time metric reads
  `Time + 10 * Cost + 100 * Violations`. (4) `MetricDirection` and `GOAL_METRIC_DIRECTION` are replaced by `MetricMinimize`/`MetricMaximize` (`MetricObjective`, `METRIC_OBJECTIVE`,
  `EXEC_MINIMIZE`, `EXEC_MAXIMIZE`, `docs/cd/exec-metric.ocd`, labels `Minimize`/`Maximize`); fixture c12 (a metric of one ValueReference) is new. A draft 8 goal is not a draft 9 goal (`structure.kind`).
  The codes are 39 (40 less `preference.weight`).

- **Draft 10 supersedes draft 9's run-time subjects, Arguments and Formula Property** (plan D39). (1) `UnitSubject` stands for the Product type
  (`…/aas/types/Product`) or the type of a kind below it (`UnitSubject.of_type("LiquidProduct")`), `CarrierSubject` for the Shuttle type
  (`type_reference`); `PRODUCT_ASSET_TYPE` and `SHUTTLE_ASSET_TYPE` are no subjects' values any more, a quantifier's Variable ranges over a type
  the same way, and `PlaceSubject` and `RequirementSubject` are unchanged. (2) `FormulaArgument` is a RelationshipElement; `FormulaArguments` lists
  RelationshipElements; `SubjectElement(subject, element, meaning)` and `type_element(type, *path)` write a subject's element, a reference writes
  one of this AAS (`first` = `THIS_AAS`); draft 9's (subject, meaning) pair is refused. (3) `TermFormula` is an SMC (`Text`: `FormulaText`,
  `exec:Term/Formula/Text`; `Arguments`), and the `Arguments` fields of `StateRelation`, `StateEffect`, `ExecutionDuration`, `ExecutionCost` and
  `MetricObjective` are gone; `FormulaOperand(...).typed(meaning, unit, name)` says what the result is. (4) The filling module measures its needle
  against the vial's inner bottom and rim through the LiquidProduct type, the mount of the shuttle holding the vial through the Shuttle type and
  its own `LinearAxisOrigin` coordinate; `NestPosition` is gone, Occupying and Releasing no longer move custody, Filling holds the shuttle as
  its fifth subject. LiquidProduct declares the state a capability reads of a unit (OutletImmersion, Weighed, FillWeight, FillResult, Stoppered,
  Capped, Inspected besides its geometry and content). The reading changes in `standsFor`, the `state` Arguments (they gain `element`), the new
  `static` and `element`-with-`property` Arguments and a formula's `meaning` and `unit`; every fixture with a unit or a carrier moves (a unit
  of a fixture stands for LiquidProduct), the paths of d18, d38 and d46 move into the Formula, a18 (a subject's elements and a typed formula) and
  d48 to d50 (`reference.type-element`, `reference.meaning`, `declaration.type`) are new. **Why** (with the user, 1 Dec): addressing is checked
  when authored (an element is mandatory in the type, every AAS bound to the subject conforms to the type), PDDL types come from the types'
  tree, and custody stays where the vial is. **Cost:** every Argument is a RelationshipElement, also where it reads the capability's own
  element (AASd-108 forbids a list of mixed model types), a reader needs the Type AASs to check addressing (not to read), and a Formula is one
  level deeper. The codes are 42.

## 17. The process graph (draft 12, flat since draft 18; plan D41, D42, D44 to D46, D54)

What a unit goes through is a graph in its Process AAS: a **ProcessStructure** (3.0, flat since D54) with its roles, its
processes, each with its binding, and their order (D41, D53). The submodel `ProcessStructures` holds one per way to make
the product on the line, a collection each, under a name of its own (D77); a product with one way has one, `Main`. Each
stands alone: a reference in a structure is to an element of the same structure. What an outcome decides is a guard in a
structure (17.1), not another structure. Which structure a unit takes is not in the Process AAS. *(Draft 24: an executor
takes the one there is and refuses a Process AAS with several, until choosing between them is specified.)* Every planner writes it (pddl-planner's PDDL and
FOND exporters, an engineer in the web UI, the Bill of Process where it says everything) and every executor reads it: the
BT_Controller compiles it into its own tree, the agents of AAS-MAS walk it. This section says what the graph means, so
that the two executors do the same thing with it. The AAS form is ontologies' (AProSO's process structure) and
aas-model's (`submodel_templates/process_structure.py`); the names here are the meaning's.

### 17.1 Processes and edges

- **Processes.** The structure's `Processes` holds every process the unit goes through, side by side: each requires one
  capability (its RequiredCapability) and has a **binding** (17.5): the role whose instance runs it. Nothing nests: a
  process is always a leaf [`graph.leaf`].
- **Precedes** (first, second), in the structure's `Precedes`, between two processes: second may start only once first has
  ended. The processes and their Precedes form a partial order: acyclic, and processes with no path between them may run
  at the same time [`graph.precedes`, `graph.cycle`]. An unguarded edge is a RelationshipElement.
- **A Relation** (draft 26) on a Precedes orders other ends of the two; the edge is then an AnnotatedRelationshipElement holding the
  Property `Relation`: **StartToStart**, second may start once first has started; **EndToEnd**, second has ended only once first has.
  Two processes may have one of each: then second overlaps first, inside its order. Such an edge has no guard, and an EndToEnd one
  is between processes whose order already says that first starts before second does: else second could wait at its end for
  something that is not on its way [`graph.relation`]. All edges together are acyclic, whatever their Relation, so a reader may
  take every edge for a plain one: it runs the graph more strictly, and right.
- **A guard** makes the edge an AnnotatedRelationshipElement holding one of: an **Outcome** of first's capability (a
  OneOf's Outcome, 5.6; e.g. Filling's `InTolerance`), or a **Condition** naming one of the structure's `Guards`: a
  ConditionSet in the grammar of section 5, its Subjects the unit and the processes' bound resources
  [`graph.guard`, `graph.guard-outcome`, `graph.guard-condition`].
- **A Join** on a process with several incoming edges says what it needs of them: **Any** (one true edge) or **All** (every
  one, 17.2) [`graph.join`].
- **Occupying and Releasing** are not in a product's graph: when the unit has each resource follows from the other processes (17.4,
  draft 36). In a task's graph they are processes like any other, ordered by Precedes.
- **Where a process comes from.** A process that realises a step of the product's Bill of Process says so by `Refines`
  (the step); one without serves the resources: the moves and loads the line needs to carry the steps out. A view groups and colours the processes by that and by their role's Type (the kind of resource that runs
  them); the structure does not nest them for it.

Who decides is kept apart (D42): a guard is the world's choice (what an outcome or a measurement turned out to be).
Choices that are ours (alternatives), loops and processes run only if a product parameter says so come back as groups
of processes (D54: a `Groups` collection, each naming its members), once a planner writes them; until then a FOND loop is
not written into the graph.

### 17.2 When a process runs

Per unit, every process is **waiting**, **running**, **succeeded**, **failed** or **skipped**, and every Precedes is
**undecided**, **true** or **false**.

1. **An edge is decided** when its first process has ended: if first **succeeded**, the edge is true when unguarded, and
   else its guard's value, evaluated **once**, on the store, after first's End effects are shown (D42): an Outcome guard is
   true iff that Outcome's Condition (D40) holds, so exactly one of a OneOf's Outcomes is true; a condition guard is true
   iff it holds (5.6: over an unknown value it is false). If first was **skipped**, the edge is false. A failed process
   decides no edge (17.6). A **StartToStart** edge is decided when its first process has started (true) or was skipped (false). An
   **EndToEnd** edge decides nothing about whether or when second starts.
2. **A process is ready** when the task has started and every incoming edge is decided; one with no incoming edge is ready
   when the task starts.
3. **A ready process runs** if it has no incoming edge, or at least one is true, or, where its `Join` is **All**, every one is;
   **otherwise it is skipped**, and so all its outgoing edges are false (dead-path elimination, as WS-BPEL has it). A Join
   decides whether the process runs, never when: with either, all its incoming edges are decided first. Most joins need
   none stated: after processes that ran in parallel every edge is true, after a choice by guards exactly one is. It
   matters where choices made in parallel meet: after two inspections of one unit, unloading needs both passed (All),
   rejecting one failed (Any); without a Join a unit that passed one and failed the other would be unloaded and rejected.
   There it must be stated (17.8).
4. **A process** runs its capability's call cycle on its bound resource (Pre, Start effects, SkillInvocation, End effects or failure,
   the awaited observed effects, Post; sections 5.6 and 9), with its Invariant checked while it runs. Before its Post is checked it
   waits until the first process of every EndToEnd edge into it has ended or was skipped. Where the first process of a StartToStart edge
   changes something observed or derived when it starts, the second **waits for its Pre** while the first runs, since the change may show
   only then (5.6); once the first has ended, the Pre has to hold (draft 29).
5. **The unit succeeds** when every process has succeeded or been skipped and the Batch's Goal (section 8) holds for it
   on the store; a graph that ends without the goal is a failed unit (one that skipped what the goal needs).

A FOND policy is a graph of this kind (D42): each OneOf the planner branches on is a process with one guarded edge per
Outcome, and a branch the goal does not need is simply not there. The path a schedule lays out is the one the expected
Outcomes give (5.6); when another comes, what is left is scheduled again on what came.

### 17.3 Loops and alternatives (later: groups, D54)

Draft 12 had them as nodes: a Repeat (Count, CountFrom, Until), an Alternatives composite and an OnlyIf on a node. The flat
graph has none yet: they return as **groups** (a `Groups` collection beside `Processes`, each group naming its member
processes and saying what it is: a Repeat with its Count and Until, Alternatives with its decider, OnlyIf with its
parameter), with the rules draft 12 gave them: a loop is always such a group, never a Precedes back to an earlier process
(`graph.cycle`); exactly one member of an Alternatives runs, chosen by the executor's decider, never by an outcome; an
OnlyIf reads the product, decided when its first member becomes ready.

### 17.4 Occupancy (D45, D46)

**The occupancy rule (D45).** Before anyone runs a skill on a resource, the resource is occupied by them: by the
**occupant**, the one the skill runs for. Since draft 16 (D50) the occupant is always a **task**, a run of a process graph:
a unit's production, a changeover, an operator's or a maintenance job's session (the module's preparation). Its IRI is
`<process AAS id>/tasks/<uuid>`, minted by the executor when it admits the task; it is the `OccupantSubject` of the
capabilities (standing for `lab:Task`), the Session every call of the task sends (the module keeps it as its owner, the
module queues it), and what `OccupiedBy` holds. The product is not the occupant: it keeps its own IRI and its custody
(`HeldBy`), and the executor asserts `Serves(task) = unit` when it admits a production task. The occupied resource is the one that offers the capability:
occupying the filling module covers its axis, pump and scale, which it drives itself; a shuttle's move occupies the shuttle,
not the planar table. The condition is **implied**: the reader adds `OccupiedBy(this resource) = occupant` to the
Invariant of every other capability of a resource that offers Occupying (one with a unit or an occupant among its subjects),
so the planner and the run-time check see the same term without a model writing it; where the capability has no
`OccupantSubject`, the reader adds one, last, as it adds the term. A component the module drives offers no Occupying, so
its capabilities have none: occupying the module covers them. The resource's Occupying already checks the declaration of
`OccupiedBy`, so `declaration.missing` is not reported for the implied term, and each level occupies its own resource, so
the comparison of levels (section 10) leaves it out. Capacity is 1: a resource serves one occupant at a time.

**A place is occupied with its resource** (draft 26). `OccupiedBy` of an element of a resource's AAS (a module's processing point)
is the resource's: whoever occupies the module has its places. A capability that takes something to a place names the module
so, without knowing which it is: `OccupiedBy(Place) = Task`.

**When a unit uses a resource follows from its graph** (draft 36, plan D93). A product's graph has no Occupying and no Releasing. Two
questions were one before: what a unit needs a resource for, which its graph says, and which unit has it when, which only somebody who
sees all the units can say. The plan of one unit cannot: it held a filling module from the first of two fills to the second, as coming
back costs a claim, and every other unit waited for it. Whoever runs the graph reads from it when the unit uses each resource:

1. **A resource is in use while one of its skills runs**, or a skill of another resource that takes part of it (the shuttle a module
   puts the unit on).
2. **A place is in use while something is at it**, and with it the resource it is a place of: from the process that brings the
   something there, by whose end the place has to be free, until a process begins that takes it away (its Start effect, 5.6). **A
   carrier is in use while it holds something.**
3. **A resource is in use while it is in a state the unit brought it into and still needs**, until a process puts it back as it was. A
   quantity that is used up is no such state.

Uses that touch or overlap are one. Between two others the resource is free for another unit, and the unit takes it again when it comes
back. Whatever is still in use where a branch ends is in use until its last process there. No rule names a kind of resource, so a line
without shuttles is read by the same three.

- **What a use begins and ends with.** It begins when no other unit uses the resource and, where the resource offers Occupying, with that:
  its Pre asks what the resource has to be for it (its state, its mode, a carrier's being empty). It ends with the resource's Releasing, whose
  Pre says what has to be so before another may come (the carrier has left the place), and where it offers none once what was
  at the place has gone. A resource that offers neither is used by one unit at a time all the same.
- **What the plan leaves out and what it keeps.** A unit is planned without the two capabilities and without `OccupiedBy = task`, which
  holds by the way it is run. What else a resource's Occupying asks of the resource every process of a use asks, but for what such a process
  changes. A capability that is left out this way may change nothing but who has the resource.
- **One occupant at a time** is counted per resource: its capacity is 1. A nest's places are counted by the state (8.4), not by occupancy.
- **Who orders the uses.** A schedule lays the uses of all units on each resource one after the other; the agents bid for them. Either has the
  whole of what a unit needs from the graph, and neither has to skip a claim that a plan put there.

**A run may occupy a resource for all its units** (draft 37). Who may command a resource and which unit uses it are two questions. Where one
executor commands every unit on the line, the first has one answer for as long as it runs. It may then occupy a resource once, before
the first unit, and release it once, as the run ends. The occupant is the **run**: one execution of a process graph for a number of
units, `<process AAS id>/runs/<uuid>`. Agents that each command their own resource go on occupying it for the task.

- **Which resources.** Every one that can fill a role of the graph, whether something moves it or not (draft 38). Which of them a unit gets
  is chosen as before (17.5): one that the run occupies is free for a unit as long as no other unit uses it.
- **The Session** of every call to such a resource, and the occupant in every condition about it (the implied term too), is the run. Which
  unit uses it is the order of the uses alone: a use begins with the unit's turn and ends, once the Releasing's Pre holds in
  its terms about the unit and the carrier, with the resource's Dismissing where it offers one and else without a call. The resource itself no longer refuses a call made for the wrong unit.
- **How it ends.** Completed, stopped or aborted, the run releases what it has, but for a resource that a unit which did not end is still at:
  that one stays occupied by the run until a recovery has put it right (17.12), which then lets go of the run's session as it does of a failed
  task's. A run whose executor died is found by its session at the next start, and what it left is released unless an open deviation is
  about it, a unit is in it, or a call of it was never answered.
- **Handed to a person.** During the run a resource can be handed over: no unit gets a turn there from then on, the use that is on ends, and
  the resource is released. The units that need it wait until it is taken back. The other resources go on.

**When a resource is not needed any more** (draft 38). To most resources it makes no difference. One to which it does offers a capability of
the class `lab:Dismissing`, as an auxiliary one; a shuttle's is the only one so far. It changes nothing about who occupies the resource.

- **Who does it.** Whoever runs the task, as the task's use of the resource ends (the three rules above, or the last process on the
  resource before its Releasing where the graph states its claims), and a run also with what it has just occupied and what it gives back. It is
  found by its class. This holds for every task: a unit of any product, a changeover, a recovery, a readiness task.
- **Its Pre says when it may be done.** A shuttle's: nothing is on it. So a carrier with a unit whose task has failed keeps its place.
- **Not planned for a unit.** One unit's plan cannot know who comes next to the resource. A recovery's plan may hold it, as it brings
  `lab:KeepsPlace` back to its `Initial` (17.12); then nobody does it again.
- **What a mover does meanwhile.** Its move has the End effect `KeepsPlace = true`: it stays where it was sent, for nobody else moves it on,
  also when the run has stopped, a fault has come or its executor has died. On the way it may be led round others; that is the mover's.

**A task's graph says it itself.** The graph of a changeover, a recovery or a readiness task holds an Occupying of every resource it runs a
skill on, because of the implied term, and a Releasing after its last use, as processes bound to that resource and ordered by Precedes. There is
one such task at a time on a resource, and that nobody else has it is what it is about. A product's graph that has them (written before draft
36) is run as it says.

**Occupying and Releasing never move a unit** (draft 19, plan D61): they only let a task use a resource, and custody (`HeldBy`) changes only
in the capabilities that work on the unit, as a robot cell's Loading, Unloading or Rejecting. So the module that takes a unit off a shuttle
is occupied before the shuttle is released, and the shuttle's Releasing, which needs `HeldBy(unit) ≠ shuttle` (4.14 step 4), waits
for the module's work that takes the unit off.

- **Running an Occupying.** It waits until the store shows `OccupiedBy(r)` unknown, nothing or the occupant, then runs its
  call cycle; refused with `NotPermitted` (another took it between the query and the call), it waits and tries again. The
  module decides (open question 24): the store is only a hint, as it lags the device. A Pre that does not hold yet is
  waited for here, not a failure (17.6). How long to wait and how often to retry is the executor's configuration, not the
  graph's. A module's Occupying enters its queue (its `OccupiedBy` observed at the queue's head, D36), its Releasing
  leaves it.
- **When an Occupying has started** (draft 26; what a StartToStart edge from it, or the process that brings the unit to a place, waits for): when the task is **next** on the
  resource, one task at a time and for good (nobody else is let onto the resource, or becomes its next, until this task is on it or
  has ended), and the resource is free, or held by a task that serves a unit, which leaves by itself, and is one that could be
  claimed but for that (draft 27: the Occupying's Pre holds, in its terms about the resource itself as 17.5 reads them). So one
  carrier at most is on its way to a module that is still occupied, and the one that comes is the one that gets it: with two on
  their way in another order than their claims, the first would stand where the second is served, and neither goes on. A resource
  held by a task without a unit (a person's session, maintenance), or held and not to be claimed (out of Production: its unit has
  failed there), is not driven to. Nor is one that the unit on it comes back to while it holds it (draft 34; only where a graph says its
  claims itself): the first carrier would stand where that unit has to go. An executor may look at this once, when the task's turn comes, and otherwise start the Occupying once the resource is its own;
  one that keeps no order of the tasks on a resource takes the edge for a plain one.
- **On failure** (the unit has failed: a process failed, 17.6, or the graph ended without the goal, 17.2, as when an
  outcome the plan assumed did not come and the rest was skipped; or its instance is halted): the executor runs Releasing on every resource the
  store shows `OccupiedBy` the unit, **unless the resource holds the product** (`HeldBy(unit) = r` on the store): then it
  is not released and the unit is quarantined (plan phase 8). Of the Releasing's Pre only what is about the resource, the unit and
  the task is asked then, not what is about another resource (draft 29: the carrier with the failed unit has not left and will not by
  itself, and nothing can come to its place while it stands there). A Releasing that fails is retried, then the unit and the
  resource are quarantined. What a fault stopped stays as it is: a recovery brings it back (17.12). This is the executor's rule, read
  from the store; the graph has no failure branch for it.
- **Deadlock** (draft 36). Units that come back to a resource can wait for one another in a circle: one is filled and has to be stoppered,
  one is stoppered and has to be filled again, and the next for each place is on its way already. A schedule excludes it if it is
  made of the same waits the units run into: a use begins after the one before it has ended, a unit sets off for a place after the one
  before it has got there (whoever gives the turns keeps to that as well, draft 37: not once that one has its turn, or the later carrier can be
  there first), **and beginning and ending a use takes time, however little**. With no time for it all units of a circle could
  go at one instant, which a schedule may say and no line can do. Kept as an order, not as times, such a schedule stays free of circles when
  a step takes longer. Agents that bid resource by resource have no such order: for them it is open (18).

### 17.5 Bindings and roles (D53)

A process's **binding** is its `Binding` element, beside its RequiredCapability: its `Resource` references a **role** of the
structure's `Roles`, and the process runs on the instance that fills that role for the unit. A binding also says **with what**
the leaf runs, as the plan chose it: its `Subjects`, one `Subject_<nn>` per run-time subject of the capability (nn its index
in the capability's Subjects), each a `Role` and, where the subject is an element of that role's AAS (the place a move
goes to), its `Path` (`<submodel idShort>#<idShort path>`); a fixed subject, a requirement and the unit are not listed (the
capability and the instance fix those). Its `Inputs` hold the values the planner resolved of the SkillInvocation (D40: an operand the
executor cannot evaluate, such as Filling's InsertPosition), each `Name`, `Variable` (the Operation's variable, a path in the
resource's AAS) and a `Value` or a `SourceElement` (the product's element whose value it takes).

A **role** (`Role`) is a resource the process needs, by type: its `Type` references the type AAS its instances are
derived from, `Only` (optional) the instances it is restricted to, or the one type AAS it is (draft 30: a part), `DistinctFrom` (optional) the roles that must be other
instances. Every leaf and subject that references one role runs on, or is, the same instance. A role's **candidates** are
the line's instances whose `derivedFrom` is its Type (or a subtype), that offer every capability its leaves require, within
Only, and usable: asked when a decider needs them, never written into the Process AAS. Which candidate fills a role per unit
is decided by the Schedule (D44; the order's AAS records it, D51, D53 (5)), the bidding of the agents, or, with neither,
the executor when the role's first leaf becomes ready: the candidate that already holds the unit (`HeldBy`, the shuttle it
was admitted on), else the first free one; it then fills the role for the rest of the unit. A leaf runs only bound
[`graph.binding`: every process has a Binding whose Resource, and every Subject's Role, is one of the Roles].

**Usable now** (draft 27) is a candidate that the unit could claim as the store shows it, read from the capability the role does
**first** on it (its Occupying):

- the store contradicts no term of that capability's Pre about the candidate itself (a shuttle's: in its production cycle, in
  Production, carrying nothing; a module's the first two). Terms about others (the unit, a carrier) are the plan's to bring about.
  A variable the store has no value for contradicts nothing; a term on a derived variable, or against a formula, is not asked here:
  the claim itself asks it;
- no task holds it (`OccupiedBy`) but one of the units that run now, which leaves it by itself. Of a candidate that one of them
  holds, a term on what the graph's own processes change is not asked: the shuttle carries the unit now, and no longer when it is
  released.

So whether a device in Maintenance, in a fault or with something still on it may be planned is said once, by the resource's own
capability, and a resource that needs more, or less, to be claimed says so there. A task's graph (work that makes no unit) names its
own resources, and nothing is chosen.

### 17.6 Failure and outcomes

A leaf **fails** when its call fails (its Reply returns an error, 5.6), its Pre does not hold (17.2 says when it is waited for), its Invariant breaks, its
Post does not hold, or an observed effect is not shown in time. A failed process fails the unit: no edge is decided, and the resources it occupies are released but the one holding it (17.4). **An outcome is never a failure**: a OneOf's
Outcome decides the guarded edges. A skill error that a FOND compilation models as an outcome (D23) is an outcome where a
guard names it, and a failure everywhere else. Recovery belongs in the graph (a planner's branch, which it proves reaches the
goal); what the graph does not foresee stops the unit.

**A resource's state tells whether it takes the next call** (draft 31). Who plans, schedules or recovers knows a resource by what it
reports. One whose skill failed and that can start the next one at once stays in Execute: the failure was that call's. One
that takes no further call until it is reset must not say Execute: it goes to **Aborted by itself, with its `ErrorID`**, whether or not
anybody commanded it. Everything else follows from that: it is no candidate any more (17.5), an order's readiness and a recovery bring
it back (17.12), and a person sees it. *(The case: a shuttle that refused every Start after a motion that did not arrive, but
said Execute. Each next unit of the batch was given it, being free and empty, and failed on it: seven of eight.)*

### 17.7 Example: the filling slice

The graph a FOND exporter writes for one vial of Vial2mL (the capabilities of section 14; the unit admitted on a shuttle,
D35). `Rejecting` stands for any reaction to a vial out of tolerance; on the example line it is the `RejectingModule`'s (vocabulary 0.40),
which drops the vial into its bin.

```
Roles      Shuttle (any planar shuttle) · FillingModule (a module offering Filling)
           UnloadingModule · RejectionModule
Processes  b  MoveToModule       MoveToPosition (to the module)   role Shuttle
           d  Filling            Filling                          role FillingModule (Refines Vial2mL's Filling step)
           f  MoveToUnloading    MoveToPosition (to unloading)    role Shuttle
           h  Unloading          Unloading                        role UnloadingModule (the unit leaves the line)
           j  MoveToRejection    MoveToPosition (to rejection)    role Shuttle
           l  Rejecting          Rejecting                        role RejectionModule
Precedes   b → d
           d → f  Outcome InTolerance · f → h
           d → j  Outcome OutOfTolerance · j → l
```

When the unit uses each resource (17.4, draft 36; until then these were processes of the graph, an Occupying and a Releasing each):

| Resource | in use from | until | by |
|---|---|---|---|
| Shuttle | b begins | h ends, or l | it runs b, f, j and holds the unit in between |
| FillingModule | b, free by b's end | f begins, or j, and the shuttle is off its point | something is at its point; it runs d |
| UnloadingModule | f, free by f's end | h ends | the shuttle at its point; it runs h |
| RejectionModule | j, free by j's end | l ends | the shuttle at its point; it runs l |

The filling module is in use while the shuttle moves there and free again once the shuttle is off its point (draft 29: its
Releasing needs `Not(Location(shuttle) = Fill)`, which the move away makes true as it starts); it never holds the
vial, which stays `HeldBy` the shuttle (section 14). Off its point means that the shuttle's own Location (its holder's measured
position, within a tolerance) is not the point any more: the shuttle has begun to turn or drive away and still stands over most of the
place. That is enough where the transport keeps carriers apart by itself and the module works only with a carrier at its point; a
module that must have its place empty (a door, a lock) states that as a Pre of what needs it. The guards sit on the edges out of Filling. The shuttle is free
once a module has taken the vial off it: its Releasing needs `HeldBy(unit) ≠ shuttle`, which Unloading or
Rejecting makes true.

- **In tolerance.** The shuttle the unit was admitted on is taken (it holds the vial); b moves it, and ends once the filling module is free.
  d runs Filling; its End shows `FillResult = lab:InTolerance`: d → f is true, d → j false. j is skipped, and so is l. f and h run (h takes the
  vial off the shuttle), and as f begins the filling module is let go: once the shuttle has left the Fill point. After h the shuttle and the
  unloading module are let go. Every process has ended and the goal holds.
- **Out of tolerance.** The same to d; then j and l run, and f and h are skipped.
- **Filling fails** (its SkillInvocation returns ErrorID ≠ 0). The unit fails; the executor releases the module (occupied for the
  unit, not holding it) and not the shuttle (`HeldBy(unit) = shuttle`): the unit is quarantined on it.
- **Two units at once.** Each takes its own shuttle, then the module, one after the other: the second sets off once the first is there, and
  waits near it until the first has left.
- **Filled twice.** With a stoppering between two fillings the filling module is free while the unit is stoppered, and another unit may be
  filled then. A schedule decides whether that is worth it.

A behaviour tree for this (informative; 4.14 step 7): every process an action, the begin of a use one that waits and retries, its end one
that waits for its Pre, a series of processes a Sequence, processes in parallel a Parallel, a crossing dependency a step that waits for its
predecessors' flags, the edges out of d a switch on Filling's outcome.

### 17.8 Validation rules of the graph

The validator of the graph (4.14 step 5) reports these with section 11's codes, under the same rules of reporting.

| Code | Severity | Rule | Section |
|---|---|---|---|
| `graph.leaf` | error | the graph has processes, and every process has a required capability | 17.1 |
| `graph.precedes` | error | a Precedes is between two processes of Processes, not a process and itself | 17.1 |
| `graph.cycle` | error | the Precedes are acyclic | 17.1, 17.3 |
| `graph.guard` | error | a guarded Precedes (an AnnotatedRelationshipElement) has an Outcome or a Condition, one of them | 17.1 |
| `graph.guard-outcome` | error | an Outcome guard names an Outcome of the capability of the edge's first process | 17.1 |
| `graph.guard-condition` | error | a Condition names one of the Guards, a valid ConditionSet (section 11's rules) whose Subjects are the unit or processes' resources | 17.1 |
| `graph.binding` | error | every process has a Binding whose Resource, and every Subject's Role, is one of the Roles | 17.5 |
| `graph.relation` | error | a Relation is StartToStart or EndToEnd, on an edge without a guard; of an EndToEnd edge, the order says that first starts before second does | 17.1 |
| `graph.join` | error | a Join is Any or All; a process states one where the outcomes before it can make more than one, but not all, of its incoming edges true, or one in one run and all in another | 17.2 |
| `graph.version` | error | the graphs are in ProcessStructures (1.0); a ProcessStructure submodel (2.0, before D77; 1.0, before D54) is not read | 17 |

The graph's reader reports the rules the graph alone decides: `graph.leaf`, `graph.precedes`, `graph.cycle`,
`graph.guard`, `graph.guard-condition` (the Guard is one of the Guards, its terms valid), `graph.relation`, `graph.binding`,
`graph.join` and `graph.version`. `graph.guard-outcome` needs the resources' capabilities and is checked beside the reader: an Outcome
guard's Outcome must be one of a OneOf of first's capability on every resource that may run it (each candidate of its
role). A process whose resource or capability is not read is not judged.

`graph.join` is decided by running the graph up to the process with every combination of what may be decided before it: for
each process with Outcome guards one of the Outcomes they name or another (the graph does not say whether it names them
all), for each Condition guard of a process true or false. A process with no Join is in order where, in every run that
makes an edge into it true, all of them are (processes in parallel), or in every such run exactly one is (alternatives). EndToEnd
edges are left out of it: they decide nothing at the start.
With more than 4096 combinations it is not judged by running, and the Join must be stated. A graph with another error
of its edges or a cycle is not judged.

### 17.9 The canonical reading of the graph (fixtures, group G)

What a reader must read from a ProcessStructure, its roles and its processes' bindings, in the manner of section 15:
idShort paths from the submodel, IRIs with their prefixes, keys absent where they do not apply, findings as section 15 has
them.

```json
{
  "graphs": {
    "ProcessStructures/Main": {
      "aas": "https://smartproductionlab.aau.dk/aas/fixtures/g01-occupancy-and-outcome-guards",
      "processes": {
        "ProcessStructures/Main/Processes/Fill": {"capability": "lab:Filling", "binding": {"role": "Module"}},
        "ProcessStructures/Main/Processes/OccupyShuttle": {"capability": "lab:Occupying", "binding": {"role": "Shuttle"}}
      },
      "precedes": [
        {"first": "ProcessStructures/Main/Processes/Fill", "second": "ProcessStructures/Main/Processes/ToBad",
         "outcome": "lab:OutOfTolerance"},
        {"first": "ProcessStructures/Main/Processes/OccupyModule", "second": "ProcessStructures/Main/Processes/Fill"}
      ],
      "roles": {"Module": {"only": ["https://…/module"]}, "Shuttle": {"type": "https://…/types/Shuttle"}}
    }
  },
  "findings": []
}
```

- **graphs**: one per ProcessStructure, keyed by its path (`ProcessStructures/<name>`; by its identity, `<submodel
  id>#<name>`, where two have the same); `aas` the AAS holding it.
- **processes** keyed by path, sorted: `capability` the meaning of its required capability; `binding` `{"role": name}`,
  with `subjects` (the subject's index in the capability, as text, to `{"role": name}` and its `path` where it is an
  element) and `inputs` (`name`, `variable` the path of the Operation's variable, and `value` or `source`, an identity)
  where the binding has them; `refines` an identity; `join` `Any` or `All`, where stated.
- **precedes** sorted by first, second and path: `first` and `second` (paths) and, guarded, `outcome` (the meaning, an
  IRI) or `condition` (the path of the Guard), or `relation` (`StartToStart`, `EndToEnd`) where it has one.
- **guards** keyed by path, each `{"subjects": […], "terms": […]}` read as a capability's subjects and condition terms
  (section 15); **roles** keyed by name, each with `type` (an AAS id), `only` (AAS ids) and `distinctFrom` (names,
  sorted) where given. A key without content is absent.
- **Invalid** fixtures (`g1n-graph-<code>`) hold `{"findings": [one finding]}` with a code of 17.8.

### 17.10 What an executor records (draft 14; plan D48)

Every executor of the graph (the BT_Controller, the agents of AAS-MAS) records what it runs in the TSDB, in the same
form, so that a production unit, a changeover and an agent-run unit are traced alike and their views and figures are
computed from the records alone (plan 4.15). The device's side is the DMP's (its signals and `operation_<skill>` rows);
the executor records the symbolic side, which only it sees: tasks, nodes, the phases of a leaf's call cycle, condition
checks, the outcomes that decide guards. The two join on the **Session** (draft 16): every call of a task sends the
task's IRI, which the DMP's `operation_<skill>` row records with the call's other inputs, so an `invoke` span is the row of
its action with that Session within the span (draft 37: at a resource occupied for the run the Session is the run's, and the row is the one
of that resource within the span, as it serves one unit at a time); the DMP's own invocation id stays internal to it.

- **Task**: one run of a graph for one occupant (17.4): a unit, or a session's job. Its **kind** is ISA-95's operation
  type: `production`, `maintenance` (a changeover, cleaning, a module's preparation), `quality`, `inventory`. A
  changeover is a graph like any other.
- **Spans.** Every record is a span: a trace id (the task's IRI, draft 16: `<process AAS id>/tasks/<uuid>`; its
  occupant's unit, where it has one, a field), a span id, its parent's span id, a start and an end. Written at its start (status `running`) and again at its end with the same time and tags.

| Measurement | One span per | Tags | Fields |
|---|---|---|---|
| `exec_task` | task | task | status (`running`, `succeeded`, `failed`, `halted`; later `quarantined`, `goal-not-reached`), duration |
| `exec_node` | node of the graph (a leaf, and later a composite) | task, node, capability, resource, role | status (`succeeded`, `failed`, `halted`, `skipped`), outcome, error, invocation, the call's status and message; for a call sent, what it sent (`inputs`), answered (`outputs`) and read of its subjects (`subjects`: each one's id and state, a Duration's Arguments among them), each as JSON; `ahead_ms` where it began while the resource an EndToEnd edge into it waits for still served another task: from its start until the last such edge's first process had ended |
| `exec_step` | phase of a leaf's call cycle | task, node, phase | duration; `invoke` with the invocation |
| `exec_check` | evaluation episode of a condition | task, node, check | result, polls, the query as evaluated, on false the evidence |
| `exec_solve` | solve of the scheduler | trigger (`start`; later `ended`, `failure`, `outcome`, `drift`, `overtaken`, `window`) | status (`optimal`, `feasible`, `infeasible`, `timeout`, `invalid`), objective, makespan_ms (of the units it plans), n, units, instances, origin_ns (the wall-clock time of the schedule's time 0), inputs (what it assumed, JSON: each instance's availability, each leaf's role and durations, the outcomes taken at guarded edges, the time limit; `later`: units to come it does not plan yet), conflicts (without a schedule) |
| `exec_planned` | leaf of a task as scheduled, at its planned start | task, node, capability, role, resource (the instance) | status `planned`, start_ms (from the schedule's time 0), assumed_ms, the **reason** for its start (`after <leaf>`, `after <task> on <instance>`, `<instance> available`, `release`, `timing limit before <leaf>`, `slack`), path, solve_ns; its parent is the solve |

Every point also carries the run's tags: `process` (the Process AAS), `run`, `task_kind`, `controller` (the
writer), `batch` where the run names one. The fields `span_id`, `parent_id`, `end_ns` and `duration_ms` are on every
span. **Phases** (section 9's cycle): `pre`, `start-effects`, `await` (an observed effect, D36), `call` (the subjects'
state and the SkillInvocation's inputs), `invoke`, `reply`, `end-effects`, `post`, and `cond-wait` (a condition waited for,
such as an Occupying waiting for its resource, 17.4). **Checks**: `Pre`, `Invariant`, `Post`, `Guard`, `Until`,
`Await`, `Condition` (any other). An episode is the first evaluation to its result, or a wait to its end; a monitor
evaluated again (an Invariant while the call runs) is recorded when its result changes, not at every evaluation.

- **Evidence.** A check that is false, or a wait that times out, records what the store held of the check's subjects
  when it was evaluated, since the store keeps no history (section 13): for each IRI bound in the check, each state
  variable with its value and its provenance record (`writer`, `source`, `time`). The source of an asserted value is the
  invocation that wrote it, of an observed one the DMP's mapping, so the evidence links a check to the call or the data
  point behind it. *(Draft 14: the whole check's subjects. Once the executor compiles conditions itself (plan 4.14 step 7),
  each term is evaluated on its own and recorded true or false with the fluent it read.)*
- **Never in the way.** Records are written after the store's commit and never delay or fail a node; one that cannot be
  written is a gap in history (plan D25).

**The schedule** (draft 19, plan 4.15 step 3). A planned span names its node as the executor's `exec_node` does (the
leaf's idShort), so plan and run join on (task, node) (an executor may put the node's position before its name, `07 Filling`, which the
join ignores): a node's delay is its start against the planned start, its
overrun its duration against `assumed_ms`, and the planned span's reason says what held it. Where a task was scheduled
more than once, the solve that ended last before the node started (`solve_ns`) is the one it ran against.

**Where an order's records go** (draft 20, plan 4.15). The Order AAS declares the trace it collects as a resource declares
the calls it logs: `Variables/Log` holds one TimeSeries SMC per measurement above (`Tasks`, `Nodes`, `Steps`, `Checks`,
`Solves`, `Planned`; aas-model's `execution_trace`). Its Record is the row: the tags as **RecordTags** (columns kept as
InfluxDB tags, a value per row), the rest as fields. Its LinkedSegment's `InfluxDb2Target` says where the rows go: the
Bucket (`execution` by default), the Measurement, and the fixed tag `batch` (the order's AAS id). The executor reads it
from the Order AAS when it starts the order and writes accordingly; the InfluxDB origin and its token stay the executor's
configuration. A run without an Order AAS, or an order that declares no Log, is recorded where the executor's
configuration says. The columns are this section's, the same for every order: an executor reads only where to write.

### 17.11 Learned durations (draft 20; plan D65)

What a resource's actions took, learned from the trace (17.10), is kept beside what was authored, never in its place:
the SMC `LearnedVariables` (semanticId `…/variables/LearnedVariables/1/0`) of each resource AAS's `Variables`, beside
its State, Measurements and Log, written only by the learner (aaspire-tools `modlearn`, element by element, never the
whole submodel), so that a designed value stays told apart from a measured one. Like the Log it is derived at run time;
the trace stays its source, and a Variables published again without it is filled again at the next learning. One
`LearnedDuration` (semanticId `…/learned/LearnedDuration/1/0`) per capability, its idShort the capability's:

| Element | |
|---|---|
| `Duration` | ModelReference to the authored Duration it learns (`…/<capability>/CapabilityRelations/Duration`) |
| `Residual` | what the quantiles are of: `Duration` (a Value: the duration itself), `Difference` (measured − formula) or `Ratio` (measured / formula) |
| `FittedTo` | for a Formula: its signature when fitted (below) |
| `Parameters` | SML of `Parameter`: `Replaces` (ModelReference to the authored element an Argument reads) and `Value` (xs:double) |
| `Quantiles` | `P50` always; `P05`, `P25`, `P75`, `P95` from 20 runs on |
| `Mean`, `StdDev` | of the Residual's kind |
| `Count`, `WindowStart`, `WindowEnd`, `FittedAt`, `Query` | how many runs, of when, fitted when, read from where |

**What is measured.** A run's duration is its node's service time: from the end of its last wait (a Pre awaited,
`cond-wait`; a turn, `ready-wait`) or else its start, to the node's end; its features the call's `inputs` and
`subjects` (17.10). A run that began while the resource it was on its way to still served another task is not measured (its
node has an `ahead_ms`, 17.10): it may hold a wait for it.

**What may be learned.** A Value is learned whole. Of a Formula only the elements its Arguments read that carry the
qualifier `Learnable` (semanticId `…/execution/Learnable/1/0`, xs:boolean `true`), and of those only the ones the runs
determine, each within 25 % (its standard error), else the authored value stands. A setpoint the call commands (a move's
Speed) is not marked: a run also holds waiting, which would pass for a slower device; a move's CallOverhead is. The
Formula's structure is never learned: a change of it is the author's.

**Whose runs.** Resources of one type (`derivedFrom`) whose Duration is authored alike (the Value, or the Text, the
Arguments and the constants' values) have one learned duration, from all their runs, written to each: they are one design
in the same surroundings, and a scheduler would prefer whichever a chance difference favours (D69). A resource whose
own runs lie clearly apart is reported to a person, not planned with. `Count` is all these runs, `Query` says so. Runs
from before a change of the resource or its controller do not count: the learner is told from when on they do, per
resource or type, and removes what earlier ones taught.

**A Formula's signature.** Its Text, then per Argument in order `<first's key values joined by /> -> <second's key values
joined by />`, one per line. Learned Parameters hold while the authored Formula has the signature `FittedTo` names.

**Reading it.** Where `Count` reaches the reader's threshold: a Value is the `P50`; a Formula is evaluated with every
Argument whose element a Parameter `Replaces` (equal ModelReferences) given that Value, the Residual's `P50` added
(Difference) or multiplied (Ratio), while the signature holds. Else, and where nothing was learned, the authored
Duration. A scheduler says which it took (`exec_solve.inputs`).

### 17.12 Deviations (plan D66)

A task that fails (17.6) raises a **deviation**, `<task IRI>/deviation`, once, when it fails and before anything is
released. It is kept in two places, for two readers:

- **As facts in the state** (section 13; vocabulary 0.31), for conditions and goals: it is a `lab:Deviation`, its
  `lab:DeviationState` is `lab:DeviationOpen`, later `lab:DeviationApproved` (a person approved its recovery) and
  `lab:DeviationClosed`, and it `lab:Concerns` what is left in question: the unit the task serves, the resource that holds
  the unit, the resource the failed step ran on, and what the task's release left held.
- **As a record in the Order AAS**, for people and the batch record: the submodel `Deviations` (semanticId
  `…/submodels/Deviations/1/0`), one record per deviation with its state, time, task, unit, what it concerns and its
  **Cause**: the step that failed (node, capability, resource), the condition that did not hold, the call's status, error,
  message and invocation. The evidence stays in the trace (17.10): the task selects its spans, the node the step.

The executor that ran the task writes the facts and, in its journal, what the record is made of; the order manager alone
writes the submodel, from both. A task halted by a Stop or an Abort raises one too, its Cause's call status `Cancelled`: it did not
fail, but its unit stays where it is.

**Recovery** (draft 32, plan D88; before, one per deviation, D66 (5)). What failed is put right for the **whole line at once**: it is brought
back to where an order starts from, and every unit that did not end is taken off it. What that is, the AASs say: each resource's
Knowledge gives the values its variables start with (`Initial`, 7). A recovery brings back each that is not so now, but

- what is set up between two orders, which the vocabulary marks (`lab:setUp`): material used stays used, a module stays where it is;
- what is derived, and what no capability of the line changes: nothing could bring it back;
- where a module is within its production cycle, unless the line can command it: it goes through that by itself.

It names no kind of resource, no place and no value. It is planned with what the resources offer and, beside that, with two sets of
their CapabilityDescription that no other plan uses: **`RecoveryCapabilities`**, what brings the line back after a fault, and
**`OnRequestCapabilities`**, what is done only where a person asks for it, then instead of what the same resource does to the same end.

- **Where the units are, a person says first**: after a fault the store may be wrong. What they say is written into it
  (`lab:HeldBy`, `lab:Rejected` of a unit that is off the line, `lab:Occupancy` of each carrier), and the plan starts from that.
- **It is several tasks behind one approval**, since the executor is told of one unit at most: everything no unit is on, then
  unit by unit (the unit rejected and no longer there; what it was on as it starts, once it is the last there), then what the units
  left occupied. Each is planned ahead from what the one before is expected to leave, and again from the store when its turn
  comes. What it does then has to be within what was approved; else the rest is planned and approved anew.
- **Nothing else runs meanwhile, so every claim is a failed task's.** Before its first step a part has the tasks that failed let go
  what they still hold: what the unit is on is stopped (an auxiliary capability, the executor's: no plan stops a carrier
  in Production) and taken out by ToMaintenance; the device then frees its claim, which the state shows but no effect states (a plan could end by
  it, the unit left on the carrier). The plan claims the carrier again (`OccupyingInMaintenance`, the same meaning and skill as Occupying). A carrier with a unit
  on it may be Reset in Maintenance, but its ToProduction needs it empty.
- In Maintenance a carrier goes to the service point only (`MoveToServicePoint`), in Production to modules only.
- **What a person does**: takes the unit off a carrier in Maintenance, at rest and at the service point (`RemoveUnit`), or, on request,
  where it stands, the table then at rest (`RemoveUnitInPlace`, the same skill); takes it out of a module that is at rest
  (`RemoveUnitFromModule`, the same skill); stops a module (`StopModule`), and puts right what stopped it and starts it again (`StartModule`).
  A module's own commands are not the line's: a program does not know what is in a tool's way.
- What no plan brings back is left as it is, and said; a person may leave out more. A unit no plan takes off makes the recovery
  impossible, with why.

A person approves it before anything moves. A part that fails raises a deviation of its own and ends the recovery; the next one is planned from the
line as it is then. It has succeeded once the state shows the line in order, not when its last task ends. The order it was asked for keeps the record: its
submodel `Recoveries` (semanticId `…/submodels/Recoveries/1/0`), one record per recovery with the units and where each was said to be, what
was left out, the parts with their steps as approved, the times and the result.

**An order whose line is brought back goes on.** Asked for while it runs, no more of its units begin, and those that run may end or are
stopped. The order is then `Interrupted`: nothing of it runs, and units are still to be made. After the recovery it makes
those; the units taken off are not made again, and one that is still where it comes from (in a nest) was not begun. From the moment a
recovery is asked for until it has ended or is declined, no other order begins; and nobody is asked where the units are before the executor is at
rest. No count of failures interrupts or ends an order: a person decides.

A deviation is closed, and its `Closure` then says when and how:

- **with a recovery** (`ClosedWith`: the recovery's id): one that succeeded closes every open deviation, of whichever order, that leaves nothing unresolved
  by then;
- **by a person**, with a `Reason`, when it no longer applies. Nothing moves and nothing in the state but
  `lab:DeviationState` changes; what the state still shows not in order is told to the person first and kept as
  `StillOpen`.

## 18. Left open (for later phases)

| Question | What remains | Needed by |
|---|---|---|
| 1 | deadlock between instances where no schedule orders all the units: agents that bid resource by resource, and graphs of different products on one line (17.4); how long a unit waits in a queue | Phase 7 |
| 3 | vocabulary terms for a unit's product type and batch | Phase 7 (admission) |
| 4 | the behaviour tree's crash window; where the call journal lives | Phase 8 |
| 5 | tick rate for Invariants; subject bindings in the tree XML | Phase 7 |
| 7 | validity ranges of derived capabilities | Phase 5 |
| 8 | a Reply naming neither outcome nor error: node or controller failure | Phase 7 |
| 21 | type-level terms in RDF | Phase 13 |
| 24 | custody: `OccupiedBy` or `Occupancy`/`Capacity`; modules without a queue | before Phases 6 and 7 |
| 28 | several of a kind: custody at an element (a nest, a slot), and how the store names it | when a carrier holds more than one unit |
| — | draft 10: the shuttles' mount height (0 until measured); whether a validator checks a formula's meaning and unit against what it is compared with; a planner's types from the Type AASs' tree; the readers and the validator on draft 10 (modplan, modreg, the line planner) | the ports (phase 13) |
| — | draft 2's choices on the ARSO owners' table: a Process's Rate being a constant of the AAS (`lab:OpenRate`) rather than a literal, the order in which simultaneous events apply (7.1), a preference over the trajectory (8.2), PDDL3's `always-within`, `hold-during` and `hold-after` (8.1), and how a planner without derived predicates expands a Derivation | Phase 3 (the line planner's PDDL compiler) |
| — | draft 4: the lab's content dictionaries (`exec-conditions`, `exec-effects`, `exec-temporal`) are experimental and served nowhere: `https://smartproductionlab.aau.dk/cd/<cd>.ocd` should resolve to the files of `docs/cd/` (the site's job); whether to propose the update and trajectory symbols to the OpenMath society | when the site publishes them |
| — | draft 11: the AAS form of When, Until, Alternatives and Claim (a RelationshipElement holds no children, so a guarded Precedes needs an AnnotatedRelationshipElement or a guard beside it); the Schedule submodel (N, bindings, order, the outcomes it assumed); capacity above 1; how an executor journals a skipped node | 4.14 steps 2, 3, 5, 8 |
| — | this spec's terms (Subjects, ConditionSet, EffectSet, Duration, SkillInvocation, the term kinds) in ARSO's capabilities module: `ARSO/Modules/capabilities.ttl` (0.14) describes only 02020's structure | Phase 0 agreement |
