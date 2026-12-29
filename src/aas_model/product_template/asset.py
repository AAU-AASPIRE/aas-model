"""The AAS of a product type (ISA-88's general recipe).

- **Nameplate** (IDTA 02006): what the product is.
- **Hierarchical Structures** (IDTA 02011): its bill of material; a part states its quantity.
- **Process Parameters** (IDTA 02031-1 with the lab's extension): the processes the product needs,
  each with the product's values, the materials it uses and the capability it requires.
- **Capability Description** (IDTA 02020, role Required): those capabilities with their values.
- **Production Sequence** (the process sequence planner's): the recipe, its steps in order.
- **Variables** (the lab's), its **Knowledge** alone: the state of a unit that the capabilities' effects change (its
  content, whether it is stoppered), what a unit starts with, and the store the values are kept in.

One per product type: an order of many items uses the same one, and a part with a recipe of its own
has one too. A part has an AAS of its kind (``Part``), and each lot of it one (``Lot``): its number, until when and whether
it may be used. The recipe bound to a line is a process AAS (``aas_model.process_template``).
"""

from __future__ import annotations

import base64
from typing import ClassVar, Dict, Optional

from aas_pydantic import AAS, Property
from aas_pydantic.submodel_templates.hierarchical_structures import (
    ArcheType, ArcheType_t, EntryNode, HierarchicalStructures, Node,
)
from aas_pydantic.submodel_templates.nameplate import (
    DateOfManufacture, ModelNameOfProduct, ModelNameOfProduct_t, Nameplate, ProductBatchOrLotId, ProductTypeId, ProductTypeId_t,
    UniqueProductIdentifier_t,
)
from pydantic import model_validator

from aas_model.constants import BASE_URL, LAB, LIQUID_PRODUCT_TYPE, PART_ASSET_TYPE, PRODUCT_ASSET_TYPE, TYPE_AAS
from aas_model.resource_template.modules.submodels import LabNameplate
from aas_model.submodel_templates.product.process_parameters import Processes, ProcessParameters
from aas_model.submodel_templates.capability_description import ModuleCapabilityDescription
from aas_model.submodel_templates.product.production_sequence import ProductionSequence
from aas_model.submodel_templates.knowledge import Knowledge, StateVariable, StateVariableInitial
from aas_model.submodel_templates.parameters import ExpiryDate, ResourceParameters
from aas_model.submodel_templates.variables import Variables

PLANS = f"{BASE_URL}/sm/process-plan"
QUANTITY = f"{BASE_URL}/semantics/Quantity"
QUANTITY_UNIT = f"{BASE_URL}/semantics/QuantityUnit"


def plan_id(aas_id: str) -> str:
    """The identifier of a product's own Production Sequence: the planner finds the recipe by it."""
    return f"{PLANS}/{base64.urlsafe_b64encode(aas_id.encode()).decode().rstrip('=')}"


class PartQuantity(Property):
    """How much of a part the product holds, in ``QuantityUnit``."""
    id_short: str = "Quantity"
    semantic_id: str = QUANTITY
    value_type: str = "xs:double"


class PartQuantityUnit(Property):
    """The unit of the part's ``Quantity``: piece, mL."""
    id_short: str = "QuantityUnit"
    semantic_id: str = QUANTITY_UNIT


class ProductPart(Node):
    """A part of the product. IDTA 02011 counts parts (BulkCount); a product also holds amounts
    (2 mL of liquid), so a part states its quantity and the unit of it, as the planner writes them.
    A part made by a recipe of its own is a self-managed entity naming its asset."""
    description: str = ""
    entity_type: str = "CoManagedEntity"
    global_asset_id: str = ""
    Quantity: Optional[PartQuantity] = None
    QuantityUnit: Optional[PartQuantityUnit] = None
    Node: Dict[str, "ProductPart"] = {}


class ProductEntry(EntryNode):
    """The product itself, the entry node of its bill of material: its asset's id is its AAS's id (resolved when
    the AAS is built)."""
    description: str = ""
    global_asset_id: str = "{aas_id}"
    Node: Dict[str, ProductPart] = {}


class BillOfMaterial(HierarchicalStructures):
    """The product as entry node and its direct parts (OneDown)."""
    EntryNode: ProductEntry = ProductEntry()
    ArcheType: ArcheType_t = ArcheType(value="OneDown")


class TypeNameplate(LabNameplate):
    """The nameplate of a kind of thing, not of one item: its id is the type's (ProductTypeId)."""
    UniqueProductIdentifier: Optional[UniqueProductIdentifier_t] = None
    ProductTypeId: ProductTypeId_t = ProductTypeId(value="{aas_id}")


class ProductNameplate(TypeNameplate):
    ModelNameOfProduct: ModelNameOfProduct_t = ModelNameOfProduct(
        value={"en": "Product"})


class Product(AAS):
    """AAS of a product type: what it is, what it consists of, the processes it needs and the recipe
    that makes it."""
    model_config = {"extra": "forbid"}
    # A product AAS describes a kind of product, not one item of it.
    ASSET_KIND: ClassVar[str] = "Type"
    asset_type: str = PRODUCT_ASSET_TYPE
    derived_from: str = f"{TYPE_AAS}Product"
    nameplate: Nameplate = ProductNameplate()
    hierarchical_structures: BillOfMaterial = BillOfMaterial()
    process_parameters: ProcessParameters = ProcessParameters(id_short="ProcessParameters", Processes=Processes())
    capability_description: Optional[ModuleCapabilityDescription] = None
    production_sequence: Optional[ProductionSequence] = None
    # Its Knowledge: the state of its units that effects change, what a unit starts with, and the store it is kept in.
    variables: Optional[Variables] = None

    @model_validator(mode="after")
    def _nameplate_says_what_it_is(self):
        if getattr(self.nameplate, "DERIVES_PRODUCT_HIERARCHY", False):
            self.nameplate.derive_from(self.asset_type)
        return self

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        """The state of a unit that every product of this type has (Variables/Knowledge; no Subject: each is about
        a unit): who holds it. A product type states the values a unit starts with."""
        return {"HeldBy": StateVariable(supplemental_semantic_ids=[f"{LAB}HeldBy"])}

    @model_validator(mode="after")
    def the_recipe_has_the_planners_identifier(self):
        recipe = self.production_sequence
        if recipe is not None and recipe.id == recipe.id_short:          # no identifier given
            recipe.id = plan_id(self.id)
        return self


class LiquidProduct(Product):
    """A liquid filled into a container and closed (a vial, a cartridge, a syringe product): a unit of it has its
    container's geometry, which says where the liquid is. Its asset type names the container's kind
    (``…/Product/VialProduct``)."""
    asset_type: str = LIQUID_PRODUCT_TYPE
    derived_from: str = f"{TYPE_AAS}LiquidProduct"

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        """Its container's geometry, which no effect changes (the product type states it as the Initial values), how much
        it holds (empty when a unit starts) and, while it is filled, how deep the outlet is in it; what filling and
        closing it leave known: whether it is weighed, its fill weight and how that compares with what the product
        requires, which entries of its bill of material are in it (none at first), whether it is stoppered, closed, capped and
        inspected and what the inspection found, whether it was rejected (a unit starts unweighed and open); beside a product's (draft 10:
        what a term reads of a unit, its type declares)."""
        def boolean(name: str) -> StateVariable:
            return StateVariable(supplemental_semantic_ids=[f"{LAB}{name}"],
                                 Initial=StateVariableInitial(value="false", value_type="xs:boolean"))
        return {
            **{name: StateVariable(supplemental_semantic_ids=[f"{LAB}{name}"])
               for name in ("InnerDiameter", "InnerBottomHeight", "RimHeight")},
            "ContentVolume": StateVariable(supplemental_semantic_ids=[f"{LAB}ContentVolume"],
                                           Initial=StateVariableInitial(value="0.0", value_type="xs:double")),
            "OutletImmersion": StateVariable(supplemental_semantic_ids=[f"{LAB}OutletImmersion"]),
            "Weighed": boolean("Weighed"),
            "FillWeight": StateVariable(supplemental_semantic_ids=[f"{LAB}FillWeight"]),
            "FillResult": StateVariable(supplemental_semantic_ids=[f"{LAB}FillResult"]),
            "Incorporated": StateVariable(supplemental_semantic_ids=[f"{LAB}Incorporated"]),      # of its bill of material (D91)
            "Stoppered": boolean("Stoppered"),
            "Closed": boolean("Closed"),
            "Capped": boolean("Capped"),
            "Inspected": boolean("Inspected"),
            "InspectionResult": StateVariable(supplemental_semantic_ids=[f"{LAB}InspectionResult"]),
            "Rejected": boolean("Rejected"),
            "Delivered": boolean("Delivered"),          # into a delivery nest (plan D57)
            **super().knowledge(),
        }


class PartNameplate(TypeNameplate):
    ModelNameOfProduct: ModelNameOfProduct_t = ModelNameOfProduct(
        value={"en": "Part"})


class Part(AAS):
    """AAS of a part type: what goes into a product (a container, a closure, the liquid), named by a node of the
    product's bill of material. Beside Product, not below it: a part has no recipe of its own unless it gets a product
    AAS. Its own parts, if it has any, are its bill of material; how big it is, where measured, its Parameters/Dimensions."""
    model_config = {"extra": "forbid"}
    ASSET_KIND: ClassVar[str] = "Type"
    asset_type: str = PART_ASSET_TYPE
    derived_from: str = f"{TYPE_AAS}Part"
    nameplate: Nameplate = PartNameplate()
    parameters: Optional[ResourceParameters] = None
    hierarchical_structures: Optional[BillOfMaterial] = None

    @model_validator(mode="after")
    def _nameplate_says_what_it_is(self):
        if getattr(self.nameplate, "DERIVES_PRODUCT_HIERARCHY", False):
            self.nameplate.derive_from(self.asset_type)
        return self


class Lot(AAS):
    """AAS of a lot: what was delivered or made of a part at once (a bag of stoppers, a bottle of liquid), so an instance of
    the part, its type: derived from the part's AAS, of the part's asset type. What it is never changes: its number and
    when it was made (Nameplate), until when it may be used (Parameters/ExpiryDate). Whether it may be used is decided on
    and may change, so it is state (Variables/Knowledge/LotStatus, asserted). How much of it a module has left is the
    module's (``lab:MaterialAmount``)."""
    model_config = {"extra": "forbid"}
    asset_type: str = PART_ASSET_TYPE
    nameplate: Nameplate = LabNameplate()
    parameters: ResourceParameters = ResourceParameters(id_short="Parameters", parameter={"ExpiryDate": ExpiryDate()})
    variables: Variables = Variables(id_short="Variables")

    @classmethod
    def knowledge(cls) -> Dict[str, StateVariable]:
        """Whether it may be used: in quarantine until it is decided."""
        return {"LotStatus": StateVariable.own(f"{LAB}LotStatus", Initial=StateVariableInitial(
            value=f"{LAB}LotQuarantined", value_type="xs:anyURI"))}

    @model_validator(mode="after")
    def _declares_what_is_known_of_it(self):
        if self.variables is not None and self.variables.Knowledge is None:
            self.variables.Knowledge = Knowledge(variable=self.knowledge())
        return self

    @classmethod
    def of(cls, part: Part, number: str, manufactured: str, expires: str, status: str = "LotReleased") -> "Lot":
        """The lot ``number`` of ``part``, made on ``manufactured`` and usable until ``expires`` (dates, YYYY-MM-DD)."""
        name = part.nameplate.ModelNameOfProduct.value["en"]
        lot = cls(id_short=f"{part.id_short}Lot{number}", id=f"{part.id}Lot{number}", asset_type=part.asset_type,
                  derived_from=part.id, display_name={"en": f"{name}, lot {number}"},
                  nameplate=LabNameplate(
                      ManufacturerName=part.nameplate.ManufacturerName.model_copy(deep=True),
                      ModelNameOfProduct=ModelNameOfProduct(value={"en": name}), ProductTypeId=ProductTypeId(value=part.id),
                      ProductBatchOrLotId=ProductBatchOrLotId(value="{aas_id}"),
                      DateOfManufacture=DateOfManufacture(value=manufactured)),
                  parameters=ResourceParameters(id_short="Parameters", parameter={"ExpiryDate": ExpiryDate(value=expires)}))
        lot.nameplate.derive_from(lot.asset_type)
        lot.variables.Knowledge.variable["LotStatus"].Initial.value = f"{LAB}{status}"
        return lot


ProductPart.model_rebuild()
ProductEntry.model_rebuild()
BillOfMaterial.model_rebuild()
Product.model_rebuild()
LiquidProduct.model_rebuild()
Part.model_rebuild()
Lot.model_rebuild()
