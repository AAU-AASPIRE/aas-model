"""The parts of the example line's product; every call returns a newly authored instance. A part is a kind of thing (kind
Type), named by the product's bill of material and by what a holder holds (``lab:Material``)."""

from __future__ import annotations

from aas_model.constants import BASE_URL, PART_ASSET_TYPE
from aas_model.product_template.asset import Part, PartNameplate
from aas_pydantic.submodel_templates.nameplate import ManufacturerName, ModelNameOfProduct

# A part's asset is its AAS's id, as every asset of the lab.
VIAL_2R = f"{BASE_URL}/aas/Vial2R"
DEMO_LIQUID = f"{BASE_URL}/aas/DemoLiquid"
RUBBER_STOPPER_13 = f"{BASE_URL}/aas/RubberStopper13"
CRIMP_CAP_13 = f"{BASE_URL}/aas/CrimpCap13"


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


PART_FACTORIES = {"vial2R": vial_2r, "demoLiquid": demo_liquid, "rubberStopper13": rubber_stopper_13, "crimpCap13": crimp_cap_13}

__all__ = ["VIAL_2R", "DEMO_LIQUID", "RUBBER_STOPPER_13", "CRIMP_CAP_13", "vial_2r", "demo_liquid", "rubber_stopper_13",
           "crimp_cap_13", "PART_FACTORIES"]
