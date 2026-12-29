"""Limited MCP 2025-11-25 stdio server for two fixed read-only tools.

Sequential requests only. No general-purpose SDK, transport or schema validator.
"""
from __future__ import annotations

from hashlib import sha1, sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
SOURCES = {
    "matrix_offer.py": "41980cee93acd90a9fccff389635b8cb1fe4587b",
    "time_matrix_cache.py": "4b854d5b7e678134a402077d505afb41f24c5ef4",
    "time_matrix_agent.py": "c300771e450c0257d85e752520f85699c0eae053",
    "matrix_avx2.py": "9e703d0afc143d56169817a2aedfbba4f98cfec6",
    "prove_ordered_gemm.py": "7d8e6bfea9213e02aa4325339c7a4d6a2233ad89",
    "time_four_columns.py": "e61b441f1dc056b6b0333765a6088acadf151561",
    "time_ordered_gemm.py": "a7792be20848b6126d09baf29a395f3165b5d2d0",
    "time_binary64.py": "63fdcb5ebdd8eb4390dbf6c3642799daf0645868",
    "check_binary64.py": "d2c6cbc0749b8ce7081f3f9307074ccfd96769a2",
    "typed_linux.py": "bb0d123812aa52b8675b8deb62c5c8dde36f9a07",
}
for name, oid in SOURCES.items():
    data = (HERE/name).read_bytes()
    if sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() != oid:
        raise ValueError("source identity "+name)
sys.path.insert(0, str(HERE))
import matrix_offer as rule
for name in SOURCES:
    if Path(sys.modules[name[:-3]].__file__).resolve() != HERE/name:
        raise ValueError("import identity "+name)

SCHEMA = "hepta.hia.matrix-offer-advice.v1"
ADAPTER = sha256(Path(__file__).read_bytes()).hexdigest()
CONTEXT = "hia_matrix_offer_context"
CHECK = "hia_matrix_offer"
SAFETY = dict(execution_authorized=False, replacement_enabled=False, fallback="original",
              local_image_checked=False, target_checked=False, measurements_verified=False,
              server_measured=False, caller_costs_verified=False)
HINTS = dict(readOnlyHint=True, destructiveHint=False,
                              idempotentHint=True, openWorldHint=False)


def obj(**fields):
    return dict(type="object", required=list(fields), properties=fields, additionalProperties=False)


INCUMBENT = {"enum": list(rule.OLD)}
TASK = {"enum": list(rule.TASKS)}
LOCAL = {"type": ["integer", "null"], "minimum": 0, "maximum": (1 << 63)-1}
OTHER = {"type": ["integer", "null"], "minimum": 0, "maximum": (1 << 64)-1}
REQUEST = obj(schema={"const": rule.SCHEMA}, contract={"const": rule.CONTRACT},
              incumbent=INCUMBENT, incumbent_image={"enum": [rule.IMAGES[n] for n in rule.OLD]},
              installed={"type": "boolean"}, task=TASK, calls={"type": "integer", "minimum": 1},
              ring={"type": "array", "items": {"enum": ["spread", "bounded"]}, "minItems": 8, "maxItems": 8},
              opt_in={"type": "boolean"}, other_upper_ns=OTHER)
TOOLS = [
    dict(name=CONTEXT, inputSchema=obj(incumbent=INCUMBENT, task=TASK), annotations=HINTS,
               description="Return the fixed matrix profile with substitution disabled. "
                           "Compare it to your actual installed image and workload before opting in."),
    dict(name=CHECK, inputSchema=obj(request=REQUEST, local_upper_ns=LOCAL), annotations=HINTS,
               description="Evaluate prior measured margins for an exact matrix profile under caller "
                           "cost caps. Conditional advice only. No build, load, target check or activation."),
]


def advise(query, local):
    reason = rule.refusal(query)
    historical = []
    threshold = None
    if not reason:
        if type(local) is not int or not 0 <= local < 1 << 63:
            reason = "unknown_local_cost"
        else:
            old, task = query["incumbent"], query["task"]
            historical = rule.savings(old, task)
            # These are declarations for a conditional calculation. Only the actual
            # local trial checks CPU capabilities, installed addresses and bytes.
            assumed = dict(target=rule.HOST, avx2=True, candidate=rule.IMAGES[rule.NEW],
                           incumbent=rule.IMAGES[old], savings_ns=historical)
            reason = rule.evaluate(query, current=assumed, elapsed_ns=local)["reason"]
            threshold = 2*(local+rule.trial.RESERVE+query["other_upper_ns"])
    eligible = reason == "accepted"
    return dict(status="eligible_for_local_check" if eligible else "retain", reason=reason,
                request_sha256=rule.digest(rule.wire(query)), conditional_candidate=rule.NEW if eligible else None,
                history=rule.HISTORY if historical else {}, historical_savings_ns=historical,
                local_upper_ns=local, other_upper_ns=query.get("other_upper_ns"),
                reserve_ns=rule.trial.RESERVE, threshold_ns=threshold)


VERSION = "2025-11-25"
MAX_LINE = 1 << 17


def matches(value, field):
    """Only the closed schemas of the two fixed tools above."""
    if "const" in field:
        return rule.wire(value) == rule.wire(field["const"])
    if "enum" in field:
        return value in field["enum"]
    kind = field["type"]
    if kind == "object":
        props = field["properties"]
        return type(value) is dict and value.keys() == props.keys() and all(
            matches(value[key], sub) for key, sub in props.items())
    if kind == "array":
        return (type(value) is list and field["minItems"] <= len(value) <= field["maxItems"]
                and all(matches(member, field["items"]) for member in value))
    if kind == "boolean":
        return type(value) is bool
    if kind == ["integer", "null"] and value is None:
        return True
    if kind in ("integer", ["integer", "null"]):
        return type(value) is int and field["minimum"] <= value <= field.get("maximum", value)
    return False


def call(params):
    name, args = params.get("name"), params.get("arguments")
    spec = next((tool for tool in TOOLS if tool["name"] == name), None)
    if spec is None or set(params)-{"name", "arguments", "_meta"} or not matches(args, spec["inputSchema"]):
        return dict(isError=True, content=[dict(type="text", text="Unknown tool or invalid arguments.")])
    try:
        if name == CONTEXT:
            data = dict(status="template", request=rule.request(args["incumbent"], args["task"]))
        else:
            data = advise(args["request"], args["local_upper_ns"])
    except (KeyError, OSError, TypeError, ValueError):
        return dict(isError=True, content=[dict(type="text", text="Unavailable evidence.")])
    data.update(schema=SCHEMA, adapter_sha256=ADAPTER, sources=SOURCES, **SAFETY)
    return dict(isError=False, structuredContent=data,
                content=[dict(type="text", text=rule.wire(data).decode("ascii"))])


def failure(ident, code, message):
    return dict(jsonrpc="2.0", id=ident, error=dict(code=code, message=message))


class Endpoint:
    def __init__(self):
        self.state = "new"

    def receive(self, message):
        if type(message) is not dict or message.get("jsonrpc") != "2.0" or type(message.get("method")) is not str:
            return failure(None, -32600, "Invalid request")
        name, args = message["method"], message.get("params", {})
        if "id" not in message:
            if name == "notifications/initialized" and self.state == "pending":
                self.state = "ready"
            return None
        key = message["id"]
        if type(key) not in (int, str):
            return failure(None, -32600, "Invalid id")
        if type(args) is not dict:
            return failure(key, -32602, "Invalid params")
        if name == "initialize" and self.state == "new":
            if not (args.get("protocolVersion") == VERSION and type(args.get("clientInfo")) is dict
                    and type(args.get("capabilities")) is dict):
                return failure(key, -32602, "Expected MCP "+VERSION)
            result = dict(protocolVersion=VERSION, capabilities=dict(tools=dict(listChanged=False)),
                          serverInfo=dict(name="hia-matrix-offer-subset", version="1.0.0"))
            self.state = "pending"
        elif name == "ping":
            result = {}
        elif self.state != "ready":
            return failure(key, -32600, "Not initialized")
        elif name == "tools/list":
            if args.get("cursor") is not None:
                return failure(key, -32602, "No pagination")
            result = dict(tools=TOOLS)
        elif name == "tools/call":
            result = call(args)
        else:
            return failure(key, -32601, "Method not implemented")
        return dict(jsonrpc="2.0", id=key, result=result)


def invalid_number(text):
    raise ValueError("Non-finite number")


def serve():
    endpoint = Endpoint()
    while True:
        line = sys.stdin.buffer.readline(MAX_LINE+1)
        if not line:
            return
        if len(line) > MAX_LINE or not line.endswith(b"\n"):
            raise ValueError("Expected a bounded newline-delimited message")
        try:
            request = json.loads(line.decode("utf-8"), parse_constant=invalid_number)
            reply = endpoint.receive(request)
        except (ValueError, RecursionError):
            reply = failure(None, -32700, "Parse error")
        if reply is not None:
            sys.stdout.buffer.write(rule.wire(reply)+b"\n")
            sys.stdout.buffer.flush()


if __name__ == "__main__":
    serve()
