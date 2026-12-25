"""
Knowledge — the SMC of an asset's Variables that declares its state as the knowledge graph keeps it.

A custom (non-IDTA) collection beside the time series of ``Variables`` (``variables.py``), and kept like one: a
time series (``TimeSeriesCollection``) states the fields of its records and the InfluxDB they are written to, the
Knowledge states the statements kept about the asset (each a state variable: a predicate of the lab vocabulary about a
subject) and the state store they are written to. A mapping sinks into a variable as it sinks into a series segment.

The state variables a capability's conditions and effects name are declared once, in the Knowledge of their
subject's AAS: what the asset reports (a station's occupation, a shuttle's position), and what only effects change (a
unit's content, who holds it). A product type has a Variables submodel for its Knowledge alone.

A variable is one of three kinds (plan, D36):

- **asserted**: only effects change it; the behaviour tree writes it when it applies the effects of an action it ran.
  Asserted state is about the unit (its content, who holds it); a tree writes asserted state about a shared resource
  only while it holds that resource's occupation;
- **observed**, a *linked projection*: a mapping of the AAS's AIMC sinks into it, as a mapping sinks into a time
  series segment. The state store is one more sink: the mapping's Lua returns the variable's value under the sink's
  SinkId, beside what it returns for its other sinks (a station's process queue into the series row, and the unit at
  its head into OccupiedBy), and its Sources are the elements the value is linked to (a data point, or static
  elements: a Coordinate and the coordinates up its ``RelativeTo`` chain, composed into the line's frame). Each run
  sets every variable the mapping sinks into; one it returns no value for has none. An effect on an observed
  variable is not written: the tree waits until the store shows it;
- **derived**: its meaning says so (``lab:derived`` in the vocabulary), and its ``Derivation`` how (a carrier's
  ``lab:Location`` is the place whose projected pose is within tolerance of its own). It is never stored: queries
  compute it; an effect on it is what the tree waits for, as for an observed one.

Which kind a variable is, is stated where it is decided: no mapping sinks into an asserted one, exactly one into an
observed one, and its meaning marks a derived one. A resource's variable names its ``Subject`` explicitly: its own AAS,
or an element of it (a coordinate: a place); a product type declares the state of its units, and its variables name
none. Whether a state variable has one value or a set, and what kind of value, is its meaning's (the lab vocabulary's
lab:cardinality and lab:valueType; AAU-AASPIRE/ontologies, Vocabulary/capabilities.ttl), written onto the variable so that no consumer
reads the vocabulary at run time.

A subject's IRI in the state store: an AAS is its id; an element is ``<submodel id>#<idShortPath>`` (list items by
``[index]``); a unit is the ``urn:uuid:`` IRI its tree minted.

Structure::

    Variables
    └── Knowledge
        ├── <variable>           StateVariable: what it means (supplemental semantic id, the lab vocabulary)
        │   ├── Subject          who it is about: the resource's own AAS, or an element of it (a coordinate: a place);
        │   │                    none on a product type, whose variables are about each unit
        │   ├── ValueType        the meaning's lab:valueType (number, boolean, string, reference), from the vocabulary
        │   ├── Cardinality      the meaning's lab:cardinality (single, set), from the vocabulary
        │   ├── Initial          the value a new subject starts with (for a unit, written when its tree admits it, D35)
        │   └── Derivation       a derived variable only: its Subjects (item 0 the variable's own) and Holds, condition
        │                        terms; a boolean one is true exactly when they hold, one whose value is a reference is
        │                        item 1 exactly when they do
        ├── Processes            optional: Process SMCs, each Subjects, Condition, Effects (continuous, with a Rate)
        ├── Events               optional: Event SMCs, the same (instantaneous, once, when the condition becomes true)
        └── Target               SparqlTarget: the state store the values are written to

Processes and events are what the world does without an action (PDDL+); a product type's Knowledge holds those of its
units (item 0 of their Subjects is the unit), a resource's those of the resource. Derivations and dynamics are read by
the planners (PDDL ``:derived``, processes and events) and compiled to SPARQL by the behaviour tree; they are never
written to the store (docs/execution-model.md, sections 7.1 and 7.2).

Two writers, never of the same variable: the DMP's mappings write observed variables, the behaviour tree applies
effects to asserted ones, in the Target.
"""

from __future__ import annotations

from typing import Dict, Optional, TypeAlias

from aas_pydantic import Key, ModelReference, Property, ReferenceElement, SubmodelElementCollection
from aas_pydantic.aas_model import AasIdString
from pydantic import model_validator

from aas_model.constants import (
    STATE_DERIVATION, STATE_DERIVATION_HOLDS, STATE_DYNAMICS_CONDITION, STATE_DYNAMICS_EFFECTS, STATE_EVENT,
    STATE_EVENTS, STATE_PROCESS, STATE_PROCESSES, STATE_SPARQL_TARGET, STATE_SPARQL_TARGET_ENDPOINT, STATE_SPARQL_TARGET_GRAPH,
    STATE_STORE_GRAPH, STATE_STORE_ORIGIN, STATE_VARIABLE, STATE_VARIABLE_CARDINALITY, STATE_VARIABLE_INITIAL,
    STATE_VARIABLE_SUBJECT, STATE_VARIABLE_VALUE_TYPE, VARIABLES_KNOWLEDGE,
)
from aas_model.state_vocabulary import STATE_PROPERTIES
from aas_model.submodel_templates.execution import ConditionTerm, EffectTerm, Subjects, generate_display_names

Subjects_t: TypeAlias = Subjects  # a field may share the class's id_short


# ── Derivation: what a derived variable's value follows from ─────────────────

class DerivationHolds(SubmodelElementCollection):
    id_short: str = "Holds"
    semantic_id: str = STATE_DERIVATION_HOLDS
    description: str = "Condition terms (an implicit And): the variable has the value exactly when they hold."
    term: Dict[str, ConditionTerm] = {}

DerivationHolds_t: TypeAlias = DerivationHolds  # a field may share the class's id_short


class Derivation(SubmodelElementCollection):
    """How a derived variable (its meaning is ``lab:derived``) is computed from other state. A boolean one is true
    exactly when ``Holds`` does. One whose value is a reference is, exactly when ``Holds`` does, item 1 of its
    ``Subjects``: a run-time subject, which stands for what the value may be (a carrier's ``lab:Location``: a kind of
    place; draft 27). ``Subjects`` are as a capability's; item 0 is the variable's own subject, and the terms in
    ``Holds`` reference them (or a quantifier's Variable) by index. Never stored: a consumer expands it (PDDL
    ``:derived`` or inline), the behaviour tree's compiler writes it as SPARQL."""
    id_short: str = "Derivation"
    semantic_id: str = STATE_DERIVATION
    description: str = "How the derived variable is computed: it is true, or its value is item 1 of the Subjects, exactly when Holds does."
    Subjects: Subjects_t = Subjects()
    Holds: DerivationHolds_t = DerivationHolds()

    @model_validator(mode="after")
    def generate_term_display_names(self):
        generate_display_names(self.Subjects, {("Holds",): self.Holds.term})
        return self

Derivation_t: TypeAlias = Derivation  # a field may share the class's id_short


class StateVariableInitial(Property):
    id_short: str = "Initial"
    semantic_id: str = STATE_VARIABLE_INITIAL
    description: str = "The value a new subject starts with; without it the variable starts unknown."

StateVariableInitial_t: TypeAlias = StateVariableInitial  # a field may share the class's id_short


class StateVariableSubject(ReferenceElement):
    id_short: str = "Subject"
    semantic_id: str = STATE_VARIABLE_SUBJECT
    description: str = ("Who the variable is about: the resource's own AAS, or an element of it (a place). A product "
                        "type's variables are about each of its units and have none.")

StateVariableSubject_t: TypeAlias = StateVariableSubject  # a field may share the class's id_short


class StateVariableValueType(Property):
    """The meaning's value type in the vocabulary (lab:valueType): number, boolean, string or reference."""
    id_short: str = "ValueType"
    semantic_id: str = STATE_VARIABLE_VALUE_TYPE
    value_type: str = "xs:string"

StateVariableValueType_t: TypeAlias = StateVariableValueType  # a field may share the class's id_short


class StateVariableCardinality(Property):
    """The meaning's cardinality in the vocabulary (lab:cardinality): single or set."""
    id_short: str = "Cardinality"
    semantic_id: str = STATE_VARIABLE_CARDINALITY
    value_type: str = "xs:string"

StateVariableCardinality_t: TypeAlias = StateVariableCardinality  # a field may share the class's id_short


class StateVariable(SubmodelElementCollection):
    """One state variable of the subject. What it means rides as a supplemental semantic id; its value type and
    cardinality are the meaning's in the vocabulary, written here from it (``state_vocabulary``)."""
    semantic_id: str = STATE_VARIABLE
    Subject: Optional[StateVariableSubject_t] = None
    ValueType: Optional[StateVariableValueType_t] = None
    Cardinality: Optional[StateVariableCardinality_t] = None
    Initial: Optional[StateVariableInitial_t] = None
    Derivation: Optional[Derivation_t] = None

    @model_validator(mode="after")
    def _typed_as_its_meaning(self):
        meaning = self.supplemental_semantic_ids[0] if self.supplemental_semantic_ids else None
        if meaning in STATE_PROPERTIES:
            value_type, cardinality = STATE_PROPERTIES[meaning]
            if self.ValueType is None:
                self.ValueType = StateVariableValueType(value=value_type)
            if self.Cardinality is None:
                self.Cardinality = StateVariableCardinality(value=cardinality)
        return self

    @classmethod
    def own(cls, meaning: str, **kwargs) -> "StateVariable":
        """A variable about the resource whose AAS declares it."""
        return cls(supplemental_semantic_ids=[meaning], Subject=StateVariableSubject(
            value=ModelReference(key=(Key(type_="AssetAdministrationShell", value="{aas_id}"),))), **kwargs)

    @classmethod
    def about(cls, meaning: str, element: ModelReference, **kwargs) -> "StateVariable":
        """A variable about an element of the resource's AAS (a place: a coordinate)."""
        return cls(supplemental_semantic_ids=[meaning], Subject=StateVariableSubject(value=element), **kwargs)


# ── Dynamics: what the world does without an action ──────────────────────────

class DynamicsCondition(SubmodelElementCollection):
    id_short: str = "Condition"
    semantic_id: str = STATE_DYNAMICS_CONDITION
    description: str = "Condition terms (an implicit And): the process runs while they hold; the event fires when they become true."
    term: Dict[str, ConditionTerm] = {}

DynamicsCondition_t: TypeAlias = DynamicsCondition  # a field may share the class's id_short


class DynamicsEffects(SubmodelElementCollection):
    id_short: str = "Effects"
    semantic_id: str = STATE_DYNAMICS_EFFECTS
    description: str = "Effect terms: a process's are continuous (increase or decrease with a Rate), an event's instantaneous."
    term: Dict[str, EffectTerm] = {}

DynamicsEffects_t: TypeAlias = DynamicsEffects  # a field may share the class's id_short


class Process(SubmodelElementCollection):
    """A continuous change that happens without an action (PDDL+ process): while ``Condition`` holds, each effect
    increases or decreases its variable at its Rate, per second. ``Subjects`` are as a capability's; item 0 is the
    Knowledge's own subject (the resource, or the unit in a product type's Knowledge), the rest run-time subjects."""
    semantic_id: str = STATE_PROCESS
    Subjects: Subjects_t = Subjects()
    Condition: DynamicsCondition_t = DynamicsCondition()
    Effects: DynamicsEffects_t = DynamicsEffects()

    @model_validator(mode="after")
    def generate_term_display_names(self):
        generate_display_names(self.Subjects, {("Condition",): self.Condition.term, ("Effects",): self.Effects.term})
        return self


class Event(SubmodelElementCollection):
    """An instantaneous change that happens without an action (PDDL+ event): once, when ``Condition`` becomes true,
    ``Effects`` are applied together (assign, increase, decrease, clear, add, remove; no Rate)."""
    semantic_id: str = STATE_EVENT
    Subjects: Subjects_t = Subjects()
    Condition: DynamicsCondition_t = DynamicsCondition()
    Effects: DynamicsEffects_t = DynamicsEffects()

    @model_validator(mode="after")
    def generate_term_display_names(self):
        generate_display_names(self.Subjects, {("Condition",): self.Condition.term, ("Effects",): self.Effects.term})
        return self


class Processes(SubmodelElementCollection):
    id_short: str = "Processes"
    semantic_id: str = STATE_PROCESSES
    description: str = "What changes continuously, without an action."
    process: Dict[str, Process] = {}

Processes_t: TypeAlias = Processes  # a field may share the class's id_short


class Events(SubmodelElementCollection):
    id_short: str = "Events"
    semantic_id: str = STATE_EVENTS
    description: str = "What changes instantaneously, without an action."
    event: Dict[str, Event] = {}

Events_t: TypeAlias = Events  # a field may share the class's id_short


class SparqlEndpoint(Property):
    id_short: str = "Endpoint"
    semantic_id: str = STATE_SPARQL_TARGET_ENDPOINT
    value: str = STATE_STORE_ORIGIN

SparqlEndpoint_t: TypeAlias = SparqlEndpoint  # a field may share the class's id_short


class SparqlGraph(Property):
    id_short: str = "Graph"
    semantic_id: str = STATE_SPARQL_TARGET_GRAPH
    value: str = STATE_STORE_GRAPH

SparqlGraph_t: TypeAlias = SparqlGraph  # a field may share the class's id_short


class SparqlTarget(SubmodelElementCollection):
    """The state store the values go to: a SPARQL 1.1 endpoint and the named graph of the current state."""
    id_short: str = "Target"
    semantic_id: str = STATE_SPARQL_TARGET
    Endpoint: SparqlEndpoint_t = SparqlEndpoint()
    Graph: SparqlGraph_t = SparqlGraph()

SparqlTarget_t: TypeAlias = SparqlTarget  # a field may share the class's id_short


class Knowledge(SubmodelElementCollection):
    """The state variables of this asset (or, on a product type, of each of its units) and the store they are kept in."""
    id_short: AasIdString = "Knowledge"
    semantic_id: str = VARIABLES_KNOWLEDGE
    description: str = "The state kept about this asset in the knowledge graph: its variables, and the store they are kept in."

    variable: Dict[str, StateVariable] = {}
    Processes: Optional[Processes_t] = None
    Events: Optional[Events_t] = None
    Target: SparqlTarget_t = SparqlTarget()


for _model in (DerivationHolds, Derivation, StateVariable, DynamicsCondition, DynamicsEffects, Process, Event, Processes,
               Events, SparqlTarget):
    _model.model_rebuild()
Knowledge_t: TypeAlias = Knowledge  # a field may share the class's id_short

Knowledge.model_rebuild()
