"""A product's required capability (IDTA Capability Description, role Required) with its constants: what a product
type's RequiredCapabilities and a process graph's step hold."""
from aas_pydantic import Capability, Qualifier
from aas_pydantic.submodel_templates.capability_description import PropertyProperty

from aas_model.submodel_templates.capability_description import (
    ModuleCapabilityContainer, StatedProperty, StatedPropertySet,
)

IDTA_CAPABILITY = "https://admin-shell.io/idta/CapabilityDescription/Capability/1/0"
REQUIRED = "https://admin-shell.io/idta/CapabilityDescription/CapabilityRoleQualifier/Required/1/0"


def required_capability(meaning: str, **properties) -> ModuleCapabilityContainer:
    """A required capability of the product: its constants, as (value, meaning, unit)."""
    return ModuleCapabilityContainer(
        Capability=Capability(
            semantic_id=IDTA_CAPABILITY, supplemental_semantic_ids=[meaning],
            qualifiers=[Qualifier(type_="CapabilityRoleQualifier/Required", value="true", semantic_id=REQUIRED,
                                  kind="ConceptQualifier")]),
        PropertySet={"PropertySet": StatedPropertySet(PropertyContainer={
            key: StatedProperty(PropertyProperty={"Value": PropertyProperty(
                value=repr(float(value)), value_type="xs:double", supplemental_semantic_ids=[prop],
                qualifiers=[Qualifier(type_="Unit", value=unit, kind="ConceptQualifier")])})
            for key, (value, prop, unit) in properties.items()})})
