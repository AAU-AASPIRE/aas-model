"""Concrete parts of the example line's product, and a lot of each a module is loaded with; every call returns a newly
authored instance. A part is a kind of thing (kind Type), named by the product's bill of material and by what a holder holds
(``lab:Material``); a lot is what was delivered or made of it at once (kind Instance, derived from the part's AAS), named by
what a module is loaded with (``lab:MaterialLot``). The lots' numbers and dates are made up."""

from __future__ import annotations

from aas_model.constants import BASE_URL, PART_ASSET_TYPE
from aas_model.product_template.asset import Lot, Part, PartNameplate
from aas_model.submodel_templates.parameters import Dimensions, ResourceParameters
from aas_pydantic.submodel_templates.nameplate import ManufacturerName, ModelNameOfProduct

# A part's asset is its AAS's id, as every asset of the lab.
VIAL_19X65 = f"{BASE_URL}/aas/Vial19x65"
VIAL_12X32 = f"{BASE_URL}/aas/Vial12x32"
DEMO_LIQUID = f"{BASE_URL}/aas/DemoLiquid"
RUBBER_STOPPER_13 = f"{BASE_URL}/aas/RubberStopper13"
CRIMP_CAP_13 = f"{BASE_URL}/aas/CrimpCap13"
# The dual-chamber syringe's, made up (D91).
DUAL_CHAMBER_BARREL = f"{BASE_URL}/aas/DualChamberBarrel"
COMPOUND_A = f"{BASE_URL}/aas/CompoundA"
COMPOUND_B = f"{BASE_URL}/aas/CompoundB"
MIDDLE_STOPPER = f"{BASE_URL}/aas/MiddleStopper"
END_STOPPER = f"{BASE_URL}/aas/EndStopper"
VIAL_19X65_LOT = f"{VIAL_19X65}LotA"
DEMO_LIQUID_LOT = f"{DEMO_LIQUID}LotA"
RUBBER_STOPPER_13_LOT = f"{RUBBER_STOPPER_13}LotA"
CRIMP_CAP_13_LOT = f"{CRIMP_CAP_13}LotA"


# The lab's vials, empty and open, as measured by hand on 29 Dec 2026 (mm); a vial of 2R (16 x 35), which the models had before,
# the lab has none. The inner diameter follows from a wall of 1 mm, which is assumed. Not weighed yet.
VIAL_19X65_SIZE = {"BodyDiameter": 18.75, "Height": 65.0, "InnerDiameter": 16.75, "InnerBottomHeight": 1.4, "OpeningDiameter": 8.0,
                   "NeckDiameter": 10.7, "FlangeDiameter": 13.0, "ShoulderHeight": 52.0, "NeckHeight": 56.0, "FlangeHeight": 61.0}
VIAL_12X32_SIZE = {"BodyDiameter": 11.65, "Height": 32.4, "InnerDiameter": 9.65, "InnerBottomHeight": 1.1, "OpeningDiameter": 6.0,
                   "NeckDiameter": 8.25, "ThreadDiameter": 9.7, "RimDiameter": 8.5, "NeckHeight": 25.0, "ThreadHeight": 28.0,
                   "ThreadTopHeight": 31.4}
# What each length is, and its meaning in the lab vocabulary where a product's state or requirements name it.
_LENGTHS = {
    "BodyDiameter": ("Outer diameter of the body, where it is held.", "GraspDiameter"),
    "Height": ("Height of the glass: of its rim.", "RimHeight"),
    "InnerDiameter": ("Inner diameter of the body. Not measured: from a wall of 1 mm.", "InnerDiameter"),
    "InnerBottomHeight": ("Height of its inner bottom.", "InnerBottomHeight"),
    "OpeningDiameter": ("Inner diameter of the neck, at its narrowest.", None),
    "NeckDiameter": ("Outer diameter of the neck.", None),
    "FlangeDiameter": ("Outer diameter of the flange a cap is crimped on.", None),
    "ThreadDiameter": ("Outer diameter of the screw thread.", None),
    "RimDiameter": ("Outer diameter of the rim over the thread.", None),
    "ShoulderHeight": ("Height at which the straight body ends and the shoulder begins.", None),
    "NeckHeight": ("Height at which the neck begins.", None),
    "FlangeHeight": ("Height of the flange's lower edge.", None),
    "ThreadHeight": ("Height of the thread's lower edge.", None),
    "ThreadTopHeight": ("Height of the thread's upper edge.", None),
}


def _part(aas_id: str, kind: str, text: str, size: dict[str, float] | None = None) -> Part:
    return Part(parameters=ResourceParameters(id_short="Parameters", parameter={"Dimensions": Dimensions.of(
                    {name: (length, *_LENGTHS[name]) for name, length in size.items()})}) if size else None,
                id_short=aas_id.rsplit("/", 1)[-1], id=aas_id, asset_type=f"{PART_ASSET_TYPE}/{kind}", display_name={"en": text},
                nameplate=PartNameplate(ManufacturerName=ManufacturerName(value={"en": "Not specified"}),
                                        ModelNameOfProduct=ModelNameOfProduct(value={"en": text})))


def vial_19x65() -> Part:
    """The big vial, for a stopper and a crimp cap of 13 mm: its neck is as ISO 8362-1 has it for those, its body is of no ISO size."""
    return _part(VIAL_19X65, "Container/Vial", "Glass vial 19 x 65 mm", VIAL_19X65_SIZE)


def vial_12x32() -> Part:
    """The small vial, with a screw thread (very likely 10-425). No product is made with it yet."""
    return _part(VIAL_12X32, "Container/Vial", "Glass vial 12 x 32 mm, screw thread", VIAL_12X32_SIZE)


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


def vial_19x65_lot() -> Lot:
    return Lot.of(vial_19x65(), "A", manufactured="2026-10-01", expires="2028-09-30")


def demo_liquid_lot() -> Lot:
    return Lot.of(demo_liquid(), "A", manufactured="2026-12-01", expires="2027-06-30")


def rubber_stopper_13_lot() -> Lot:
    return Lot.of(rubber_stopper_13(), "A", manufactured="2026-10-01", expires="2028-09-30")


def crimp_cap_13_lot() -> Lot:
    return Lot.of(crimp_cap_13(), "A", manufactured="2026-10-01", expires="2028-09-30")


PART_FACTORIES = {"vial19x65": vial_19x65, "vial12x32": vial_12x32, "demoLiquid": demo_liquid, "rubberStopper13": rubber_stopper_13, "crimpCap13": crimp_cap_13,
                  "dualChamberBarrel": dual_chamber_barrel, "compoundA": compound_a, "compoundB": compound_b,
                  "middleStopper": middle_stopper, "endStopper": end_stopper}
LOT_FACTORIES = {"vial19x65LotA": vial_19x65_lot, "demoLiquidLotA": demo_liquid_lot, "rubberStopper13LotA": rubber_stopper_13_lot, "crimpCap13LotA": crimp_cap_13_lot}

__all__ = ["VIAL_19X65", "VIAL_12X32", "VIAL_19X65_SIZE", "VIAL_12X32_SIZE", "vial_12x32", "DEMO_LIQUID", "RUBBER_STOPPER_13", "CRIMP_CAP_13", "VIAL_19X65_LOT", "DEMO_LIQUID_LOT", "RUBBER_STOPPER_13_LOT",
           "CRIMP_CAP_13_LOT", "vial_19x65", "demo_liquid", "rubber_stopper_13", "crimp_cap_13", "vial_19x65_lot", "demo_liquid_lot",
           "rubber_stopper_13_lot", "crimp_cap_13_lot", "DUAL_CHAMBER_BARREL", "COMPOUND_A", "COMPOUND_B", "MIDDLE_STOPPER", "END_STOPPER",
           "dual_chamber_barrel", "compound_a", "compound_b", "middle_stopper", "end_stopper", "PART_FACTORIES", "LOT_FACTORIES"]
