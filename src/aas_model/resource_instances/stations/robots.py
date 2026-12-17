"""The lab's robots: the KUKAs the loading and unloading modules are built around (aseptic-line's
``cell/modules/python/loading.yaml``: "a KUKA robot (KR C4) takes a container from the tray and places it on a
shuttle"). Each is a component of its module (its HierarchicalStructures' part), as the filling module's axis, pump and
scale are of it; its base is a ``lab:RobotBase`` relative to the module's base, which is where the robot stands in its
corner of the table (the web UI's live view's KUKA1 and KUKA4)."""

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
KUKA1 = f"{BASE_URL}/aas/KUKA1AAS"
KUKA4 = f"{BASE_URL}/aas/KUKA4AAS"


def _kuka(identity: str, module: str, role: str) -> Component:
    """A KUKA KR3 R540 on a KR C4 built into ``module`` (its AAS id): its base where the module's is."""
    return Component(
        id_short=identity.rsplit("/", 1)[-1], id=identity, asset_type=ROBOT_TYPE,
        nameplate=lab_nameplate(f"KUKA KR3 R540 (KR C4), the {role} module's robot"),
        # A part of its module (which has it as its part in turn).
        hierarchical_structures=ResourceHierarchicalStructures(ArcheType="OneUp", EntryNode=EntryNode(
            global_asset_id=identity, Node={module.rsplit("/", 1)[-1]: Node(global_asset_id=module)})),
        variables=Variables(id_short="Variables", Measurements=MeasurementsGroup(value={
            "Coordinates": Coordinates(coordinate={"RobotBase": RelativeCoordinate(
                id_short="RobotBase", display_name={"en": "The robot's base frame"},
                supplemental_semantic_ids=[f"{LAB}RobotBase"],
                RelativeTo=CoordinateRelativeTo(value=coordinate_ref("ModuleBase", module)),
                X=CoordinateX(value="0.0"), Y=CoordinateY(value="0.0"), Yaw=CoordinateYaw(value="0.0"))}),
        })),
    )


def kuka1() -> Component:
    """KUKA1, the loading module's robot, in the table's bottom left corner."""
    return _kuka(KUKA1, f"{BASE_URL}/aas/LoadingStationAAS", "loading")


def kuka4() -> Component:
    """KUKA4, the unloading module's robot, in the table's bottom right corner."""
    return _kuka(KUKA4, f"{BASE_URL}/aas/UnloadingStationAAS", "unloading")


ROBOT_FACTORIES = {"kuka1": kuka1, "kuka4": kuka4}
"""The robots, beside the stations built around them (components, as the filling module's are in MODULE_FACTORIES)."""
