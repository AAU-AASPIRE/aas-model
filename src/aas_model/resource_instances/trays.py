"""The trays the line's robots load from and unload into (plan D51 (2), vocabulary 0.22): the input tray at the loading
station, the good and the reject tray at the unloading station. Which tray is an order's source, good destination and
reject place the order (the batch) says; where each is mounted is its own (MountedAt, asserted)."""

from aas_model.constants import BASE_URL
from aas_model.resource_template.modules import lab_nameplate
from aas_model.resource_template.resources import Tray
from aas_model.submodel_templates.knowledge import StateVariableInitial

LOADING_STATION = f"{BASE_URL}/aas/LoadingStationAAS"
UNLOADING_STATION = f"{BASE_URL}/aas/UnloadingStationAAS"


def tray(identity: str, text: str, station: str) -> Tray:
    resource = Tray(id_short=identity, id=f"{BASE_URL}/aas/{identity}", nameplate=lab_nameplate(text))
    resource.variables.Knowledge.variable["MountedAt"].Initial = StateVariableInitial(value=station, value_type="xs:anyURI")
    return resource


def input_tray() -> Tray:
    return tray("InputTrayAAS", "Tray of empty vials at the loading station", LOADING_STATION)


def good_tray() -> Tray:
    return tray("GoodTrayAAS", "Tray of finished vials at the unloading station", UNLOADING_STATION)


def reject_tray() -> Tray:
    return tray("RejectTrayAAS", "Tray of rejected vials at the unloading station", UNLOADING_STATION)


TRAYS = (input_tray, good_tray, reject_tray)
