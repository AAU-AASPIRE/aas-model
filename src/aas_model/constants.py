"""
Shared constants for the templates package.

All project-specific semantic IDs are defined here.
IDTA-defined semantic IDs (admin-shell.io/idta/...) stay in their generated templates.
Third-party semantic IDs (w3.org, schema.org, purl.org, etc.) stay inline in their modules.
"""

# ═══════════════════════════════════════════════════════════════════════════════
# Base URLs
# ═══════════════════════════════════════════════════════════════════════════════

BASE_URL = "https://smartproductionlab.aau.dk"
# Where the MQTT message schemas are published (AAU-AASPIRE/mqtt_schemas, this repository's MQTTSchemas submodule; the package has a copy, mqtt_schemas/).
SCHEMA_BASE = "https://aau-aaspire.github.io/mqtt_schemas"

# ═══════════════════════════════════════════════════════════════════════════════
# Infrastructure defaults
# ═══════════════════════════════════════════════════════════════════════════════

# The MQTT broker the resources' interfaces name: for now the local stack's (deploy's compose service mosquitto, as the
# DMP and the simulated modules reach it on the Docker network; the lab's broker is mqtt://192.168.0.104:1883).
BROKER = "mqtt://mosquitto:1883"
SITE = "NN/Nybrovej/InnoLab"

# Shared invocation service origin. Resource-specific identity belongs in
# authored URL path segments, never in a per-resource host/config setting.
INVOCATION_ORIGIN = "http://dmp:8080"
# An Operation's invocationDelegation URL: the origin and the path the Operation is invoked at in the AAS API,
# filled in once the Operation's submodel id and idShortPath are known (invocation_authoring).
INVOCATION_URL_TEMPLATE = f"{INVOCATION_ORIGIN}{{operation_path}}"

# ═══════════════════════════════════════════════════════════════════════════════
# Ontology
# ═══════════════════════════════════════════════════════════════════════════════

CSSX = "http://www.w3id.org/aau-ra/cssx"

# The concepts of an operational device's state: its PackML state and its occupation (the process queue).
STATE_OPERATIONAL = "https://w3id.org/2026/apex/semantic/state/operational"
STATE_OCCUPIED = "https://w3id.org/2026/apex/semantic/state/occupied"

# The lab vocabulary (iec61499-mgmt-py, ontology/Vocabulary): what capabilities, properties and skill types mean.
# Elements carry these as supplemental semantic ids; their semantic id names the AAS structure.
LAB = f"{BASE_URL}/semantics/"

# ═══════════════════════════════════════════════════════════════════════════════
# Execution semantics — what a capability needs and changes (plans/kg-planning-execution-PLAN.md, 4.2)
# ═══════════════════════════════════════════════════════════════════════════════
# In a capability's CapabilityRelations, beside 02020's relations and ConstraintSet (which the lab leaves as IDTA
# has it): ConditionSet (Pre, Invariant, Post) and EffectSet (Start, During, End), each
# a tree of terms; who takes part is in the SubjectSet beside the PropertySet (a Goal's, a Knowledge element's and a skill's
# Conditions' in their Subjects). A term's kind is its semantic id; the property it is about rides as a supplemental semantic id.

EXECUTION_SUBJECTS = f"{BASE_URL}/execution/Subjects/1/0"
EXECUTION_SUBJECT = f"{BASE_URL}/execution/Subject/1/0"
# A capability's subjects by name, beside its PropertySet (D75): a SubjectContainer each.
EXECUTION_SUBJECT_SET = f"{BASE_URL}/execution/SubjectSet/1/0"
EXECUTION_SUBJECT_CONTAINER = f"{BASE_URL}/execution/SubjectContainer/1/0"
# A subject that is what the unit's product requires (a property of one of its required capabilities, found by its
# meaning): bound when the behaviour tree is built, from the batch's product type.
EXECUTION_SUBJECT_REQUIREMENT = f"{BASE_URL}/execution/Subject/Requirement/1/0"

# What a resource is, as its asset type says (the ARSO ontology recognises an AAS by the beginning of it): css:Resource,
# then its ARSO kind (a Module, a Component of one, a System of modules; software has no ARSO kind), then the kind of
# resource it is (…/Resource/Module/LoadingModule). The lab's nameplates derive their product hierarchy from it.
RESOURCE_TYPE = f"{BASE_URL}/Resource"
MODULE_TYPE = f"{RESOURCE_TYPE}/Module"
COMPONENT_TYPE = f"{RESOURCE_TYPE}/Component"
SYSTEM_TYPE = f"{RESOURCE_TYPE}/System"
SOFTWARE_TYPE = f"{RESOURCE_TYPE}/Software"

# The systems (ARSO's system AAS): resources made of resources. A production system has lines, a line its modules
# and a planar table, the table its shuttles (their Hierarchical Structures; ontologies Vocabulary/types.ttl).
PRODUCTION_SYSTEM_TYPE = f"{SYSTEM_TYPE}/ProductionSystem"
PRODUCTION_LINE_TYPE = f"{SYSTEM_TYPE}/ProductionLine"
PLANAR_TABLE_TYPE = f"{SYSTEM_TYPE}/PlanarTable"

# What a unit of any product is (the asset type of a product type AAS): what a subject that is a unit stands for.
PRODUCT_ASSET_TYPE = f"{BASE_URL}/Product"
# A liquid filled into a container and closed (the container's geometry is the product's), and in a vial.
LIQUID_PRODUCT_TYPE = f"{PRODUCT_ASSET_TYPE}/LiquidProduct"
VIAL_PRODUCT_TYPE = f"{PRODUCT_ASSET_TYPE}/VialProduct"
SYRINGE_PRODUCT_TYPE = f"{PRODUCT_ASSET_TYPE}/SyringeProduct"
# What goes into a product (a container, a closure, the liquid), beside Product, not below it.
PART_ASSET_TYPE = f"{BASE_URL}/Part"
# A product's recipe bound to a production system (the asset of a process AAS).
PROCESS_ASSET_TYPE = f"{BASE_URL}/Process"

# The Type AASs (D39): one per kind that has a type, ``<TYPE_AAS><Name>`` (``aas_model.types``). Every AAS aas-model
# builds names the one of its kind's type, or the nearest above it, as derivedFrom.
TYPE_AAS = f"{BASE_URL}/aas/types/"
# What a shuttle is (the asset type of the shuttles begins with it): what a subject that is a carrier stands for.
SHUTTLE_ASSET_TYPE = f"{COMPONENT_TYPE}/Shuttle"
NEST_TYPE = f"{RESOURCE_TYPE}/Nest"
BIN_TYPE = f"{RESOURCE_TYPE}/Bin"
OPERATOR_TYPE = f"{RESOURCE_TYPE}/Operator"

# How long an action takes, in seconds, where no Rate of an End effect says it.
EXECUTION_DURATION = f"{BASE_URL}/execution/Duration/1/0"
# The longest a primitive skill that its Postcondition ends may run before it fails with Timeout (ARSO 0.15): a Duration's form.
SKILL_TIMEOUT = f"{BASE_URL}/skill/Timeout"
# What a primitive skill needs, keeps and ends on (ARSO 0.16): the execution model's term trees over its resource's own state.
SKILL_CONDITIONS = f"{BASE_URL}/skill/Conditions"
# What an action costs, in the unit of the goal's metric (draft 2, feature action-costs): beside Duration.
EXECUTION_COST = f"{BASE_URL}/execution/Cost/1/0"

# The order AAS (plan D56, 4.16 gap 1): what is asked (order lines: a product type and how many, each with its sampling;
# a due date, a priority, the line) and where the order stands (the order manager's record). It names no nests (D57).
ORDER_ASSET_TYPE = f"{BASE_URL}/Order"
SM_ORDER_INFORMATION = f"{BASE_URL}/submodels/OrderInformation/1/0"
SM_ORDER_STATUS = f"{BASE_URL}/submodels/OrderStatus/1/0"
SM_CONTROL_RECIPE = f"{BASE_URL}/submodels/ControlRecipe/1/0"   # one entry per task (4.16 gaps 4 and 9)
SM_DEVIATIONS = f"{BASE_URL}/submodels/Deviations/1/0"          # what went wrong in it, and its evidence (D66)
DEVIATION = f"{BASE_URL}/deviation"    # its elements' semantic ids: f"{DEVIATION}/<Name>/1/0"
SM_ELIGIBILITY = f"{BASE_URL}/submodels/Eligibility/1/0"       # who can carry out what (plan D76)
ORDER = f"{BASE_URL}/order"            # the elements' semantic ids: f"{ORDER}/<Name>/1/0"
SM_CHANGEOVER = f"{BASE_URL}/submodels/Changeover/1/0"         # what is done to the line before the order (D85)
CHANGEOVER = f"{BASE_URL}/changeover"  # its elements' semantic ids: f"{CHANGEOVER}/<Name>/1/0"
SM_RECOVERIES = f"{BASE_URL}/submodels/Recoveries/1/0"         # how the line was brought back while the order ran, or after it (D88)
RECOVERY = f"{BASE_URL}/recovery"      # its elements' semantic ids: f"{RECOVERY}/<Name>/1/0"

# The line configuration AAS (D85): which module stands at which place of a line, chosen from a simulation; what an order
# is made on, and what a changeover brings about.
LINE_CONFIGURATION_TYPE = f"{BASE_URL}/LineConfiguration"
SM_LINE_LAYOUT = f"{BASE_URL}/submodels/LineLayout/1/0"
LINE_LAYOUT = f"{BASE_URL}/lineLayout"  # its elements' semantic ids: f"{LINE_LAYOUT}/<Name>/1/0"

# The batch AAS (D10, D13): what is made, how many, and the goal every unit is to reach. Units are not listed: each
# BT instance mints the IRI of the unit it makes (urn:uuid:<uuid>, D35).
BATCH_ASSET_TYPE = f"{BASE_URL}/Batch"
SM_BATCH_INFORMATION = f"{BASE_URL}/submodels/BatchInformation/1/0"
SM_GOAL = f"{BASE_URL}/submodels/Goal/1/0"
BATCH_PRODUCT_TYPE = f"{BASE_URL}/batch/ProductType/1/0"

# The task AAS (D64 (4), 4.18): work on the line that makes no unit (bringing resources up after a restart, taking one
# out of production), stated as a goal over resources; planned like a unit's work and run as a task without a unit.
TASK_ASSET_TYPE = f"{BASE_URL}/Task"
BATCH_QUANTITY = f"{BASE_URL}/batch/Quantity/1/0"
GOAL_CONDITION = f"{BASE_URL}/goal/Condition/1/0"
# Beside the Goal's Condition (draft 2): trajectory constraints over the whole plan (PDDL3), soft goals, a metric.
GOAL_CONSTRAINTS = f"{BASE_URL}/goal/Constraints/1/0"
GOAL_CONSTRAINT_ALWAYS = f"{BASE_URL}/goal/Constraint/Always/1/0"
GOAL_CONSTRAINT_SOMETIME = f"{BASE_URL}/goal/Constraint/Sometime/1/0"
GOAL_CONSTRAINT_AT_MOST_ONCE = f"{BASE_URL}/goal/Constraint/AtMostOnce/1/0"
GOAL_CONSTRAINT_SOMETIME_BEFORE = f"{BASE_URL}/goal/Constraint/SometimeBefore/1/0"
GOAL_CONSTRAINT_SOMETIME_AFTER = f"{BASE_URL}/goal/Constraint/SometimeAfter/1/0"
GOAL_CONSTRAINT_WITHIN = f"{BASE_URL}/goal/Constraint/Within/1/0"
GOAL_CONSTRAINT_TRIGGER = f"{BASE_URL}/goal/Constraint/Trigger/1/0"
GOAL_CONSTRAINT_WITNESS = f"{BASE_URL}/goal/Constraint/Witness/1/0"
GOAL_CONSTRAINT_TIME = f"{BASE_URL}/goal/Constraint/Time/1/0"
GOAL_PREFERENCES = f"{BASE_URL}/goal/Preferences/1/0"
GOAL_PREFERENCE = f"{BASE_URL}/goal/Preference/1/0"
GOAL_METRIC = f"{BASE_URL}/goal/Metric/1/0"
# A Metric holds one Objective (draft 9): Minimize or Maximize, an SMC whose symbol (exec-metric) says which, wrapping the operand.
METRIC_OBJECTIVE = f"{BASE_URL}/execution/Metric/Objective/1/0"
# What a metric's Argument may stand for besides a subject's state or a preference of the goal: the makespan of the plan
# (seconds) and the sum of its actions' Costs. External references, the value of an Argument.
METRIC_TOTAL_TIME = f"{BASE_URL}/execution/Metric/TotalTime/1/0"
METRIC_TOTAL_COST = f"{BASE_URL}/execution/Metric/TotalCost/1/0"
EXECUTION_CONDITION_SET = f"{BASE_URL}/execution/ConditionSet/1/0"
EXECUTION_PRE = f"{BASE_URL}/execution/ConditionSet/Pre/1/0"
EXECUTION_INVARIANT = f"{BASE_URL}/execution/ConditionSet/Invariant/1/0"
EXECUTION_POST = f"{BASE_URL}/execution/ConditionSet/Post/1/0"
EXECUTION_EFFECT_SET = f"{BASE_URL}/execution/EffectSet/1/0"
EXECUTION_START = f"{BASE_URL}/execution/EffectSet/Start/1/0"
EXECUTION_DURING = f"{BASE_URL}/execution/EffectSet/During/1/0"
EXECUTION_END = f"{BASE_URL}/execution/EffectSet/End/1/0"
# The kinds of a term (draft 6): a Fluent is one property of one subject, a Relation (conditions) or an Effect applies
# its operator, the supplemental semantic id, to a Fluent and (unless the operator is unary) one operand.
EXECUTION_FLUENT = f"{BASE_URL}/execution/Fluent/1/0"
EXECUTION_RELATION = f"{BASE_URL}/execution/Relation/1/0"
EXECUTION_EFFECT = f"{BASE_URL}/execution/Effect/1/0"
EXECUTION_TERM_SUBJECT = f"{BASE_URL}/execution/Term/Subject/1/0"
EXECUTION_TERM_VALUE = f"{BASE_URL}/execution/Term/Value/1/0"
EXECUTION_TERM_VALUE_REFERENCE = f"{BASE_URL}/execution/Term/ValueReference/1/0"
# An arithmetic operand is text: a Formula (infix) beside the Arguments (ReferenceElements) its names stand for.
EXECUTION_TERM_FORMULA = f"{BASE_URL}/execution/Term/Formula/1/0"
# Draft 10: a Formula is an SMC (its result's meaning as supplemental semantic id, its unit a qualifier) holding its Text and Arguments.
EXECUTION_FORMULA_TEXT = f"{BASE_URL}/execution/Term/Formula/Text/1/0"
EXECUTION_FORMULA_ARGUMENTS = f"{BASE_URL}/execution/Term/Arguments/1/0"
EXECUTION_FORMULA_ARGUMENT = f"{BASE_URL}/execution/Term/Argument/1/0"
OPENMATH = "http://www.openmath.org/cd/"
# The identifiers of what a term does are OpenMath symbols (<CDBase>/<cd>#<name>, docs/execution-model.md 5.4): OpenMath's
# own content dictionaries where it has the symbol (relation1, set1, logic1, quant1), the lab's where it has not
# (docs/cd/exec-conditions.ocd, exec-effects.ocd, exec-temporal.ocd, exec-metric.ocd). The semantic id says the structure, the symbol the meaning.
CD_BASE = f"{BASE_URL}/cd"
OM_EQ, OM_NEQ, OM_LT = f"{OPENMATH}relation1#eq", f"{OPENMATH}relation1#neq", f"{OPENMATH}relation1#lt"
OM_LEQ, OM_GT, OM_GEQ = f"{OPENMATH}relation1#leq", f"{OPENMATH}relation1#gt", f"{OPENMATH}relation1#geq"
OM_IN, OM_NOTIN = f"{OPENMATH}set1#in", f"{OPENMATH}set1#notin"
OM_AND, OM_OR, OM_NOT = f"{OPENMATH}logic1#and", f"{OPENMATH}logic1#or", f"{OPENMATH}logic1#not"
OM_EXISTS, OM_FORALL = f"{OPENMATH}quant1#exists", f"{OPENMATH}quant1#forall"
EXEC_UNCHANGED = f"{CD_BASE}/exec-conditions#unchanged"
EXEC_ASSIGN, EXEC_INCREASE, EXEC_DECREASE = (f"{CD_BASE}/exec-effects#{n}" for n in ("assign", "increase", "decrease"))
EXEC_MEASURED, EXEC_CLEAR, EXEC_ADD, EXEC_REMOVE = (f"{CD_BASE}/exec-effects#{n}" for n in ("measured", "clear", "add", "remove"))
EXEC_WHEN, EXEC_ONE_OF = f"{CD_BASE}/exec-effects#when", f"{CD_BASE}/exec-effects#oneOf"
EXEC_ALWAYS, EXEC_SOMETIME, EXEC_AT_MOST_ONCE = (f"{CD_BASE}/exec-temporal#{n}" for n in ("always", "sometime", "atMostOnce"))
EXEC_SOMETIME_BEFORE, EXEC_SOMETIME_AFTER, EXEC_WITHIN = (
    f"{CD_BASE}/exec-temporal#{n}" for n in ("sometimeBefore", "sometimeAfter", "within"))
EXEC_MINIMIZE, EXEC_MAXIMIZE = (f"{CD_BASE}/exec-metric#{n}" for n in ("minimize", "maximize"))
# The display name of a node that carries a symbol is the symbol as a word (draft 8, docs/execution-model.md 5.9): a view for
# viewers that show the display name before the idShort, generated by the builders and read by no consumer. The lab's
# dictionaries (docs/cd/*.ocd) give each of their symbols the same word as the first words of its description.
SYMBOL_LABELS = {
    OM_EQ: "Equals", OM_NEQ: "NotEquals", OM_LT: "Less", OM_LEQ: "LessOrEqual", OM_GT: "Greater", OM_GEQ: "GreaterOrEqual",
    OM_IN: "In", OM_NOTIN: "NotIn", EXEC_UNCHANGED: "Unchanged",
    EXEC_ASSIGN: "Assign", EXEC_INCREASE: "Increase", EXEC_DECREASE: "Decrease", EXEC_MEASURED: "Measured",
    EXEC_CLEAR: "Clear", EXEC_ADD: "Add", EXEC_REMOVE: "Remove",
    OM_AND: "And", OM_OR: "Or", OM_NOT: "Not", OM_EXISTS: "Exists", OM_FORALL: "ForAll", EXEC_WHEN: "When",
    EXEC_ONE_OF: "OneOf",
    EXEC_ALWAYS: "Always", EXEC_SOMETIME: "Sometime", EXEC_AT_MOST_ONCE: "AtMostOnce", EXEC_SOMETIME_BEFORE: "SometimeBefore",
    EXEC_SOMETIME_AFTER: "SometimeAfter", EXEC_WITHIN: "Within",
    EXEC_MINIMIZE: "Minimize", EXEC_MAXIMIZE: "Maximize",
}
EXECUTION_RATE = f"{BASE_URL}/execution/Effect/Rate/1/0"
EXECUTION_AND = f"{BASE_URL}/execution/And/1/0"
EXECUTION_OR = f"{BASE_URL}/execution/Or/1/0"
EXECUTION_NOT = f"{BASE_URL}/execution/Not/1/0"
EXECUTION_EXISTS = f"{BASE_URL}/execution/Exists/1/0"
EXECUTION_FOR_ALL = f"{BASE_URL}/execution/ForAll/1/0"
EXECUTION_QUANTIFIED_VARIABLE = f"{BASE_URL}/execution/Variable/1/0"
EXECUTION_BODY = f"{BASE_URL}/execution/Body/1/0"
EXECUTION_WHEN = f"{BASE_URL}/execution/When/1/0"
EXECUTION_WHEN_CONDITION = f"{BASE_URL}/execution/When/Condition/1/0"
EXECUTION_WHEN_THEN = f"{BASE_URL}/execution/When/Then/1/0"
EXECUTION_ONE_OF = f"{BASE_URL}/execution/OneOf/1/0"
EXECUTION_OUTCOME = f"{BASE_URL}/execution/OneOf/Outcome/1/0"
# The qualifier of the Outcome that normally happens, which a plan and a schedule count on (D77 (3)).
EXECUTION_EXPECTED_OUTCOME = f"{BASE_URL}/execution/ExpectedOutcome/1/0"

# What selects an Outcome of a OneOf (D40): conditions on the state after the action.
EXECUTION_OUTCOME_CONDITION = f"{BASE_URL}/execution/OneOf/Outcome/Condition/1/0"

# How the behaviour tree calls the realizing skill and reads its answer (D40, replacing D34's Lua Translation): one
# operand per input of the realizing Operation, and which outputs say that it succeeded or why it failed.
EXECUTION_SKILL_INVOCATION = f"{BASE_URL}/execution/SkillInvocation/1/0"
EXECUTION_SKILL_INVOCATION_INPUTS = f"{BASE_URL}/execution/SkillInvocation/Inputs/1/0"
EXECUTION_SKILL_INVOCATION_INPUT = f"{BASE_URL}/execution/SkillInvocation/Input/1/0"
EXECUTION_SKILL_INVOCATION_VARIABLE = f"{BASE_URL}/execution/SkillInvocation/Input/Variable/1/0"
EXECUTION_SKILL_INVOCATION_SUCCESS = f"{BASE_URL}/execution/SkillInvocation/Success/1/0"
EXECUTION_SKILL_INVOCATION_OUTPUT = f"{BASE_URL}/execution/SkillInvocation/Output/1/0"
EXECUTION_SKILL_INVOCATION_ERROR_CODE = f"{BASE_URL}/execution/SkillInvocation/ErrorCode/1/0"
# A reading of an input's operand (supplemental semantic id of the Input): the uuid of a unit's IRI (urn:uuid:<uuid>, D35).
EXECUTION_SKILL_INVOCATION_UUID = f"{BASE_URL}/execution/SkillInvocation/Uuid/1/0"

# The role of an Operation variable (D27): a parameter the payload is built from.
OPERATION_VARIABLE_PARAMETER = f"{BASE_URL}/aas/OperationVariable/Parameter/1/0"
# A parameter that may be sent as a reference, resolved by the DMP at the call (D27).
OPERATION_VARIABLE_ACCEPTS_REFERENCE = f"{BASE_URL}/aas/OperationVariable/AcceptsReference/1/0"

# The Knowledge of an asset's Variables: the state variables of a subject, of which kind each is, and where they are kept.
VARIABLES_KNOWLEDGE = f"{BASE_URL}/variables/Knowledge/1/0"
STATE_VARIABLE = f"{BASE_URL}/state/StateVariable/1/0"
STATE_VARIABLE_INITIAL = f"{BASE_URL}/state/StateVariable/Initial/1/0"
STATE_VARIABLE_SUBJECT = f"{BASE_URL}/state/StateVariable/Subject/1/0"
STATE_VARIABLE_VALUE_TYPE = f"{BASE_URL}/state/StateVariable/ValueType/1/0"
STATE_VARIABLE_CARDINALITY = f"{BASE_URL}/state/StateVariable/Cardinality/1/0"
# What the world does without an action (draft 2): processes (continuous) and events (instantaneous) of a Knowledge,
# and the derivation of a derived variable.
STATE_PROCESSES = f"{BASE_URL}/state/Processes/1/0"
STATE_PROCESS = f"{BASE_URL}/state/Process/1/0"
STATE_EVENTS = f"{BASE_URL}/state/Events/1/0"
STATE_EVENT = f"{BASE_URL}/state/Event/1/0"
STATE_DYNAMICS_CONDITION = f"{BASE_URL}/state/Dynamics/Condition/1/0"
STATE_DYNAMICS_EFFECTS = f"{BASE_URL}/state/Dynamics/Effects/1/0"
STATE_DERIVATION = f"{BASE_URL}/state/Derivation/1/0"
STATE_DERIVATION_HOLDS = f"{BASE_URL}/state/Derivation/Holds/1/0"
STATE_SPARQL_TARGET = f"{BASE_URL}/state/SparqlTarget/1/0"
STATE_SPARQL_TARGET_ENDPOINT = f"{BASE_URL}/state/SparqlTarget/Endpoint/1/0"
STATE_SPARQL_TARGET_GRAPH = f"{BASE_URL}/state/SparqlTarget/Graph/1/0"

# The state store every Knowledge of this workspace points at (plans/kg-planning-execution-PLAN.md, 4.1).
STATE_STORE_ORIGIN = "http://state-store:7878"
STATE_STORE_GRAPH = f"{BASE_URL}/state"

# ═══════════════════════════════════════════════════════════════════════════════
# Submodel ids
# ═══════════════════════════════════════════════════════════════════════════════
# The id injector gives each submodel of a resource the id ``{aas_id}/submodels/<idShort>``; references into a
# resource's own submodels are authored against these and resolved with it.

AID_SUBMODEL_ID = "{aas_id}/submodels/AssetInterfacesDescription"
SKILLS_SUBMODEL_ID = "{aas_id}/submodels/Skills"
VARIABLES_SUBMODEL_ID = "{aas_id}/submodels/Variables"
PARAMETERS_SUBMODEL_ID = "{aas_id}/submodels/Parameters"
CAPABILITIES_SUBMODEL_ID = "{aas_id}/submodels/CapabilityDescription"
HIERARCHICAL_STRUCTURES_SUBMODEL_ID = "{aas_id}/submodels/HierarchicalStructures"

# ═══════════════════════════════════════════════════════════════════════════════
# AID extension (docs/aid-extension.md) — WoT TD terms AID 1.2 does not carry.
# IRIs are those of the TD 1.1 JSON-LD context (td:, hctl:, jsonschema:).
# ═══════════════════════════════════════════════════════════════════════════════

WOT_TD = "https://www.w3.org/2019/wot/td#"
WOT_HCTL = "https://www.w3.org/2019/wot/hypermedia#"
WOT_JSONSCHEMA = "https://www.w3.org/2019/wot/json-schema#"

# Affordance members. AID gives a property member its own id
# (``…/1/0/PropertyDefinition``) and the TD class to the container; actions
# and events follow the same pattern with ids in this project's namespace.
AID_ACTION_DEFINITION = f"{BASE_URL}/aid/ActionDefinition/1/0"
AID_EVENT_DEFINITION = f"{BASE_URL}/aid/EventDefinition/1/0"
AID_WOT_NAME = f"{WOT_TD}name"

# ActionAffordance
AID_ACTION_INPUT = f"{WOT_TD}hasInputSchema"
AID_ACTION_OUTPUT = f"{WOT_TD}hasOutputSchema"
AID_WOT_SAFE = f"{WOT_TD}isSafe"
AID_WOT_IDEMPOTENT = f"{WOT_TD}isIdempotent"
AID_SYNCHRONOUS = f"{WOT_TD}isSynchronous"

# EventAffordance
AID_EVENT_SUBSCRIPTION = f"{WOT_TD}hasSubscriptionSchema"
AID_EVENT_DATA = f"{WOT_TD}hasNotificationSchema"
AID_EVENT_DATA_RESPONSE = f"{WOT_TD}hasNotificationResponseSchema"
AID_EVENT_CANCELLATION = f"{WOT_TD}hasCancellationSchema"

# DataSchema terms AID marks EXTERNAL (TD 1.1 context, jsonschema: prefix).
# readOnly/writeOnly apply to any data schema, not only to properties.
AID_WOT_READ_ONLY = f"{WOT_JSONSCHEMA}readOnly"
AID_WOT_WRITE_ONLY = f"{WOT_JSONSCHEMA}writeOnly"
AID_WOT_DATA_SCHEMA = f"{WOT_JSONSCHEMA}DataSchema"
AID_WOT_REQUIRED = f"{WOT_JSONSCHEMA}required"
AID_WOT_ONE_OF = f"{WOT_JSONSCHEMA}oneOf"
AID_WOT_ITEMS = f"{WOT_JSONSCHEMA}items"
AID_WOT_EXCLUSIVE_MINIMUM = f"{WOT_JSONSCHEMA}exclusiveMinimum"
AID_WOT_EXCLUSIVE_MAXIMUM = f"{WOT_JSONSCHEMA}exclusiveMaximum"
AID_WOT_MULTIPLE_OF = f"{WOT_JSONSCHEMA}multipleOf"
AID_WOT_PATTERN = f"{WOT_JSONSCHEMA}pattern"
AID_WOT_FORMAT = f"{WOT_JSONSCHEMA}format"
AID_WOT_CONTENT_ENCODING = f"{WOT_JSONSCHEMA}contentEncoding"
AID_WOT_CONTENT_MEDIA_TYPE = f"{WOT_JSONSCHEMA}contentMediaType"

# Form
AID_WOT_OPERATION_TYPE = f"{WOT_HCTL}hasOperationType"
AID_WOT_RESPONSE_FORM = f"{WOT_HCTL}returns"
AID_WOT_ADDITIONAL_RESPONSES = f"{WOT_HCTL}additionalReturns"
AID_WOT_ADDITIONAL_RESPONSE = f"{WOT_HCTL}AdditionalExpectedResponse"
AID_WOT_RESPONSE_SUCCESS = f"{WOT_HCTL}isSuccess"
AID_WOT_RESPONSE_SCHEMA = f"{WOT_HCTL}hasAdditionalOutputSchema"

# MQTT 5 request/reply. The WoT MQTT binding has no request/reply; the request
# carries this topic as its Response Topic and the reply echoes the request's
# Correlation Data.
AID_MQTT_RESPONSE_TOPIC = f"{BASE_URL}/aid/MqttResponseTopic/1/0"

# OPC UA. OPC 10101 v1.00 defines uav:componentOf but no event vocabulary, so
# the event terms live in this project's namespace: the EventType a
# subscription is filtered to (where clause, OfType) and, per data-schema
# property, the field's browse path relative to the event (select clause).
AID_OPCUA_COMPONENT_OF = "http://opcfoundation.org/UA/WoT-Binding/componentOf"
AID_OPCUA_EVENT_TYPE = f"{BASE_URL}/aid/OpcuaEventType/1/0"
AID_OPCUA_EVENT_FIELD = f"{BASE_URL}/aid/OpcuaEventField/1/0"

# ═══════════════════════════════════════════════════════════════════════════════
# AIMC — DMP extensions of the IDTA MappingConfiguration
# ═══════════════════════════════════════════════════════════════════════════════
# IDTA AIMC 2.0 defines Sources, Sinks, Transformation and DefaultPollingInterval.
# Everything an operation mapping adds lives in this project's namespace, so a
# standard AIMC consumer can tell the additions apart. Per invocation:
# command (IDTA Sources/Transformation/Sinks) → response (Response*).

# Response: members of the action's output, the Lua that builds the caller's
# reply, and the elements it writes.
AIMC_RESPONSE_SOURCES = f"{BASE_URL}/aimc/ResponseSources/1/0"
AIMC_RESPONSE_SOURCE = f"{BASE_URL}/aimc/ResponseSource/1/0"
AIMC_RESPONSE_SOURCE_REFERENCE = f"{BASE_URL}/aimc/ResponseSource/Source/1/0"
AIMC_RESPONSE_SOURCE_ID = f"{BASE_URL}/aimc/ResponseSource/SourceId/1/0"
AIMC_RESPONSE_TRANSFORMATION = f"{BASE_URL}/aimc/ResponseTransformation/1/0"
AIMC_RESPONSE_SINKS = f"{BASE_URL}/aimc/ResponseSinks/1/0"
AIMC_RESPONSE_SINK = f"{BASE_URL}/aimc/ResponseSink/1/0"
AIMC_RESPONSE_SINK_REFERENCE = f"{BASE_URL}/aimc/ResponseSink/Sink/1/0"
AIMC_RESPONSE_SINK_ID = f"{BASE_URL}/aimc/ResponseSink/SinkId/1/0"

# Which source updates execute an ordinary mapping.
# A Source's Evaluation: whether it triggers its mapping and how its value is obtained.
AIMC_EVALUATION = f"{BASE_URL}/aimc/Evaluation/1/0"
AIMC_EVALUATION_MODE = f"{BASE_URL}/aimc/Evaluation/Mode/1/0"

# How long a mapping an Operation triggers waits for the device's terminal reply.
AIMC_INVOCATION_TIMEOUT = f"{BASE_URL}/aimc/InvocationTimeout/1/0"

# ═══════════════════════════════════════════════════════════════════════════════
# TimeSeries — DMP profile of IDTA 02008 (TimeSeries SMCs in Variables)
# ═══════════════════════════════════════════════════════════════════════════════
# A TimeSeries SMC is shaped exactly like the IDTA submodel; only the SMC
# itself and the DMP additions (the LinkedSegment's write target, Record fields,
# groups and references) carry ids in this project's namespace.

# The InfluxDB 2 instance every LinkedSegment of this workspace points at.
INFLUX_ORIGIN = "http://influxdb:8086"
INFLUX_ORG = "ap2030"
INFLUX_BUCKET = "ap2030"

TS_COLLECTION = f"{BASE_URL}/variables/TimeSeries/1/0"
TS_RECORD_FIELD = f"{BASE_URL}/timeseries/RecordField/1/0"
TS_RECORD_GROUP = f"{BASE_URL}/timeseries/RecordGroup/1/0"
TS_RECORD_REFERENCE = f"{BASE_URL}/timeseries/RecordReference/1/0"
TS_RECORD_RANGE = f"{BASE_URL}/timeseries/RecordRange/1/0"
TS_RECORD_FILE = f"{BASE_URL}/timeseries/RecordFile/1/0"
TS_RECORD_TEXT = f"{BASE_URL}/timeseries/RecordText/1/0"
TS_RECORD_TAG = f"{BASE_URL}/timeseries/RecordTag/1/0"
TS_INFLUX_TARGET = f"{BASE_URL}/timeseries/InfluxDb2Target/1/0"
TS_INFLUX_TARGET_BUCKET = f"{BASE_URL}/timeseries/InfluxDb2Target/Bucket/1/0"
TS_INFLUX_TARGET_MEASUREMENT = f"{BASE_URL}/timeseries/InfluxDb2Target/Measurement/1/0"
TS_INFLUX_TARGET_TAGS = f"{BASE_URL}/timeseries/InfluxDb2Target/Tags/1/0"
TS_INFLUX_TARGET_TAG = f"{BASE_URL}/timeseries/InfluxDb2Target/Tag/1/0"
TS_INFLUX_TARGET_WRITE_MODE = f"{BASE_URL}/timeseries/InfluxDb2Target/WriteMode/1/0"
