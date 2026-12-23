"""An order of 2 mL vials, as the order manager writes it: ten vials, every third one sampled (inspected), due on a
day, on the example filling line. It names no nests (D57) and no Process AAS: the order manager plans one for it
(D56 (1)). Scheduled: its control recipe has a task per vial, its index and whether it is sampled; the task's and the
unit's IRIs are filled in as the tasks run (4.16 gaps 4 and 9)."""

from aas_pydantic import Key, ModelReference

from aas_model.constants import BASE_URL
from aas_model.order_template import Order
from aas_model.product_instances.vial_2ml import AAS_ID as VIAL
from aas_model.submodel_templates.order import (
    ControlRecipe, GoalMaxRejectRate, GoalObjective, GoalTarget, HistoryAt, HistoryEntry, HistoryState, OrderDueDate,
    OrderGoal, OrderHistory, OrderInformation, OrderLine, OrderLineProductType, OrderLineQuantity, OrderLines,
    OrderNumber, OrderPriority, OrderProductionLine, OrderState, OrderStatus, RecipeProcess, RecipeTask, RecipeTasks,
    Sampling, SamplingEvery, SamplingKind, SamplingOffset, TaskIndex, TaskSampled,
)

AAS_ID = f"{BASE_URL}/aas/Vial2mLOrder"            # an example: apart from the order manager's Order0001, ...
PROCESS = f"{BASE_URL}/aas/Vial2mLOrderProcess"        # the Process AAS the order manager planned for it
QUANTITY, EVERY = 10, 3
LINE = f"{BASE_URL}/aas/AAUFillingLine"


def _shell(aas: str) -> ModelReference:
    return ModelReference(key=(Key(type_="AssetAdministrationShell", value=aas),))


def vial_2ml_order() -> Order:
    return Order(
        id_short="Vial2mLOrder", id=AAS_ID, display_name={"en": "An example order: ten 2 mL vials"},
        order_information=OrderInformation(
            OrderNumber=OrderNumber(value="0001"),
            Line=OrderProductionLine(value=_shell(LINE)),
            DueDate=OrderDueDate(value="2026-12-20T12:00:00+00:00"),
            Priority=OrderPriority(value="1"),
            OrderGoal=OrderGoal(Target=GoalTarget(value="AllUnitsEnded"), MaxRejectRate=GoalMaxRejectRate(value="0.2"),
                                Objective=GoalObjective(value="Tardiness")),
            OrderLines=OrderLines(value=[OrderLine(
                ProductType=OrderLineProductType(value=_shell(VIAL)), Quantity=OrderLineQuantity(value=str(QUANTITY)),
                Sampling=Sampling(Kind=SamplingKind(value="Every"), Every=SamplingEvery(value=str(EVERY)),
                                  Offset=SamplingOffset(value="0")))]),
        ),
        order_status=OrderStatus(
            State=OrderState(value="Scheduled"),
            History=OrderHistory(value=[HistoryEntry(State=HistoryState(value=state), At=HistoryAt(value=at))
                                        for state, at in (("Created", "2026-12-16T09:00:00+00:00"),
                                                          ("Planning", "2026-12-16T09:00:01+00:00"),
                                                          ("Checked", "2026-12-16T09:00:03+00:00"),
                                                          ("Scheduled", "2026-12-16T09:05:00+00:00"))]),
        ),
        control_recipe=ControlRecipe(
            Process=RecipeProcess(value=_shell(PROCESS)),
            Tasks=RecipeTasks(value=[RecipeTask(Index=TaskIndex(value=str(i)),
                                                Sampled=TaskSampled(value="true" if i % EVERY == 0 else "false"))
                                     for i in range(QUANTITY)]),
        ),
    )
