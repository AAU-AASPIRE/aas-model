"""The people who work on the lab's line, each under a pseudonymous id (plan D63): the AAS says what the person may do,
never who they are."""

from aas_model.constants import BASE_URL
from aas_model.resource_template.operator import QUALIFICATIONS, Operator, operator_contract


def operator(identity: str, qualified_for: tuple = QUALIFICATIONS) -> Operator:
    """The operator known as ``identity``, who offers what they are qualified for (names of ``QUALIFICATIONS``)."""
    return Operator(id_short=identity, id=f"{BASE_URL}/aas/{identity}",
                    **operator_contract(identity, f"Work list of {identity}", qualified_for))


def operator_1() -> Operator:
    return operator("Operator1")
