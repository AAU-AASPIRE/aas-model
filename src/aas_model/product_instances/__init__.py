"""Concrete product types of the example line; every call returns a newly authored instance."""

from .dual_chamber import dual_chamber, dual_chamber_syringe
from .vial_2ml import vial_2ml

PRODUCT_FACTORIES = {"vial2mL": vial_2ml, "dualChamberSyringe": dual_chamber_syringe}

__all__ = ["dual_chamber", "dual_chamber_syringe", "vial_2ml", "PRODUCT_FACTORIES"]
