"""The task AAS (D64 (4)): a goal over resources, read as any goal is."""
from aas_model.constants import LAB, TASK_ASSET_TYPE
from aas_model.task_template import READY_STATE, readiness_task


def test_the_readiness_task_names_each_resource_and_asks_it_running():
    task = readiness_task("https://example.org/aas/Readiness0001", "Readiness0001",
                          ["https://example.org/aas/PlanarTable", "https://example.org/aas/PlanarShuttle1"])
    assert task.asset_type == TASK_ASSET_TYPE
    subjects = task.goal.Subjects.value
    assert [s.value.key[0].value for s in subjects] == ["https://example.org/aas/PlanarTable",
                                                        "https://example.org/aas/PlanarShuttle1"]
    terms = task.goal.Condition.term
    assert len(terms) == 2
    for i, term in enumerate(terms.values()):
        dumped = term.model_dump_json()
        assert f"{LAB}PackMLState" in dumped and READY_STATE in dumped and f'"ReferenceElement","value":"{i}"' in dumped
    assert READY_STATE == f"{LAB}PackMLExecute"
