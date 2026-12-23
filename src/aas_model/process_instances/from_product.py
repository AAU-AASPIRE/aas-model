"""The Process AAS a product type's Bill of Process gives on a line, before planning (plan D49, D52; execution model 17).

One process per step of the product's Production Sequence, each refining that step and requiring its capability, in the
sequence's order: the recipe as the product states it, no line's logistics in it. The planner's exporter replaces them
with the processes that carry the steps out on the line, flat (D54): the value-adding ones, still refining their steps,
and those the resources need (loads, moves, Occupying and Releasing), with the branches of the outcomes. One Process AAS
per product type and line (D52 (5): the master recipe); an order binds its units to it.

    process = process_from_product(vial_2ml(), line_id=LINE_ID)
"""

from __future__ import annotations

from aas_pydantic import Key, ModelReference

from aas_model.constants import BASE_URL
from aas_model.process_template import Process
from aas_model.submodel_templates.process import process_information as pi, validation as v
from aas_model.submodel_templates.process_structure import (
    MAIN, GraphProcess, NodeRequiredCapability, Processes, ProcessStructure, ProcessStructures, Refines, precedes, precedes_set,
    PROCESS_STRUCTURES_SUBMODEL_ID,
)

REQUIRED = "RequiredCapabilities"
SMC = "SubmodelElementCollection"


class NotPlannable(ValueError):
    """The product's Production Sequence has what the generator does not take yet."""


def process_id(product_id: str) -> str:
    """The Process AAS's id: the product's with ``Process`` after it."""
    return f"{product_id.removesuffix('AAS')}Process"


def _shell(aas_id: str) -> ModelReference:
    return ModelReference(key=(Key(type_="AssetAdministrationShell", value=aas_id),))


def _required(product, reference: ModelReference):
    """The product's RequiredCapability a step's reference names (``…/RequiredCapabilities/<name>/Capability``)."""
    keys = [k.value for k in reference.key]
    if REQUIRED not in keys:
        raise NotPlannable(f"{'/'.join(keys)}: not one of the product's RequiredCapabilities")
    name = keys[keys.index(REQUIRED) + 1]
    return product.capability_description.CapabilitySet[REQUIRED].CapabilityContainer[name]


def _steps(sequence) -> list[tuple[str, str, object]]:
    """The steps in order: (their idShort in Steps, NodeId, the Step). Only steps one after another (kind ``step``)."""
    found = []
    for key, step in sequence.Steps.Step.items():
        kind = step.Kind.value if step.Kind is not None else "step"
        if kind != "step":
            raise NotPlannable(f"{key}: a {kind} node; the generator takes only steps one after another yet")
        order = float(step.Order.value or 0) if step.Order is not None else 0.0
        node = step.NodeId.value if step.NodeId is not None and step.NodeId.value else key     # as the planner reads it
        found.append((order, key, node, step))
    orders = [o for o, *_ in found]
    if len(set(orders)) != len(orders):
        raise NotPlannable("two steps share an Order: steps side by side are not generated yet")
    names = [node for _, _, node, _ in found]
    if len(set(names)) != len(names):
        raise NotPlannable(f"two steps share a NodeId: {sorted({n for n in names if names.count(n) > 1})}")
    return [(key, node, step) for _, key, node, step in sorted(found, key=lambda f: f[0])]


def _refines(sequence_id: str, key: str) -> Refines:
    """The Production Sequence step a node realises."""
    return Refines(value=ModelReference(key=(Key(type_="Submodel", value=sequence_id), Key(type_=SMC, value="Steps"),
                                             Key(type_=SMC, value=key))))


def _asset(product, name: str) -> str:
    """The product type's asset: its bill of material's entry, else ``assets/<name>``."""
    structures = getattr(product, "hierarchical_structures", None)
    entry = getattr(structures, "EntryNode", None)
    return getattr(entry, "global_asset_id", None) or f"{BASE_URL}/assets/{name}"


def process_from_product(product, line_id: str) -> Process:
    """The Process AAS of ``product`` (a product type's AAS, as aas-model builds it) on the line ``line_id``."""
    sequence = product.production_sequence
    if sequence is None:
        raise NotPlannable(f"{product.id_short}: no Production Sequence")
    aas_id = process_id(product.id)
    name = product.id_short.removesuffix("AAS")
    nodes = {}
    for key, node, step in _steps(sequence):
        references = list(step.RequiredCapabilities.RequiredCapability.values()) if step.RequiredCapabilities else []
        if len(references) != 1:
            raise NotPlannable(f"{node}: requires {len(references)} capabilities; a leaf requires one")
        capability = _required(product, references[0].value).Capability
        nodes[node] = GraphProcess(
            display_name={"en": step.Name.value if step.Name is not None else node},
            RequiredCapability=NodeRequiredCapability(Capability=capability), Refines=_refines(sequence.id, key))
    order = list(nodes)
    return Process(
        id_short=f"{name}Process", id=aas_id, display_name={"en": f"Make {name} on the line"},
        specific_asset_ids={"product": _asset(product, name), "line": line_id},
        process_information=pi.ProcessInformation(
            id_short="ProcessInformation", Product=pi.Product(value=_shell(product.id)), Line=pi.Line(value=_shell(line_id)),
            Recipe=pi.Recipe(), RecipeRevision=pi.RecipeRevision(value="0"), Status=pi.Status(value="Draft")),
        validation=v.Validation(id_short="Validation", Result=v.Result(value=""), CheckedBy=v.CheckedBy(value="")),
        process_structures=structures(PROCESS_STRUCTURES_SUBMODEL_ID.replace("{aas_id}", aas_id), nodes, order))


def structures(submodel_id: str, nodes: dict, order: list) -> ProcessStructures:
    """The ProcessStructures with one structure: the steps ``nodes`` (name -> process) one after another in ``order``."""
    return ProcessStructures(id=submodel_id, ProcessStructure={MAIN: ProcessStructure(
        Processes=Processes(Process=nodes),
        Precedes=precedes_set({f"Precedes_{k:02d}": precedes(a, b_, submodel_id=submodel_id)
                               for k, (a, b_) in enumerate(zip(order, order[1:]))}))})


__all__ = ["NotPlannable", "process_from_product", "process_id"]
