"""The process AAS's ProcessStructure: the graph a unit goes through (execution model, section 17; AProSO 0.2).

An IDTA 02011 Hierarchical Structures submodel whose nodes are processes: the EntryNode is the unit's whole process, a
Node a sub-process at any level. A node holds in its statements its sub-processes (``Node``), the Precedes between
them (an AnnotatedRelationshipElement; with an Outcome and its Leaf, or a Condition, it is guarded), the Guards those
name, its Composition (All or Alternatives), Repeat, OnlyIf, and for a leaf its RequiredCapability and its Binding: the
role that runs it, what its subjects are bound to and what its inputs are handed (section 17.5, plan D53). The EntryNode
holds the Roles: one per resource the process needs, by the type its instances are derived from; which instance fills a
role is decided per unit, outside the Process AAS. Occupying and releasing a resource are leaves like any other (17.4).

Every element carries the template's semanticId and, as its supplemental semantic id, the concept of PPRL or CSS it
stands for (``css:Process``, ``pprl:directlyPrecedes``, ``pprl:until``, ...). The projection (modreg) reads the graph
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


def role_ref(role: str, submodel_id: str = PROCESS_STRUCTURE_SUBMODEL_ID) -> ModelReference:
    """A reference to the role ``role`` of the EntryNode's Roles."""
    return ModelReference(key=(*node_ref(submodel_id=submodel_id).key, Key(type_="SubmodelElementCollection", value="Roles"),
                               Key(type_="SubmodelElementCollection", value=role)))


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


# ── Roles and a leaf's binding (17.5, D53) ─────────────────────────────────────

class RoleType(ReferenceElement):
    id_short: str = "Type"
    semantic_id: str = f"{BASE}/Role/Type/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}roleType"]
    description: str = "The type AAS the role's instances are derived from (derivedFrom); its candidates are the line's instances of it."


class RoleInstance(ReferenceElement):
    semantic_id: str = f"{BASE}/Role/Instance/1/0"
    description: str = "An AAS (a model reference to it)."


class RoleOnly(SubmodelElementList):
    id_short: str = "Only"
    semantic_id: str = f"{BASE}/Role/Only/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}restrictedTo"]
    description: str = "The instances the role is restricted to (e.g. those qualified for the product); without it, every instance of its Type."
    type_value_list_element: str = "ReferenceElement"
    order_relevant: bool = True
    value: List[RoleInstance] = []


class RoleReference(ReferenceElement):
    semantic_id: str = f"{BASE}/Role/Reference/1/0"
    description: str = "A role of the EntryNode's Roles."


class RoleDistinctFrom(SubmodelElementList):
    id_short: str = "DistinctFrom"
    semantic_id: str = f"{BASE}/Role/DistinctFrom/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}distinctFrom"]
    description: str = "Roles that must be filled by other instances than this one."
    type_value_list_element: str = "ReferenceElement"
    order_relevant: bool = False
    value: List[RoleReference] = []


class Role(SubmodelElementCollection):
    """A resource the process needs, as a type: every leaf that references it runs on the one instance that fills it for a
    unit."""
    id_short: str = "Role"
    semantic_id: str = f"{BASE}/Role/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}ResourceRole"]
    description: str = "A resource the process needs: its type; filled per unit by one instance, which every leaf referencing it runs on."
    Type: Optional[RoleType] = None
    Only: Optional[RoleOnly] = None
    DistinctFrom: Optional[RoleDistinctFrom] = None

    @model_validator(mode="after")
    def _type_or_only(self):
        if self.Type is None and (self.Only is None or not self.Only.value):
            raise ValueError(f"role {self.id_short}: a Type or the instances it is restricted to")
        return self


Role_t: TypeAlias = Role


class Roles(SubmodelElementCollection):
    id_short: str = "Roles"
    semantic_id: str = f"{BASE}/Roles/1/0"
    description: str = "The resources the process needs, one Role each."
    Role: Dict[str, Role_t] = {}


class BindingResource(ReferenceElement):
    id_short: str = "Resource"
    semantic_id: str = f"{BASE}/Binding/Resource/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}executedByRole"]
    description: str = "The role whose instance runs the leaf."


class SubjectRole(ReferenceElement):
    id_short: str = "Role"
    semantic_id: str = f"{BASE}/Binding/Subject/Role/1/0"
    description: str = "The role whose instance the subject is, or holds the element the subject is."


class SubjectPath(Property):
    id_short: str = "Path"
    semantic_id: str = f"{BASE}/Binding/Subject/Path/1/0"
    description: str = "The subject's element in the role's AAS: <submodel idShort>#<idShort path>; absent, the AAS itself."
    value_type: str = "xs:string"


class BoundSubject(SubmodelElementCollection):
    semantic_id: str = f"{BASE}/Binding/Subject/1/0"
    description: str = "What one run-time subject of the capability is bound to (idShort Subject_<nn>, nn its index in the capability's Subjects)."
    Role: SubjectRole
    Path: Optional[SubjectPath] = None


class BoundSubjects(SubmodelElementCollection):
    id_short: str = "Subjects"
    semantic_id: str = f"{BASE}/Binding/Subjects/1/0"
    description: str = "What the capability's run-time subjects are bound to; a fixed subject, a requirement and the unit are not listed."
    Subject: Dict[str, BoundSubject] = {}


class InputName(Property):
    id_short: str = "Name"
    semantic_id: str = f"{BASE}/Binding/Input/Name/1/0"
    description: str = "The name of the Call's input."
    value_type: str = "xs:string"


class InputVariable(Property):
    id_short: str = "Variable"
    semantic_id: str = f"{BASE}/Binding/Input/Variable/1/0"
    description: str = "The input itself in the resource's AAS: <submodel idShort>#<idShort path> of the Operation's variable."
    value_type: str = "xs:string"


class InputValue(Property):
    id_short: str = "Value"
    semantic_id: str = f"{BASE}/Binding/Input/Value/1/0"
    description: str = "The constant the input takes (what the planner resolved), when no SourceElement is given."
    value_type: str = "xs:string"


class InputSource(ReferenceElement):
    id_short: str = "SourceElement"
    semantic_id: str = f"{BASE}/Binding/Input/SourceElement/1/0"
    description: str = "The product's element whose value the input takes."


class BoundInput(SubmodelElementCollection):
    semantic_id: str = f"{BASE}/Binding/Input/1/0"
    description: str = "What one input of the leaf's Call is handed."
    Name: InputName
    Variable: InputVariable
    Value: Optional[InputValue] = None
    SourceElement: Optional[InputSource] = None


class BoundInputs(SubmodelElementCollection):
    id_short: str = "Inputs"
    semantic_id: str = f"{BASE}/Binding/Inputs/1/0"
    description: str = "What the inputs of the leaf's Call are handed."
    Input: Dict[str, BoundInput] = {}


class NodeBinding(SubmodelElementCollection):
    """Who runs a leaf and with what: its role, its subjects, its inputs (17.5)."""
    id_short: str = "Binding"
    semantic_id: str = f"{BASE}/Binding/1/0"
    description: str = "Who runs the leaf (a role) and with what (its subjects, its inputs)."
    Resource: BindingResource
    Subjects: Optional[BoundSubjects] = None
    Inputs: Optional[BoundInputs] = None


def binding(role: str, subjects: Optional[dict] = None, inputs: Optional[list] = None,
            submodel_id: str = PROCESS_STRUCTURE_SUBMODEL_ID) -> NodeBinding:
    """A leaf's binding: run by ``role``; ``subjects`` index -> (role, path or None); ``inputs`` [(name, variable path,
    value or a ModelReference to a product element)]."""
    return NodeBinding(
        Resource=BindingResource(value=role_ref(role, submodel_id)),
        Subjects=BoundSubjects(Subject={f"Subject_{i:02d}": BoundSubject(
            Role=SubjectRole(value=role_ref(r, submodel_id)), Path=SubjectPath(value=p) if p else None)
            for i, (r, p) in sorted(subjects.items())}) if subjects else None,
        Inputs=BoundInputs(Input={f"Input_{n:02d}": BoundInput(
            Name=InputName(value=name), Variable=InputVariable(value=variable),
            Value=InputValue(value=value) if isinstance(value, str) else None,
            SourceElement=InputSource(value=value) if isinstance(value, ModelReference) else None)
            for n, (name, variable, value) in enumerate(inputs)}) if inputs else None)


def role(type_aas: Optional[str] = None, only: tuple = (), distinct_from: tuple = (),
         submodel_id: str = PROCESS_STRUCTURE_SUBMODEL_ID) -> Role:
    """A role of ``type_aas`` (an AAS id), restricted to ``only`` (AAS ids), other than the roles ``distinct_from``."""
    shell = lambda i: ModelReference(key=(Key(type_="AssetAdministrationShell", value=i),))
    return Role(Type=RoleType(value=shell(type_aas)) if type_aas else None,
                Only=RoleOnly(value=[RoleInstance(value=shell(i)) for i in only]) if only else None,
                DistinctFrom=RoleDistinctFrom(value=[RoleReference(value=role_ref(r, submodel_id)) for r in distinct_from])
                if distinct_from else None)


# A field may share its class's name.
Precedes_t: TypeAlias = Precedes
Guard_t: TypeAlias = Guard
Composition_t: TypeAlias = Composition
ProcessType_t: TypeAlias = ProcessType
Refines_t: TypeAlias = Refines
OnlyIf_t: TypeAlias = OnlyIf
Repeat_t: TypeAlias = Repeat
Until_t: TypeAlias = Until
Roles_t: TypeAlias = Roles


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
    ProcessType: Optional[ProcessType_t] = None
    Refines: Optional[Refines_t] = None
    RequiredCapability: Optional[NodeRequiredCapability] = None
    Binding: Optional[NodeBinding] = None
    OnlyIf: Optional[OnlyIf_t] = None
    Repeat: Optional[Repeat_t] = None

    @model_validator(mode="after")
    def _composite_or_leaf(self):
        if self.Node and (self.RequiredCapability is not None or self.Binding is not None):
            raise ValueError(f"node {self.id_short}: a composite requires no capability and has no binding (graph.leaf)")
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
    Roles: Optional[Roles_t] = None


class ProcessStructure(HierarchicalStructures):
    """The process map of one product on one line, with the flow in the same tree."""
    id_short: str = "ProcessStructure"
    semantic_id: str = f"{BASE}/1/0/Submodel"
    supplemental_semantic_ids: List[str] = [HIERARCHICAL_STRUCTURES]
    description: str = "The graph a unit goes through: its processes, their order and their guards."
    VERSION: ClassVar[str] = "1"
    REVISION: ClassVar[str] = "0"
    EntryNode: ProcessEntryNode
    ArcheType: ArcheType_t = ArcheType(value="Full")


ProcessNode.model_rebuild()
ProcessEntryNode.model_rebuild()
ProcessStructure.model_rebuild()
