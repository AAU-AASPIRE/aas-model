"""The line configuration AAS (plan D85): which module stands at which place of a line.

A configuration is a layout somebody chose, usually after simulating it in the web UI, and gave a name: an order names the one it
is made on, and a changeover brings it about. It says nothing of how the line is now (each module's own AAS does,
Parameters/Installation) and nothing of materials (the order's).

    LineLayout
    ├── Line                  the production line it is a configuration of (its AAS)
    ├── CreatedAt             when it was kept, Note: why, in the words of whoever kept it
    └── Modules               SML of ModuleAtPlace: Module (its AAS), Place (the coordinate of the line's AAS it stands at)

A module of the line that it does not name is in storage. One that cannot be moved (it has no Installation) is not named.
"""

from __future__ import annotations

from typing import ClassVar, Dict, List, Optional, TypeAlias

from aas_pydantic import AAS, Key, ModelReference, Property, ReferenceElement, Submodel, SubmodelElementCollection, SubmodelElementList

from aas_model.constants import LINE_CONFIGURATION_TYPE, LINE_LAYOUT, SM_LINE_LAYOUT
from aas_model.resource_template.references import coordinate_ref


def _sid(name: str) -> str:
    return f"{LINE_LAYOUT}/{name}/1/0"


class LayoutLine(ReferenceElement):
    id_short: str = "Line"
    semantic_id: str = _sid("Line")
    description: str = "The production line it is a configuration of (its AAS)."


class LayoutCreatedAt(Property):
    id_short: str = "CreatedAt"
    semantic_id: str = _sid("CreatedAt")
    description: str = "When it was kept."
    value_type: str = "xs:dateTime"


class LayoutNote(Property):
    id_short: str = "Note"
    semantic_id: str = _sid("Note")
    description: str = "Why it was kept, in the words of whoever kept it (what a simulation showed)."


class PlacedModule(ReferenceElement):
    id_short: str = "Module"
    semantic_id: str = _sid("PlacedModule")
    description: str = "The module (its AAS)."


class ModulesPlace(ReferenceElement):
    id_short: str = "Place"
    semantic_id: str = _sid("Place")
    description: str = "Where it stands: a coordinate of the line's AAS (lab:ModulePlace)."


class ModuleAtPlace(SubmodelElementCollection):
    """One module at its place."""
    semantic_id: str = _sid("ModuleAtPlace")
    Module: PlacedModule = PlacedModule()
    Place: ModulesPlace = ModulesPlace()


class LayoutModules(SubmodelElementList):
    id_short: str = "Modules"
    semantic_id: str = _sid("Modules")
    description: str = "The modules on the line, each at its place; the line's others are in storage."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("ModuleAtPlace")
    order_relevant: bool = False
    item_type: ClassVar = ModuleAtPlace
    value: List[ModuleAtPlace] = []


LayoutLine_t: TypeAlias = LayoutLine
LayoutModules_t: TypeAlias = LayoutModules


class LineLayout(Submodel):
    id_short: str = "LineLayout"
    semantic_id: str = SM_LINE_LAYOUT
    description: str = "Which module stands at which place of the line."
    Line: LayoutLine_t = LayoutLine()
    CreatedAt: Optional[LayoutCreatedAt] = None
    Note: Optional[LayoutNote] = None
    Modules: LayoutModules_t = LayoutModules()


class LineConfiguration(AAS):
    """AAS of one configuration of a production line."""
    model_config = {"extra": "forbid"}
    ASSET_KIND: ClassVar[str] = "Instance"
    asset_type: str = LINE_CONFIGURATION_TYPE
    line_layout: LineLayout = LineLayout()


def line_configuration(configuration_id: str, name: str, line: str, modules: Dict[str, str], created_at: Optional[str] = None,
                       note: Optional[str] = None) -> LineConfiguration:
    """The configuration ``name`` of ``line`` (its AAS): ``modules`` (AAS id -> the idShort of the line's coordinate it
    stands at, ``Place_W2``). Two modules at one place are refused."""
    at = list(modules.values())
    if twice := sorted({p for p in at if at.count(p) > 1}):
        raise ValueError(f"more than one module at {', '.join(twice)}")
    shell = lambda aas: ModelReference(key=(Key(type_="AssetAdministrationShell", value=aas),))      # noqa: E731
    return LineConfiguration(
        id_short=configuration_id.rsplit("/", 1)[-1], id=configuration_id, display_name={"en": name},
        line_layout=LineLayout(
            Line=LayoutLine(value=shell(line)),
            CreatedAt=LayoutCreatedAt(value=created_at) if created_at else None,
            Note=LayoutNote(value=note) if note else None,
            Modules=LayoutModules(value=[ModuleAtPlace(Module=PlacedModule(value=shell(module)),
                                                       Place=ModulesPlace(value=coordinate_ref(place, line)))
                                         for module, place in sorted(modules.items())])))


__all__ = ["LineConfiguration", "LineLayout", "ModuleAtPlace", "line_configuration"]
