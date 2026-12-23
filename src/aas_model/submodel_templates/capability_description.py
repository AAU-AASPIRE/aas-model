"""
Capability Description — the IDTA template (02020) as the lab's resources state it.

The generated template (``aas_pydantic.submodel_templates.capability_description``) stays pristine. What a
resource states differently, the stations and the modules (ARSO) alike:

- a capability is realized by a skill of the same AAS or of a component's (``RealizedBySkill``: a model
  reference, where IDTA leaves an external one);
- a property is the variable of the resource it is (``SameAs``), so that capabilities naming it talk of one
  state;
- a property that an input of the realizing skill takes names that input (``RealizedByInput``: 02020's PropertyRealizedBy as a
  model reference), and says how its value is calculated where it is (``PropertyCalculatedBy``, the lab's; plan D74, a trial
  on the filling module's Filling);
- a property constraint is a ``BasicConstraint`` expression; the ConstraintSet is otherwise as IDTA has it, and
  the lab does not use it to say what a capability needs and changes;
- the CapabilityRelations also hold who takes part (``Subjects``), what must hold of them (``ConditionSet``: Pre,
  Invariant, Post), what the capability changes (``EffectSet``: Start, During, End), as trees of terms, and how
  long it takes (``Duration``) where no Rate says it, what it costs (``Cost``), and how the behaviour tree calls the realizing skill and reads
  its answer (``Call``) (``execution``): what the planners and the behaviour tree read. The DMP does not.

Everything else keeps its IDTA ids, so a consumer of the standard template reads the container as before and
ignores the extension. The meaning of a capability (``lab:Filling``) rides as a supplemental semantic id on its
Capability element.

The classes are named after the modules, where ARSO introduced them (``ModuleCapabilityDescription``); the
stations state their capabilities with the same ones.
"""

from __future__ import annotations

from typing import Dict, Optional, TypeAlias

from aas_pydantic import ModelReference, Qualifier
from aas_pydantic.submodel_templates import capability_description as cd
from pydantic import model_validator

from aas_model.submodel_templates.execution import (
    ConditionSet, EffectSet, ExecutionCost, ExecutionDuration, PropertyCalculatedBy, Subjects, Call, name_capability_terms,
)

ConditionSet_t: TypeAlias = ConditionSet  # the field shares the class's id_short
EffectSet_t: TypeAlias = EffectSet  # the field shares the class's id_short
Subjects_t: TypeAlias = Subjects  # the field shares the class's id_short
Duration_t: TypeAlias = ExecutionDuration  # the field shares the class's id_short
Call_t: TypeAlias = Call  # the field shares the class's id_short
Cost_t: TypeAlias = ExecutionCost  # the field shares the class's id_short
PropertyCalculatedBy_t: TypeAlias = PropertyCalculatedBy  # the field shares the class's id_short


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


class RealizedByInput(cd.PropertyRealizedBy):
    """IDTA 02020 leaves both ends open; here the value of the property (first) is sent to the input of the realizing
    skill's Operation (second)."""
    first: ModelReference = ModelReference()
    second: ModelReference = ModelReference()


class StatedProperty(cd.PropertyContainer):
    PropertyRealizedBy: Dict[str, RealizedByInput] = {}
    SameProperty: Dict[str, SameAs] = {}
    PropertyCalculatedBy: Optional[PropertyCalculatedBy_t] = None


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
    Call: Optional[Call_t] = None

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
OFFERED_CAPABILITIES = "OfferedCapabilities"
AUXILIARY_CAPABILITIES = "AuxiliaryCapabilities"
MODULE_CONTROL_CAPABILITIES = "ModuleControl"


class ModuleCapabilityContainer(cd.CapabilityContainer):
    """One capability: its properties and its relations, with who takes part and what it needs and changes."""
    PropertySet: Dict[str, StatedPropertySet] = {}
    CapabilityRelations: Optional[ModuleCapabilityRelations] = None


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
