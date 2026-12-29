"""Read-only MCP view of the qualified matrix offer. No live observation or execution."""
from __future__ import annotations

import asyncio
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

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
HINTS = types.ToolAnnotations(readOnlyHint=True, destructiveHint=False,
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
    types.Tool(name=CONTEXT, inputSchema=obj(incumbent=INCUMBENT, task=TASK), annotations=HINTS,
               description="Return the fixed matrix profile with substitution disabled. "
                           "Compare it to your actual installed image and workload before opting in."),
    types.Tool(name=CHECK, inputSchema=obj(request=REQUEST, local_upper_ns=LOCAL), annotations=HINTS,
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


async def serve():
    server = Server("hia-matrix-offer", version="1.0.0",
                    instructions="Read-only matrix advice. Always keep the incumbent without local validation.")

    @server.list_tools()
    async def tools():
        return TOOLS

    @server.call_tool()
    async def call(name, arguments):
        error = False
        try:
            if name == CONTEXT:
                result = dict(status="template", request=rule.request(arguments["incumbent"], arguments["task"]))
            elif name == CHECK:
                result = advise(arguments["request"], arguments["local_upper_ns"])
            else:
                raise ValueError("unknown tool")
        except (KeyError, OSError, TypeError, ValueError):
            error = True
            result = dict(status="retain", reason="invalid_request_or_evidence", conditional_candidate=None)
        result.update(schema=SCHEMA, adapter_sha256=ADAPTER, sources=SOURCES, **SAFETY)
        return types.CallToolResult(isError=error, structuredContent=result,
            content=[types.TextContent(type="text", text=rule.wire(result).decode("ascii"))])

    async with stdio_server() as (reader, writer):
        await server.run(reader, writer, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(serve())
