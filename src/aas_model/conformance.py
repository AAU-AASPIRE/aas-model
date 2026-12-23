"""Conformance of a derived AAS to its parent (D39): an instance to its kind's type, or a type to the type above it.

IDTA gives ``derivedFrom`` no inheritance semantics; ours is this. A derived AAS conforms when it holds every element
its parent marks mandatory (``SMT/Cardinality`` One or OneToMany, and so is everything above it) at the same
idShortPath, of the same model type and with the same semanticId; it may hold more. Elements are reached by idShort
(collections, entities); a list's items have none, so a list is checked as a whole. Values are not compared: a type
states structure, an instance its facts.

Both are read as AAS JSON (an environment with one shell and its submodels), so that any tool can check an AAS it was
handed (modreg does, before the execution model's validator).
"""

from __future__ import annotations

from typing import Iterator, Optional

CARDINALITY = "SMT/Cardinality"
MANDATORY = ("One", "OneToMany")


def shell(env: dict) -> dict:
    return env["assetAdministrationShells"][0]


def derived_from(env: dict) -> Optional[str]:
    """The id of the AAS this one is derived from, if it names one."""
    reference = shell(env).get("derivedFrom")
    return reference["keys"][-1]["value"] if reference else None


def _semantic_id(element: dict) -> Optional[str]:
    reference = element.get("semanticId")
    return reference["keys"][0]["value"] if reference else None


def _cardinality(element: dict) -> Optional[str]:
    return next((q.get("value") for q in element.get("qualifiers", ()) if q.get("type") == CARDINALITY), None)


def _children(element: dict) -> list:
    kind = element.get("modelType")
    if kind == "Submodel":
        return element.get("submodelElements", [])
    if kind == "SubmodelElementCollection":
        return element.get("value", [])
    if kind == "Entity":
        return element.get("statements", [])
    return []


def _walk(element: dict, path: str, mandatory: bool) -> Iterator[tuple]:
    mandatory = mandatory and _cardinality(element) in MANDATORY
    yield path, element, mandatory
    for child in _children(element):
        yield from _walk(child, f"{path}/{child['idShort']}", mandatory)


def elements(env: dict) -> dict:
    """Every element of the AAS reached by idShort, by its idShortPath (a submodel by its idShort): (model type,
    semanticId, mandatory)."""
    found = {}
    for submodel in env.get("submodels", ()):
        for path, element, mandatory in _walk(submodel, submodel["idShort"], True):
            found[path] = (element.get("modelType"), _semantic_id(element), mandatory)
    return found


def mandatory(env: dict) -> dict:
    """What the AAS marks mandatory: idShortPath to (model type, semanticId)."""
    return {path: (kind, semantic) for path, (kind, semantic, required) in elements(env).items() if required}


def conformance(derived: dict, parent: dict) -> list:
    """What keeps ``derived`` from conforming to ``parent``: one finding per mandatory element it lacks or holds
    otherwise; none when it conforms."""
    held, findings = elements(derived), []
    name = shell(parent).get("idShort", "its type")
    for path, (kind, semantic) in mandatory(parent).items():
        if path not in held:
            findings.append(f"{path}: missing, mandatory in {name}")
            continue
        its_kind, its_semantic, _ = held[path]
        if its_kind != kind:
            findings.append(f"{path}: a {its_kind}, a {kind} in {name}")
        elif semantic and its_semantic != semantic:
            findings.append(f"{path}: semanticId {its_semantic}, {semantic} in {name}")
    return findings
