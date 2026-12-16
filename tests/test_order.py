"""The Order AAS (plan D56, 4.16 gap 1): what an order asks, in its order lines, and where it stands."""

import json

from basyx.aas import model
from basyx.aas.adapter.json import json_serialization

from aas_model import build_from_model
from aas_model.constants import ORDER_ASSET_TYPE, SM_ORDER_INFORMATION, SM_ORDER_STATUS
from aas_model.order_instances import vial_2ml_order
from aas_model.order_instances.vial_2ml_order import AAS_ID, LINE
from aas_model.product_instances.vial_2ml import AAS_ID as VIAL
from aas_model.submodel_templates.order import ORDER, STATES


def _document():
    return json.loads(json_serialization.object_store_to_json(build_from_model(vial_2ml_order())))


def _by_name(elements):
    return {e["idShort"]: e for e in elements if "idShort" in e}


def test_the_order_asks_for_order_lines_on_a_line_by_a_date_and_names_no_nests():
    doc = _document()
    (shell,) = doc["assetAdministrationShells"]
    assert shell["id"] == AAS_ID and shell["assetInformation"]["assetType"] == ORDER_ASSET_TYPE
    subs = {sm["idShort"]: sm for sm in doc["submodels"]}
    assert set(subs) == {"OrderInformation", "OrderStatus"}
    info = subs["OrderInformation"]
    assert info["semanticId"]["keys"][0]["value"] == SM_ORDER_INFORMATION
    i = _by_name(info["submodelElements"])
    assert set(i) == {"OrderNumber", "Line", "DueDate", "Priority", "OrderLines"}       # no Source, no destinations (D57)
    assert i["Line"]["value"]["keys"][0]["value"] == LINE and i["DueDate"]["valueType"] == "xs:dateTime"
    (line,) = i["OrderLines"]["value"]
    assert "idShort" not in line and line["semanticId"]["keys"][0]["value"] == f"{ORDER}/OrderLine/1/0"
    fields = _by_name(line["value"])
    assert fields["ProductType"]["value"]["keys"][0]["value"] == VIAL and fields["Quantity"]["value"] == "10"
    assert "Process" not in fields                          # none pinned: the order manager plans one (D56 (1))
    sampling = {e["idShort"]: e["value"] for e in fields["Sampling"]["value"]}
    assert sampling == {"Kind": "Every", "Every": "3", "Offset": "0"}                  # the order's sampling (D56 (3))
    every = [e for sm in doc["submodels"] for e in _walk(sm["submodelElements"])]
    assert all(e["semanticId"]["keys"][0]["value"].startswith(ORDER) for e in every)


def _walk(elements):
    for e in elements:
        yield e
        if isinstance(e.get("value"), list):
            yield from _walk([v for v in e["value"] if isinstance(v, dict) and "modelType" in v])


def test_the_status_is_the_order_managers_record():
    status = {sm["idShort"]: sm for sm in _document()["submodels"]}["OrderStatus"]
    assert status["semanticId"]["keys"][0]["value"] == SM_ORDER_STATUS
    s = _by_name(status["submodelElements"])
    assert s["State"]["value"] == "Created" and "Created" in STATES
    (entry,) = s["History"]["value"]
    assert {e["idShort"]: e["value"] for e in entry["value"]} == {"State": "Created", "At": "2026-12-16T09:00:00+00:00"}


def test_the_order_reads_back_with_the_basyx_deserializer():
    from basyx.aas.adapter.json import read_aas_json_file
    import io
    store = read_aas_json_file(io.StringIO(json.dumps(_document())), failsafe=False)
    info = next(o for o in store if o.id == f"{AAS_ID}/submodels/OrderInformation")
    lines = info.get_referable("OrderLines")
    assert isinstance(lines, model.SubmodelElementList) and len(lines.value) == 1
