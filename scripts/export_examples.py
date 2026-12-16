#!/usr/bin/env python3
"""Write the example AASs as AAS JSON into ``examples/aas/``: the filling module, its components, the 2 mL vial, a
batch of it and its filling slice (a Process AAS with its process graph), and the "open time" example (a vial, a press, a batch) that shows draft 2 of the execution model; and the
Type AASs every AAS of aas-model is derived from (D39) into ``examples/aas/types/``.

One file per AAS (``<idShort>.json``), an AAS environment with the shell and its submodels, as BaSyx loads it.
``tests/test_example_line.py`` fails when the checked-in files are not what this script writes. Run from the
repository root::

    python scripts/export_examples.py
"""

from __future__ import annotations

import json
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "src"))

from basyx.aas.adapter.json import json_serialization  # noqa: E402

from aas_model import build_from_model  # noqa: E402
from aas_model.batch_instances import BATCH_FACTORIES  # noqa: E402
from aas_model.open_time_instances import OPEN_TIME_FACTORIES  # noqa: E402
from aas_model.order_instances import ORDER_FACTORIES  # noqa: E402
from aas_model.process_instances import PROCESS_FACTORIES  # noqa: E402
from aas_model.product_instances import PRODUCT_FACTORIES  # noqa: E402
from aas_model.resource_instances.modules import MODULE_FACTORIES  # noqa: E402
from aas_model.types import TYPES, build_type  # noqa: E402

OUTPUT = os.path.join(_ROOT, "examples", "aas")
FACTORIES = {**MODULE_FACTORIES, **PRODUCT_FACTORIES, **BATCH_FACTORIES, **ORDER_FACTORIES, **OPEN_TIME_FACTORIES, **PROCESS_FACTORIES}


def documents() -> dict[str, str]:
    """Each example AAS's file name and its AAS JSON (sorted keys, so a change shows as a small diff)."""
    found = {}
    for factory in FACTORIES.values():
        made = factory()
        found[f"{made.id_short}.json"] = _text(build_from_model(made))
    for name in TYPES:
        found[f"types/{name}Type.json"] = _text(build_type(name))
    return found


def _text(store) -> str:
    document = json.loads(json_serialization.object_store_to_json(store))
    # BaSyx keeps a shell's submodel references, the store its identifiables and an element its qualifiers as sets:
    # put them in a fixed order, so that the same AAS is always the same file.
    for shell in document.get("assetAdministrationShells", ()):
        shell["submodels"] = sorted(shell.get("submodels", ()), key=lambda ref: ref["keys"][0]["value"])
    document["submodels"] = sorted(document.get("submodels", ()), key=lambda submodel: submodel["id"])
    _order_qualifiers(document)
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _order_qualifiers(value) -> None:
    if isinstance(value, dict):
        if isinstance(value.get("qualifiers"), list):
            value["qualifiers"].sort(key=lambda q: json.dumps(q, sort_keys=True))
        for child in value.values():
            _order_qualifiers(child)
    elif isinstance(value, list):
        for child in value:
            _order_qualifiers(child)


def main() -> None:
    for name, text in documents().items():
        os.makedirs(os.path.dirname(os.path.join(OUTPUT, name)), exist_ok=True)
        with open(os.path.join(OUTPUT, name), "w", encoding="utf-8") as out:
            out.write(text)
        print(os.path.relpath(os.path.join(OUTPUT, name), _ROOT))


if __name__ == "__main__":
    main()
