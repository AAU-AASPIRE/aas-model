"""What a product's step leaves true of the unit: the Post of each of its required capabilities (plan D49).

A product's Bill of Process names, for each step, the capability it requires (``RequiredCapabilities/<step>``) with the
product's values (FillVolume, the FillWeight range, ...). What the step leaves the unit with is the capability class's posts
in the lab vocabulary (``pprl:post`` of ``lab:Filling``: ``ContentVolume = FillVolume``), the operands resolved to the
step's own requirement properties, and, for each classification the capability carries, its conforming value
(``lab:FillResult = lab:InTolerance``) where the classification judges a property the requirement states, or judges none
(``lab:InspectionResult``). aas-model writes them as the required capability's ``CapabilityRelations``: one Subject, the
unit, and ``ConditionSet/Post`` (D20: authored once, in the vocabulary, generated where it is needed), so the planner composes
the product's goal and order from the AAS alone.

The tables below are what the vocabulary (AAU-AASPIRE/ontologies, ``Vocabulary/capabilities.ttl``, 0.20) says;
``tests/test_vocabulary.py`` checks that the two agree. Only the ``=`` posts are a step's result: ``measured``, ``given``
and ``+=`` say how a resource gets there, not where the unit ends.
"""

from __future__ import annotations

from typing import Mapping, Optional, Union

from aas_pydantic import Key, ModelReference

from aas_model.constants import LAB
from aas_model.submodel_templates.capability_description import (
    ModuleCapabilityContainer, ModuleCapabilityRelations, StatedPropertySet,
)
from aas_model.submodel_templates.execution import (
    ConditionSet, PostTerms, SubjectSet, TermValue, UnitSubject, condition, individual, name_capability_terms,
)

# The `=` posts of each process capability: (state property, value). A value is True/False, or the local name of a property
# of the requirement (the step's PropertySet), the property it is set to.
POSTS: dict[str, tuple[tuple[str, Union[bool, str]], ...]] = {
    f"{LAB}Filling": ((f"{LAB}ContentVolume", "FillVolume"),),
    f"{LAB}Stoppering": ((f"{LAB}Stoppered", True),),
    f"{LAB}Capping": ((f"{LAB}Capped", True),),
    f"{LAB}Inspection": ((f"{LAB}Inspected", True),),
    f"{LAB}Rejecting": ((f"{LAB}Rejected", True),),
}

# A process capability below another (rdfs:subClassOf): what holds of the other holds of it, its posts included.
SPECIALIZES: dict[str, str] = {
    f"{LAB}BottomUpFilling": f"{LAB}Filling",
}

# Each classification: the capabilities it characterizes, the measured property it classifies (None: the resource judges),
# its conforming value.
CLASSIFICATIONS: dict[str, tuple[frozenset[str], Optional[str], str]] = {
    f"{LAB}FillResult": (frozenset({f"{LAB}Filling", f"{LAB}ToppingUp"}), f"{LAB}FillWeight", f"{LAB}InTolerance"),
    f"{LAB}InspectionResult": (frozenset({f"{LAB}Imaging", f"{LAB}Inspection"}), None, f"{LAB}Passed"),
}


class NoSuchRequirement(ValueError):
    """A post's value names a property the step's requirement does not state."""


def _local(iri: str) -> str:
    return iri.rsplit("/", 1)[-1].rsplit("#", 1)[-1]


def _stated(property_sets: Mapping[str, StatedPropertySet]) -> dict[str, tuple[str, str, str, str]]:
    """The requirement's properties by meaning: (PropertySet idShort, PropertyContainer idShort, the held element's idShort,
    its kind: Property or Range)."""
    found = {}
    for set_name, property_set in property_sets.items():
        for name, container in property_set.PropertyContainer.items():
            for kind, held in (("Property", container.PropertyProperty), ("Range", container.PropertyRange)):
                for held_name, element in held.items():
                    for meaning in element.supplemental_semantic_ids or ():
                        found.setdefault(meaning, (set_name, name, held_name, kind))
    return found


def _lineage(meaning: str) -> list[str]:
    """The capability and those it specializes, itself first."""
    found = [meaning]
    while found[-1] in SPECIALIZES:
        found.append(SPECIALIZES[found[-1]])
    return found


def post_terms(meaning: str, property_sets: Mapping[str, StatedPropertySet], unit: ModelReference,
               requirement: "callable") -> dict:
    """The Post's terms of a step requiring ``meaning`` with ``property_sets``: ``unit`` the reference to the unit subject,
    ``requirement(set, container, held)`` the reference to a stated property's value."""
    stated = _stated(property_sets)
    lineage = _lineage(meaning)
    terms = []
    for prop, value in next((POSTS[m] for m in lineage if m in POSTS), ()):
        if isinstance(value, bool):
            operand = TermValue(value=str(value).lower(), value_type="xs:boolean")
            text = _local(prop) if value else f"Not {_local(prop)}"
        else:
            where = stated.get(f"{LAB}{value}")
            if where is None:
                raise NoSuchRequirement(f"{_local(meaning)}: its post sets {_local(prop)} to {value}, which the requirement "
                                        "does not state")
            if where[3] != "Property":
                raise NoSuchRequirement(f"{_local(meaning)}: its post sets {_local(prop)} to {value}, which the requirement "
                                        "states as a range, not one value")
            operand = requirement(*where[:3])
            text = f"{_local(prop)} = {value}"
        terms.append(condition(prop, unit, "eq", operand, description=text))
    for prop, (characterizes, classifies, conforming) in CLASSIFICATIONS.items():
        if characterizes.intersection(lineage) and (classifies is None or classifies in stated):
            terms.append(condition(prop, unit, "eq", individual(conforming),
                                   description=f"{_local(prop)} {_local(conforming)}"))
    return {f"Term_{i:02d}": term for i, term in enumerate(terms)}


def with_posts(aas_id: str, set_name: str, containers: dict[str, ModuleCapabilityContainer], unit_type: str = "Product",
               submodel: str = "CapabilityDescription") -> dict[str, ModuleCapabilityContainer]:
    """``containers`` (the required capabilities of the product ``aas_id``, in the set ``set_name``), each with the
    CapabilityRelations of its step: the unit as its one subject (a unit of the type ``unit_type``, the kind whose Knowledge
    declares what the Post reads: ``LiquidProduct``), and the Post of its capability; a container whose capability has no post
    is left as it is."""
    sm = Key(type_="Submodel", value=f"{aas_id}/submodels/{submodel}")
    smc = "SubmodelElementCollection"
    for name, container in containers.items():
        meaning = (container.Capability.supplemental_semantic_ids or [None])[0]
        here = (sm, Key(type_=smc, value=set_name), Key(type_=smc, value=name))
        unit = ModelReference(key=(*here, Key(type_=smc, value="SubjectSet"), Key(type_=smc, value="Unit")))

        def requirement(set_id: str, prop: str, held: str, here=here) -> ModelReference:
            return ModelReference(key=(*here, Key(type_=smc, value=set_id), Key(type_=smc, value=prop),
                                       Key(type_="Property", value=held)))

        terms = post_terms(meaning, container.PropertySet, unit, requirement) if meaning else {}
        if terms:
            container.SubjectSet = SubjectSet.of(Unit=UnitSubject.of_type(unit_type, display_name={"en": "The unit"}))
            container.CapabilityRelations = ModuleCapabilityRelations(ConditionSet=ConditionSet(Post=PostTerms(term=terms)))
            name_capability_terms(container.CapabilityRelations, container.SubjectSet)     # set after the container was built
    return containers
