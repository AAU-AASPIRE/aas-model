"""What the line has learned of how long its actions take (plan D65; execution-model.md 17.11): a submodel of each
resource AAS beside its authored CapabilityDescription, written only by the learner (aaspire-tools `modlearn`) from the
execution trace (17.10), never authored.

Structure::

    LearnedDurations                  (on a resource AAS; id <aas>/submodels/LearnedDurations)
    └── <capability>                  LearnedDuration, one per capability whose Duration was learned
        ├── Duration                  the authored Duration it learns (ModelReference to …/CapabilityRelations/Duration)
        ├── Residual                  what the quantiles are of: Duration (a Value: the duration itself), or, for a
        │                             Formula, its Difference (measured - formula) or Ratio (measured / formula)
        ├── FittedTo                  a Formula's signature when fitted (formula_signature); none for a Value
        ├── Parameters                SML: the Formula's parameters the data determined
        │   └── Parameter             Replaces (the authored element its Argument reads), Value
        ├── Quantiles                 P05, P25, P50, P75, P95 (P50 always; the rest from MIN_TAILS runs on)
        ├── Mean, StdDev
        └── Count, WindowStart, WindowEnd, FittedAt, Query   how many runs, of when, fitted when, from what

A reader takes the learned duration where Count reaches its threshold, else the authored one: a Value as the P50; a
Formula with each Argument that reads an element some Parameter `Replaces` given that Parameter's Value (matched by
reference, not by semantic id: two speeds of one formula stay apart), the Residual's P50 added (Difference) or
multiplied (Ratio); and only while the Formula's signature is still `FittedTo`, else the authored Duration stands
until the learner fits again. Which of a Formula's parameters may be learned the author says: the `Learnable`
qualifier on the element its Argument reads.
"""

from __future__ import annotations

from typing import ClassVar, Dict, List, Optional, TypeAlias

from aas_pydantic import Property, Qualifier, ReferenceElement, Submodel, SubmodelElementCollection, SubmodelElementList

from aas_model.constants import BASE_URL

SM_LEARNED_DURATIONS = f"{BASE_URL}/submodels/LearnedDurations/1/0"
LEARNED = f"{BASE_URL}/learned"          # the elements' semantic ids: f"{LEARNED}/<Name>/1/0"
LEARNABLE = f"{BASE_URL}/execution/Learnable/1/0"
RESIDUALS = ("Duration", "Difference", "Ratio")
QUANTILES = ("P05", "P25", "P50", "P75", "P95")
MIN_TAILS = 20   # runs from which the outer quantiles mean something


def _sid(name: str) -> str:
    return f"{LEARNED}/{name}/1/0"


def learnable() -> Qualifier:
    """The qualifier that lets the learner fit the element a Duration's Formula reads (a PropertySet's Value)."""
    return Qualifier(type_="Learnable", value="true", value_type="xs:boolean", semantic_id=LEARNABLE)


def formula_signature(formula: dict) -> str:
    """A Formula's signature, from its AAS JSON: its Text, then per Argument in order the keys of its `first` and of
    its `second` (`first -> second`, each key's value joined by /), one per line. A learned Formula's parameters hold
    only while the authored Formula still has the signature they were fitted to (bt-controller computes it alike)."""
    children = {c.get("idShort"): c for c in formula.get("value") or []}
    lines = [str((children.get("Text") or {}).get("value", ""))]
    for argument in (children.get("Arguments") or {}).get("value") or []:
        def keys(side: str) -> str:
            return "/".join(k.get("value", "") for k in (argument.get(side) or {}).get("keys") or [])
        lines.append(f"{keys('first')} -> {keys('second')}")
    return "\n".join(lines)


class LearnedFor(ReferenceElement):
    id_short: str = "Duration"
    semantic_id: str = _sid("Duration")
    description: str = "The authored Duration this learns (its capability's CapabilityRelations/Duration)."


class LearnedResidual(Property):
    id_short: str = "Residual"
    semantic_id: str = _sid("Residual")
    description: str = "What the quantiles are of: " + ", ".join(RESIDUALS) + "."
    value: str = "Duration"


class LearnedFittedTo(Property):
    id_short: str = "FittedTo"
    semantic_id: str = _sid("FittedTo")
    description: str = "The Formula's signature when its parameters were fitted."


class ParameterReplaces(ReferenceElement):
    id_short: str = "Replaces"
    semantic_id: str = _sid("Replaces")
    description: str = "The authored element (Learnable) a Formula's Argument reads, this Value instead."


class ParameterValue(Property):
    id_short: str = "Value"
    semantic_id: str = _sid("ParameterValue")
    description: str = "The fitted value, in the replaced element's unit."
    value_type: str = "xs:double"


class LearnedParameter(SubmodelElementCollection):
    semantic_id: str = _sid("Parameter")
    Replaces: ParameterReplaces = ParameterReplaces()
    Value: ParameterValue = ParameterValue()


class LearnedParameters(SubmodelElementList):
    id_short: str = "Parameters"
    semantic_id: str = _sid("Parameters")
    description: str = "The Formula's parameters the runs determined."
    type_value_list_element: str = "SubmodelElementCollection"
    semantic_id_list_element: str = _sid("Parameter")
    item_type: ClassVar = LearnedParameter
    value: List[LearnedParameter] = []


class LearnedP05(Property):
    id_short: str = "P05"
    semantic_id: str = _sid("P05")
    description: str = "5th percentile, seconds (of the Residual's kind)."
    value_type: str = "xs:double"

LearnedP05_t: TypeAlias = LearnedP05  # a field may share the class's id_short


class LearnedP25(Property):
    id_short: str = "P25"
    semantic_id: str = _sid("P25")
    description: str = "25th percentile."
    value_type: str = "xs:double"

LearnedP25_t: TypeAlias = LearnedP25  # a field may share the class's id_short


class LearnedP50(Property):
    id_short: str = "P50"
    semantic_id: str = _sid("P50")
    description: str = "Median: what a scheduler takes."
    value_type: str = "xs:double"

LearnedP50_t: TypeAlias = LearnedP50  # a field may share the class's id_short


class LearnedP75(Property):
    id_short: str = "P75"
    semantic_id: str = _sid("P75")
    description: str = "75th percentile."
    value_type: str = "xs:double"

LearnedP75_t: TypeAlias = LearnedP75  # a field may share the class's id_short


class LearnedP95(Property):
    id_short: str = "P95"
    semantic_id: str = _sid("P95")
    description: str = "95th percentile: beyond it a run has drifted."
    value_type: str = "xs:double"

LearnedP95_t: TypeAlias = LearnedP95  # a field may share the class's id_short


class LearnedMean(Property):
    id_short: str = "Mean"
    semantic_id: str = _sid("Mean")
    description: str = "Mean, of the Residual's kind."
    value_type: str = "xs:double"

LearnedMean_t: TypeAlias = LearnedMean  # a field may share the class's id_short


class LearnedStdDev(Property):
    id_short: str = "StdDev"
    semantic_id: str = _sid("StdDev")
    description: str = "Standard deviation."
    value_type: str = "xs:double"

LearnedStdDev_t: TypeAlias = LearnedStdDev  # a field may share the class's id_short


class LearnedQuantiles(SubmodelElementCollection):
    id_short: str = "Quantiles"
    semantic_id: str = _sid("Quantiles")
    P05: Optional[LearnedP05_t] = None
    P25: Optional[LearnedP25_t] = None
    P50: LearnedP50_t = LearnedP50()
    P75: Optional[LearnedP75_t] = None
    P95: Optional[LearnedP95_t] = None

LearnedQuantiles_t: TypeAlias = LearnedQuantiles


class LearnedCount(Property):
    id_short: str = "Count"
    semantic_id: str = _sid("Count")
    description: str = "How many runs it was fitted on."
    value_type: str = "xs:int"


class LearnedWindowStart(Property):
    id_short: str = "WindowStart"
    semantic_id: str = _sid("WindowStart")
    description: str = "The first run's start."
    value_type: str = "xs:dateTime"


class LearnedWindowEnd(Property):
    id_short: str = "WindowEnd"
    semantic_id: str = _sid("WindowEnd")
    description: str = "The last run's start."
    value_type: str = "xs:dateTime"


class LearnedFittedAt(Property):
    id_short: str = "FittedAt"
    semantic_id: str = _sid("FittedAt")
    description: str = "When it was fitted."
    value_type: str = "xs:dateTime"


class LearnedQuery(Property):
    id_short: str = "Query"
    semantic_id: str = _sid("Query")
    description: str = "Where its runs were read: the trace's bucket and selection."


class LearnedDuration(SubmodelElementCollection):
    """How long a capability's action took on this resource, learned from its runs."""
    semantic_id: str = _sid("LearnedDuration")
    Duration: LearnedFor = LearnedFor()
    Residual: LearnedResidual = LearnedResidual()
    FittedTo: Optional[LearnedFittedTo] = None
    Parameters: Optional[LearnedParameters] = None
    Quantiles: LearnedQuantiles_t = LearnedQuantiles()
    Mean: Optional[LearnedMean_t] = None
    StdDev: Optional[LearnedStdDev_t] = None
    Count: LearnedCount = LearnedCount()
    WindowStart: Optional[LearnedWindowStart] = None
    WindowEnd: Optional[LearnedWindowEnd] = None
    FittedAt: Optional[LearnedFittedAt] = None
    Query: Optional[LearnedQuery] = None

LearnedDuration_t: TypeAlias = LearnedDuration  # a field may share the class's id_short


class LearnedDurations(Submodel):
    """What the line has learned of its actions' durations on this resource: one LearnedDuration per capability."""
    id_short: str = "LearnedDurations"
    semantic_id: str = SM_LEARNED_DURATIONS
    LearnedDuration: Dict[str, LearnedDuration_t] = {}
