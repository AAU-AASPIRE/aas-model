"""The lab's robots: the KUKAs the loading, unloading and rejecting modules are built around (aseptic-line's
``cell/modules/python/loading.yaml``: "a KUKA robot (KR C4) takes a container from the tray and places it on a
shuttle"). Each is a component of its module (its HierarchicalStructures' part), as the filling module's axis, pump and
scale are of it; its base is a ``lab:RobotBase`` relative to the module's base (the back right corner of the
module's square, as every module's): (-125, -125), (845, -125) and (845, 1085) mm in the table's frame, not measured yet
(the web UI's live view's KUKA1, KUKA4 and KUKA5)."""

from __future__ import annotations

from aas_pydantic.submodel_templates.hierarchical_structures import EntryNode, Node

from aas_model.constants import BASE_URL, COMPONENT_TYPE, LAB
from aas_model.resource_template.modules.asset import Component
from aas_model.resource_template.modules.submodels import lab_nameplate
from aas_model.resource_template.references import coordinate_ref
from aas_model.submodel_templates.hierarchical_structures import ResourceHierarchicalStructures
from aas_model.submodel_templates.coordinates import (
    Coordinates, CoordinateRelativeTo, CoordinateX, CoordinateY, CoordinateYaw, RelativeCoordinate,
)
from aas_model.submodel_templates.variables import MeasurementsGroup, Variables

ROBOT_TYPE = f"{COMPONENT_TYPE}/Robot"
KUKA1 = f"{BASE_URL}/aas/KUKA1"
KUKA4 = f"{BASE_URL}/aas/KUKA4"
KUKA5 = f"{BASE_URL}/aas/KUKA5"


def _kuka(identity: str, module: str, role: str, x: float, y: float, model: str = "KUKA KR3 R540 (KR C4)") -> Component:
    """A KUKA (``model``) built into ``module`` (its AAS id), its base at (x, y) mm in the module's frame (X
    towards the table, Y to the module's left), turned as the module."""
    return Component(
        id_short=identity.rsplit("/", 1)[-1], id=identity, asset_type=ROBOT_TYPE,
        nameplate=lab_nameplate(f"{model}, the {role} module's robot"),
        # A part of its module (which has it as its part in turn).
        hierarchical_structures=ResourceHierarchicalStructures(ArcheType="OneUp", EntryNode=EntryNode(
            global_asset_id=identity, Node={module.rsplit("/", 1)[-1]: Node(global_asset_id=module)})),
        variables=Variables(id_short="Variables", Measurements=MeasurementsGroup(value={
            "Coordinates": Coordinates(coordinate={"RobotBase": RelativeCoordinate(
                id_short="RobotBase", display_name={"en": "The robot's base frame"},
                supplemental_semantic_ids=[f"{LAB}RobotBase"],
                RelativeTo=CoordinateRelativeTo(value=coordinate_ref("ModuleBase", module)),
                X=CoordinateX(value=str(x)), Y=CoordinateY(value=str(y)), Yaw=CoordinateYaw(value="0.0"))}),
        })),
    )


def kuka1() -> Component:
    """KUKA1, the loading module's robot, in the table's bottom left corner."""
    return _kuka(KUKA1, f"{BASE_URL}/aas/LoadingModule", "loading", 115.0, 125.0)


def kuka4() -> Component:
    """KUKA4, the unloading module's robot, in the table's bottom right corner."""
    return _kuka(KUKA4, f"{BASE_URL}/aas/UnloadingModule", "unloading", 115.0, 115.0)


def kuka5() -> Component:
    """KUKA5, the rejecting module's robot, in the table's top right corner."""
    return _kuka(KUKA5, f"{BASE_URL}/aas/RejectingModule", "rejecting", 115.0, 125.0, model="KUKA KR4 R600 (KR C4 compact)")


ROBOT_FACTORIES = {"kuka1": kuka1, "kuka4": kuka4, "kuka5": kuka5}
"""The robots, beside the stations built around them (components, as the filling module's are in MODULE_FACTORIES)."""
