"""The nests the line's robots load from and unload into (plan D51 (2), vocabulary 0.22): the input nest at the loading
station, the good and the reject nest at the unloading station. Which nest is an order's source, good destination and
reject place the order (the batch) says; where each is mounted is its own (MountedAt, asserted)."""

from aas_model.constants import BASE_URL
from aas_model.resource_template.modules import lab_nameplate
from aas_model.resource_template.resources import Nest
from aas_model.submodel_templates.knowledge import StateVariableInitial

LOADING_STATION = f"{BASE_URL}/aas/LoadingStationAAS"
UNLOADING_STATION = f"{BASE_URL}/aas/UnloadingStationAAS"


def nest(identity: str, text: str, station: str) -> Nest:
    resource = Nest(id_short=identity, id=f"{BASE_URL}/aas/{identity}", nameplate=lab_nameplate(text))
    resource.variables.Knowledge.variable["MountedAt"].Initial = StateVariableInitial(value=station, value_type="xs:anyURI")
    return resource


def input_nest() -> Nest:
    return nest("InputNestAAS", "Nest of empty vials at the loading station", LOADING_STATION)


def good_nest() -> Nest:
    return nest("GoodNestAAS", "Nest of finished vials at the unloading station", UNLOADING_STATION)


def reject_nest() -> Nest:
    return nest("RejectNestAAS", "Nest of rejected vials at the unloading station", UNLOADING_STATION)


NESTS = (input_nest, good_nest, reject_nest)
