"""An order of 2 mL vials, as the order manager writes it when the GUI submits it: ten vials, every third one
sampled (inspected), due on a day, on the example filling line. It names no nests (D57) and no Process AAS: the order
manager plans one for it (D56 (1))."""

from aas_pydantic import Key, ModelReference

from aas_model.constants import BASE_URL
from aas_model.order_template import Order
from aas_model.product_instances.vial_2ml import AAS_ID as VIAL
from aas_model.submodel_templates.order import (
    HistoryAt, HistoryEntry, HistoryState, OrderDueDate, OrderHistory, OrderInformation, OrderLine, OrderLineProductType,
    OrderLineQuantity, OrderLines, OrderNumber, OrderPriority, OrderProductionLine, OrderState, OrderStatus, Sampling,
    SamplingEvery, SamplingKind, SamplingOffset,
)

AAS_ID = f"{BASE_URL}/aas/Order0001AAS"
LINE = f"{BASE_URL}/aas/aauFillingLineAAS"


def _shell(aas: str) -> ModelReference:
    return ModelReference(key=(Key(type_="AssetAdministrationShell", value=aas),))


def vial_2ml_order() -> Order:
    return Order(
        id_short="Order0001AAS", id=AAS_ID, display_name={"en": "Order 0001: ten 2 mL vials"},
        order_information=OrderInformation(
            OrderNumber=OrderNumber(value="0001"),
            Line=OrderProductionLine(value=_shell(LINE)),
            DueDate=OrderDueDate(value="2026-12-20T12:00:00+00:00"),
            Priority=OrderPriority(value="1"),
            OrderLines=OrderLines(value=[OrderLine(
                ProductType=OrderLineProductType(value=_shell(VIAL)), Quantity=OrderLineQuantity(value="10"),
                Sampling=Sampling(Kind=SamplingKind(value="Every"), Every=SamplingEvery(value="3"),
                                  Offset=SamplingOffset(value="0")))]),
        ),
        order_status=OrderStatus(
            State=OrderState(value="Created"),
            History=OrderHistory(value=[HistoryEntry(State=HistoryState(value="Created"),
                                                     At=HistoryAt(value="2026-12-16T09:00:00+00:00"))]),
        ),
    )
