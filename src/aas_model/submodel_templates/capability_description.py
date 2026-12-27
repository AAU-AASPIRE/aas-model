"""
Capability Description — the IDTA template (02020) as the lab's resources state it.

The generated template (``aas_pydantic.submodel_templates.capability_description``) stays pristine. What a
resource states differently, with components of their own (ARSO) or without:

- a capability is realized by a skill of the same AAS or of a component's (``RealizedBySkill``: a model
  reference, where IDTA leaves an external one);
- a property is the variable of the resource it is (``SameAs``), so that capabilities naming it talk of one
  state;
- a property constraint is a ``BasicConstraint`` expression; the ConstraintSet is otherwise as IDTA has it, and
  the lab does not use it to say what a capability needs and changes;
- who takes part is in a ``SubjectSet`` beside the PropertySet, each by name (D75);
- the CapabilityRelations also hold what must hold of them (``ConditionSet``: Pre,
  Invariant, Post), what the capability changes (``EffectSet``: Start, During, End), as trees of terms, and how
  long it takes (``Duration``) where no Rate says it, what it costs (``Cost``), and how the behaviour tree calls the realizing skill and reads
  its answer (``SkillInvocation``) (``execution``): what the planners and the behaviour tree read. The DMP does not.

Everything else keeps its IDTA ids, so a consumer of the standard template reads the container as before and
ignores the extension. The meaning of a capability (``lab:Filling``) rides as a supplemental semantic id on its
Capability element.

The classes are named after the modules, where ARSO introduced them (``ModuleCapabilityDescription``); the
modules state their capabilities with the same ones.
"""

from __future__ import annotations

from typing import Dict, Optional, TypeAlias

from aas_pydantic import ModelReference, Qualifier
from aas_pydantic.submodel_templates import capability_description as cd
from pydantic import model_validator

from aas_model.constants import LAB
from aas_model.submodel_templates.execution import (
    ConditionSet, EffectSet, ExecutionCost, ExecutionDuration, Subjects, SubjectSet, SkillInvocation, name_capability_terms,
)

ConditionSet_t: TypeAlias = ConditionSet  # the field shares the class's id_short
EffectSet_t: TypeAlias = EffectSet  # the field shares the class's id_short
Subjects_t: TypeAlias = Subjects  # the field shares the class's id_short
SubjectSet_t: TypeAlias = SubjectSet  # the field shares the class's id_short
Duration_t: TypeAlias = ExecutionDuration  # the field shares the class's id_short
SkillInvocation_t: TypeAlias = SkillInvocation  # the field shares the class's id_short
Cost_t: TypeAlias = ExecutionCost  # the field shares the class's id_short


def role(name: str) -> Qualifier:
    """The role of a capability (IDTA 02020: Required, Offered or NotAssigned, a boolean each, exactly one of them true;
    a capability without one is NotAssigned), a qualifier of its Capability element."""
    return Qualifier(type_=f"{ROLE}/{name}", value="true", value_type="xs:boolean", kind="ConceptQualifier",
                     semantic_id=f"https://admin-shell.io/idta/CapabilityDescription/{ROLE}/{name}/1/0")


ROLE = "CapabilityRoleQualifier"


class RealizedBySkill(cd.CapabilityRealizedBy):
    """IDTA 02020 leaves the skill open (an external reference); ARSO wants a skill of the same AAS
    or of a component's (its primitive), so here it is a model reference to it."""
    second: ModelReference = ModelReference()


class SameAs(cd.SameProperty):
    """IDTA 02020 leaves both ends open; here the property (first) names the variable of the module
    it is (second), so that the capabilities naming it talk of one state."""
    first: ModelReference = ModelReference()
    second: ModelReference = ModelReference()


class StatedProperty(cd.PropertyContainer):
    SameProperty: Dict[str, SameAs] = {}


class StatedPropertySet(cd.PropertySet):
    PropertyContainer: Dict[str, StatedProperty] = {}


class BasicConstraintContainer(cd.PropertyConstraintContainer):
    """A property constraint in the form a resource states a characteristic (ARSO 0.11): a BasicConstraint, an
    expression over the capability's properties. IDTA 02020 has exactly one of four forms; the generated class
    asks for all four."""
    CustomConstraint: Optional[cd.CustomConstraint] = None
    OCLConstraint: Optional[cd.OCLConstraint] = None
    OperationConstraint: Optional[cd.OperationConstraint] = None


class ModuleConstraintSet(cd.ConstraintSet):
    PropertyConstraintContainer: Dict[str, BasicConstraintContainer] = {}


class ModuleCapabilityRelations(cd.CapabilityRelations):
    CapabilityRealizedBy: Dict[str, RealizedBySkill] = {}
    ConstraintSet: Dict[str, ModuleConstraintSet] = {}
    Subjects: Optional[Subjects_t] = None
    ConditionSet: Optional[ConditionSet_t] = None
    EffectSet: Optional[EffectSet_t] = None
    Duration: Optional[Duration_t] = None
    Cost: Optional[Cost_t] = None
    SkillInvocation: Optional[SkillInvocation_t] = None

    @model_validator(mode="after")
    def generate_term_display_names(self):
        """A term's display name is generated from it, never authored (docs/execution-model.md 5.9)."""
        name_capability_terms(self)
        return self


# The CapabilitySets every resource groups its capabilities in, as the lab vocabulary splits them (plan D8): a process
# capability (lab:ProcessCapability: what a product can require, matched against its requirements: Filling, Loading,
# Inspection, ...) is offered (OfferedCapabilities); an auxiliary one (lab:AuxiliaryCapability: it serves other skills:
# Positioning, Transporting, ...) is auxiliary (AuxiliaryCapabilities); taking a unit and handing it back, what the
# resource's ModuleControl skills realize, is ModuleControl. A product type's are its RequiredCapabilities.
def stated(properties: Dict[str, tuple[str, str]]) -> Dict[str, "StatedPropertySet"]:
    """The PropertySet of a capability that takes one value of each property: name in the lab's vocabulary -> (value,
    unit). With a unit it is a number, without one a text (what a product requires is compared with it, plan D76)."""
    return {"PropertySet": StatedPropertySet(PropertyContainer={
        name: StatedProperty(PropertyProperty={"Value": cd.PropertyProperty(
            value=value, value_type="xs:double" if unit else "xs:string", supplemental_semantic_ids=[f"{LAB}{name}"],
            qualifiers=[Qualifier(type_="Unit", value=unit, kind="ConceptQualifier")] if unit else [])})
        for name, (value, unit) in properties.items()})}


OFFERED_CAPABILITIES = "OfferedCapabilities"
AUXILIARY_CAPABILITIES = "AuxiliaryCapabilities"
# What sets the line up for an order: done between orders, never for a unit (D85).
CHANGEOVER_CAPABILITIES = "ChangeoverCapabilities"
# What brings the line back to where it starts from after a fault: planned with by a recovery only (D88). The second: not
# by itself either, only where somebody asks for it.
RECOVERY_CAPABILITIES = "RecoveryCapabilities"
ON_REQUEST_CAPABILITIES = "OnRequestCapabilities"
MODULE_CONTROL_CAPABILITIES = "ModuleControl"


class ModuleCapabilityContainer(cd.CapabilityContainer):
    """One capability: who takes part (SubjectSet, D75), its properties and its relations, with what it needs and changes."""
    SubjectSet: Optional[SubjectSet_t] = None
    PropertySet: Dict[str, StatedPropertySet] = {}
    CapabilityRelations: Optional[ModuleCapabilityRelations] = None

    @model_validator(mode="after")
    def name_terms_by_subject(self):
        """The terms' display names, with the names of the subjects beside the relations."""
        if self.SubjectSet is not None and self.CapabilityRelations is not None:
            if self.CapabilityRelations.Subjects is not None:
                raise ValueError("a capability states its subjects once: in its SubjectSet, or in its relations' Subjects")
            name_capability_terms(self.CapabilityRelations, self.SubjectSet)
        return self


class ModuleCapabilitySet(cd.CapabilitySet):
    CapabilityContainer: Dict[str, ModuleCapabilityContainer] = {}


class ModuleCapabilityDescription(cd.CapabilityDescription):
    """The capabilities a resource offers, each realized by one of its skills, and in a set per
    component the capabilities of its components, each realized by a primitive (ARSO 0.11)."""
    CapabilitySet: Dict[str, ModuleCapabilitySet] = {}

    @model_validator(mode="after")
    def offer_the_offered(self):
        """A capability among the OfferedCapabilities has the role Offered, unless its author gave it one."""
        offered = self.CapabilitySet.get(OFFERED_CAPABILITIES)
        for container in (offered.CapabilityContainer if offered else {}).values():
            capability = container.Capability
            if not any(q.type_.startswith(ROLE) for q in capability.qualifiers):
                capability.qualifiers = [*capability.qualifiers, role("Offered")]
        return self


for _model in (ModuleConstraintSet, ModuleCapabilityRelations,
               ModuleCapabilityContainer, ModuleCapabilitySet, ModuleCapabilityDescription):
    _model.model_rebuild()
