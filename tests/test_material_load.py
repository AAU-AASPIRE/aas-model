"""What a module is loaded with and how much of it is left (vocabulary 0.42): the part, its lot and the amount loaded in the
AAS (Parameters/MaterialLoad), the part and the lot mirrored into the state store, the amount left kept there alone by the
effects of the capability that uses it."""

from __future__ import annotations

import pytest

from aas_model.constants import EXEC_DECREASE, LAB
from aas_model.part_instances import LOT_FACTORIES, PART_FACTORIES
from aas_model.product_instances import PRODUCT_FACTORIES
from aas_model.resource_instances import RESOURCE_FACTORIES
from aas_model.resource_instances.modules import MODULE_FACTORIES
from aas_model.resource_template.resources import StopperingModule
from aas_model.submodel_templates.parameters import MaterialLoad

FACTORIES = {**RESOURCE_FACTORIES, **MODULE_FACTORIES}
# The module, its capability, the step's part in the vial's bill of material.
USES = [("loadingModule", "Loading", "Vial"), ("fillingModule", "Filling", "Liquid"), ("stopperingModule", "Stoppering", "Stopper"),
        ("cappingModule", "Capping", "Cap")]


def _load(name: str) -> MaterialLoad:
    return FACTORIES[name]().parameters.parameter["MaterialLoad"]


def _mapping(name: str):
    return next(m for m in FACTORIES[name]().asset_interfaces_mapping_configuration.MappingConfigurations.value
                if m.id_short == "MaterialLoad")


@pytest.mark.parametrize("module, capability, part", USES)
def test_a_module_is_loaded_with_a_part_of_the_vial_from_a_lot_of_that_part(module, capability, part):
    load, node = _load(module), PRODUCT_FACTORIES["vial2mL"]().hierarchical_structures.EntryNode.Node[part]
    parts, lots = ({made.id: made for made in (make() for make in found.values())} for found in (PART_FACTORIES, LOT_FACTORIES))
    assert load.Material.value == node.global_asset_id and load.Material.value in parts
    assert lots[load.Lot.value].derived_from == load.Material.value
    assert load.Unit.value == node.QuantityUnit.value                      # so what is needed and what is left compare
    assert float(load.Amount.value) >= float(node.Quantity.value)


@pytest.mark.parametrize("module, capability, part", USES)
def test_the_capability_needs_what_one_unit_takes_and_takes_it(module, capability, part):
    resource = FACTORIES[module]()
    relations = resource.capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer[capability].CapabilityRelations
    about = lambda terms: [t for t in terms.values()  # noqa: E731
                           if getattr(getattr(t, "Term_00", None), "supplemental_semantic_ids", None) == [f"{LAB}MaterialAmount"]]
    # Counted when the call starts: one that fails has no End effects, and what it took is gone.
    (left,), (used,), corrected = (about(terms) for terms in (
        relations.ConditionSet.Pre.term, relations.EffectSet.Start.term, relations.EffectSet.End.term))
    assert used.supplemental_semantic_ids == [EXEC_DECREASE]
    for term in (left, used, *corrected):
        assert term.Term_00.Subject.value.key[-1].value == "Resource"
    if capability == "Loading":           # no step of the product: the vial is what its steps work on, one for each unit
        assert not corrected and float(left.Term_01.value) == float(used.Term_01.value) == 1.0
        return
    use = PRODUCT_FACTORIES["vial2mL"]().process_parameters.Processes.Process[capability].ProcessBoM.MaterialUse[part]
    if capability == "Filling":          # the volume the product requires, which is the volume the call is given
        assert left.Term_01.value.key[-1].value == "RequiredFillVolume" and used.Term_01.value.key[-1].value == "Volume"
        assert use.QuantityParameterReference.value.key[-1].value == "FillVolume"
        # The module weighs what it filled, and the count follows the scale: less by what it used beyond the volume.
        (measured,) = corrected
        assert measured.supplemental_semantic_ids == [EXEC_DECREASE] and measured.Term_01.Text.value == "$0 / $1 - $2"
        assert [a.second.key[-1].value for a in measured.Term_01.Arguments.value] == ["Weight", "RequiredDensity", "Volume"]
        assert [q.value for q in measured.Term_01.qualifiers] == [_load(module).Unit.value]
    else:
        assert not corrected                                                # nothing measures a stopper or a cap
        assert float(left.Term_01.value) == float(used.Term_01.value) == float(use.Quantity.value) == 1.0


@pytest.mark.parametrize("module", [use[0] for use in USES])
def test_what_was_loaded_is_observed_and_what_is_left_asserted_from_the_amount_loaded(module):
    known = FACTORIES[module]().variables.Knowledge.variable
    assert {sink.Sink.value.key[-1].value for sink in _mapping(module).Sinks.value} == {"Material", "MaterialLot"}
    assert known["Material"].Initial is None and known["MaterialLot"].Initial is None
    assert known["MaterialAmount"].Initial.value == _load(module).Amount.value


def test_the_mapping_mirrors_the_load_and_clears_what_is_not_loaded():
    pytest.importorskip("lupa.lua52")
    from test_state_mappings import _load as sandbox, _py, _table
    mapped = sandbox(_mapping("stopperingModule").Transformation.value.decode("utf-8"), "Transformation").aimc_main
    assert _py(mapped(_table({"Material": "urn:part", "Lot": "urn:lot"}))) == {"Material": "urn:part", "MaterialLot": "urn:lot"}
    assert _py(mapped(_table({"Material": "", "Lot": ""}))) == {"Material": None, "MaterialLot": None}


def test_the_piece_a_loading_module_takes_is_the_unit_from_then_on():
    """Where a unit starts follows from this (D89): the one capability that uses up what its module holds and hands the unit on, from
    the nest mounted there. What the vials are is the module's to say, not the nest's."""
    made = {name: make() for name, make in FACTORIES.items()}

    def terms(relations, *path):
        for name in path:
            relations = getattr(relations, name, None)
        return [t.Term_00.supplemental_semantic_ids for t in (getattr(relations, "term", None) or {}).values() if getattr(t, "Term_00", None) is not None]
    found = []
    for name, resource in made.items():
        for of in getattr(getattr(resource, "capability_description", None), "CapabilitySet", None) or {}:
            for capability, container in resource.capability_description.CapabilitySet[of].CapabilityContainer.items():
                changes = container.CapabilityRelations and container.CapabilityRelations.EffectSet
                if changes and [f"{LAB}MaterialAmount"] in terms(changes, "Start") and [f"{LAB}HeldBy"] in terms(changes, "End"):
                    found.append((name, capability))
    assert found == [("loadingModule", "Loading")]
    nests = [resource for resource in made.values() if type(resource).__name__ == "Nest"]
    assert nests and all(set(nest.variables.Knowledge.variable) == {"MountedAt", "NestPurpose"} for nest in nests)


def test_the_loading_module_takes_a_nest_of_five_by_five():
    """The most an order can be: a module is filled up between orders only. How much fits into the others nobody has said."""
    assert {name: _load(name).Capacity and float(_load(name).Capacity.value) for name, _, _ in USES} == {
        "loadingModule": 25.0, "fillingModule": None, "stopperingModule": None, "cappingModule": None}
    assert float(_load("loadingModule").Amount.value) == 25.0


def test_a_module_restored_from_json_is_loaded_with_the_same():
    for name in ("stopperingModule", "fillingModule"):
        made = FACTORIES[name]()
        restored = type(made).model_validate_json(made.model_dump_json())
        load = restored.parameters.parameter["MaterialLoad"]
        assert isinstance(load, MaterialLoad) and load.Lot.value == _load(name).Lot.value
    assert StopperingModule(id_short="Empty").parameters.parameter["MaterialLoad"].Material.value == ""      # a type's: nothing


def test_the_unloading_modules_nest_fills_up_and_only_a_person_empties_it():
    """The other end of the line (vocabulary 0.47, D92): Unloading needs a place, takes one as it starts, and EmptyNest frees them all."""
    from aas_model import build_from_model
    from aas_model.constants import EXEC_INCREASE
    from aas_model.resource_instances import operator_1
    module = FACTORIES["unloadingModule"]()
    assert float(module.parameters.parameter["NestPlaces"].Capacity.value) == 25
    assert module.variables.Knowledge.variable["PlacesTaken"].Initial is None            # nobody has looked yet: not taken to be empty
    relations = module.capability_description.CapabilitySet["OfferedCapabilities"].CapabilityContainer["Unloading"].CapabilityRelations
    (free,) = [t for t in relations.ConditionSet.Pre.term.values() if t.Term_00.supplemental_semantic_ids == [f"{LAB}PlacesTaken"]]
    assert [k.value for k in free.Term_01.value.key[1:]] == ["NestPlaces", "Capacity"]
    (used,) = relations.EffectSet.Start.term.values()
    assert (used.supplemental_semantic_ids, float(used.Term_01.value)) == ([EXEC_INCREASE], 1.0)
    emptied = operator_1().capability_description.CapabilitySet["ChangeoverCapabilities"].CapabilityContainer["EmptyNest"]
    (end,) = emptied.CapabilityRelations.EffectSet.End.term.values()
    assert (end.Term_00.supplemental_semantic_ids, float(end.Term_01.value)) == ([f"{LAB}PlacesTaken"], 0.0)
    build_from_model(module)
