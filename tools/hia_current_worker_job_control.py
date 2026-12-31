"""Author the current Core's explicit native durable-job control profile.

The original public catalog and controller sources are retained. Generated
policies require fresh native compilation and consumer qualification.
"""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path
import sys
from tools import hia_current_worker_manifest as manifest
from tools.hia_current_worker_controller_products import Capture, decode, pin
from tools.hia_current_worker_products import Outputs, require, write_new, json_new

PROFILE = "current-Core-native-job-control-v1"
SCHEMA = "hepta.hia.current-native-worker-job-control-authoring.v1"
CONTRACT = "hepta.hia.job-control.v1"
NAMES = ("hia_job_status_v1", "hia_job_cancel_v1")
HISTORICAL_ALGORITHM = {
    "commit": "ce8a38df1f242d2edd655f60a881c7651f010faf",
    "path": "tools/generate_hia_mcp_job_control_v1.py",
    "blob": "3eae10fc824a2f192c97374329ccbc35b9be40d0",
}
PUBLIC_TOOLS = (
    "hia_describe", "hia_artifact", "hia_read", "hia_context", "hia_inspect",
    "hia_candidate", "hia_verify", "hia_emit", "hia_evaluate", "hia_adopt",
    "hia_rollback", "hia_slot_status",
)
PRIVATE_TOOLS = ("request_history", "request_archive", "usage_stats")
CONTROL_MAGIC = int.from_bytes(b"HIAMJC01", "little")
S_MODE, S_UNWRAPPED, S_OPERATION, S_OUTER_TOOL = 34200, 34208, 34224, 34240
S_CONTROL_ARGS, S_CONTROL_OPERATION = 281 << 20, 280 << 20
B_MODE, B_OPERATION, B_RAW_SIZE, B_PACKET = 61000, 61016, 61032, 61040
B_OBSERVATION = 28311552
BOOT = "examples/hia_bootstrap/"
ROLE_NAMES = (
    "service_dispatch", "service_response", "sdk_request",
    "bridge_bootstrap", "bridge_registry", "bridge_result", "bridge_process",
    "audit_session", "audit_records", "audit_archive_query",
)
BASE_FILES = {
    "service_dispatch": BOOT + "mcp_service_dispatch.hepta",
    "service_response": BOOT + "mcp_service_response.hepta",
    "sdk_request": BOOT + "mcp_sdk_request.hepta",
    **{name: BOOT + "mcp_job_" + name + ".hepta" for name in ROLE_NAMES
       if name.startswith("bridge_")},
    **{name: BOOT + "mcp_request_" + name + ".hepta" for name in ROLE_NAMES
       if name.startswith("audit_")},
}
MODULES = (
    "hepta.hia_agent_assembly", "tools.generate_hia_mcp_service",
    "tools.generate_hia_mcp_job_bridge", "tools.generate_hia_mcp_service_owner_common",
    "tools.generate_hia_mcp_job_bridge_common", "tools.generate_hia_mcp_sdk_request",
    "tools.generate_hia_mcp_request", "tools.hia_mcp_service_tool_ordinals",
    "tools.generate_hia_worker_config_json", "tools.generate_hia_mcp_service_session",
    "tools.generate_hia_mcp_service_dispatch", "tools.generate_hia_mcp_service_response",
    "tools.generate_hia_mcp_job_bridge_bootstrap", "tools.generate_hia_mcp_job_bridge_registry",
    "tools.generate_hia_mcp_job_bridge_result", "tools.generate_hia_mcp_job_bridge_process",
    "tools.generate_hia_mcp_request_audit_session", "tools.generate_hia_mcp_request_audit_records",
    "tools.generate_hia_mcp_request_audit_archive_query",
)
QUALIFICATION_FLAGS = (
    "native_execution", "complete_worker_authority", "worker_release_qualified",
    "installed_execution_qualified", "request_recovery_qualified",
    "default_sealed_memfd_qualified", "independent_semantic_refinement_proof",
)


def validate_public_tools(names):
    require(type(names) in (tuple, list) and tuple(names) == PUBLIC_TOOLS,
            "complete current twelve-tool public catalog required")
    return tuple(names)


def literal_dispatch(source, name):
    nodes = [node for node in ast.parse(source).body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(nodes) == 1, "unique literal dispatch function required")
    node = nodes[0]
    require(len(node.args.args) == 1 and node.args.args[0].arg == "value"
            and len(node.body) > 1, "literal dispatch signature differs")
    mapping = {}
    for item in node.body[:-1]:
        require(isinstance(item, ast.If) and not item.orelse
                and isinstance(item.test, ast.Compare)
                and isinstance(item.test.left, ast.Name) and item.test.left.id == "value"
                and len(item.test.ops) == 1 and isinstance(item.test.ops[0], ast.Eq)
                and len(item.test.comparators) == 1
                and isinstance(item.test.comparators[0], ast.Constant)
                and type(item.test.comparators[0].value) is int
                and len(item.body) == 1 and isinstance(item.body[0], ast.Return)
                and isinstance(item.body[0].value, ast.Constant)
                and type(item.body[0].value.value) is int,
                "current literal dispatch branch differs")
        key, value = item.test.comparators[0].value, item.body[0].value.value
        require(key > 0 and value > 0 and key not in mapping,
                "duplicate or invalid current dispatch ordinal")
        mapping[key] = value
    final = node.body[-1]
    require(isinstance(final, ast.Return) and isinstance(final.value, ast.Constant)
            and type(final.value.value) is int and final.value.value == 0,
            "current literal dispatch must reject unknown tokens")
    return mapping

def validate_layout(service_common, bridge_common):
    require(service_common.STATE_BYTES == 384 << 20
            and bridge_common.STATE_BYTES == 256 << 20,
            "current native controller state extents differ")
    expected_service = {
        "TABLE": 32768, "SCHEDULE_DESCRIPTOR": 35840, "TASK_TABLE": 36864,
        "TASK_BYTES": 128, "TASK_COUNT": 32, "ORIGINAL_ARGS": 278 << 20,
        "NORMAL_ARGS": 279 << 20, "BRIDGE_IMAGE": 288 << 20,
        "BRIDGE_CAP": 16 << 20, "AUDIT_IMAGE": 352 << 20,
    }
    expected_bridge = {
        "TABLE": 32768, "SCAN": B_OBSERVATION, "SCAN_HASHES": 29360128,
        "CHILD_IN": 33554432, "CHILD_OUT": 50331648,
        "HOST_ISOLATED": 816, "NATIVE_JOBS_CONFIGURED": 824, "SYSTEM_JOBCTL": 832,
    }
    for key, value in expected_service.items():
        require(service_common.C.get(key) == value, "current service layout differs: " + key)
    for key, value in expected_bridge.items():
        require(bridge_common.C.get(key) == value, "current bridge layout differs: " + key)
    for common, count, ceiling in ((service_common, 36, S_MODE), (bridge_common, 61, 60576)):
        require(type(common.SLOT) is dict and len(common.SLOT) == count
                and list(common.SLOT.values()) == [32768 + i * 16 for i in range(count)]
                and max(common.SLOT.values()) + 16 < ceiling,
                "current native slot layout overlaps the explicit control region")
    require(S_OUTER_TOOL + 16 < expected_service["SCHEDULE_DESCRIPTOR"]
            and S_CONTROL_OPERATION + 1536 < S_CONTROL_ARGS
            and S_CONTROL_ARGS + 524288 < expected_service["BRIDGE_IMAGE"]
            and B_PACKET + 8 < 65536
            and B_OBSERVATION + 262144 < expected_bridge["SCAN_HASHES"],
            "explicit current control regions overlap")


class CurrentAuthority:
    """Current declarations plus outer ordinary-Git/source admission precondition."""
    def __init__(self, capture, context):
        self.capture = capture
        self.root, self.rows, _ = manifest.core_inputs(capture, context)
        self.head, self.tree = context["core"]["head"], context["core"]["tree"]
        self.pins, self.modules, self.checked_roles = {}, {}, {}
        self.render_assembly = self.module("hepta.hia_agent_assembly").render_assembly
        self.service = self.module("tools.generate_hia_mcp_service")
        self.bridge = self.module("tools.generate_hia_mcp_job_bridge")
        self.service_common = self.module("tools.generate_hia_mcp_service_owner_common")
        self.bridge_common = self.module("tools.generate_hia_mcp_job_bridge_common")
        self.sdk = self.module("tools.generate_hia_mcp_sdk_request")
        self.config_author = self.module("tools.generate_hia_worker_config_json")
        ordinal = self.module("tools.hia_mcp_service_tool_ordinals")
        self.module("tools.generate_hia_mcp_request")
        raw_catalog = manifest._current(capture, self.root, self.rows,
            "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json", self.pins)
        self.catalog = decode(raw_catalog)
        require(type(self.catalog) is dict and type(self.catalog.get("tools")) is list,
                "actual current tool catalog is required")
        self.public_tools = validate_public_tools([tool["name"] for tool in self.catalog["tools"]])
        require(tuple(ordinal.public_tool_names()) == self.public_tools
                and tuple(ordinal.legacy_tool_names()) == self.public_tools[:-1],
                "current public/private ordinal declarations disagree")
        self.sdk_tools = self.public_tools[:-1] + PRIVATE_TOOLS + self.public_tools[-1:]
        self.sdk_tokens = tuple(dict.fromkeys((*self.sdk.KEYS, *self.sdk.METHODS,
            *self.sdk.STANDARD, *self.sdk_tools, *self.sdk.VERSIONS,
            "2.0", "light", "dark", "ref/resource", "ref/prompt")))
        expected = {self.sdk_tokens.index(name) + 1: i
                    for i, name in enumerate(self.sdk_tools, 1)}
        require(literal_dispatch(self.sdk.program(), "sdk_tool") == expected,
                "actual current SDK ordinals differ from the retained private prefix")
        session = self.module("tools.generate_hia_mcp_service_session")
        marker = ("    tool = session_get(w, 56)\n"
                  "    if action == 2 and tool >= 12:\n"
                  "        tool = tool+1\n"
                  "    put(o, 32, choose(action == 5, 12, tool))")
        require(type(session.POLICY) is str and session.POLICY.count(marker) == 1,
                "actual current session/resource ordinal mapping differs")
        validate_layout(self.service_common, self.bridge_common)

    def module(self, name):
        require(name in MODULES, "undeclared current job-control author")
        if name not in self.modules:
            module = manifest._current_import(self.capture, self.root, self.rows, name, self.pins)
            if hasattr(module, "ROOT"):
                require(Path(module.ROOT).resolve(strict=True) == self.root,
                        "current author root differs from the selected Core")
            self.modules[name] = module
        return self.modules[name]

    def document_author(self, role):
        require(role in ROLE_NAMES, "unknown current control role")
        if role.startswith("bridge_"):
            return self.bridge
        return self.config_author if role == "sdk_request" else self.service

    def checked_source(self, role, source):
        require(role in ROLE_NAMES and type(source) is str and source,
                "complete current source role is required")
        name = BASE_FILES[role]
        raw = manifest._current(self.capture, self.root, self.rows, name, self.pins)
        rendered = self.render_assembly(self.document_author(role).document(
            source, Path(name).stem)).encode()
        require(raw == rendered, "checked-in current policy differs from its actual author: " + role)
        value = {"path": name, "source": pin(raw), "dsl": pin(source.encode())}
        old = self.checked_roles.setdefault(role, value)
        require(old == value, "current role changed during authoring")
        return source

    def route_map(self):
        return {name: {"sdk": self.sdk_tools.index(name) + 1,
                       "service": i + 1 if i < 11 else 16}
                for i, name in enumerate(self.public_tools)}

    def close_loaded_sources(self):
        for name, module in sorted(tuple(sys.modules.items())):
            value = getattr(module, "__file__", None)
            if value is None:
                continue
            path = Path(value)
            if path.is_absolute() and path.is_relative_to(self.root):
                relative = path.relative_to(self.root).as_posix()
                manifest._current(self.capture, self.root, self.rows, relative, self.pins)

def one(source, before, after):
    if source.count(before) != 1:
        raise ValueError("reviewed authoring site changed: " + before[:120])
    return source.replace(before, after, 1)


def function(source, name, change):
    nodes = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name == name]
    if len(nodes) != 1:
        raise ValueError("reviewed authoring function changed: " + name)
    before = ast.get_source_segment(source, nodes[0])
    after = change(before)
    ast.parse(after)
    return one(source, before, after)


def fragment(raw, common, prefix, *, text=None, extra=None):
    """Resolve the existing HIA authoring DSL with a disjoint helper namespace."""
    resolved = common.authored(raw, text=text, extra=extra)
    tree = ast.parse(resolved)
    names = {node.name: prefix + node.name for node in tree.body}

    class Rename(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            self.generic_visit(node)
            node.name = names[node.name]
            return node

        def visit_Name(self, node):
            if node.id in names:
                node.id = names[node.id]
            return node

    return ast.unparse(ast.fix_missing_locations(Rename().visit(tree))) + "\n"


def literal_function(name, data):
    raw = data.encode()
    lines = [f"def {name}(w:mutbuf, at:u64) -> u64:"]
    for start in range(0, len(raw), 8):
        part = raw[start:start + 8]
        if len(part) == 8:
            lines.append(f"    put(w, at + {start}, {int.from_bytes(part, 'little')})")
        else:
            lines.extend(f"    store(w, at + {start + index}, {value})" for index, value in enumerate(part))
    lines.append(f"    return at + {len(raw)}")
    return "\n".join(lines) + "\n"


def catalog(current):
    operation = {"type": "object", "additionalProperties": False,
                 "required": ["host", "job_id", "request_sha256", "report_artifact"],
                 "properties": {"host": {"type": "string", "minLength": 1, "maxLength": 128},
                                "job_id": {"type": "string", "pattern": "^[A-Za-z0-9_-]{1,128}$"},
                                "request_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                                "report_artifact": {"type": "null"}}}
    schema = {"type": "object", "additionalProperties": False,
              "required": ["tool", "arguments", "operation"],
              "properties": {"tool": {"type": "string", "enum": list(current.public_tools)},
                             "arguments": {"type": "object"}, "operation": operation}}
    return [
        {"name": NAMES[0], "title": "Observe an Existing Native Durable Job",
         "description": "Observe the exact operation returned by an earlier native HIA call. Supply its original tool and arguments. Missing or mismatched bindings are refused; this route never launches a job. A confirmed terminal publication is distinct from business-result or complete-output qualification.",
         "inputSchema": schema, "annotations": {"readOnlyHint": True, "destructiveHint": False,
                                                   "idempotentHint": True, "openWorldHint": False}},
        {"name": NAMES[1], "title": "Request Cancellation of an Existing Native Durable Job",
         "description": "Request identity-bound cancellation of the exact earlier native HIA operation. Original host/profile authority is rechecked. A signal acknowledgement never confirms termination; observe the same operation afterward. Unknown effects must not be replayed automatically. This differs from cancelling one MCP request.",
         "inputSchema": schema, "annotations": {"readOnlyHint": False, "destructiveHint": True,
                                                   "idempotentHint": False, "openWorldHint": False}},
    ]


SERVICE_REQUEST = r'''
def advance(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    phase = get(w, 0)
    result = get(w, 8)
    if phase == 80:
        if result == 0 or result > 524288:
            return rpc_error(w, 1)
        return decode(o, w, 81, PURE_OUTPUT, result)
    if phase == 81:
        if result < 128 or result > ARENA_BYTES or get(w, ARENA + 64) != 6:
            return rpc_error(w, 1)
        root = ARENA + 64
        if exact_fields(w, root, 0, 3) == False:
            return rpc_error(w, 1)
        tool = own_field(w, root, 0)
        arguments = own_field(w, root, 1)
        operation = own_field(w, root, 2)
        if tool == NONE or get(w, tool) != 4 or arguments == NONE or get(w, arguments) != 6:
            return rpc_error(w, 1)
        ordinal = original_tool(w, tool)
        if ordinal == 0 or exact_fields(w, operation, 3, 4) == False:
            return rpc_error(w, 1)
        host = own_field(w, operation, 3)
        job = own_field(w, operation, 4)
        digest = own_field(w, operation, 5)
        artifact = own_field(w, operation, 6)
        if host == NONE or get(w, host) != 4 or get(w, host + 32) == 0 or get(w, host + 32) > 128:
            return rpc_error(w, 1)
        if job == NONE or get(w, job) != 4 or job_name(w, ARENA + get(w, job + 24), get(w, job + 32)) == False:
            return rpc_error(w, 1)
        if digest == NONE or get(w, digest) != 4 or get(w, digest + 32) != 64 or lowerhex(w, ARENA + get(w, digest + 24), 64) == False:
            return rpc_error(w, 1)
        if artifact == NONE or get(w, artifact) != 0 or get(w, operation + 64) > 512:
            return rpc_error(w, 1)
        bind(w, OUTER_TOOL, get(w, S_TOOL), get(w, S_TOOL + 8))
        end = raw(w, operation, CONTROL_OPERATION)
        bind(w, CONTROL_OPERATION_SLOT, CONTROL_OPERATION, end - CONTROL_OPERATION)
        end = raw(w, tool, CONTROL_OPERATION + 1024)
        bind(w, S_TOOL, CONTROL_OPERATION + 1024, end - CONTROL_OPERATION - 1024)
        end = raw(w, arguments, CONTROL_ARGS)
        put(w, 288, CONTROL_ARGS)
        put(w, 296, end - CONTROL_ARGS)
        put(w, 264, ordinal)
        put(w, CONTROL_UNWRAPPED, 1)
        return enter(w, 3, 10)
    return 0

def exact_fields(w:mutbuf, parent:u64, first:u64, count:u64) -> bool:
    if parent == NONE or get(w, parent) != 6:
        return False
    seen = 0
    child = get(w, parent + 24)
    while child != NONE:
        row = ARENA + 64 + child * 72
        key = first
        matched = False
        while key < first + count:
            if text_is(w, ARENA + get(w, row + 40), get(w, row + 48), key):
                bit = 1 << (key - first)
                if seen & bit != 0:
                    return False
                seen = seen | bit
                matched = True
            key = key + 1
        if matched == False:
            return False
        child = get(w, row + 16)
    return seen == (1 << count) - 1

def own_field(w:mutbuf, parent:u64, key:u64) -> u64:
    if parent == NONE or get(w, parent) != 6:
        return NONE
    child = get(w, parent + 24)
    while child != NONE:
        row = ARENA + 64 + child * 72
        if text_is(w, ARENA + get(w, row + 40), get(w, row + 48), key):
            return row
        child = get(w, row + 16)
    return NONE

def job_name(w:mutbuf, at:u64, size:u64) -> bool:
    if size == 0 or size > 128:
        return False
    index = 0
    while index < size:
        ch = byte(w, at + index)
        if (ch < 65 or ch > 90) and (ch < 97 or ch > 122) and (ch < 48 or ch > 57) and ch != 45 and ch != 95:
            return False
        index = index + 1
    return True

def original_tool(w:mutbuf, row:u64) -> u64:
    index = 0
    while index < 12:
        if text_is(w, ARENA + get(w, row + 24), get(w, row + 32), 7 + index):
            return choose(index == 11, 16, index + 1)
        index = index + 1
    return 0
'''


def service_dispatch(current):
    module = current.module("tools.generate_hia_mcp_service_dispatch")
    original = current.checked_source("service_dispatch", module.source())
    source = original
    source = function(source, "advance", lambda value: one(value, "    if phase == 50 or phase == 51:",
        "    if phase == 80 or phase == 81:\n        return jobs_request_advance(s, o, w)\n    if phase == 50 or phase == 51:"))
    source = function(source, "advance", lambda value: one(value, "        action = get(w, 256)\n        if action == 1:",
        f"        put(w, {S_MODE}, choose(get(w, 264) == 17, 1, choose(get(w, 264) == 18, 2, 0)))\n        put(w, {S_UNWRAPPED}, 0)\n        action = get(w, 256)\n        if action == 1:"))
    source = function(source, "advance", lambda value: one(value,
        "    if phase == 10:\n        action = get(w, 256)",
        f"    if phase == 10:\n        if get(w, {S_MODE}) != 0 and get(w, {S_UNWRAPPED}) == 0:\n            if get(w, 2016) != 0:\n                return rpc_error(w, 4)\n            if get(w, 296) == 0 or get(w, 296) > 524288:\n                return rpc_error(w, 1)\n            return pure(o, w, 80, 2, get(w, 288), get(w, 296), 117440512, 8388608, 134217728, {current.service_common.C['W_CANONICAL']})\n        action = get(w, 256)"))
    source = function(source, "advance", lambda value: one(value,
        "    if phase == 2:\n        if result != 0:",
        f"    if phase == 2:\n        if get(w, {S_MODE}) != 0 and result != 0:\n            return rpc_error(w, 1)\n        if result != 0:"))
    source = function(source, "advance", lambda value: one(value,
        "    if phase == 3:\n        if result == 0 or result > 524288:",
        f"    if phase == 3:\n        if get(w, {S_MODE}) != 0 and (result == 0 or result > 524288):\n            return rpc_error(w, 1)\n        if result == 0 or result > 524288:"))
    source = function(source, "descriptor", lambda value: one(value, "get(w, 264) > 16", "get(w, 264) > 18"))
    source = function(source, "tool_json", lambda value: one(value, "    return at", "    return jobs_tool_name(w, role, at)"))
    source = function(source, "history_catalog", lambda value: one(value,
        "    return control_reply(w, 117440512, at - 117440512)",
        "    at = jobs_catalog_extension(w, at - 2)\n    return control_reply(w, 117440512, at - 117440512)"))
    old_magic = int.from_bytes(b"HIAMJB01", "little")
    source = function(source, "bridge_frame", lambda value: one(value,
        f"    put(w, body, {old_magic})", f"    put(w, body, choose(get(w, {S_MODE}) == 0, {old_magic}, {CONTROL_MAGIC}))"))
    source = function(source, "bridge_frame", lambda value: one(value,
        "    put(w, body + 64, 0)\n    at = cp(w, 32944, body + 72)",
        f"    put(w, body + 64, get(w, {S_MODE}))\n    if get(w, {S_MODE}) != 0:\n        put(w, body + 72, get(w, {S_OPERATION + 8}))\n        put(w, body + 80, 0)\n    at = cp(w, 32944, body + choose(get(w, {S_MODE}) == 0, 72, 88))"))
    source = function(source, "bridge_frame", lambda value: one(value,
        "    put(w, start + 8, at - body)",
        f"    if get(w, {S_MODE}) != 0:\n        at = cp(w, {S_OPERATION}, at)\n    put(w, start + 8, at - body)"))
    source += fragment(SERVICE_REQUEST, current.service_common, "jobs_request_", extra={
        "CONTROL_OPERATION": S_CONTROL_OPERATION, "CONTROL_OPERATION_SLOT": S_OPERATION,
        "CONTROL_ARGS": S_CONTROL_ARGS, "CONTROL_UNWRAPPED": S_UNWRAPPED, "OUTER_TOOL": S_OUTER_TOOL,
        "_checks": ("tool", "arguments", "operation", "host", "job_id", "request_sha256", "report_artifact", *current.public_tools)})
    source += "\ndef jobs_tool_name(w:mutbuf, role:u64, at:u64) -> u64:\n    if role == 17:\n        return jobs_status_name(w, at)\n    if role == 18:\n        return jobs_cancel_name(w, at)\n    return at\n"
    source += literal_function("jobs_status_name", json.dumps(NAMES[0]))
    source += literal_function("jobs_cancel_name", json.dumps(NAMES[1]))
    source += literal_function("jobs_catalog_extension", "," + ",".join(json.dumps(row, separators=(",", ":")) for row in catalog(current)) + "]}")
    return source


SERVICE_COMPLETION = r'''
def advance(w:mutbuf, result:u64) -> u64:
    if result >= 4294967292 or get(w, 280) != 2:
        return 0
    root = ARENA + 64
    if str_is(w, own_field(w, root, 0), 3) == False:
        return 0
    status = field(w, F_STATUS)
    if str_is(w, status, 5):
        return 1
    if str_is(w, status, 4) == False:
        return 0
    error = field(w, F_ERROR)
    retry = own_field(w, error, 2)
    if boolean(w, retry, 0) == False:
        return 0
    code = own_field(w, error, 1)
    if str_is(w, code, 6) or str_is(w, code, 7) or str_is(w, code, 8):
        return 2
    return 0

def own_field(w:mutbuf, parent:u64, key:u64) -> u64:
    if parent == NONE or get(w, parent) != 6:
        return NONE
    child = get(w, parent + 24)
    found = NONE
    while child != NONE:
        row = ARENA + 64 + child * 72
        if text_is(w, ARENA + get(w, row + 40), get(w, row + 48), key):
            if found != NONE:
                return NONE
            found = row
        child = get(w, row + 16)
    return found
'''


def service_response(current):
    module = current.module("tools.generate_hia_mcp_service_response")
    original = current.checked_source("service_response", module.source())
    source = function(original, "advance", lambda value: one(value, "    if phase == 0:",
        f"    if phase == 0:\n        if get(w, {S_MODE}) != 0 and get(w, {S_UNWRAPPED}) != 0:\n            put(w, 264, get(w, {S_MODE}) + 16)\n            bind(w, 33024, get(w, {S_OUTER_TOOL}), get(w, {S_OUTER_TOOL + 8}))"))
    source = function(source, "advance", lambda value: one(value,
        "        completion = 0\n        if get(w, 264) == 12:",
        f"        completion = 0\n        if get(w, {S_MODE}) != 0:\n            completion = jobs_completion_advance(w, result)\n        elif get(w, 264) == 12:"))
    # Only the new routes classify their three proved pre-effect refusals as
    # failed dispatch. An unknown control outcome remains unknown; completion
    # still records dispatch observation, never business or termination success.
    return source + fragment(SERVICE_COMPLETION, current.service_common, "jobs_completion_", extra={
        "_checks": ("contract_version", "code", "automatic_operation_retry", CONTRACT,
                    "rejected", "completed", "HIA_JOB_BINDING_NOT_FOUND",
                    "HIA_JOB_OPERATION_MISMATCH", "HIA_JOB_CONTROL_UNSUPPORTED_TRANSPORT")})


def service_sdk(current):
    source = current.checked_source("sdk_request", current.sdk.standalone_program())
    old_tools = current.sdk_tools
    tokens = tuple(dict.fromkeys((*current.sdk.KEYS, *current.sdk.METHODS, *current.sdk.STANDARD, *old_tools, *current.sdk.VERSIONS,
                                 "2.0", "light", "dark", "ref/resource", "ref/prompt")))
    values = (len(tokens) + 1, len(tokens) + 2)
    source = function(source, "sdk_tool", lambda value: one(value, "    return 0",
        f"    if value == {values[0]}:\n        return 16\n    if value == {values[1]}:\n        return 17\n    return 0"))
    source = function(source, "sdk_tokens", lambda value: one(value, "    return 0", "    return jobs_sdk_tokens(w, size)"))
    source += "\ndef jobs_sdk_tokens(w:mutbuf, size:u64) -> u64:\n"
    for name, token in zip(NAMES, values):
        raw = name.encode()
        source += f"    if size == {len(raw)}:\n        difference = " + " | ".join(
            f"(sdk_word(w, {22000 + offset}, {len(raw[offset:offset + 8])}) ^ {int.from_bytes(raw[offset:offset + 8], 'little')})"
            for offset in range(0, len(raw), 8)) + f"\n        if difference == 0:\n            return {token}\n"
    return source + "    return 0\n"


def bridge_bootstrap(current):
    module = current.module("tools.generate_hia_mcp_job_bridge_bootstrap")
    original = current.checked_source("bridge_bootstrap", module.source())
    source = original
    old_magic = int.from_bytes(b"HIAMJB01", "little")
    source = function(source, "admit", lambda value: one(value,
        f"    if get(w, 1048576) != {old_magic} or get(w, 1048576 + 56) != 64 or get(w, 1048576 + 64) != 0:\n        return 0\n    cursor = 1048576 + 72",
        f"    put(w, {B_MODE}, 0)\n    header = 72\n    if get(w, 1048576) == {CONTROL_MAGIC}:\n        if business < 88 or get(w, 1048576 + 64) < 1 or get(w, 1048576 + 64) > 2 or get(w, 1048576 + 80) != 0:\n            return 0\n        put(w, {B_MODE}, get(w, 1048576 + 64))\n        header = 88\n    elif get(w, 1048576) != {old_magic} or get(w, 1048576 + 64) != 0:\n        return 0\n    if get(w, 1048576 + 56) != 64:\n        return 0\n    cursor = 1048576 + header"))
    source = function(source, "admit", lambda value: one(value,
        "    if cursor != 1048576 + business or filesystem_path_ok",
        f"    if get(w, {B_MODE}) != 0:\n        extra = get(w, 1048576 + 72)\n        if extra == 0 or extra > 512 or extra > 1048576 + business - cursor:\n            return 0\n        bind(w, {B_OPERATION}, cursor, extra)\n        cursor = cursor + extra\n    if cursor != 1048576 + business or filesystem_path_ok"))
    return source


BRIDGE_REPLY = r'''
def advance(o:mutbuf, w:mutbuf, kind:u64) -> u32:
    at = text_open(w, FINISH)
    if kind >= 10:
        at = text_rejected(w, at)
    else:
        at = text_completed(w, at)
    at = text_operation(w, at)
    if get(w, S_OPERATION + 8) == 0:
        at = text_null(w, at)
    else:
        at = cp(w, S_OPERATION, at)
    if kind >= 10:
        at = text_error(w, at)
        if kind == 10:
            at = text_missing(w, at)
        elif kind == 11:
            at = text_mismatch(w, at)
        elif kind == 12:
            at = text_unsupported(w, at)
        else:
            at = text_unknown(w, at)
        at = text_error_end(w, at)
    else:
        at = text_result(w, at)
        if get(w, CONTROL_MODE) == 2:
            at = text_cancel(w, at)
        else:
            at = text_status(w, at)
        at = text_confirmation(w, at)
        if kind == 1:
            at = text_true(w, at)
        else:
            at = text_false(w, at)
        at = text_state(w, at)
        if kind == 1:
            state = get(w, 30000)
            if state == 2:
                at = text_timed_out(w, at)
            elif state == 3:
                at = text_cancelled(w, at)
            elif state == 4:
                at = text_failed(w, at)
            else:
                at = text_succeeded(w, at)
        elif kind == 2:
            at = text_acknowledged(w, at)
        else:
            at = text_unconfirmed(w, at)
        at = text_output_scope(w, at)
        if get(w, CONTROL_MODE) == 2:
            at = text_termination_unconfirmed(w, at)
            at = text_native_ack(w, at)
        else:
            at = text_native_observation(w, at)
        if get(w, CONTROL_RAW_SIZE) == 0:
            at = text_null(w, at)
        else:
            at = copy_state(w, CONTROL_RAW, at, get(w, CONTROL_RAW_SIZE))
        at = text_result_end(w, at)
    if at - FINISH > 524288:
        return 0
    return finish(o, w, FINISH, at - FINISH)
'''


def bridge_reply(current):
    return fragment(BRIDGE_REPLY, current.bridge_common, "jobs_reply_", text={
        "open": '{"contract_version":"' + CONTRACT + '","status":',
        "rejected": '"rejected"', "completed": '"completed"', "operation": ',"operation":',
        "error": ',"error":{"code":', "missing": '"HIA_JOB_BINDING_NOT_FOUND"',
        "mismatch": '"HIA_JOB_OPERATION_MISMATCH"', "unsupported": '"HIA_JOB_CONTROL_UNSUPPORTED_TRANSPORT"',
        "unknown": '"HIA_JOB_CONTROL_OUTCOME_UNKNOWN"',
        "error_end": ',"automatic_operation_retry":false}}',
        "result": ',"result":{"action":', "cancel": '"cancel"', "status": '"status"',
        "confirmation": ',"terminal_publication_confirmed":', "state": ',"state":',
        "timed_out": '"timed_out"', "cancelled": '"cancelled"', "failed": '"failed"',
        "succeeded": '"succeeded"', "acknowledged": '"cancellation_result_unconfirmed"',
        "unconfirmed": '"unconfirmed"',
        "output_scope": ',"complete_output_bytes_read":false,"business_result_qualified":false,"automatic_operation_retry":false',
        "termination_unconfirmed": ',"termination_confirmed":false',
        "native_ack": ',"native_cancel_ack":', "native_observation": ',"native_observation":',
        "result_end": '}}',
    }, extra={"CONTROL_MODE": B_MODE, "CONTROL_RAW_SIZE": B_RAW_SIZE, "CONTROL_RAW": B_OBSERVATION})


def bridge_registry(current):
    module = current.module("tools.generate_hia_mcp_job_bridge_registry")
    original = current.checked_source("bridge_registry", module.source())
    source = function(original, "advance", lambda value: one(value, "    if phase == 70:",
        f"    if phase == 70:\n        if get(w, {B_MODE}) != 0:\n            return jobs_reply_advance(o, w, 10)"))
    return source + bridge_reply(current)


def bridge_result(current):
    module = current.module("tools.generate_hia_mcp_job_bridge_result")
    original = current.checked_source("bridge_result", module.source())
    source = function(original, "advance", lambda value: one(value,
        "    if phase == 0:",
        f"    if get(w, {B_MODE}) != 0 and (phase == 600 or phase == 700 or phase == 701):\n        return jobs_reply_advance(o, w, 0)\n    if phase == 0:"))
    source = function(source, "advance", lambda value: one(value,
        "        if terminal_proof(w) == False:\n            return publication_error(w, 5)",
        f"        if terminal_proof(w) == False:\n            if get(w, {B_MODE}) != 0:\n                return jobs_reply_advance(o, w, 13)\n            return publication_error(w, 5)\n        if get(w, {B_MODE}) != 0:\n            return jobs_reply_advance(o, w, 1)"))
    return source + bridge_reply(current)


BRIDGE_PROCESS = r'''
def advance(o:mutbuf, w:mutbuf, phase:u64, result:u64) -> u32:
    if phase == 801:
        if result == 0 or result > 512 or result != get(w, CONTROL_OPERATION + 8):
            return jobs_reply_advance(o, w, 11)
        if equal(w, ARENA, get(w, CONTROL_OPERATION), result) == False:
            return jobs_reply_advance(o, w, 11)
        put(w, CONTROL_RAW_SIZE, 0)
        put(w, 1904, 0)
        return enter(w, 3, 200)
    if phase == 810:
        authority = get(w, 4104)
        writer = get(w, 4168)
        if authority < 64 or authority > 1048576 or writer < 64 or writer > 1048576:
            return jobs_reply_advance(o, w, 12)
        at = get(w, 1816)
        put(w, CONTROL_PACKET, at)
        put(w, at, CANCEL_MAGIC)
        put(w, at + 8, 1000000000)
        put(w, at + 16, authority)
        put(w, at + 24, writer)
        put(w, at + 32, 0)
        put(w, at + 40, get(w, S_JOB_DIRECTORY + 8))
        put(w, at + 48, get(w, S_JOB_ID + 8))
        put(w, at + 56, get(w, S_UNIT + 8))
        put(w, at + 64, 64)
        put(w, at + 72, 0)
        at = cp(w, S_JOB_DIRECTORY, at + 80)
        at = cp(w, S_JOB_ID, at)
        at = cp(w, S_UNIT, at)
        at = cp(w, S_JOB_DIGEST, at)
        at = copy_state(w, 4112, at, 32)
        at = copy_state(w, 4176, at, 32)
        put(w, 1816, at)
        put(w, 1832, 1)
        put(w, 1800, 811)
        put(w, 1824, 0)
        return image_read(o, w)
    if phase == 811:
        put(w, 1832, 2)
        put(w, 1800, 812)
        put(w, 1824, 0)
        return image_read(o, w)
    if phase == 812:
        end = get(w, 1816)
        put(w, CHILD_IN + 24, end - get(w, CONTROL_PACKET))
        return child(w, 3, 813, 11, end - CHILD_IN, 8388608, 8388608, 15000000000, NONE)
    if phase == 813:
        if child_ok(w) == False or get(w, 616) != 0 or get(w, 624) < 2 or get(w, 624) > 262144:
            return jobs_reply_advance(o, w, 13)
        copy_state(w, CHILD_OUT, CONTROL_RAW, get(w, 624))
        put(w, CONTROL_RAW_SIZE, get(w, 624))
        return decode(o, w, 814, CHILD_OUT, get(w, 624))
    if phase == 814:
        if result >= 4294967292 or cancel_ack(w) == False:
            return jobs_reply_advance(o, w, 13)
        return jobs_reply_advance(o, w, 2)
    return 0

def cancel_ack(w:mutbuf) -> bool:
    root = ARENA + 64
    if get(w, root) != 6:
        return False
    seen = 0
    child = get(w, root + 24)
    while child != NONE:
        row = ARENA + 64 + child * 72
        key = 0
        matched = False
        while key < 6:
            if text_is(w, ARENA + get(w, row + 40), get(w, row + 48), key):
                bit = 1 << key
                if seen & bit != 0:
                    return False
                seen = seen | bit
                matched = True
            key = key + 1
        if matched == False:
            return False
        child = get(w, row + 16)
    job = own_field(w, root, 0)
    decision = own_field(w, root, 1)
    if job == NONE or get(w, job) != 4 or get(w, job + 32) != get(w, S_JOB_ID + 8):
        return False
    if equal(w, ARENA + get(w, job + 24), get(w, S_JOB_ID), get(w, S_JOB_ID + 8)) == False:
        return False
    if decision == NONE or get(w, decision) != 4:
        return False
    start = ARENA + get(w, decision + 24)
    size = get(w, decision + 32)
    if text_is(w, start, size, 6):
        return seen == 3
    if seen != 63 or (text_is(w, start, size, 7) == False and text_is(w, start, size, 8) == False):
        return False
    if boolean(w, own_field(w, root, 2), 1) == False or boolean(w, own_field(w, root, 4), 0) == False:
        return False
    pid = number(w, own_field(w, root, 3))
    if pid < 2 or pid > 2147483647:
        return False
    reconcile = own_field(w, root, 5)
    return reconcile != NONE and get(w, reconcile) == 4 and text_is(w, ARENA + get(w, reconcile + 24), get(w, reconcile + 32), 9)

def own_field(w:mutbuf, parent:u64, key:u64) -> u64:
    child = get(w, parent + 24)
    while child != NONE:
        row = ARENA + 64 + child * 72
        if text_is(w, ARENA + get(w, row + 40), get(w, row + 48), key):
            return row
        child = get(w, row + 16)
    return NONE
'''


def bridge_process(current):
    module = current.module("tools.generate_hia_mcp_job_bridge_process")
    original = current.checked_source("bridge_process", module.source())
    source = function(original, "advance", lambda value: one(value,
        "    if phase == 0:",
        "    if phase == 801 or (phase >= 810 and phase <= 814):\n        return jobs_process_advance(o, w, phase, result)\n    if phase == 0:"))
    source = function(source, "advance", lambda value: one(value,
        "        put(w, 1912, 0)\n        if get(w, 1504) != 0:",
        f"        put(w, 1912, 0)\n        if get(w, {B_MODE}) != 0:\n            if get(w, 1504) != 0:\n                return jobs_reply_advance(o, w, 10)\n            if get(w, 832) != 0 or get(w, 824) == 0:\n                return jobs_reply_advance(o, w, 12)\n            return jobs_process_operation(o, w)\n        if get(w, 1504) != 0:"))
    source = function(source, "advance", lambda value: one(value,
        "    if phase == 201:\n        if get(w, 1552) == 0:",
        f"    if phase == 201:\n        if get(w, {B_MODE}) != 0 and get(w, 1552) == 0:\n            return jobs_reply_advance(o, w, 11)\n        if get(w, 1552) == 0:"))
    source = function(source, "advance", lambda value: one(value,
        "        return outer(o, w, 5, 2, 202)",
        f"        if get(w, {B_MODE}) != 0:\n            put(w, {B_RAW_SIZE}, 0)\n            if get(w, {B_MODE}) == 2:\n                return outer(o, w, 6, 3, 810)\n        return outer(o, w, 5, 2, 202)"))
    source = function(source, "advance", lambda value: one(value,
        "        if get(w, 1904) == 2:\n            return enter(w, 5, 400)",
        f"        if get(w, {B_MODE}) == 1:\n            if get(w, 616) != 0 or get(w, 624) < 2 or get(w, 624) > 262144:\n                return jobs_reply_advance(o, w, 0)\n            copy_state(w, 50331648, {B_OBSERVATION}, get(w, 624))\n            put(w, {B_RAW_SIZE}, get(w, 624))\n        if get(w, 1904) == 2:\n            return enter(w, 5, 400)"))
    source += fragment(BRIDGE_PROCESS, current.bridge_common, "jobs_process_", extra={
        "CONTROL_MODE": B_MODE, "CONTROL_OPERATION": B_OPERATION, "CONTROL_RAW_SIZE": B_RAW_SIZE,
        "CONTROL_RAW": B_OBSERVATION, "CONTROL_PACKET": B_PACKET,
        "CANCEL_MAGIC": int.from_bytes(b"HIAJCQ02", "little"),
        "_checks": ("job_id", "result", "atomic_identity", "supervisor_pid", "termination_confirmed",
                    "reconcile_via", "already_exited", "term_sent", "stop_requested", "process_status"),
    })
    source += fragment("def advance(o:mutbuf, w:mutbuf) -> u32:\n    return canonical(o, w, 801, get(w, S_OPERATION), get(w, S_OPERATION + 8))\n",
                       current.bridge_common, "jobs_operation_")
    source += "\ndef jobs_process_operation(o:mutbuf, w:mutbuf) -> u32:\n    return jobs_operation_advance(o, w)\n"
    return source + bridge_reply(current)


def audit_component(current, name):
    module = current.module("tools.generate_hia_mcp_request_audit_" + name)
    original = current.checked_source("audit_" + name, module.source())
    def extend(value):
        rows = value.splitlines()
        addition = []
        for tool in NAMES:
            raw = tool.encode()
            addition += [f"    if size == {len(raw)}:",
                         "        if " + " and ".join(f"byte(w, at + {index}) == {byte}" for index, byte in enumerate(raw)) + ":",
                         "            return True"]
        return "\n".join([rows[0], *addition, *rows[1:]])
    # Existing [a-z_] names keep their exact original validation. Only these
    # two complete versioned route names extend audit admission and readback.
    return function(original, "valid_tool", extend)


def sources(current):
    return {
        "service_dispatch": service_dispatch(current),
        "service_response": service_response(current),
        "sdk_request": service_sdk(current),
        "bridge_bootstrap": bridge_bootstrap(current),
        "bridge_registry": bridge_registry(current),
        "bridge_result": bridge_result(current),
        "bridge_process": bridge_process(current),
        "audit_session": audit_component(current, "session"),
        "audit_records": audit_component(current, "records"),
        "audit_archive_query": audit_component(current, "archive_query"),
    }


def outputs(current):
    result = {}
    for name, source in sources(current).items():
        author = current.document_author(name)
        path = "examples/hia_bootstrap/mcp_jobs_v1_" + name + ".hepta"
        result[path] = current.render_assembly(author.document(source, "mcp_jobs_v1_" + name)).encode()
    result["docs/HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json"] = (json.dumps({
        "schema": "hepta.hia.job-control-catalog-extension.v1", "contract": CONTRACT,
        "base_source": current.head, "base_tree": current.tree, "profile": PROFILE, "original_hia_tools": list(current.public_tools), "additional_tools": catalog(current),
        "original_catalog_replaced": False, "whole_runtime_replaced": False,
        "original_tool_ordinals": current.route_map(),
        "additional_sdk_ordinals": {NAMES[0]: 16, NAMES[1]: 17},
        "additional_service_ordinals": {NAMES[0]: 17, NAMES[1]: 18},
        **{flag: False for flag in QUALIFICATION_FLAGS},
    }, indent=2, sort_keys=True) + "\n").encode()
    return result


def author(output, context):
    """Create current policies with input/output closure; do not run the Worker."""
    output = Path(output)
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
            and not output.exists() and not output.is_symlink(),
            "new canonical private authoring directory required")
    output.mkdir(mode=0o700)
    capture, retained = Capture(), Outputs()
    report = {
        "schema": SCHEMA, "profile": PROFILE, "status": "STARTED",
        "source_admission_scope": manifest.source_admission_scope(),
        "historical_algorithm": HISTORICAL_ALGORITHM,
        "historical_binary_consumed": False, "historical_receipt_consumed": False,
        "outputs": {}, "closure_errors": [],
        **{flag: False for flag in QUALIFICATION_FLAGS},
    }
    primary = None
    current = None
    try:
        implementation = Path(__file__).resolve(strict=True)
        report["author_source"] = {"path": str(implementation), **pin(capture.read(implementation))}
        current = CurrentAuthority(capture, context)
        generated = outputs(current)
        expected_paths = {BOOT + "mcp_jobs_v1_" + name + ".hepta" for name in ROLE_NAMES}
        expected_paths.add("docs/HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json")
        require(type(generated) is dict and set(generated) == expected_paths
                and set(current.checked_roles) == set(ROLE_NAMES),
                "complete ten-policy source migration and explicit catalog extension required")
        for name, raw in sorted(generated.items()):
            manifest.relative_name(name)
            require(type(raw) is bytes and 0 < len(raw) <= 1 << 20,
                    "bounded generated current policy required")
            if name in current.rows:
                require(manifest._current(capture, current.root, current.rows, name, current.pins) == raw,
                        "current checked-in control source cannot be shadowed")
            path = output / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            report["outputs"][name] = write_new(path, raw, 0o400, outputs=retained)
        current.close_loaded_sources()
        report.update(core=current.head, core_tree=current.tree,
            current_source_pins=current.pins, original_roles=current.checked_roles,
            original_tool_ordinals=current.route_map(),
            additional_sdk_ordinals={NAMES[0]: 16, NAMES[1]: 17},
            additional_service_ordinals={NAMES[0]: 17, NAMES[1]: 18},
            generated_policy_count=len(ROLE_NAMES), generated_output_count=len(generated),
            source_files_written_inside_core=0, original_catalog_replaced=False)
    except BaseException as error:
        primary = error
        report["error"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        if current is not None:
            report["current_source_pins"] = current.pins
            report["original_roles"] = current.checked_roles
        try:
            capture.close()
        except BaseException as error:
            report["closure_errors"].append({"scope": "captured-current-inputs", "error": repr(error)})
        report["outputs_before"] = dict(retained.before)
        report["outputs_closed"] = False
        try:
            report["outputs_after"] = retained.close()
            report["outputs_closed"] = True
        except BaseException as error:
            report["outputs_after"] = dict(retained.after)
            report["closure_errors"].append({"scope": "published-current-policies", "error": repr(error)})
        report["status"] = ("PASS_CURRENT_JOB_CONTROL_AUTHORING"
                            if primary is None and not report["closure_errors"] else "FAIL")
        report["complete"] = report["status"] == "PASS_CURRENT_JOB_CONTROL_AUTHORING"
        receipt = json_new(output / "REPORT.json", report)
    if not report["complete"]:
        raise ValueError({"authoring_failed": receipt, "error": report.get("error"),
                          "closure_errors": report["closure_errors"]}) from primary
    return report, receipt
