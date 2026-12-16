"""Author a separate native MCP profile with versioned durable job controls.

The original fourteen-route controller and its source files are unchanged.
These additional HIA policy images share its sealed role inventory and native
syscall adapters. Python runs only while authoring these checked-in sources.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib
import json
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_mcp_service as service
from tools import generate_hia_mcp_job_bridge as bridge
from tools import generate_hia_mcp_service_owner_common as service_common
from tools import generate_hia_mcp_job_bridge_common as bridge_common
from tools import generate_hia_mcp_sdk_request as sdk
from tools.generate_hia_mcp_request import tool_names, service_tool_roles


ROOT = Path(__file__).resolve().parents[1]
BASE_SOURCE = "5a2322f47b809c07647f9d73b30c400387725852"
CONTRACT = "hepta.hia.job-control.v1"
NAMES = ("hia_job_status_v1", "hia_job_cancel_v1")
CONTROL_MAGIC = int.from_bytes(b"HIAMJC01", "little")
# Existing service slots end below 34 KiB; its scheduler descriptor starts at
# 35 KiB. The new argument custody region precedes the 288 MiB bridge image.
S_MODE = 34200
S_UNWRAPPED = 34208
S_OPERATION = 34224
S_OUTER_TOOL = 34240
S_CONTROL_ARGS = 281 << 20
S_CONTROL_OPERATION = 280 << 20
# The original transaction lock ends at 60576. Transport's argv strings start
# at 65536; keep these scalar slots inside the unused gap between them.
B_MODE = 61000
B_OPERATION = 61016
B_RAW_SIZE = 61032
B_PACKET = 61040
B_OBSERVATION = bridge_common.C["SCAN"]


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


def catalog():
    service_tool_roles()
    operation = {"type": "object", "additionalProperties": False,
                 "required": ["host", "job_id", "request_sha256", "report_artifact"],
                 "properties": {"host": {"type": "string", "minLength": 1, "maxLength": 128},
                                "job_id": {"type": "string", "pattern": "^[A-Za-z0-9_-]{1,128}$"},
                                "request_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                                "report_artifact": {"type": "null"}}}
    schema = {"type": "object", "additionalProperties": False,
              "required": ["tool", "arguments", "operation"],
              "properties": {"tool": {"type": "string", "enum": list(tool_names())},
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
        if result >= 4294967292 or get(w, ARENA + 64) != 6:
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
    while index < PUBLIC_TOOL_MAX:
        if text_is(w, ARENA + get(w, row + 24), get(w, row + 32), 7 + index):
            return index + 1
        index = index + 1
    return 0
'''


def service_dispatch():
    roles = service_tool_roles()
    module = importlib.import_module("tools.generate_hia_mcp_service_dispatch")
    source = module.source()
    source = function(source, "advance", lambda value: one(value, "    if phase == 50 or phase == 51:",
        "    if phase == 80 or phase == 81:\n        return jobs_request_advance(s, o, w)\n    if phase == 50 or phase == 51:"))
    source = function(source, "advance", lambda value: one(value, "        action = get(w, 256)\n        if action == 1:",
        f"        put(w, {S_MODE}, choose(get(w, 264) >= {roles['USAGE_TOOL'] + 1}, get(w, 264) - {roles['USAGE_TOOL']}, 0))\n        put(w, {S_UNWRAPPED}, 0)\n        action = get(w, 256)\n        if action == 1:"))
    source = function(source, "advance", lambda value: one(value,
        "    if phase == 10:\n        action = get(w, 256)",
        f"    if phase == 10:\n        if get(w, {S_MODE}) != 0 and get(w, {S_UNWRAPPED}) == 0:\n            if get(w, 2016) != 0:\n                return rpc_error(w, 4)\n            if get(w, 296) == 0 or get(w, 296) > 524288:\n                return rpc_error(w, 1)\n            return pure(o, w, 80, 2, get(w, 288), get(w, 296), 117440512, 8388608, 134217728, {service_common.C['W_CANONICAL']})\n        action = get(w, 256)"))
    source = function(source, "advance", lambda value: one(value,
        "    if phase == 2:\n        if result != 0:",
        f"    if phase == 2:\n        if get(w, {S_MODE}) != 0 and result != 0:\n            return rpc_error(w, 1)\n        if result != 0:"))
    source = function(source, "advance", lambda value: one(value,
        "    if phase == 3:\n        if result == 0 or result > 524288:",
        f"    if phase == 3:\n        if get(w, {S_MODE}) != 0 and (result == 0 or result > 524288):\n            return rpc_error(w, 1)\n        if result == 0 or result > 524288:"))
    source = function(source, "descriptor", lambda value: one(value, f"get(w, 264) > {roles['USAGE_TOOL']}", f"get(w, 264) > {roles['USAGE_TOOL'] + 2}"))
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
    source += fragment(SERVICE_REQUEST, service_common, "jobs_request_", extra={
        **roles,
        "CONTROL_OPERATION": S_CONTROL_OPERATION, "CONTROL_OPERATION_SLOT": S_OPERATION,
        "CONTROL_ARGS": S_CONTROL_ARGS, "CONTROL_UNWRAPPED": S_UNWRAPPED, "OUTER_TOOL": S_OUTER_TOOL,
        "_checks": ("tool", "arguments", "operation", "host", "job_id", "request_sha256", "report_artifact", *tool_names())})
    source += f"\ndef jobs_tool_name(w:mutbuf, role:u64, at:u64) -> u64:\n    if role == {roles['USAGE_TOOL'] + 1}:\n        return jobs_status_name(w, at)\n    if role == {roles['USAGE_TOOL'] + 2}:\n        return jobs_cancel_name(w, at)\n    return at\n"
    source += literal_function("jobs_status_name", json.dumps(NAMES[0]))
    source += literal_function("jobs_cancel_name", json.dumps(NAMES[1]))
    source += literal_function("jobs_catalog_extension", "," + ",".join(json.dumps(row, separators=(",", ":")) for row in catalog()) + "]}")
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


def service_response():
    roles = service_tool_roles()
    module = importlib.import_module("tools.generate_hia_mcp_service_response")
    source = function(module.source(), "advance", lambda value: one(value, "    if phase == 0:",
        f"    if phase == 0:\n        if get(w, {S_MODE}) != 0 and get(w, {S_UNWRAPPED}) != 0:\n            put(w, 264, get(w, {S_MODE}) + {roles['USAGE_TOOL']})\n            bind(w, 33024, get(w, {S_OUTER_TOOL}), get(w, {S_OUTER_TOOL + 8}))"))
    source = function(source, "advance", lambda value: one(value,
        f"        completion = 0\n        if get(w, 264) == {roles['RESOURCE_TOOL']}:",
        f"        completion = 0\n        if get(w, {S_MODE}) != 0:\n            completion = jobs_completion_advance(w, result)\n        elif get(w, 264) == {roles['RESOURCE_TOOL']}:"))
    # Only the new routes classify their three proved pre-effect refusals as
    # failed dispatch. An unknown control outcome remains unknown; completion
    # still records dispatch observation, never business or termination success.
    return source + fragment(SERVICE_COMPLETION, service_common, "jobs_completion_", extra={
        "_checks": ("contract_version", "code", "automatic_operation_retry", CONTRACT,
                    "rejected", "completed", "HIA_JOB_BINDING_NOT_FOUND",
                    "HIA_JOB_OPERATION_MISMATCH", "HIA_JOB_CONTROL_UNSUPPORTED_TRANSPORT")})


def service_sdk():
    roles = service_tool_roles()
    source = sdk.standalone_program()
    old_tools = (*tool_names(), "request_history", "request_archive", "usage_stats")
    tokens = tuple(dict.fromkeys((*sdk.KEYS, *sdk.METHODS, *sdk.STANDARD, *old_tools, *sdk.VERSIONS,
                                 "2.0", "light", "dark", "ref/resource", "ref/prompt")))
    values = (len(tokens) + 1, len(tokens) + 2)
    source = function(source, "sdk_tool", lambda value: one(value, "    return 0",
        f"    if value == {values[0]}:\n        return {roles['USAGE_TOOL']}\n    if value == {values[1]}:\n        return {roles['USAGE_TOOL'] + 1}\n    return 0"))
    source = function(source, "sdk_tokens", lambda value: one(value, "    return 0", "    return jobs_sdk_tokens(w, size)"))
    source += "\ndef jobs_sdk_tokens(w:mutbuf, size:u64) -> u64:\n"
    for name, token in zip(NAMES, values):
        raw = name.encode()
        source += f"    if size == {len(raw)}:\n        difference = " + " | ".join(
            f"(sdk_word(w, {22000 + offset}, {len(raw[offset:offset + 8])}) ^ {int.from_bytes(raw[offset:offset + 8], 'little')})"
            for offset in range(0, len(raw), 8)) + f"\n        if difference == 0:\n            return {token}\n"
    return source + "    return 0\n"


def bridge_bootstrap():
    module = importlib.import_module("tools.generate_hia_mcp_job_bridge_bootstrap")
    source = module.source()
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


def bridge_reply():
    return fragment(BRIDGE_REPLY, bridge_common, "jobs_reply_", text={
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


def bridge_registry():
    module = importlib.import_module("tools.generate_hia_mcp_job_bridge_registry")
    source = function(module.source(), "advance", lambda value: one(value, "    if phase == 70:",
        f"    if phase == 70:\n        if get(w, {B_MODE}) != 0:\n            return jobs_reply_advance(o, w, 10)"))
    return source + bridge_reply()


def bridge_result():
    module = importlib.import_module("tools.generate_hia_mcp_job_bridge_result")
    source = function(module.source(), "advance", lambda value: one(value,
        "    if phase == 0:",
        f"    if get(w, {B_MODE}) != 0 and (phase == 600 or phase == 700 or phase == 701):\n        return jobs_reply_advance(o, w, 0)\n    if phase == 0:"))
    source = function(source, "advance", lambda value: one(value,
        "        if terminal_proof(w) == False:\n            return publication_error(w, 5)",
        f"        if terminal_proof(w) == False:\n            if get(w, {B_MODE}) != 0:\n                return jobs_reply_advance(o, w, 13)\n            return publication_error(w, 5)\n        if get(w, {B_MODE}) != 0:\n            return jobs_reply_advance(o, w, 1)"))
    return source + bridge_reply()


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


def bridge_process():
    module = importlib.import_module("tools.generate_hia_mcp_job_bridge_process")
    source = function(module.source(), "advance", lambda value: one(value,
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
    source += fragment(BRIDGE_PROCESS, bridge_common, "jobs_process_", extra={
        "CONTROL_MODE": B_MODE, "CONTROL_OPERATION": B_OPERATION, "CONTROL_RAW_SIZE": B_RAW_SIZE,
        "CONTROL_RAW": B_OBSERVATION, "CONTROL_PACKET": B_PACKET,
        "CANCEL_MAGIC": int.from_bytes(b"HIAJCQ02", "little"),
        "_checks": ("job_id", "result", "atomic_identity", "supervisor_pid", "termination_confirmed",
                    "reconcile_via", "already_exited", "term_sent", "stop_requested", "process_status"),
    })
    source += fragment("def advance(o:mutbuf, w:mutbuf) -> u32:\n    return canonical(o, w, 801, get(w, S_OPERATION), get(w, S_OPERATION + 8))\n",
                       bridge_common, "jobs_operation_")
    source += "\ndef jobs_process_operation(o:mutbuf, w:mutbuf) -> u32:\n    return jobs_operation_advance(o, w)\n"
    return source + bridge_reply()


def audit_component(name):
    module = importlib.import_module("tools.generate_hia_mcp_request_audit_" + name)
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
    return function(module.source(), "valid_tool", extend)


def sources():
    return {
        "service_dispatch": service_dispatch(),
        "service_response": service_response(),
        "sdk_request": service_sdk(),
        "bridge_bootstrap": bridge_bootstrap(),
        "bridge_registry": bridge_registry(),
        "bridge_result": bridge_result(),
        "bridge_process": bridge_process(),
        "audit_session": audit_component("session"),
        "audit_records": audit_component("records"),
        "audit_archive_query": audit_component("archive_query"),
    }


def outputs():
    result = {}
    for name, source in sources().items():
        author = bridge if name.startswith("bridge_") else service
        path = "examples/hia_bootstrap/mcp_jobs_v1_" + name + ".hepta"
        result[path] = render_assembly(author.document(source, "mcp_jobs_v1_" + name)).encode()
    result["docs/HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json"] = (json.dumps({
        "schema": "hepta.hia.job-control-catalog-extension.v1", "contract": CONTRACT,
        "base_source": BASE_SOURCE, "original_hia_tools": list(tool_names()), "additional_tools": catalog(),
        "original_catalog_replaced": False, "whole_runtime_replaced": False,
    }, indent=2, sort_keys=True) + "\n").encode()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, raw in outputs().items():
        path = ROOT / name
        if args.check:
            if path.read_bytes() != raw:
                raise ValueError("versioned control source differs: " + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        print(json.dumps({"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}), flush=True)


if __name__ == "__main__":
    main()
