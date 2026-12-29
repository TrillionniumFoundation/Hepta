"""Opt-in local MCP adapter. Returns plans only and never executes a candidate."""
from __future__ import annotations

import asyncio
from hashlib import sha256
import json
from pathlib import Path
import sys

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    "hepta/hia_context_planner.py": "eac9bc1e7cdb589a5e3e698a0a0e085f70bfb2cdf7b422f8cfbac89165847751",
    "hepta/hia_agent_assembly.py": "2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7",
    "hepta/hia_program.py": "be01d89f00518a23ebd229a6fa906fec9fac00607f4b451b501a37c8b61ede11",
}
for filename, digest in SOURCES.items():
    if sha256((ROOT/filename).read_bytes()).hexdigest() != digest:
        raise ValueError("unrecognized source " + filename)
sys.path.insert(0, str(ROOT))
from hepta import hia_context_planner as planner

for filename in SOURCES:
    module = sys.modules[filename[:-3].replace("/", ".")]
    if Path(module.__file__).resolve() != (ROOT/filename).resolve():
        raise ValueError("unexpected import " + filename)

NAME = "hia_context_plan"
ADAPTER = sha256(Path(__file__).read_bytes()).hexdigest()
HASH = {"type": "string", "pattern": "^[a-f0-9]{64}$"}
TEXT = {"type": "string", "minLength": 1, "maxLength": 128}
SOURCE = {"type": "string", "minLength": 1, "maxLength": 16384}
POSITIVE = {"type": "integer", "minimum": 1}
COST = {"type": "integer", "minimum": 0}


def obj(optional=(), **props):
    return dict(type="object", additionalProperties=False, properties=props,
                required=[k for k in props if k not in optional])


def seq(items, lo, hi):
    return dict(type="array", items=items, minItems=lo, maxItems=hi)


REQUEST = obj(schema={"const": planner.REQUEST},
              target=obj(target=TEXT, abi=TEXT, usable_features=seq(TEXT, 0, 256)),
              contract=obj(layout=TEXT, reduction=TEXT, count=COST, bytes_readable=seq(COST, 1, 2),
                           immutable={"type": "boolean"}, final_only={"type": "boolean"}),
              terms=seq({"oneOf": [obj(source=SOURCE), obj(source=SOURCE, offset=COST,
                                                          sign={"enum": ["+", "-"]})]}, 1, 3),
              workload=obj(cpu=TEXT, calls=POSITIVE, mod64=seq(COST, 1, 2)))
EVIDENCE = obj(timing_key=HASH, pairs_ns=seq(seq(POSITIVE, 2, 2), 16, 256),
               setup_ns=COST, lookup_ns=COST)
TIMING = obj(optional=("report_sha256",), origin={"enum": ["caller_measured", "synthetic"]},
             run_id={"type": "string", "pattern": "^[A-Za-z0-9_.-]{1,64}$"},
             clock={"enum": ["perf_counter_ns", "monotonic_ns", "synthetic"]}, report_sha256=HASH,
             evidence_sha256=HASH, evidence=EVIDENCE)
TOOL = types.Tool(
    name=NAME,
    description="Plan HIA folds or image reductions from source and an explicit caller contract. "
                "Timing is optional, caller-supplied and unverified. No build, run or installation.",
    inputSchema=obj(optional=("timing",), request=REQUEST, timing=TIMING),
    annotations=types.ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                      idempotentHint=True, openWorldHint=False))


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode("ascii")).hexdigest()


def dispatch(args):
    timing = args.get("timing")
    provenance = dict(origin="none", measured_by_server=False, report_verified=False,
                      measurements_verified=False)
    evidence = None
    if timing is not None:
        evidence = timing["evidence"]
        if digest(evidence) != timing["evidence_sha256"]:
            raise ValueError("evidence_digest")
        synthetic = timing["origin"] == "synthetic"
        if synthetic != (timing["clock"] == "synthetic") or synthetic == ("report_sha256" in timing):
            raise ValueError("timing_provenance")
        provenance.update({k: v for k, v in timing.items() if k != "evidence"})
        provenance["submission_sha256"] = digest(timing)
    result = planner.plan_context(args["request"], evidence=evidence)
    if provenance["origin"] == "synthetic" and result["status"] == "candidates":
        cost = result["cost"]
        cost["simulation"] = cost["suggestion"]
        cost["suggestion"] = "original"
    return dict(result, timing_provenance=provenance)


async def serve():
    server = Server("hia-context-planner", version="1.0.0",
                    instructions="Use hia_context_plan for a non-executing proposal.")

    @server.list_tools()
    async def tools():
        return [TOOL]

    @server.call_tool()
    async def call(name, arguments):
        try:
            if name != NAME:
                raise ValueError("unknown_tool")
            result = dispatch(arguments)
        except (ValueError, KeyError, TypeError) as error:
            reason = str(error)
            if reason not in ("unknown_tool", "evidence_digest", "timing_provenance"):
                reason = "invalid_request"
            result = dict(schema=planner.RESULT, status="retain", reason=reason, candidates=[],
                          cost=dict(suggestion="original"), **planner.SAFETY)
        result.update(adapter_sha256=ADAPTER, sources=SOURCES)
        return types.CallToolResult(
            isError=result["status"] != "candidates", structuredContent=result,
            content=[types.TextContent(type="text", text=json.dumps(result, sort_keys=True,
                                                                    allow_nan=False))])

    async with stdio_server() as (reader, writer):
        await server.run(reader, writer, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(serve())
