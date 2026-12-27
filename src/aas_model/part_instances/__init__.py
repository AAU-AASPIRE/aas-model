"""Concrete parts of the example line's product, and a lot of each a module is loaded with; every call returns a newly
authored instance. A part is a kind of thing (kind Type), named by the product's bill of material and by what a holder holds
(``lab:Material``); a lot is what was delivered or made of it at once (kind Instance, derived from the part's AAS), named by
what a module is loaded with (``lab:MaterialLot``). The lots' numbers and dates are made up."""

from __future__ import annotations

from aas_model.constants import BASE_URL, PART_ASSET_TYPE
from aas_model.product_template.asset import Lot, Part, PartNameplate
from aas_pydantic.submodel_templates.nameplate import ManufacturerName, ModelNameOfProduct

# A part's asset is its AAS's id, as every asset of the lab.
VIAL_2R = f"{BASE_URL}/aas/Vial2R"
DEMO_LIQUID = f"{BASE_URL}/aas/DemoLiquid"
RUBBER_STOPPER_13 = f"{BASE_URL}/aas/RubberStopper13"
CRIMP_CAP_13 = f"{BASE_URL}/aas/CrimpCap13"
# The dual-chamber syringe's, made up (D91).
DUAL_CHAMBER_BARREL = f"{BASE_URL}/aas/DualChamberBarrel"
COMPOUND_A = f"{BASE_URL}/aas/CompoundA"
COMPOUND_B = f"{BASE_URL}/aas/CompoundB"
MIDDLE_STOPPER = f"{BASE_URL}/aas/MiddleStopper"
END_STOPPER = f"{BASE_URL}/aas/EndStopper"
VIAL_2R_LOT = f"{VIAL_2R}LotA"
DEMO_LIQUID_LOT = f"{DEMO_LIQUID}LotA"
RUBBER_STOPPER_13_LOT = f"{RUBBER_STOPPER_13}LotA"
CRIMP_CAP_13_LOT = f"{CRIMP_CAP_13}LotA"


def _part(aas_id: str, kind: str, text: str) -> Part:
    return Part(id_short=aas_id.rsplit("/", 1)[-1], id=aas_id, asset_type=f"{PART_ASSET_TYPE}/{kind}", display_name={"en": text},
                nameplate=PartNameplate(ManufacturerName=ManufacturerName(value={"en": "Not specified"}),
                                        ModelNameOfProduct=ModelNameOfProduct(value={"en": text})))


def vial_2r() -> Part:
    return _part(VIAL_2R, "Container/Vial", "Glass vial 2R")


def demo_liquid() -> Part:
    return _part(DEMO_LIQUID, "Liquid", "Demo liquid")


def rubber_stopper_13() -> Part:
    return _part(RUBBER_STOPPER_13, "Closure/Stopper", "Rubber stopper 13 mm")


def crimp_cap_13() -> Part:
    return _part(CRIMP_CAP_13, "Closure/Cap", "Crimp cap 13 mm")


def dual_chamber_barrel() -> Part:
    return _part(DUAL_CHAMBER_BARREL, "Container/Syringe", "Dual-chamber syringe barrel")


def compound_a() -> Part:
    return _part(COMPOUND_A, "Liquid", "Compound A")


def compound_b() -> Part:
    return _part(COMPOUND_B, "Liquid", "Compound B")


def middle_stopper() -> Part:
    return _part(MIDDLE_STOPPER, "Closure/Stopper", "Middle stopper 8 mm")


def end_stopper() -> Part:
    return _part(END_STOPPER, "Closure/Stopper", "End stopper 8 mm")


def vial_2r_lot() -> Lot:
    return Lot.of(vial_2r(), "A", manufactured="2026-10-01", expires="2028-09-30")


def demo_liquid_lot() -> Lot:
    return Lot.of(demo_liquid(), "A", manufactured="2026-12-01", expires="2027-06-30")


def rubber_stopper_13_lot() -> Lot:
    return Lot.of(rubber_stopper_13(), "A", manufactured="2026-10-01", expires="2028-09-30")


def crimp_cap_13_lot() -> Lot:
    return Lot.of(crimp_cap_13(), "A", manufactured="2026-10-01", expires="2028-09-30")


PART_FACTORIES = {"vial2R": vial_2r, "demoLiquid": demo_liquid, "rubberStopper13": rubber_stopper_13, "crimpCap13": crimp_cap_13,
                  "dualChamberBarrel": dual_chamber_barrel, "compoundA": compound_a, "compoundB": compound_b,
                  "middleStopper": middle_stopper, "endStopper": end_stopper}
LOT_FACTORIES = {"vial2RLotA": vial_2r_lot, "demoLiquidLotA": demo_liquid_lot, "rubberStopper13LotA": rubber_stopper_13_lot, "crimpCap13LotA": crimp_cap_13_lot}

__all__ = ["VIAL_2R", "DEMO_LIQUID", "RUBBER_STOPPER_13", "CRIMP_CAP_13", "VIAL_2R_LOT", "DEMO_LIQUID_LOT", "RUBBER_STOPPER_13_LOT",
           "CRIMP_CAP_13_LOT", "vial_2r", "demo_liquid", "rubber_stopper_13", "crimp_cap_13", "vial_2r_lot", "demo_liquid_lot",
           "rubber_stopper_13_lot", "crimp_cap_13_lot", "DUAL_CHAMBER_BARREL", "COMPOUND_A", "COMPOUND_B", "MIDDLE_STOPPER", "END_STOPPER",
           "dual_chamber_barrel", "compound_a", "compound_b", "middle_stopper", "end_stopper", "PART_FACTORIES", "LOT_FACTORIES"]
