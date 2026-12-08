"""Process AASs of the example line; every call returns a newly authored instance."""

from .filling_slice import filling_slice

PROCESS_FACTORIES = {"fillingSlice": filling_slice}

__all__ = ["filling_slice", "PROCESS_FACTORIES"]
