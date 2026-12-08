"""The process AAS's ProcessStructure: the graph a unit goes through (execution model, section 17; AProSO 0.2).

An IDTA 02011 Hierarchical Structures submodel whose nodes are processes: the EntryNode is the unit's whole process, a
Node a sub-process at any level. A node holds in its statements its sub-processes (``Node``), the Precedes between
them (an AnnotatedRelationshipElement; with an Outcome and its Leaf, or a Condition, it is guarded), the Guards those
name, its Composition (All or Alternatives), a Claim (the node is a claim scope), Repeat, OnlyIf, and for a leaf its
RequiredCapability. Which resource runs a leaf is the Bindings submodel's.

Every element carries the template's semanticId and, as its supplemental semantic id, the concept of PPRL or CSS it
stands for (``css:Process``, ``pprl:directlyPrecedes``, ``pprl:claims``, ...). The projection (modreg) reads the graph
in those terms, and the ontology's SHACL rules check what it makes of it: the ontology says what the concepts are,
this module how an AAS shows them.
"""

from __future__ import annotations

from typing import ClassVar, Dict, List, Optional, TypeAlias

from pydantic import model_validator

from aas_pydantic import (
    AnnotatedRelationshipElement, Key, ModelReference, Property, ReferenceElement, SubmodelElementCollection,
    SubmodelElementList,
)
from aas_pydantic.submodel_templates.hierarchical_structures import (
    ArcheType, EntryNode, HierarchicalStructures, Node,
)

from aas_model.submodel_templates.capability_description import ModuleCapabilityContainer
from aas_model.submodel_templates.execution import ConditionTerm, Subjects

Subjects_t: TypeAlias = Subjects
ArcheType_t: TypeAlias = ArcheType

BASE = "https://smartproductionlab.aau.dk/ProcessStructure"
PPRL = "https://w3id.org/2025/pprl#"
CSS = "http://www.w3id.org/hsu-aut/css#"
HIERARCHICAL_STRUCTURES = "https://admin-shell.io/idta/HierarchicalStructures/1/1/Submodel"
PROCESS_STRUCTURE_SUBMODEL_ID = "{aas_id}/submodels/ProcessStructure"
ALTERNATIVES = "Alternatives"


def node_ref(*path: str, submodel_id: str = PROCESS_STRUCTURE_SUBMODEL_ID) -> ModelReference:
    """A reference to the node at ``path`` below the EntryNode (none: the EntryNode itself)."""
    return ModelReference(key=(Key(type_="Submodel", value=submodel_id), Key(type_="Entity", value="EntryNode"),
                               *(Key(type_="Entity", value=name) for name in path)))


def guard_ref(*path: str, guard: str, submodel_id: str = PROCESS_STRUCTURE_SUBMODEL_ID) -> ModelReference:
    """A reference to the Guard ``guard`` of the node at ``path``."""
    return ModelReference(key=(*node_ref(*path, submodel_id=submodel_id).key,
                               Key(type_="SubmodelElementCollection", value=guard)))


# ── Precedes and its guard ────────────────────────────────────────────────────

class GuardOutcome(ReferenceElement):
    id_short: str = "Outcome"
    semantic_id: str = f"{BASE}/Precedes/Outcome/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}whenOutcome"]
    description: str = "The guard: the meaning of an Outcome of the Leaf's capability (an ExternalReference)."


class GuardLeaf(ReferenceElement):
    id_short: str = "Leaf"
    semantic_id: str = f"{BASE}/Precedes/Leaf/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}outcomeOf"]
    description: str = "The leaf whose capability has the Outcome: the edge's first node or a node inside it."


class GuardCondition(ReferenceElement):
    id_short: str = "Condition"
    semantic_id: str = f"{BASE}/Precedes/Condition/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}whenCondition"]
    description: str = "The guard: a Guard of the node that holds the edge."


class Precedes(AnnotatedRelationshipElement):
    """first ends before second starts; both children of the node that holds it. With Outcome and Leaf, or with
    Condition, it is guarded: second runs only if the guard held when first ended."""
    id_short: str = "Precedes"
    semantic_id: str = f"{BASE}/Precedes/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}directlyPrecedes"]
    description: str = "First ends before second starts; guarded, second runs only if the guard held then."
    Outcome: Optional[GuardOutcome] = None
    Leaf: Optional[GuardLeaf] = None
    Condition: Optional[GuardCondition] = None

    @model_validator(mode="after")
    def _one_guard(self):
        if self.Outcome is not None and self.Condition is not None:
            raise ValueError(f"Precedes {self.id_short}: an Outcome or a Condition, not both")
        if (self.Outcome is None) != (self.Leaf is None):
            raise ValueError(f"Precedes {self.id_short}: an Outcome names its Leaf, and a Leaf only comes with one")
        return self


def outcome(meaning: str) -> GuardOutcome:
    from aas_pydantic import ExternalReference
    return GuardOutcome(value=ExternalReference(key=(Key(type_="GlobalReference", value=meaning),)))


def precedes(parent: tuple, first: str, second: str, when: Optional[str] = None, leaf: Optional[tuple] = None,
             condition: Optional[str] = None) -> Precedes:
    """first → second among the children of the node at ``parent``; ``when`` the meaning of an Outcome of the leaf at
    ``leaf`` (a path), or ``condition`` the name of a Guard of the parent."""
    return Precedes(first=node_ref(*parent, first), second=node_ref(*parent, second),
                    Outcome=outcome(when) if when else None,
                    Leaf=GuardLeaf(value=node_ref(*leaf)) if when else None,
                    Condition=GuardCondition(value=guard_ref(*parent, guard=condition)) if condition else None)


class Guard(SubmodelElementCollection):
    """A condition a guarded Precedes names, in the grammar of the execution model (section 5): its Subjects (the unit
    and the leaves' bound resources) and its terms; true iff it holds on the store once the edge's first node ended."""
    id_short: str = "Guard"
    semantic_id: str = f"{BASE}/Guard/1/0"
    description: str = "A condition a guarded Precedes names, evaluated once its first node has ended."
    Subjects: Optional[Subjects_t] = None
    term: Dict[str, ConditionTerm] = {}


# ── Node attributes ───────────────────────────────────────────────────────────

class Composition(Property):
    id_short: str = "Composition"
    semantic_id: str = f"{BASE}/Composition/1/0"
    description: str = "All (every child runs) or Alternatives (exactly one child runs, chosen by the executor's decider)."
    value_type: str = "xs:string"
    FORM_CHOICES: ClassVar[tuple] = ("All", ALTERNATIVES)


class ClaimResource(ReferenceElement):
    id_short: str = "Resource"
    semantic_id: str = f"{BASE}/Claim/Resource/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}claims"]
    description: str = "The resource the scope claims (its AAS)."


class ClaimCandidates(SubmodelElementList):
    id_short: str = "Candidates"
    semantic_id: str = f"{BASE}/Claim/Candidates/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}claimCandidate"]
    description: str = "The resources the scope may claim (their AASs): the one holding the unit, else the first free."
    type_value_list_element: str = "ReferenceElement"
    item_type: ClassVar = ReferenceElement
    value: List[ReferenceElement] = []


class Claim(SubmodelElementCollection):
    """The node is a claim scope: its children run while the unit holds the resource; the executor occupies it on
    entry and releases it on exit and on failure, unless the resource holds the product (D43, D45)."""
    id_short: str = "Claim"
    semantic_id: str = f"{BASE}/Claim/1/0"
    description: str = "The node is a claim scope: its children run while the unit holds Resource or one of Candidates."
    Resource: Optional[ClaimResource_t] = None
    Candidates: Optional[ClaimCandidates_t] = None

    @model_validator(mode="after")
    def _resource_or_candidates(self):
        if (self.Resource is None) == (self.Candidates is None):
            raise ValueError("a Claim names its Resource or its Candidates, one of them")
        return self


class Until(SubmodelElementCollection):
    id_short: str = "Until"
    semantic_id: str = f"{BASE}/Repeat/Until/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}until"]
    description: str = "The body runs again until this holds on the store (with Count: at most Count times)."
    Subjects: Optional[Subjects_t] = None
    term: Dict[str, ConditionTerm] = {}


class RepeatCount(Property):
    id_short: str = "Count"
    semantic_id: str = f"{BASE}/Repeat/Count/1/0"
    description: str = "How many times the body runs (with Until: at most)."
    value_type: str = "xs:unsignedInt"


class RepeatCountFrom(ReferenceElement):
    id_short: str = "CountFrom"
    semantic_id: str = f"{BASE}/Repeat/CountFrom/1/0"
    description: str = "The product parameter that says how many times the body runs."


class Repeat(SubmodelElementCollection):
    id_short: str = "Repeat"
    semantic_id: str = f"{BASE}/Repeat/1/0"
    description: str = "The node runs several times: Count or CountFrom, and/or Until."
    Count: Optional[RepeatCount] = None
    CountFrom: Optional[RepeatCountFrom] = None
    Until: Optional[Until_t] = None


class OnlyIfParameter(ReferenceElement):
    id_short: str = "Parameter"
    semantic_id: str = f"{BASE}/OnlyIf/Parameter/1/0"
    description: str = "The product parameter."


class OnlyIfEquals(Property):
    id_short: str = "Equals"
    semantic_id: str = f"{BASE}/OnlyIf/Equals/1/0"
    description: str = "The value it must have for the node to run."
    value_type: str = "xs:string"


class OnlyIf(SubmodelElementCollection):
    id_short: str = "OnlyIf"
    semantic_id: str = f"{BASE}/OnlyIf/1/0"
    description: str = "The node runs only if a product parameter has a value."
    Parameter: OnlyIfParameter
    Equals: OnlyIfEquals


class ProcessType(Property):
    id_short: str = "ProcessType"
    semantic_id: str = f"{BASE}/ProcessType/1/0"
    description: str = "The process class (an IRI)."
    value_type: str = "xs:anyURI"


class Refines(ReferenceElement):
    id_short: str = "Refines"
    semantic_id: str = f"{BASE}/Refines/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}refines"]
    description: str = "The process of the product's Bill of Process this node realises on the line."


class NodeRequiredCapability(ModuleCapabilityContainer):
    """The capability a leaf requires: an IDTA 02020 CapabilityContainer with the role Required."""
    id_short: str = "RequiredCapability"


# A field may share its class's name.
Precedes_t: TypeAlias = Precedes
Guard_t: TypeAlias = Guard
Composition_t: TypeAlias = Composition
Claim_t: TypeAlias = Claim
ProcessType_t: TypeAlias = ProcessType
Refines_t: TypeAlias = Refines
OnlyIf_t: TypeAlias = OnlyIf
Repeat_t: TypeAlias = Repeat
Until_t: TypeAlias = Until
ClaimResource_t: TypeAlias = ClaimResource
ClaimCandidates_t: TypeAlias = ClaimCandidates


# ── Nodes ─────────────────────────────────────────────────────────────────────

class ProcessNode(Node):
    """A process at any level: a composite (it has sub-nodes) or a leaf (it requires one capability)."""
    id_short: str = "Node"
    entity_type: str = "CoManagedEntity"
    supplemental_semantic_ids: List[str] = [f"{CSS}Process"]
    description: str = "A process: a composite with its sub-processes, or a leaf that requires one capability."
    Node: Dict[str, "ProcessNode"] = {}
    Precedes: Dict[str, Precedes_t] = {}
    Guard: Dict[str, Guard_t] = {}
    Composition: Optional[Composition_t] = None
    Claim: Optional[Claim_t] = None
    ProcessType: Optional[ProcessType_t] = None
    Refines: Optional[Refines_t] = None
    RequiredCapability: Optional[NodeRequiredCapability] = None
    OnlyIf: Optional[OnlyIf_t] = None
    Repeat: Optional[Repeat_t] = None

    @model_validator(mode="after")
    def _composite_or_leaf(self):
        if self.Node and self.RequiredCapability is not None:
            raise ValueError(f"node {self.id_short}: a composite requires no capability (graph.leaf)")
        if self.Claim is not None and self.RequiredCapability is not None:
            raise ValueError(f"node {self.id_short}: a claim scope requires no capability")
        return self


class ProcessEntryNode(EntryNode):
    """The unit's whole process: the Process AAS's own asset."""
    supplemental_semantic_ids: List[str] = [f"{CSS}Process"]
    Node: Dict[str, ProcessNode] = {}
    Precedes: Dict[str, Precedes_t] = {}
    Guard: Dict[str, Guard_t] = {}
    Composition: Optional[Composition_t] = None
    ProcessType: Optional[ProcessType_t] = None
    Refines: Optional[Refines_t] = None


class ProcessStructure(HierarchicalStructures):
    """The process map of one product on one line, with the flow in the same tree."""
    id_short: str = "ProcessStructure"
    semantic_id: str = f"{BASE}/1/0/Submodel"
    supplemental_semantic_ids: List[str] = [HIERARCHICAL_STRUCTURES]
    description: str = "The graph a unit goes through: its processes, their order and guards, and the claim scopes."
    VERSION: ClassVar[str] = "1"
    REVISION: ClassVar[str] = "0"
    EntryNode: ProcessEntryNode
    ArcheType: ArcheType_t = ArcheType(value="Full")


ProcessNode.model_rebuild()
ProcessEntryNode.model_rebuild()
ProcessStructure.model_rebuild()
