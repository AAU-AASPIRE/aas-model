"""Process AASs of the example line; every call returns a newly authored instance."""

from aas_model.product_instances.vial_2ml import vial_2ml

from .filling_slice import LINE_ID, filling_slice
from .from_product import NotPlannable, process_from_product, process_id


def vial_2ml_process():
    """The vial's Process AAS on the line, from its Bill of Process (D52): one node per step, not yet planned."""
    return process_from_product(vial_2ml(), LINE_ID)


# Exported as examples. The vial's Process AAS is not: unplanned, its steps are bound to nothing (graph.binding).
PROCESS_FACTORIES = {"fillingSlice": filling_slice}

__all__ = ["filling_slice", "vial_2ml_process", "process_from_product", "process_id", "NotPlannable", "PROCESS_FACTORIES"]
