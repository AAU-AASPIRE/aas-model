"""A dual-chamber syringe: two compounds kept apart by a stopper between them, and a second one that closes the syringe. A product
that is filled twice and stoppered twice, each time with another part (plan D91).

What is in a unit follows from its bill of material (``lab:Incorporated``), so its steps need no capability of their own: the two
fillings require ``lab:Filling``, the two stopperings ``lab:Stoppering``, each with its values and the entry of the bill of material it
puts in. The first stopper leaves the syringe open (``lab:Closes`` false), the second closes it. That the first stopper goes in between
the two compounds is the order of the steps, which no bill of material says.

``dual_chamber`` makes the product of the parts it is given; the parts named here are made up, as are the dimensions, volumes and
tolerances: no such syringe is made on the line. The compound in front is often freeze-dried before the second is filled in; that
would be a step of its own between them."""

from __future__ import annotations

from typing import NamedTuple, Optional

from aas_pydantic import Capability, Key, ModelReference, Qualifier
from aas_pydantic.submodel_templates.capability_description import PropertyProperty, PropertyRange
from aas_pydantic.submodel_templates.nameplate import (
    CodeOfProduct, ModelNameOfProduct, OrderCodeOfProduct, ProductTypeId,
)

from aas_model.constants import BASE_URL, LAB, SYRINGE_PRODUCT_TYPE
from aas_model.part_instances import COMPOUND_A, COMPOUND_B, DUAL_CHAMBER_BARREL, END_STOPPER, MIDDLE_STOPPER
from aas_model.product_template import (
    BillOfMaterial, LiquidProduct, PartQuantity, PartQuantityUnit, ProductEntry, ProductNameplate, ProductPart, plan_id,
)
from aas_model.required_posts import components, with_posts
from aas_model.submodel_templates.capability_description import (
    ModuleCapabilityContainer, ModuleCapabilityDescription, ModuleCapabilitySet, StatedProperty, StatedPropertySet, role,
)
from aas_model.submodel_templates.knowledge import Knowledge, StateVariableInitial
from aas_model.submodel_templates.product import process_parameters as pp, production_sequence as ps
from aas_model.submodel_templates.variables import Variables

SMC = "SubmodelElementCollection"
IDTA_CAPABILITY = "https://admin-shell.io/idta/CapabilityDescription/Capability/1/0"
NUMBER, BOOLEAN = "xs:double", "xs:boolean"


class Value(NamedTuple):
    """What a step requires of a property: one value, or a range (``most``)."""
    value: str
    type: str = "xs:string"
    unit: str = ""
    most: Optional[str] = None


class Step(NamedTuple):
    name: str
    capability: str
    text: str
    seconds: int
    puts_in: Optional[str]                      # the entry of the bill of material
    requires: dict[str, Value]


def _qualified(unit: str) -> list:
    return [Qualifier(type_="Unit", value=unit, kind="ConceptQualifier")] if unit else []


def _stated(name: str, v: Value) -> StatedProperty:
    given = dict(value_type=v.type, supplemental_semantic_ids=[f"{LAB}{name}"], qualifiers=_qualified(v.unit))
    if v.most is not None:
        return StatedProperty(PropertyRange={"Value": PropertyRange(min=v.value, max=v.most, **given)})
    return StatedProperty(PropertyProperty={"Value": PropertyProperty(value=v.value, **given)})


def dual_chamber(name: str, text: str, container: str, compounds: tuple[str, str], stoppers: tuple[str, str], *,
                 container_type: str = "syringe", grasp: str = "10.0", stopper: str = "8.0", volumes: tuple[str, str] = ("0.5", "1.0"),
                 inner: str = "8.0", bottom: str = "1.0", rim: str = "50.0", asset_type: str = SYRINGE_PRODUCT_TYPE) -> LiquidProduct:
    """The product ``name``, made of the parts ``container``, ``compounds`` (front, rear) and ``stoppers`` (middle, end; the ids of their
    AASs, which may be the same part twice). The dimensions are mm, the ``volumes`` mL."""
    aas = f"{BASE_URL}/aas/{name}"
    shell = Key(type_="AssetAdministrationShell", value=aas)
    processes = (Key(type_="Submodel", value=f"{aas}/submodels/ProcessParameters"), Key(type_=SMC, value="Processes"))
    bill = (Key(type_="Submodel", value=f"{aas}/submodels/HierarchicalStructures"), Key(type_="Entity", value="EntryNode"))
    required = (Key(type_="Submodel", value=f"{aas}/submodels/CapabilityDescription"), Key(type_=SMC, value="RequiredCapabilities"))
    capability = lambda step: ModelReference(key=(*required, Key(type_=SMC, value=step), Key(type_="Capability", value="Capability")))  # noqa: E731

    held = {"ContainerType": Value(container_type), "GraspDiameter": Value(grasp, NUMBER, "mm")}

    def filling(step: str, entry: str, where: str, volume: str) -> Step:
        v = float(volume)
        return Step(step, "Filling", f"Fill {volume} mL into the {where} chamber", 10, entry, {
            **held, "FillVolume": Value(volume, NUMBER, "mL"), "AbsoluteFillError": Value("0.0", NUMBER, "mL", "0.1"),
            "Density": Value("1.0", NUMBER, "g/mL"), "FillWeight": Value(f"{v - 0.1:.1f}", NUMBER, "g", f"{v + 0.1:.1f}")})

    def stoppering(step: str, entry: str, says: str, closes: bool) -> Step:
        return Step(step, "Stoppering", says, 5, entry, {
            **held, "StopperDiameter": Value(stopper, NUMBER, "mm"), "Closes": Value(str(closes).lower(), BOOLEAN)})
    steps = [
        filling("FrontFilling", "FrontCompound", "front", volumes[0]),
        stoppering("MiddleStoppering", "MiddleStopper", "Press the middle stopper in above the front compound", False),
        filling("RearFilling", "RearCompound", "rear", volumes[1]),
        stoppering("EndStoppering", "EndStopper", "Close the container with the end stopper", True),
        Step("Inspection", "Inspection", "Inspect the closed container and decide whether it passes", 3, None,
             {**held, "InspectionMethod": Value("vision")}),
    ]
    parts = {"Container": (container, "1.0", "piece"), "FrontCompound": (compounds[0], volumes[0], "mL"),
             "MiddleStopper": (stoppers[0], "1.0", "piece"), "RearCompound": (compounds[1], volumes[1], "mL"),
             "EndStopper": (stoppers[1], "1.0", "piece")}

    def uses(i: int, step: Step) -> dict:
        entry = lambda e: pp.MaterialReference(value=ModelReference(key=(*bill, Key(type_="Entity", value=e))))   # noqa: E731
        found = {"Container": pp.MaterialUse(MaterialReference=entry("Container"), Role=pp.Role(value="workpiece"),
                                             Quantity=pp.Quantity(value="1.0"), Unit=pp.Unit(value="piece"))} if i == 0 else {}
        if step.puts_in:
            _, amount, unit = parts[step.puts_in]
            found[step.puts_in] = pp.MaterialUse(MaterialReference=entry(step.puts_in), Role=pp.Role(value="incorporated"),
                                                 Quantity=pp.Quantity(value=amount), Unit=pp.Unit(value=unit))
        return found
    parameters = pp.ProcessParameters(id_short="ProcessParameters", Processes=pp.Processes(Process={
        s.name: pp.Process(
            ProcessId=pp.ProcessId(value=s.name), ProcessName=pp.ProcessName(value=s.name),
            ProcessDescription=pp.ProcessDescription(value={"en": s.text}),
            PlannedProcessTime=pp.PlannedProcessTime(value=f"PT{s.seconds}S"),
            ProductParameters=pp.ProductParameters(Parameter={
                n: pp.Parameter(semantic_id=f"{LAB}{n}", value=v.value, value_type=v.type, qualifiers=_qualified(v.unit))
                for n, v in s.requires.items() if v.most is None and n not in ("Density", "Closes")}),
            ProcessParameters=pp.ProcessParameterGroup(), ResourceParameters=pp.ResourceParameters(),
            ProcessBoM=pp.ProcessBoM(MaterialUse=uses(i, s)), RequiredCapability=pp.RequiredCapability(value=capability(s.name)))
        for i, s in enumerate(steps)}))

    known = LiquidProduct.knowledge()
    for prop, value in (("InnerDiameter", inner), ("InnerBottomHeight", bottom), ("RimHeight", rim)):
        known[prop].Initial = StateVariableInitial(value=value, value_type=NUMBER)
    return LiquidProduct(
        id_short=name, id=aas, asset_type=asset_type, description=text, display_name={"en": text},
        nameplate=ProductNameplate(
            ProductTypeId=ProductTypeId(value=aas), ModelNameOfProduct=ModelNameOfProduct(value={"en": text}),
            CodeOfProduct=CodeOfProduct(value=name), OrderCodeOfProduct=OrderCodeOfProduct(value=name.upper())),
        hierarchical_structures=BillOfMaterial(EntryNode=ProductEntry(display_name={"en": text}, global_asset_id=aas, Node={
            entry: ProductPart(display_name={"en": entry}, entity_type="SelfManagedEntity", global_asset_id=part,
                               Quantity=PartQuantity(value=amount), QuantityUnit=PartQuantityUnit(value=unit))
            for entry, (part, amount, unit) in parts.items()})),
        process_parameters=parameters,
        capability_description=ModuleCapabilityDescription(id_short="CapabilityDescription", CapabilitySet={
            "RequiredCapabilities": ModuleCapabilitySet(CapabilityContainer=with_posts(aas, "RequiredCapabilities", {
                s.name: ModuleCapabilityContainer(
                    Capability=Capability(semantic_id=IDTA_CAPABILITY, supplemental_semantic_ids=[f"{LAB}{s.capability}"],
                                          qualifiers=[role("Required")]),
                    PropertySet={"PropertySet": StatedPropertySet(PropertyContainer={n: _stated(n, v) for n, v in s.requires.items()})})
                for s in steps}, unit_type="LiquidProduct", puts_in=components(parameters)))}),
        production_sequence=ps.ProductionSequence(
            id_short="ProductionSequence", id=plan_id(aas), PlanSchema=ps.PlanSchema(value="production-sequence/2.0"),
            Revision=ps.Revision(value="1"), SequenceId=ps.SequenceId(value="product"), Name=ps.Name(value=text),
            Role=ps.Role(value="Primary"), Subject=ps.Subject(value=ModelReference(key=(shell,))),
            Steps=ps.Steps(Step={f"Step_{i:04d}": ps.Step(
                NodeId=ps.NodeId(value=s.name), Kind=ps.Kind(value="step"), Name=ps.Name(value=s.name), Order=ps.Order(value=str(i)),
                ProcessOwner=ps.ProcessOwner(value=ModelReference(key=(shell,))),
                ProcessReference=ps.ProcessReference(value=ModelReference(key=(*processes, Key(type_=SMC, value=s.name)))),
                RequiredCapabilities=ps.RequiredCapabilities(RequiredCapability={s.name: ps.RequiredCapability(value=capability(s.name))}))
                for i, s in enumerate(steps)})),
        variables=Variables(id_short="Variables", Knowledge=Knowledge(variable=known)),
    )


def dual_chamber_syringe() -> LiquidProduct:
    return dual_chamber("DualChamberSyringe", "Dual-chamber syringe", DUAL_CHAMBER_BARREL, (COMPOUND_A, COMPOUND_B),
                        (MIDDLE_STOPPER, END_STOPPER))
