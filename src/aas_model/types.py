"""The Type AASs (D39): one AAS of kind Type per kind of resource, product and process that has a type, built from its
pydantic type, with ``SMT/Cardinality`` on its submodels and elements, its asset type the kind's class (ontologies,
``Vocabulary/types.ttl``) and ``derivedFrom`` the Type AAS of the kind above it.

The tree follows the ontology, not Python's inheritance: each ``TypeSpec`` names its parent. A type marks mandatory
(``One``) what every AAS of its kind holds: its parent's mandatory elements, and the paths it adds (``mandatory``), with
everything above them; whatever else it has is ``ZeroToOne``, an item of a list has none. A derived AAS (an instance,
or the type of a kind below) conforms when it holds every element its parent marks mandatory at the same idShortPath
with the same semanticId (``aas_model.conformance``). Protocol is no kind: a type's interface and mapping submodels
are empty, and what is mandatory of them is that they are there.

Each type is published as ``<TYPE_AAS><Name>`` (idShort ``<Name>Type``) and exported with the examples
(``examples/aas/types/``). Kinds without a type of their own (LinearAxis, VialProduct, …) have their
instances derived from the type of the kind above them.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Iterator, Optional

from aas_pydantic import AAS
from aas_pydantic.submodel_templates.hierarchical_structures import EntryNode
from basyx.aas import model
from basyx.aas.model import DictIdentifiableStore, Identifiable

from aas_model.builder import build_from_model
from aas_model.constants import (
    COMPONENT_TYPE, LIQUID_PRODUCT_TYPE, MODULE_TYPE, PART_ASSET_TYPE, PLANAR_TABLE_TYPE, PROCESS_ASSET_TYPE,
    PRODUCT_ASSET_TYPE, PRODUCTION_LINE_TYPE, PRODUCTION_SYSTEM_TYPE, RESOURCE_TYPE, SHUTTLE_ASSET_TYPE, SOFTWARE_TYPE,
    SYSTEM_TYPE, NEST_TYPE, BIN_TYPE, OPERATOR_TYPE, TYPE_AAS,
)
from aas_model.process_template import Process
from aas_model.product_template import LiquidProduct, Part, Product
from aas_model.resource_template import resources as r
from aas_model.resource_template.modules import Component, Module
from aas_model.resource_template.operator import Operator
from aas_model.resource_template.operational import MODULE_CONTROL, ModuleControlCapabilities
from aas_model.submodel_templates.aid import DmpAssetInterfacesDescription
from aas_model.submodel_templates.capability_description import ModuleCapabilityDescription
from aas_model.submodel_templates.hierarchical_structures import ResourceHierarchicalStructures
from aas_model.submodel_templates.knowledge import Knowledge
from aas_model.submodel_templates.process import bindings as b, process_information as pi, validation as v
from aas_model.submodel_templates.skills import MODULE_CONTROL as MODULE_CONTROL_SKILL, ModuleSkill, ModuleSkills
from aas_model.submodel_templates.variables import Variables

CARDINALITY = "https://admin-shell.io/SubmodelTemplates/Cardinality/1/0"
MANDATORY = ("One", "OneToMany")


def type_id(name: str) -> str:
    """The id of the Type AAS of the kind ``name``."""
    return f"{TYPE_AAS}{name}"


@dataclass(frozen=True)
class TypeSpec:
    """A kind with a type: its name, its class (the asset type), the type above it, how its content is made (its
    pydantic type's defaults, given an id and an idShort), and the idShortPaths it makes mandatory beyond its parent's
    (``Submodel/Element/…``, a submodel by its idShort)."""
    name: str
    kind: str
    parent: Optional[str]
    make: Callable[..., AAS]
    mandatory: tuple = ()


# ── What the types share ────────────────────────────────────────────────────────────────────────────────────────────

# What a resource under module control holds (a module, a shuttle): the submodels its interface lives in, the skills
# Occupy and Release, the capabilities they realize (Occupying, Releasing: the type-level terms, D32) and who it serves.
MODULE_CONTROL_PATHS = (
    "Nameplate", "AssetInterfacesDescription", "AssetInterfacesMappingConfiguration",
    "Skills/Occupy", "Skills/Release",
    f"CapabilityDescription/{MODULE_CONTROL}/Occupying", f"CapabilityDescription/{MODULE_CONTROL}/Releasing",
    "Variables/Knowledge/OccupiedBy", "Variables/Knowledge/PackMLState", "Variables/Knowledge/UnitMode",
)


def _module_control_skills() -> ModuleSkills:
    """Occupy and Release as a type has them: the skill and its kind; how it is invoked is the instance's interface."""
    return ModuleSkills(id_short="Skills", Skill={
        name: ModuleSkill(supplemental_semantic_ids=[MODULE_CONTROL_SKILL]) for name in ("Occupy", "Release")})


def _no_protocol() -> dict:
    """An interface description without an interface, and no mappings: protocol is the instance's."""
    return {"asset_interfaces_description": DmpAssetInterfacesDescription(id_short="AssetInterfacesDescription")}


def _own_structures() -> ResourceHierarchicalStructures:
    """A bill of material with the asset itself as entry node and no parts: what an instance fills in."""
    return ResourceHierarchicalStructures(ArcheType="OneDown", EntryNode=EntryNode(global_asset_id="{aas_id}"))


def _module(cls=Module, **kwargs) -> Callable[..., AAS]:
    def make(**ids) -> AAS:
        content = cls(**ids, **{**_no_protocol(), "skills": _module_control_skills(), **kwargs})
        if getattr(content, "hierarchical_structures", None) is None:
            content.hierarchical_structures = _own_structures()
        if content.capability_description is None:
            content.capability_description = ModuleCapabilityDescription(id_short="CapabilityDescription")
        if MODULE_CONTROL not in content.capability_description.CapabilitySet:
            content.capability_description.CapabilitySet[MODULE_CONTROL] = ModuleControlCapabilities(
                id_short=MODULE_CONTROL)
        if content.variables is None or content.variables.Knowledge is None:
            content.variables = content.variables or Variables(id_short="Variables")
            content.variables.Knowledge = Knowledge(variable={"OccupiedBy": r.occupied_by(), **r.readiness()})
        return content
    return make


def _system(cls=r.System) -> Callable[..., AAS]:
    return lambda **ids: cls(**ids, hierarchical_structures=_own_structures(), **_no_protocol())


def _product(cls) -> Callable[..., AAS]:
    return lambda **ids: cls(**ids, variables=Variables(id_short="Variables",
                                                        Knowledge=Knowledge(variable=cls.knowledge())))


def _process(**ids) -> AAS:
    return Process(
        **ids,
        process_information=pi.ProcessInformation(
            id_short="ProcessInformation", Product=pi.Product(), Line=pi.Line(), Recipe=pi.Recipe(),
            RecipeRevision=pi.RecipeRevision(value="0"), Status=pi.Status(value="Draft")),
        bindings=b.ProcessBindings(id_short="Bindings"),
        validation=v.Validation(id_short="Validation", Result=v.Result(value=""), CheckedBy=v.CheckedBy(value="")))


def _offered(capability: str) -> str:
    return f"CapabilityDescription/OfferedCapabilities/{capability}"


MODULES = {
    "StopperingModule": (r.StopperingModule, ("Stoppering",)),
    "CappingModule": (r.CappingModule, ("Capping",)),
    "FillingModule": (r.FillingModule, ("Filling",)),
    "LoadingModule": (r.LoadingModule, ("Loading",)),
    "UnloadingModule": (r.UnloadingModule, ("Unloading",)),
    "RejectingModule": (r.RejectingModule, ("Rejecting",)),
    "InspectionModule": (r.InspectionModule, ("Inspection",)),
}

# A person takes and leaves a task as a module does (D63), but has no PackML state or mode: whether they take tasks.
OPERATOR_PATHS = (
    *(p for p in MODULE_CONTROL_PATHS if not p.endswith(("Nameplate", "PackMLState", "UnitMode"))),
    "Variables/Knowledge/Available",
)

SHUTTLE_PATHS = (
    *MODULE_CONTROL_PATHS,
    "Variables/Knowledge/Location", "Variables/Knowledge/X", "Variables/Knowledge/Y", "Variables/Knowledge/Yaw", "Variables/Knowledge/Landed",
    "Variables/Knowledge/KeepsPlace",
    "Variables/Measurements/Coordinates/Mover", "Variables/Measurements/Coordinates/Mount",
    "Variables/Measurements/Coordinates/Mount/RelativeTo",
)


# ── The types, parents first ────────────────────────────────────────────────────────────────────────────────────────

TYPES: Dict[str, TypeSpec] = {spec.name: spec for spec in (
    TypeSpec("Resource", RESOURCE_TYPE, None, lambda **ids: r.Resource(**ids, **_no_protocol())),
    TypeSpec("Module", MODULE_TYPE, "Resource", _module(),
             (*MODULE_CONTROL_PATHS, "HierarchicalStructures")),
    *(TypeSpec(name, f"{MODULE_TYPE}/{name}", "Module", _module(cls),
               tuple(_offered(capability) for capability in capabilities))
      for name, (cls, capabilities) in MODULES.items()),
    TypeSpec("Component", COMPONENT_TYPE, "Resource", lambda **ids: Component(**ids), ("Skills",)),
    TypeSpec("Shuttle", SHUTTLE_ASSET_TYPE, "Resource",
             lambda **ids: r.Shuttle(**ids, **_no_protocol(), skills=_module_control_skills()), SHUTTLE_PATHS),
    TypeSpec("PlanarShuttle", f"{SHUTTLE_ASSET_TYPE}/PlanarShuttle", "Shuttle",
             lambda **ids: r.PlanarShuttle(**ids, **_no_protocol(), skills=_module_control_skills()),
             tuple(f"CapabilityDescription/AuxiliaryCapabilities/{c}" for c in ("MoveToPosition", "Landing", "Levitating", "Dismissing"))),
    TypeSpec("Nest", NEST_TYPE, "Resource", lambda **ids: r.Nest(**ids, **_no_protocol()),
             ("Variables/Knowledge/MountedAt", "Variables/Knowledge/NestPurpose")),
    TypeSpec("Bin", BIN_TYPE, "Resource", lambda **ids: r.Bin(**ids, **_no_protocol()), ("Variables/Knowledge/MountedAt",)),
    TypeSpec("Operator", OPERATOR_TYPE, "Resource",
             lambda **ids: Operator(**ids, **_no_protocol(), skills=_module_control_skills()), OPERATOR_PATHS),
    TypeSpec("System", SYSTEM_TYPE, "Resource", _system(), ("HierarchicalStructures",)),
    TypeSpec("ProductionSystem", PRODUCTION_SYSTEM_TYPE, "System", _system()),
    TypeSpec("ProductionLine", PRODUCTION_LINE_TYPE, "System", _system(r.ProductionLine)),
    TypeSpec("PlanarTable", PLANAR_TABLE_TYPE, "System", _system(r.PlanarTable),
             ("Variables/Measurements/Coordinates/TableBase",)),
    TypeSpec("SoftwareResource", SOFTWARE_TYPE, "Resource", lambda **ids: r.SoftwareResource(**ids, **_no_protocol())),
    TypeSpec("Product", PRODUCT_ASSET_TYPE, None, _product(Product),
             ("Nameplate", "HierarchicalStructures", "ProcessParameters", "Variables/Knowledge/HeldBy")),
    TypeSpec("LiquidProduct", LIQUID_PRODUCT_TYPE, "Product", _product(LiquidProduct),
             tuple(f"Variables/Knowledge/{name}" for name in LiquidProduct.knowledge() if name != "HeldBy")),
    TypeSpec("Part", PART_ASSET_TYPE, None, lambda **ids: Part(**ids), ("Nameplate",)),
    TypeSpec("Process", PROCESS_ASSET_TYPE, None, _process, ("ProcessInformation", "Bindings", "Validation")),
)}


def mandatory_paths(name: str) -> tuple:
    """The idShortPaths the type of ``name`` makes mandatory: its parent's and its own, with everything above them."""
    spec = TYPES[name]
    own = (*(mandatory_paths(spec.parent) if spec.parent else ()), *spec.mandatory)
    closed = []
    for path in own:
        parts = path.split("/")
        for n in range(1, len(parts) + 1):
            prefix = "/".join(parts[:n])
            if prefix not in closed:
                closed.append(prefix)
    return tuple(closed)


def content(name: str) -> AAS:
    """The pydantic AAS of the type of ``name``: its content, its ids, its kind's class and its parent type."""
    spec = TYPES[name]
    made = spec.make(id_short=f"{name}Type", id=type_id(name))
    made.asset_type = spec.kind
    made.derived_from = type_id(spec.parent) if spec.parent else ""
    return made


def build_type(name: str) -> DictIdentifiableStore[Identifiable]:
    """The Type AAS of ``name`` as a BaSyx store: kind Type, ``SMT/Cardinality`` on every submodel and element."""
    store = build_from_model(content(name))
    required = set(mandatory_paths(name))
    shell = next(obj for obj in store if isinstance(obj, model.AssetAdministrationShell))
    shell.asset_information.asset_kind = model.AssetKind.TYPE
    found = set()
    for submodel in (obj for obj in store if isinstance(obj, model.Submodel)):
        for path, element in _walk(submodel, submodel.id_short):
            _cardinality(element, "One" if path in required else "ZeroToOne")
            found.add(path)
    missing = sorted(required - found)
    if missing:
        raise ValueError(f"the type {name} lacks what it makes mandatory: {missing}")
    return store


def _walk(element, path: str) -> Iterator[tuple]:
    """An element and everything below it reached by idShort (collections, entities), with its idShortPath. A list's
    items have no idShort (AASd-120), so a list is a leaf."""
    yield path, element
    if isinstance(element, model.Submodel):
        children = element.submodel_element
    elif isinstance(element, model.SubmodelElementCollection):
        children = element.value
    elif isinstance(element, model.Entity):
        children = element.statement
    else:
        return
    for child in children:
        yield from _walk(child, f"{path}/{child.id_short}")


def _cardinality(element, value: str) -> None:
    for qualifier in [q for q in element.qualifier if q.type == "SMT/Cardinality"]:
        element.qualifier.remove(qualifier)
    element.qualifier.add(model.Qualifier(
        "SMT/Cardinality", model.datatypes.String, value,
        kind=model.QualifierKind.TEMPLATE_QUALIFIER,
        semantic_id=model.ExternalReference((model.Key(model.KeyTypes.GLOBAL_REFERENCE, CARDINALITY),))))
