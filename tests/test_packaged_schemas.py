"""The MQTT message schemas the package carries are the submodule's (MQTTSchemas), and loading aas_model needs no network."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

import aas_model

PACKAGED = Path(aas_model.__file__).resolve().parent / "mqtt_schemas"
SUBMODULE = Path(__file__).resolve().parents[1] / "MQTTSchemas"


@pytest.mark.skipif(not (SUBMODULE / "command.schema.json").is_file(), reason="the submodule MQTTSchemas is not checked out")
def test_the_package_has_the_submodules_schemas():
    def documents(folder: Path) -> dict[str, str]:
        return {p.name: p.read_text(encoding="utf-8") for p in folder.glob("*.json")}

    assert documents(PACKAGED) == documents(SUBMODULE), "copy MQTTSchemas/*.json to src/aas_model/mqtt_schemas"


def test_every_resource_is_made_without_the_network():
    code = """
import socket
def refuse(*a, **k): raise OSError("the network was asked")
socket.socket.connect = refuse
socket.getaddrinfo = refuse
from aas_model.resource_instances import RESOURCE_FACTORIES
for make in RESOURCE_FACTORIES.values(): make()
"""
    env = {k: v for k, v in os.environ.items() if k != "MQTT_SCHEMAS_DIR"}
    done = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-2000:]
