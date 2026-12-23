"""The files aas-model ships for its File elements (``aas_model/assets``), such as the AP2030 logo a lab nameplate's
CompanyLogo names. A File element's value is a path in the AAS server's file store: the server serves the content
only once it was uploaded as the element's attachment, which whoever publishes the AAS does with what
``packaged`` returns (``modreg.service.AasServer.publish``)."""

from __future__ import annotations

from importlib import resources


def packaged(value: str | None) -> bytes | None:
    """The content of the file a File element's value names, if aas-model ships it (a bare file name such as
    ``AP2030-logo.png``); None for any other value (a URL, a path, a file uploaded on the server)."""
    if not value or "/" in value or "\\" in value or value.startswith("."):
        return None
    found = resources.files("aas_model").joinpath("assets", value)
    return found.read_bytes() if found.is_file() else None
