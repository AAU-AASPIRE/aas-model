"""The nests the line's robots load from and unload into (plan D51 (2), vocabulary 0.22): the supply nest at the loading
station, the delivery nest at the unloading station; and the bin the rejecting station drops failed vials into
(vocabulary 0.40). They are the stations' (plan D57, vocabulary 0.24): where each is mounted (MountedAt), what it is for there (NestPurpose) and what a supply nest holds (Material, the
part's asset as a product's bill of material names it) are its own, asserted; an order names no nest."""

from aas_model.constants import BASE_URL
from aas_model.resource_template.modules import lab_nameplate
from aas_model.resource_template.resources import Bin, Nest
from aas_model.submodel_templates.knowledge import StateVariableInitial

LAB = "https://smartproductionlab.aau.dk/semantics/"
LOADING_STATION = f"{BASE_URL}/aas/LoadingModule"
UNLOADING_STATION = f"{BASE_URL}/aas/UnloadingModule"
REJECTING_STATION = f"{BASE_URL}/aas/RejectingModule"
VIAL_2R = f"{BASE_URL}/assets/Vial2R"          # the empty 2R glass vial, as the vial's bill of material names it


def nest(identity: str, text: str, station: str, purpose: str, material: str | None = None) -> Nest:
    resource = Nest(id_short=identity, id=f"{BASE_URL}/aas/{identity}", nameplate=lab_nameplate(text))
    knowledge = resource.variables.Knowledge.variable
    knowledge["MountedAt"].Initial = StateVariableInitial(value=station, value_type="xs:anyURI")
    knowledge["NestPurpose"].Initial = StateVariableInitial(value=f"{LAB}{purpose}", value_type="xs:anyURI")
    if material:
        knowledge["Material"].Initial = StateVariableInitial(value=material, value_type="xs:anyURI")
    return resource


def input_nest() -> Nest:
    return nest("InputNest", "Nest of empty vials at the loading station", LOADING_STATION, "Supply", VIAL_2R)


def good_nest() -> Nest:
    return nest("GoodNest", "Nest of finished vials at the unloading station", UNLOADING_STATION, "Delivery")


def reject_bin() -> Bin:
    resource = Bin(id_short="RejectBin", id=f"{BASE_URL}/aas/RejectBin",
                   nameplate=lab_nameplate("Bin of rejected vials at the rejecting station"))
    resource.variables.Knowledge.variable["MountedAt"].Initial = StateVariableInitial(value=REJECTING_STATION, value_type="xs:anyURI")
    return resource


NESTS = (input_nest, good_nest)
