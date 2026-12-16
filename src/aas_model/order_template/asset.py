"""The order AAS: what to make and how many (its order lines), on which line, by when, and where the order stands."""

from __future__ import annotations

from typing import ClassVar, Optional

from aas_pydantic import AAS

from aas_model.constants import ORDER_ASSET_TYPE
from aas_model.submodel_templates.batch import Goal
from aas_model.submodel_templates.order import OrderInformation, OrderStatus


class Order(AAS):
    """AAS of one production order (ISA-95's production request; plan D56): ``OrderInformation`` what is asked,
    ``OrderStatus`` where it stands (the order manager's), and optionally a hand-written unit ``Goal`` (D13; without
    one the goal is generated from each product's steps, D51 (3)). It names no nests (D57) and lists no units (D35)."""
    model_config = {"extra": "forbid"}
    ASSET_KIND: ClassVar[str] = "Instance"
    asset_type: str = ORDER_ASSET_TYPE
    order_information: OrderInformation = OrderInformation()
    order_status: OrderStatus = OrderStatus()
    goal: Optional[Goal] = None


Order.model_rebuild()
