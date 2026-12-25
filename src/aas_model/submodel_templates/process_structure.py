"""The process AAS's ProcessStructures: the graphs a unit may go through (execution model, section 17; plan D54, D77).

One submodel, ``ProcessStructures``, holds the possible structures, each a collection under its own name: the ways the
product can be made on the line, one per route (D77 (5)). Where there is one, it is ``Main``. Which one a unit takes is not
said here. References into a structure go by its name (``ProcessStructures/Main/Processes/Filling``).

A structure (ProcessStructure 3.0) is flat (D54): ``Roles``, one per resource the process needs, by the type its instances are derived
from (D53); ``Processes``, one collection per process, each a leaf that requires one capability (its RequiredCapability),
with its Binding (the role that runs it, what its subjects are bound to, what its inputs are handed) and, where it realises
a step of the product's Bill of Process, ``Refines``; ``Precedes``, the edges: first ends before second starts, a
RelationshipElement; an AnnotatedRelationshipElement where guarded by an Outcome of first's capability or a Condition naming
one of ``Guards``, or where it orders the two by other ends of theirs (``Relation``: StartToStart, EndToEnd; D82).
Processes with no Precedes path between them run in parallel. What groups the
processes (by product step, by resource) a view draws; nothing is nested. A process that several edges lead to may say
whether one true edge is enough or every one is needed (``Join``, 17.2). Occupying and releasing a resource are processes
like any other (17.4).

Every element carries the template's semanticId and, as its supplemental semantic id, the concept of PPRL or CSS it
stands for (``css:Process``, ``pprl:directlyPrecedes``, ...). The projection (modreg) reads the graph in those terms, and
the ontology's SHACL rules check what it makes of it: the ontology says what the concepts are, this module how an AAS
shows them.
"""

from __future__ import annotations

from typing import ClassVar, Dict, List, Optional, TypeAlias

from pydantic import model_validator

from aas_pydantic import (
    AnnotatedRelationshipElement, Key, ModelReference, Property, ReferenceElement, RelationshipElement, Submodel,
    SubmodelElementCollection, SubmodelElementList,
)

from aas_model.submodel_templates.capability_description import ModuleCapabilityContainer
from aas_model.submodel_templates.execution import ConditionTerm, Subjects

Subjects_t: TypeAlias = Subjects

BASE = "https://smartproductionlab.aau.dk/ProcessStructure"
PPRL = "https://w3id.org/2025/pprl#"
CSS = "http://www.w3id.org/hsu-aut/css#"
STRUCTURES = "https://smartproductionlab.aau.dk/ProcessStructures"
PROCESS_STRUCTURES_SUBMODEL_ID = "{aas_id}/submodels/ProcessStructures"
MAIN = "Main"                                           # the structure's name where a product has one


def _in(submodel_id: str, structure: str, collection: str, name: str) -> ModelReference:
    return ModelReference(key=(Key(type_="Submodel", value=submodel_id),
                               Key(type_="SubmodelElementCollection", value=structure),
                               Key(type_="SubmodelElementCollection", value=collection),
                               Key(type_="SubmodelElementCollection", value=name)))


def process_ref(name: str, submodel_id: str = PROCESS_STRUCTURES_SUBMODEL_ID, structure: str = MAIN) -> ModelReference:
    """A reference to the process ``name`` of Processes."""
    return _in(submodel_id, structure, "Processes", name)


def role_ref(role: str, submodel_id: str = PROCESS_STRUCTURES_SUBMODEL_ID, structure: str = MAIN) -> ModelReference:
    """A reference to the role ``role`` of Roles."""
    return _in(submodel_id, structure, "Roles", role)


def guard_ref(guard: str, submodel_id: str = PROCESS_STRUCTURES_SUBMODEL_ID, structure: str = MAIN) -> ModelReference:
    """A reference to the Guard ``guard`` of Guards."""
    return _in(submodel_id, structure, "Guards", guard)


# ── Precedes and its guard ────────────────────────────────────────────────────

class GuardOutcome(ReferenceElement):
    id_short: str = "Outcome"
    semantic_id: str = f"{BASE}/Precedes/Outcome/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}whenOutcome"]
    description: str = "The guard: the meaning of an Outcome of first's capability (an ExternalReference)."


class GuardCondition(ReferenceElement):
    id_short: str = "Condition"
    semantic_id: str = f"{BASE}/Precedes/Condition/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}whenCondition"]
    description: str = "The guard: one of the Guards."


class Precedes(RelationshipElement):
    """first ends before second starts; both processes of Processes."""
    id_short: str = "Precedes"
    semantic_id: str = f"{BASE}/Precedes/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}directlyPrecedes"]
    description: str = "First ends before second starts."


class GuardedPrecedes(AnnotatedRelationshipElement):
    """A Precedes with a guard: second runs only if first ended with the Outcome, or the Condition held when it ended."""
    id_short: str = "GuardedPrecedes"
    semantic_id: str = f"{BASE}/Precedes/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}directlyPrecedes"]
    description: str = "First ends before second starts; second runs only if the guard held then."
    Outcome: Optional[GuardOutcome] = None
    Condition: Optional[GuardCondition] = None

    @model_validator(mode="after")
    def _one_guard(self):
        if (self.Outcome is None) == (self.Condition is None):
            raise ValueError(f"Precedes {self.id_short}: guarded by an Outcome or a Condition, one of them")
        return self


START_TO_START, END_TO_END = "StartToStart", "EndToEnd"


class PrecedesRelation(Property):
    id_short: str = "Relation"
    semantic_id: str = f"{BASE}/Precedes/Relation/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}orderRelation"]
    description: str = ("Which ends of the two the edge orders: StartToStart, second starts once first has started; EndToEnd, second "
                        "ends once first has ended. An edge without it is EndToStart.")
    value_type: str = "xs:string"


class TimedPrecedes(AnnotatedRelationshipElement):
    """A Precedes between other ends of its processes than first's end and second's start (17.1); it has no guard. A reader
    that takes it for a plain one orders the two more strictly, never wrongly."""
    id_short: str = "TimedPrecedes"
    semantic_id: str = f"{BASE}/Precedes/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}directlyPrecedes"]
    description: str = "Second may overlap first: it starts once first has started, or ends once first has ended (Relation)."
    Relation: PrecedesRelation

    @model_validator(mode="after")
    def _known_relation(self):
        if self.Relation.value not in (START_TO_START, END_TO_END):
            raise ValueError(f"Precedes {self.id_short}: its Relation is {START_TO_START} or {END_TO_END}")
        return self


def outcome(meaning: str) -> GuardOutcome:
    from aas_pydantic import ExternalReference
    return GuardOutcome(value=ExternalReference(key=(Key(type_="GlobalReference", value=meaning),)))


def precedes(first: str, second: str, when: Optional[str] = None, condition: Optional[str] = None,
             submodel_id: str = PROCESS_STRUCTURES_SUBMODEL_ID, structure: str = MAIN,
             relation: Optional[str] = None) -> Precedes | GuardedPrecedes | TimedPrecedes:
    """first → second, two processes of Processes; ``when`` the meaning of an Outcome of first's capability, or
    ``condition`` the name of one of the Guards: then guarded. ``relation``: START_TO_START or END_TO_END, else second
    starts once first has ended."""
    ends = dict(first=process_ref(first, submodel_id, structure), second=process_ref(second, submodel_id, structure))
    if relation is not None:
        if when is not None or condition is not None:
            raise ValueError(f"{first} -> {second}: a guard is on an edge from an end to a start, not on a {relation} one")
        return TimedPrecedes(**ends, Relation=PrecedesRelation(value=relation))
    if when is None and condition is None:
        return Precedes(**ends)
    return GuardedPrecedes(**ends, Outcome=outcome(when) if when else None,
                           Condition=GuardCondition(value=guard_ref(condition, submodel_id, structure)) if condition else None)


class Guard(SubmodelElementCollection):
    """A condition a guarded Precedes names, in the grammar of the execution model (section 5): its Subjects (the unit
    and the processes' bound resources) and its terms; true iff it holds on the store once the edge's first has ended."""
    id_short: str = "Guard"
    semantic_id: str = f"{BASE}/Guard/1/0"
    description: str = "A condition a guarded Precedes names, evaluated once its first process has ended."
    Subjects: Optional[Subjects_t] = None
    term: Dict[str, ConditionTerm] = {}


# ── A process's attributes ────────────────────────────────────────────────────

class Refines(ReferenceElement):
    id_short: str = "Refines"
    semantic_id: str = f"{BASE}/Refines/1/0"
    supplemental_semantic_ids: List[str] = [f"{PPRL}refines"]
    description: str = "The process of the product's Bill of Process this process realises on the line."


class Join(Property):
    id_short: str = "Join"
    semantic_id: str = f"{BASE}/Process/Join/1/0"
    description: str = ("Of several Precedes into the process: Any, it runs if at least one is true (so without a Join); All, only if "
                        "every one is. Either way it waits until all are decided.")
    value_type: str = "xs:string"


class NodeRequiredCapability(ModuleCapabilityContainer):
    """The capability a process requires: an IDTA 02020 CapabilityContainer with the role Required."""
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
    description: str = "A role of Roles."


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
    description: str = "The name of the SkillInvocation's input."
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
    description: str = "What one input of the leaf's SkillInvocation is handed."
    Name: InputName
    Variable: InputVariable
    Value: Optional[InputValue] = None
    SourceElement: Optional[InputSource] = None


class BoundInputs(SubmodelElementCollection):
    id_short: str = "Inputs"
    semantic_id: str = f"{BASE}/Binding/Inputs/1/0"
    description: str = "What the inputs of the leaf's SkillInvocation are handed."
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
            submodel_id: str = PROCESS_STRUCTURES_SUBMODEL_ID, structure: str = MAIN) -> NodeBinding:
    """A leaf's binding: run by ``role``; ``subjects`` index -> (role, path or None); ``inputs`` [(name, variable path,
    value or a ModelReference to a product element)]."""
    return NodeBinding(
        Resource=BindingResource(value=role_ref(role, submodel_id, structure)),
        Subjects=BoundSubjects(Subject={f"Subject_{i:02d}": BoundSubject(
            Role=SubjectRole(value=role_ref(r, submodel_id, structure)), Path=SubjectPath(value=p) if p else None)
            for i, (r, p) in sorted(subjects.items())}) if subjects else None,
        Inputs=BoundInputs(Input={f"Input_{n:02d}": BoundInput(
            Name=InputName(value=name), Variable=InputVariable(value=variable),
            Value=InputValue(value=value) if isinstance(value, str) else None,
            SourceElement=InputSource(value=value) if isinstance(value, ModelReference) else None)
            for n, (name, variable, value) in enumerate(inputs)}) if inputs else None)


def role(type_aas: Optional[str] = None, only: tuple = (), distinct_from: tuple = (),
         submodel_id: str = PROCESS_STRUCTURES_SUBMODEL_ID, structure: str = MAIN) -> Role:
    """A role of ``type_aas`` (an AAS id), restricted to ``only`` (AAS ids), other than the roles ``distinct_from``."""
    shell = lambda i: ModelReference(key=(Key(type_="AssetAdministrationShell", value=i),))
    return Role(Type=RoleType(value=shell(type_aas)) if type_aas else None,
                Only=RoleOnly(value=[RoleInstance(value=shell(i)) for i in only]) if only else None,
                DistinctFrom=RoleDistinctFrom(value=[RoleReference(value=role_ref(r, submodel_id, structure)) for r in distinct_from])
                if distinct_from else None)


# A field may share its class's name.
Precedes_t: TypeAlias = Precedes
GuardedPrecedes_t: TypeAlias = GuardedPrecedes
TimedPrecedes_t: TypeAlias = TimedPrecedes
Guard_t: TypeAlias = Guard
Refines_t: TypeAlias = Refines
Join_t: TypeAlias = Join
JOINS = ("Any", "All")


# ── The structure ─────────────────────────────────────────────────────────────

class GraphProcess(SubmodelElementCollection):
    """A process: a leaf that requires one capability, run by a role (its Binding), realising a product step (Refines)
    where it has one."""
    id_short: str = "Process"
    semantic_id: str = f"{BASE}/Process/1/0"
    supplemental_semantic_ids: List[str] = [f"{CSS}Process"]
    description: str = "A process: requires one capability, run by a role; realises a product step where it refines one."
    RequiredCapability: Optional[NodeRequiredCapability] = None
    Binding: Optional[NodeBinding] = None
    Refines: Optional[Refines_t] = None
    Join: Optional[Join_t] = None

    @model_validator(mode="after")
    def _known_join(self):
        if self.Join is not None and self.Join.value not in JOINS:
            raise ValueError(f"process {self.id_short}: its Join is {' or '.join(JOINS)}, not {self.Join.value!r}")
        return self


Process_t: TypeAlias = GraphProcess


class Processes(SubmodelElementCollection):
    id_short: str = "Processes"
    semantic_id: str = f"{BASE}/Processes/1/0"
    description: str = "The processes a unit goes through, every one a leaf."
    Process: Dict[str, Process_t] = {}


class PrecedesSet(SubmodelElementCollection):
    id_short: str = "Precedes"
    semantic_id: str = f"{BASE}/PrecedesSet/1/0"
    description: str = "The order of the processes: plain edges, and guarded ones."
    Precedes: Dict[str, Precedes_t] = {}
    GuardedPrecedes: Dict[str, GuardedPrecedes_t] = {}
    TimedPrecedes: Dict[str, TimedPrecedes_t] = {}


class Guards(SubmodelElementCollection):
    id_short: str = "Guards"
    semantic_id: str = f"{BASE}/Guards/1/0"
    description: str = "The conditions guarded Precedes name."
    Guard: Dict[str, Guard_t] = {}


def precedes_set(edges: Dict[str, Precedes | GuardedPrecedes | TimedPrecedes]) -> PrecedesSet:
    """The Precedes collection of ``edges`` (idShort -> edge, ``precedes``), by their kind."""
    of = lambda kind: {k: e for k, e in edges.items() if isinstance(e, kind)}                         # noqa: E731
    return PrecedesSet(Precedes=of(Precedes), GuardedPrecedes=of(GuardedPrecedes), TimedPrecedes=of(TimedPrecedes))


Roles_t: TypeAlias = Roles
Processes_t: TypeAlias = Processes
PrecedesSet_t: TypeAlias = PrecedesSet
Guards_t: TypeAlias = Guards


class ProcessStructure(SubmodelElementCollection):
    """One way to make the product on the line: its roles, its processes and their order (flat, D54)."""
    id_short: str = "ProcessStructure"
    semantic_id: str = f"{BASE}/3/0"
    description: str = "A graph a unit may go through: its roles, its processes, their order and their guards."
    Roles: Optional[Roles_t] = None
    Processes: Processes_t = Processes()
    Precedes: PrecedesSet_t = PrecedesSet()
    Guards: Optional[Guards_t] = None


ProcessStructure_t: TypeAlias = ProcessStructure


class ProcessStructures(Submodel):
    """The possible process structures of one product on one line, by name (D77 (5))."""
    id_short: str = "ProcessStructures"
    semantic_id: str = f"{STRUCTURES}/1/0/Submodel"
    description: str = "The ways the product can be made on the line, each a graph a unit may go through."
    VERSION: ClassVar[str] = "1"
    REVISION: ClassVar[str] = "0"
    ProcessStructure: Dict[str, ProcessStructure_t] = {}


GraphProcess.model_rebuild()
ProcessStructure.model_rebuild()
ProcessStructures.model_rebuild()
