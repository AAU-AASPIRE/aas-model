# Skills

The skills of a resource: what it can do, how each skill is called, and what a skill made of other
skills runs. The resource ontology ARSO's control component (`https://w3id.org/2025/arso`, module
`skills.ttl`). It takes the place of IDTA 02015's Control Component Instance in every resource of the
lab: a module and its components (`aas_model.resource_template.modules`), and the MQTT and OPC UA
stations, the shuttles and the software resources (`aas_model.resource_template.resources`).

Classes: `aas_model.submodel_templates.arso.skills` (generated), `ModuleSkill`, `ModuleSkills` and
`command_skill` (`aas_model.submodel_templates.skills`).

## Structure

```
Skills
├── {Skill}                       a skill; its kind and its type as supplemental semantic ids
│   ├── Deployment                Built | Described
│   ├── Start, Stop, Abort, Reset the commands
│   │   ├── InterfaceReference    the AID action that calls the command
│   │   ├── {Operation}           named like the command: Session and parameters in;
│   │   │                         Accepted, ErrorID and results out
│   │   └── Steps                 of a composite: what the command runs
│   │       └── {Step}            NodeId, Kind, Name, Order, Skill, Bindings, Outputs,
│   │                             Branches (parallel, decision), Condition, Steps
│   ├── Conditions                of a primitive: Precondition, Postcondition, Invariant
│   ├── Duration                  of a primitive a time ends: Value (s) or Formula (ARSO 0.15)
│   └── Timeout                   of a primitive its Postcondition ends: the longest it may run
├── RuleSet                       the rules the program is built by
└── Errors                        the codes an ErrorID can carry
```

## How it is used

- **Three kinds of skill**, told apart by a supplemental semantic id: `.../skill/Primitive` (one
  function block of the program moves one component: MoveAxis, Dispense, Weigh), `.../skill/Composite`
  (a module level skill whose steps run primitives: Dispensing), `.../skill/ModuleControl` (the
  module's own commands: Occupy, Release, Reset, Start, Stop, Abort, Clear). A second supplemental id
  says what the skill does (a skill type of the lab's vocabulary).
- **A primitive is in the AAS of the component it moves**, a composite in the module's. A step of a
  composite refers to the skill it runs by a model reference, so the steps of Dispensing lead into the
  pump's, the axis' and the scale's AASs. A component's commands refer to actions of its module's
  interface description: the module carries them out.
- **A command is called through its Operation.** The Operation delegates the call to the action named
  by `InterfaceReference` (the mapping configuration says how). Its input variables are `Session` (the
  occupation the caller holds) and the parameters; its outputs are `Accepted`, `ErrorID` and the
  results. A parameter carries `Unit`, `Minimum`, `Maximum` and `Default` as qualifiers, and what it
  means (a property of the vocabulary) as a supplemental semantic id. `Session`, `Accepted` and
  `ErrorID` carry `.../ControlComponent/Skill/OperationVariable/1/0`: they are the protocol, not
  parameters.
- **What a step hands its skill** is a binding per input of that skill: a constant (`Value`) or a
  variable of the command's own Operation (`SourceElement`), and the input itself (`InputReference`).
- **A station's skill is one command.** A PackML station (or a shuttle, or a software resource) carries
  each skill out on one action of its interface: the skill has a Start command whose `InterfaceReference`
  names that action and whose Operation (`Skills/<skill>/Start/Start`) holds the action's variables
  (`Uuid`, `State`, `Outcome` and the parameters); `command_skill` builds it. Occupy, Release and Halt are
  `.../skill/ModuleControl`, the process skill (Loading, Dispensing, MoveToPosition) `.../skill/Primitive`.
  The AIMC mapping that has the Operation's variables as Sources binds the call to the action (its
  Sinks); the DMP matches nothing by name.
- **Deployment**: `Built` when the module's program carries the skill out, `Described` when it is in
  the AAS only. A described skill is built online by the integrator's tools; until then the capability
  it realizes is offered after a reconfiguration.

## Why it is shaped so

- **A skill is its commands.** An IEC 61499 skill is a state machine that is started, stopped,
  aborted and reset; each is called on its own and answers on its own. One Operation per skill (the
  Control Component Instance's) cannot say what stopping runs.
- **The steps use the Production Sequence's elements** (the same idShorts and semantic ids): a
  module's composition of skills and a product's recipe are read, drawn and edited by the same code
  (the process sequence planner and the skill editor of the web UI).
- **Primitives in the component's AAS:** every linear axis has the same two skills; a component kind
  is described once, wherever it is built in.
- **Conditions, Duration and Timeout** are what a planner needs to compose new skills from primitives, and
  what the program checks while a primitive runs. A primitive ends either by its Postcondition (a sensor), bounded by its
  `Timeout`, or by a time, its `Duration` (ARSO 0.15; until then `Completion` held both as `After` and `Timeout`
  strings). Both are in the execution model's form of a capability's Duration: a `Value` in seconds, or a `Formula`
  (its Text over its Arguments, each a RelationshipElement to an input of the Start Operation): the pump's Dispense runs
  `Volume / FlowRate`, so a name can no longer drift from the parameter it means, and the capability's Duration and the
  skill's are one form.
- **RuleSet** names the rules the program is built by, so a tool knows it can read the program back
  and build a described skill online. What was built in detail is the integrator's record, not the
  AAS's ([ControlConfiguration](ControlConfiguration.md)).

## Example

The filling module's Dispensing in iec61499-mgmt-py (`cell/modules/filling.yaml`, built by `modreg`):
a composite whose Start runs MoveAxis, Dispense, Home and Weigh of the axis', pump's and scale's AASs,
handing its own `Volume` to Dispense; its Stop runs Home.

## Elements

<!-- The table below is written by scripts/lab_docs.py from the template; do not edit it. -->

**Submodel** `Skills`, semantic id `https://smartproductionlab.aau.dk/ARSO/Skills/1/0/Submodel`, version 1.0; template `templates/arso/Skills.json`.

| Element (path) | Kind | Card. | Semantic id | Description |
| --- | --- | --- | --- | --- |
| `{Skill}` | SMC | 0..* | `https://smartproductionlab.aau.dk/skill` | A named skill, an element of the Skills submodel itself, recognised by its semanticId (no idShort — the skill name is user-defined). |
| `{Skill}/Deployment` | Property (xs:string) | 0..1 | – | Built: the resource's program carries the skill out; Described: the skill is in the AAS only and is offered after a reconfiguration. |
| `{Skill}/SemanticId` | Property (xs:string) | 0..1 | – | What the skill does, as the short form of older AASs states it. |
| `{Skill}/Start` | SMC | 0..1 | – | One command of a skill: the action that calls it, its Operation, and what it runs. |
| `{Skill}/Start/InterfaceReference` | Ref | 0..1 | – | The AID action (arso:InterfaceSMC/InteractionMetadata/actions/{action}) that calls the command; in the short form, the action that starts the skill. |
| `{Skill}/Start/{SkillOperation}` | Operation | 0..* | – | Operation — the invocable Operation of a command (named like it), or in the short form of a skill (named like the skill). |
| `{Skill}/Start/Steps` | SMC | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Steps/1/0` | What a command runs (or a branch, or the body of a conditional step): steps in the order of their Order. |
| `{Skill}/Start/Steps/{SkillStep}` | SMC | 0..* | `https://smartproductionlab.aau.dk/ProductionSequence/Step/1/0` | One node of the flow. |
| `{Skill}/Start/Steps/{SkillStep}/Steps` | SMC | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Steps/1/0` |  |
| `{Skill}/Start/Steps/{SkillStep}/NodeId` | Property (xs:string) | 1 | `https://smartproductionlab.aau.dk/ProductionSequence/NodeId/1/0` | The node's identifier, unique in its command. |
| `{Skill}/Start/Steps/{SkillStep}/Kind` | Property (xs:string) | 1 | `https://smartproductionlab.aau.dk/ProductionSequence/Kind/1/0` | Step, parallel, decision or conditional. |
| `{Skill}/Start/Steps/{SkillStep}/Name` | Property (xs:string) | 1 | `https://smartproductionlab.aau.dk/ProductionSequence/Name/1/0` | What a step, a branch or an output is called for a person; of a Binding, the input of the step's skill it is about. |
| `{Skill}/Start/Steps/{SkillStep}/Order` | Property (xs:string) | 1 | `https://smartproductionlab.aau.dk/ProductionSequence/Order/1/0` | The position among its siblings, from 0; it decides the order, not the place in the collection. |
| `{Skill}/Start/Steps/{SkillStep}/Skill` | Ref | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Skill/1/0` | The skill a step runs, the whole of it: running it is its Start, and its other commands are what ends it early. |
| `{Skill}/Start/Steps/{SkillStep}/Bindings` | SMC | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Bindings/1/0` | What the inputs of the step's skill are handed. |
| `{Skill}/Start/Steps/{SkillStep}/Bindings/{StepBinding}` | SMC | 0..* | `https://smartproductionlab.aau.dk/ProductionSequence/Binding/1/0` | One input of the step's skill (Name) and what it is handed, an operand of the execution model: a constant (Value), an element (SourceElement: a variable of the command's Operation, or the Output of an earlier step of the same flow), or a Formula over such elements. |
| `{Skill}/Start/Steps/{SkillStep}/Bindings/{StepBinding}/Name` | Property (xs:string) | 1 | `https://smartproductionlab.aau.dk/ProductionSequence/Name/1/0` | What a step, a branch or an output is called for a person; of a Binding, the input of the step's skill it is about. |
| `{Skill}/Start/Steps/{SkillStep}/Bindings/{StepBinding}/Value` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Value/1/0` | A constant: what a Binding hands to the input (the value as it runs), or what a Condition compares with. |
| `{Skill}/Start/Steps/{SkillStep}/Bindings/{StepBinding}/SourceElement` | Ref | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/SourceElement/1/0` | What is handed down to the input: a variable of the command's Operation, or the Output (Output_0000, ...) of an earlier step of the same flow, whose result it is. |
| `{Skill}/Start/Steps/{SkillStep}/Bindings/{StepBinding}/Formula` | SMC | 0..1 | `https://smartproductionlab.aau.dk/execution/Term/Formula/1/0` | What the input is handed, computed: the execution model's Formula (aas-model docs/execution-model.md 5.5), its Text over $0, $1, ... and its Arguments, each a RelationshipElement whose first is this AAS and second a variable of the command's Operation or the Output of an earlier step of the flow; its unit a Unit qualifier. |
| `{Skill}/Start/Steps/{SkillStep}/Bindings/{StepBinding}/InputReference` | Ref | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/InputReference/1/0` | The input itself: the variable of the Start Operation of the step's skill. |
| `{Skill}/Start/Steps/{SkillStep}/Outputs` | SMC | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Outputs/1/0` | The results of the command that this step gives. |
| `{Skill}/Start/Steps/{SkillStep}/Outputs/{StepOutput}` | SMC | 0..* | `https://smartproductionlab.aau.dk/ProductionSequence/Output/1/0` | One result: OutputId names the output variable of the command's Operation; it is the result of the step's skill (ResultReference) or computed as the step has ended (Formula, v0.15). |
| `{Skill}/Start/Steps/{SkillStep}/Outputs/{StepOutput}/Name` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Name/1/0` | What a step, a branch or an output is called for a person; of a Binding, the input of the step's skill it is about. |
| `{Skill}/Start/Steps/{SkillStep}/Outputs/{StepOutput}/OutputId` | Property (xs:string) | 1 | `https://smartproductionlab.aau.dk/ProductionSequence/OutputId/1/0` | The output's identifier: the idShort of the output variable of the command's Operation. |
| `{Skill}/Start/Steps/{SkillStep}/Outputs/{StepOutput}/DataType` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/DataType/1/0` | Boolean, number or string. |
| `{Skill}/Start/Steps/{SkillStep}/Outputs/{StepOutput}/Unit` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Unit/1/0` | The unit of an output or of what a Condition compares; empty for none. |
| `{Skill}/Start/Steps/{SkillStep}/Outputs/{StepOutput}/ResultReference` | Ref | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/ResultReference/1/0` | The result: an output variable of the Start Operation of the step's skill. |
| `{Skill}/Start/Steps/{SkillStep}/Outputs/{StepOutput}/Formula` | SMC | 0..1 | `https://smartproductionlab.aau.dk/execution/Term/Formula/1/0` | The result, computed as the step has ended: the execution model's Formula (aas-model docs/execution-model.md 5.5) whose Arguments are variables of the command's Operation or the Outputs of this and earlier steps of the flow; its unit a Unit qualifier. |
| `{Skill}/Start/Steps/{SkillStep}/Branches` | SMC | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Branches/1/0` | The branches of a parallel step (two or more, all have to end) or of a decision (exactly two). |
| `{Skill}/Start/Steps/{SkillStep}/Branches/{FlowBranch}` | SMC | 0..* | `https://smartproductionlab.aau.dk/ProductionSequence/Branch/1/0` | One branch: BranchId, Name, Order and its Steps. |
| `{Skill}/Start/Steps/{SkillStep}/Branches/{FlowBranch}/Steps` | SMC | 1 | `https://smartproductionlab.aau.dk/ProductionSequence/Steps/1/0` |  |
| `{Skill}/Start/Steps/{SkillStep}/Branches/{FlowBranch}/Name` | Property (xs:string) | 1 | `https://smartproductionlab.aau.dk/ProductionSequence/Name/1/0` | What a step, a branch or an output is called for a person; of a Binding, the input of the step's skill it is about. |
| `{Skill}/Start/Steps/{SkillStep}/Branches/{FlowBranch}/Order` | Property (xs:string) | 1 | `https://smartproductionlab.aau.dk/ProductionSequence/Order/1/0` | The position among its siblings, from 0; it decides the order, not the place in the collection. |
| `{Skill}/Start/Steps/{SkillStep}/Branches/{FlowBranch}/BranchId` | Property (xs:string) | 1 | `https://smartproductionlab.aau.dk/ProductionSequence/BranchId/1/0` | The branch's identifier, unique in its command. |
| `{Skill}/Start/Steps/{SkillStep}/Condition` | SMC | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Condition/1/0` | What a decision or a conditional step looks at: every N-th run (ConditionType everyNthProduct: EveryNProducts, CounterScope), a comparison (ConditionType comparison: Operand, Operator, Expected, Unit), or a group (ConditionType all or any: Conditions). |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Order` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Order/1/0` | The position among its siblings, from 0; it decides the order, not the place in the collection. |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Unit` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Unit/1/0` | The unit of an output or of what a Condition compares; empty for none. |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Conditions` | SMC | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Conditions/1/0` | The conditions of a group: all of them hold (ConditionType all) or one does (any). |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Conditions/Condition` | SMC | 1..* | `https://smartproductionlab.aau.dk/ProductionSequence/Condition/1/0` |  |
| `{Skill}/Start/Steps/{SkillStep}/Condition/ConditionType` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/ConditionType/1/0` | EveryNthProduct, comparison, all or any. |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Operator` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Operator/1/0` | Eq, ne, gt, gte, lt or lte. |
| `{Skill}/Start/Steps/{SkillStep}/Condition/EveryNProducts` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/EveryNProducts/1/0` | The condition holds on every N-th run. |
| `{Skill}/Start/Steps/{SkillStep}/Condition/CounterScope` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/CounterScope/1/0` | What the runs are counted over. |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Expected` | SMC | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Expected/1/0` | What the operand is compared with: DataType and Value. |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Expected/Value` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Value/1/0` | A constant: what a Binding hands to the input (the value as it runs), or what a Condition compares with. |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Expected/DataType` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/DataType/1/0` | Boolean, number or string. |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Operand` | SMC | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Operand/1/0` | What is compared: a variable of the command's Operation (OperandType parameter: SourceElement) or the output of an earlier step (OperandType output: StepId, OutputId). |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Operand/SourceElement` | Ref | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/SourceElement/1/0` | What is handed down to the input: a variable of the command's Operation, or the Output (Output_0000, ...) of an earlier step of the same flow, whose result it is. |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Operand/OutputId` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/OutputId/1/0` | The output's identifier: the idShort of the output variable of the command's Operation. |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Operand/OperandType` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/OperandType/1/0` | Parameter or output. |
| `{Skill}/Start/Steps/{SkillStep}/Condition/Operand/StepId` | Property (xs:string) | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/StepId/1/0` | The NodeId of the step whose output is compared. |
| `{Skill}/Stop` | SMC | 0..1 | – | One command of a skill: the action that calls it, its Operation, and what it runs. |
| `{Skill}/Stop/InterfaceReference` | Ref | 0..1 | – | The AID action (arso:InterfaceSMC/InteractionMetadata/actions/{action}) that calls the command; in the short form, the action that starts the skill. |
| `{Skill}/Stop/{SkillOperation}` | Operation | 0..* | – | Operation — the invocable Operation of a command (named like it), or in the short form of a skill (named like the skill). |
| `{Skill}/Stop/Steps` | SMC | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Steps/1/0` | As `{Skill}/Start/Steps`. |
| `{Skill}/Abort` | SMC | 0..1 | – | One command of a skill: the action that calls it, its Operation, and what it runs. |
| `{Skill}/Abort/InterfaceReference` | Ref | 0..1 | – | The AID action (arso:InterfaceSMC/InteractionMetadata/actions/{action}) that calls the command; in the short form, the action that starts the skill. |
| `{Skill}/Abort/{SkillOperation}` | Operation | 0..* | – | Operation — the invocable Operation of a command (named like it), or in the short form of a skill (named like the skill). |
| `{Skill}/Abort/Steps` | SMC | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Steps/1/0` | As `{Skill}/Start/Steps`. |
| `{Skill}/Reset` | SMC | 0..1 | – | One command of a skill: the action that calls it, its Operation, and what it runs. |
| `{Skill}/Reset/InterfaceReference` | Ref | 0..1 | – | The AID action (arso:InterfaceSMC/InteractionMetadata/actions/{action}) that calls the command; in the short form, the action that starts the skill. |
| `{Skill}/Reset/{SkillOperation}` | Operation | 0..* | – | Operation — the invocable Operation of a command (named like it), or in the short form of a skill (named like the skill). |
| `{Skill}/Reset/Steps` | SMC | 0..1 | `https://smartproductionlab.aau.dk/ProductionSequence/Steps/1/0` | As `{Skill}/Start/Steps`. |
| `{Skill}/InterfaceReference` | Ref | 0..1 | – | The AID action (arso:InterfaceSMC/InteractionMetadata/actions/{action}) that calls the command; in the short form, the action that starts the skill. |
| `{Skill}/{SkillOperation}` | Operation | 0..* | – | Operation — the invocable Operation of a command (named like it), or in the short form of a skill (named like the skill). |
| `{Skill}/Conditions` | SMC | 0..1 | `https://smartproductionlab.aau.dk/skill/Conditions` | Of a primitive skill: what has to hold when it starts (Pre), all the while it runs (Invariant) and when it has succeeded (Post: a sensor ends it), as the execution model's term trees (aas-model docs/execution-model.md section 5): Subjects, whose item 0 is the resource whose skill it is (its own AAS), and Pre, Invariant and Post, each holding its terms (relations of a Fluent, the connectives And, Or, Not). |
| `{Skill}/Duration` | SMC | 0..1 | `https://smartproductionlab.aau.dk/execution/Duration/1/0` | Of a primitive skill a time ends (no Postcondition): how long it runs, in seconds; it has succeeded when that has passed. |
| `{Skill}/Timeout` | SMC | 0..1 | `https://smartproductionlab.aau.dk/skill/Timeout` | Of a primitive skill its Postcondition ends: the longest it may run, in seconds, before the program aborts it with the error Timeout. |
| `{Skill}/StateMachine` | Property (xs:string) | 0..1 | – | Present only on asynchronous skills of the short form. |
| `RuleSet` | Property (xs:string) | 0..1 | – | The rule set the resource's program is built by, named by its URI. It says that the program can be read back by the rules and that a described skill can be built online; a tool that does not know the rule set does not change the program. |
| `Errors` | SMC | 1 | – | What the ErrorID in the answer of an Operation can be: one property per error. |
| `Errors/{SkillError}` | Property (xs:integer) | 0..* | – | A named error; its value is the code an ErrorID carries. |
