"""A batch of 2 mL vials, as the MES would write it: three units, each to be filled with the vial's fill volume
and weighed, its fill in tolerance. The units are not listed; each BT instance mints the IRI of the one it makes (D35).

The goal is what the filling line of the example can reach (a shuttle brings a vial to the filling module, which
takes it, fills and weighs it): the vial's further processes (stoppering, capping, inspection) are not yet
modelled with what they need and change, so the goal does not ask for them yet. A unit whose fill stays out of
tolerance is rejected, which also ends it: the goal is the good unit or the rejected one, and the batch makes up its
Quantity with more units (plan D47: how many run is the scheduler's).
"""

from aas_pydantic import Key, ModelReference

from aas_model.batch_template import Batch
from aas_model.constants import BASE_URL, LAB
from aas_model.product_instances.vial_2ml import AAS_ID as VIAL, REQUIRED_SET
from aas_model.submodel_templates.batch import BatchInformation, BatchProductType, BatchQuantity, Goal, GoalCondition
from aas_model.submodel_templates.execution import And, Or, Subjects, TermValue, UnitSubject, condition, individual

AAS_ID = f"{BASE_URL}/aas/Vial2mLBatch0001AAS"
QUANTITY = 3

GOAL = Key(type_="Submodel", value=f"{AAS_ID}/submodels/Goal")
THE_UNIT = ModelReference(key=(GOAL, Key(type_="SubmodelElementList", value="Subjects"),
                                Key(type_="ReferenceElement", value="0")))
REQUIRED_FILL_VOLUME = ModelReference(key=(
    *REQUIRED_SET, Key(type_="SubmodelElementCollection", value="Filling"),
    Key(type_="SubmodelElementCollection", value="PropertySet"),
    Key(type_="SubmodelElementCollection", value="FillVolume"), Key(type_="Property", value="Value")))


def vial_2ml_batch() -> Batch:
    return Batch(
        id_short="Vial2mLBatch0001AAS", id=AAS_ID, display_name={"en": "Batch 0001 of 2 mL vials"},
        batch_information=BatchInformation(
            ProductType=BatchProductType(value=ModelReference(key=(
                Key(type_="AssetAdministrationShell", value=VIAL),))),
            Quantity=BatchQuantity(value=str(QUANTITY)),
        ),       # no nests: the stations own theirs, and the goal asks for the unit delivered or rejected (plan D57)
        # The unit filled with the vial's fill volume, weighed, its weight in tolerance and delivered (into a delivery
        # nest, D57), or else rejected (into a rejection nest); it holds for every unit of the batch.
        goal=Goal(
            Subjects=Subjects(value=[UnitSubject(display_name={"en": "The unit"})]),
            Condition=GoalCondition(term={"Term_00": Or(description="Good, or rejected", term={
                "Term_00": And(description="Good", term={
                    "Term_00": condition(f"{LAB}ContentVolume", THE_UNIT, "eq", REQUIRED_FILL_VOLUME,
                                         description="Filled with the fill volume"),
                    "Term_01": condition(f"{LAB}Weighed", THE_UNIT, "eq",
                                         TermValue(value="true", value_type="xs:boolean"), description="Weighed"),
                    "Term_02": condition(f"{LAB}FillResult", THE_UNIT, "eq", individual(f"{LAB}InTolerance"),
                                         description="Fill in tolerance"),
                    "Term_03": condition(f"{LAB}Delivered", THE_UNIT, "eq",
                                         TermValue(value="true", value_type="xs:boolean"), description="Delivered"),
                }),
                "Term_01": condition(f"{LAB}Rejected", THE_UNIT, "eq", TermValue(value="true", value_type="xs:boolean"),
                                     description="Rejected"),
            })}),
        ),
    )
