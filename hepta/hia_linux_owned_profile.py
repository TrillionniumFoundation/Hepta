"""One declaration for explicitly selected Linux durable owned-slot operations."""
from copy import deepcopy

MODE = "linux-owned-native-v1"
EXECUTION_PROFILE = "hepta.hia.linux-owned-native.v1"
CATALOG_FILE = "HIA_AGENT_LINUX_OWNED_TOOL_CATALOG.json"
CATALOG_CHECK_FILE = "HIA_AGENT_LINUX_OWNED_CONTRACT_SCHEMA_CHECK.json"
TOOL = "hia_owned_slot"
OBSERVE_TOOL = "hia_owned_observe"
DEFAULT_TOOLS = ("hia_describe", "hia_artifact", "hia_read", "hia_context",
    "hia_inspect", "hia_candidate", "hia_verify", "hia_emit", "hia_evaluate",
    "hia_adopt", "hia_rollback", "hia_slot_status")
ACTIONS = ("acquire", "invoke", "release", "close")
OBSERVATIONS = ("owner", "lease", "invocation")
ACCESS = ("observe_only", "mutate")
READ_ONLY_TOOLS = ("hia_describe", "hia_read", "hia_slot_status", OBSERVE_TOOL)
MAX_PENDING_KEYS = 4096


def declaration():
    return {
        "schema": "hepta.hia.ordinary-execution-mode.v1",
        "execution_mode": MODE, "execution_profile": EXECUTION_PROFILE,
        "host": {"system": "Linux", "machine": "x86_64"},
        "target": "x86_64-linux-gnu",
        "agent": {"tools": [TOOL, OBSERVE_TOOL], "actions": list(ACTIONS),
            "observations": list(OBSERVATIONS), "common_tools": list(DEFAULT_TOOLS),
            "catalog_tools": [*DEFAULT_TOOLS, TOOL, OBSERVE_TOOL],
            "catalog_resource": "docs/" + CATALOG_FILE},
        "operator": {"fields": ["owner", "namespace", "binding_sha256", "access"],
            "access": list(ACCESS), "read_only_tools": list(READ_ONLY_TOOLS),
            "request_arguments_grant_authority": False,
            "context_grants_authority": False},
        "execution": {"implementation": "hepta.hia_owned_leases.OwnedSlotLeases",
            "prepare": "explicit original context/verify/emit/evaluate/adopt operations",
            "invoke": "original adopted shared image and original recorded native budget",
            "abi": "zero to six unsigned scalar arguments; one unsigned scalar result",
            "new_request_after_restart": "explicit mutate operator scope, same owner/binding/namespace and open lease",
            "old_request_after_restart": "exact terminal replay or UNKNOWN observation; never redispatch",
            "unknown": "durable pending intent retains and fences its lease",
            "closed": "cannot reopen or admit new work",
            "observation": "existing owner only; no owner/lease creation or native call"},
        "entrypoints": {"sdk": "linux_owned_execution_scope and HIAAgentService",
            "worker": "hia-agent-worker --execution-mode " + MODE,
            "mcp": "Runtime operator-selected " + MODE + " adapter"},
        "unsupported": ["implicit Context creation", "caller-supplied owner or binding",
            "caller-supplied lease object or executable", "native helper/producers mixed selection",
            "foreign buffers", "floating-point or SIMD arguments", "unconfirmed invocation retry"],
        "registry_grants_execution": False,
    }


def tool_shapes(artifact, profile, digest, identifier, u64):
    def obj(properties, required=None):
        return {"type": "object", "properties": properties,
                "required": list(properties) if required is None else required,
                "additionalProperties": False}
    def nullable(value):
        return {"anyOf": [value, {"type": "null"}]}
    ids = {"type": "array", "items": identifier, "maxItems": MAX_PENDING_KEYS}
    base = {"catalog_sha256": digest, "request_key": identifier, "execution_profile": profile}
    fields = {
        "acquire": {"target_slot": identifier, "expected_generation": u64,
                    "expected_artifact": artifact},
        "invoke": {"acquire_request_key": identifier,
                   "function": {"type": "string", "pattern": "^[A-Za-z_][A-Za-z_0-9]{0,127}$",
                                "not": {"pattern": "[^A-Za-z_0-9]"}},
                   "arguments": {"type": "array", "items": u64, "maxItems": 6}},
        "release": {"acquire_request_key": identifier},
        "close": {},
    }
    mutation_input = {"type": "object", "oneOf": [
        obj({**deepcopy(base), "action": {"const": action}, **deepcopy(fields[action])})
        for action in ACTIONS]}
    lease = obj({"request_key": identifier, "lease_id": identifier, "target_slot": identifier,
                 "generation": u64, "artifact": artifact, "state": {"enum": ["active", "released"]}})
    common_result = {"execution_mode": {"const": MODE}, "owner": identifier,
                     "namespace": identifier, "binding_sha256": digest,
                     "owner_state": {"enum": ["open", "closing", "closed"]}}
    native_values = {"type": "array", "items": u64, "maxItems": 1}
    mutation_result = obj({**deepcopy(common_result), "action": {"enum": list(ACTIONS)},
        "lease": nullable(lease), "invocation_request_key": nullable(identifier),
        "native_status": nullable({"type": "string", "minLength": 1, "maxLength": 128}),
        "native_values": nullable(native_values), "termination_confirmed": {"type": "boolean"},
        "released": {"type": "boolean"}, "closed": {"type": "boolean"},
        "receipt": artifact})
    observed = {"owner": {}, "lease": {"acquire_request_key": identifier},
                "invocation": {"acquire_request_key": identifier, "invocation_request_key": identifier}}
    observe_input = {"type": "object", "oneOf": [
        obj({**deepcopy(base), "kind": {"const": kind}, **deepcopy(observed[kind])})
        for kind in OBSERVATIONS]}
    observe_result = obj({**deepcopy(common_result), "kind": {"enum": list(OBSERVATIONS)},
        "lease": nullable(lease), "invocation_request_key": nullable(identifier),
        "invocation_state": nullable({"enum": ["absent", "pending", "complete"]}),
        "native_status": nullable({"type": "string", "minLength": 1, "maxLength": 128}),
        "native_values": nullable(native_values), "termination_confirmed": {"type": "boolean"},
        "active_acquisitions": u64, "pending_invocations": ids,
        "read_only": {"const": True}, "execution_authority_granted": {"const": False}})
    return (mutation_input, mutation_result), (observe_input, observe_result)
