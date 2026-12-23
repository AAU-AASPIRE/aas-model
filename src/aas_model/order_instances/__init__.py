"""Orders of the example line; every call returns a newly authored instance."""

from .vial_2ml_order import vial_2ml_order

ORDER_FACTORIES = {"vial2mLOrder": vial_2ml_order}

__all__ = ["vial_2ml_order", "ORDER_FACTORIES"]
