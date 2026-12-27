"""The order AAS: what to make and how many (its order lines), on which line, by when, and where the order stands."""

from __future__ import annotations

from typing import ClassVar, Optional

from aas_pydantic import AAS

from aas_model.constants import ORDER_ASSET_TYPE
from aas_model.submodel_templates.batch import Goal
from aas_model.submodel_templates.changeover import Changeover
from aas_model.submodel_templates.deviations import Deviations
from aas_model.submodel_templates.execution_trace import OrderVariables
from aas_model.submodel_templates.order import ControlRecipe, Eligibility, OrderInformation, OrderStatus
from aas_model.submodel_templates.recoveries import Recoveries


class Order(AAS):
    """AAS of one production order (ISA-95's production request; plan D56): ``OrderInformation`` what is asked,
    ``OrderStatus`` where it stands (the order manager's), once checked its ``Eligibility`` (who
    can make it, D76), once queued its ``Changeover`` (what is done to the line before it, D85), once scheduled its ``ControlRecipe`` (one task per unit), once
    a task of it failed its ``Deviations`` (D66), once the line was brought back for it its ``Recoveries`` (D88), and
    optionally a hand-written unit ``Goal`` (D13; without
    one the goal is generated from each product's steps, D51 (3)), and in its ``Variables`` the execution trace it
    collects (``Log``, plan 4.15), which the executor reads to know where to write. It names no nests (D57) and lists no units (D35)."""
    model_config = {"extra": "forbid"}
    ASSET_KIND: ClassVar[str] = "Instance"
    asset_type: str = ORDER_ASSET_TYPE
    order_information: OrderInformation = OrderInformation()
    order_status: OrderStatus = OrderStatus()
    control_recipe: Optional[ControlRecipe] = None          # once scheduled (4.16 gaps 4 and 9)
    eligibility: Optional[Eligibility] = None               # once checked: who can make it (D76)
    changeover: Optional[Changeover] = None                 # once queued: what is done to the line before it (D85)
    deviations: Optional[Deviations] = None                 # once a task of it failed (D66)
    recoveries: Optional[Recoveries] = None                 # once the line was brought back for it (D88)
    goal: Optional[Goal] = None
    variables: OrderVariables = OrderVariables()


Order.model_rebuild()
