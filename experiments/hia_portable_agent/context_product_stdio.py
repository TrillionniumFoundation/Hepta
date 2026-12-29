"""Opt-in local HIA product service. Workers may build only the pinned catalogue."""
from __future__ import annotations

import argparse
import asyncio
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

HERE = Path(__file__).resolve().parent
ADAPTERS = {
    "context_stdio.py": "2a1f83dbe3a6b2eedcf036fe28088f0889b49a792664d7e4e616161f637130cb",
    "context_artifact.py": "26e2ae015a3acc7ff9556014442f61887ca8a4e41083357ef0bd210edee967d2",
}
EXAMPLES = {"context-records.json":"d5b2a46695ca30647fcd72acfe1c51b5ca8bf8e34e35bf1154605d73dd5f70b6","context-images.json":"93f047459f3a192aa5c618499af62af5caf7ad7eb40db55b0421e3f97d8b41ab"}

for filename, digest in {**ADAPTERS, **EXAMPLES}.items():
    if sha256((HERE/filename).read_bytes()).hexdigest() != digest:
        raise ValueError("changed dependency " + filename)
sys.path.insert(0, str(HERE))
import context_stdio as plans
from context_artifact import Builder, wire, need, pin

SERVICE = pin(Path(__file__).read_bytes())
GUIDE, BUILD, CHECK = "hia_context_guide", "hia_context_build", "hia_context_check"
SCHEMA = "hepta.hia.context-product-service.v1"
SELECT = dict(request=plans.REQUEST, proof_key=plans.HASH, timing_key=plans.HASH)
PRODUCT = plans.obj(receipt={"type": "object"}, object_b64={"type": "string", "maxLength": 16384},
                    image_b64={"type": "string", "maxLength": 32768})


def tool(name, description, schema):
    return types.Tool(name=name, description=description, inputSchema=schema,
                      annotations=types.ToolAnnotations(readOnlyHint=name == GUIDE,
                          destructiveHint=False, idempotentHint=True, openWorldHint=False))


TOOLS = [
    tool(GUIDE, "Discover example HIA programs, caller obligations and tool order.", plans.obj()),
    plans.TOOL,
    tool(BUILD, "Build a selected reference object and image with local HIA tools. "
         "Does not run generated products.", plans.obj(**SELECT)),
    tool(CHECK, "Rebuild the request and compare its entire product, including exact bytes. "
         "Does not establish semantic safety or deployment eligibility.", plans.obj(**SELECT, product=PRODUCT)),
]


def guide():
    examples = []
    for name, digest in EXAMPLES.items():
        raw = (HERE/name).read_bytes()
        need(pin(raw) == digest, "changed example")
        examples.append(dict(name=name, sha256=digest, request=json.loads(raw)))
    return dict(
        status="guide", examples=examples,
        steps=[
            "Use an example as a template. Verify all assumptions with the caller.",
            "Send {request} to hia_context_plan. Retain the original if no candidate applies.",
            "Choose a candidate. Send request and both of its keys to hia_context_build.",
            "Decode both returned Base64 fields and compare lengths and hashes with the receipt.",
            "Pass the same inputs and product to hia_context_check to rebuild and compare.",
        ],
        obligations=[
            "The caller must supply the correct ABI and features usable by this process, including OS state.",
            "Prove readable lengths, immutability, offsets, order and final-only observation independently.",
            "CPU label, alignment and call count scope timing. The server does not measure them.",
            "Proof keys identify obligations. They are not proofs. Neither a plan nor a match authorizes use.",
        ])


def answer(builder, name, args):
    if name == GUIDE:
        return guide()
    if name == plans.NAME:
        return dict(plans.dispatch(args), adapter_sha256=plans.ADAPTER, sources=plans.SOURCES)
    need(name in (BUILD, CHECK), "unknown tool")
    receipt, obj, image = builder.emit(wire(args["request"]), args["proof_key"], args["timing_key"])
    product = dict(receipt=receipt, object_b64=b64encode(obj).decode("ascii"),
                   image_b64=b64encode(image).decode("ascii"))
    common = dict(product_sha256=pin(wire(product)), receipt_sha256=pin(wire(receipt)))
    if name == BUILD:
        return dict(status="built", product=product, **common)
    need(wire(product) == wire(args["product"]), "changed product")
    return dict(status="matched", **common)


async def serve(builder):
    server = Server("hia-context-products", version="1.0.0",
                    instructions="Start with hia_context_guide. No deployment or execution of products.")
    lock = asyncio.Lock()

    @server.list_tools()
    async def tools():
        return TOOLS

    @server.call_tool()
    async def call(name, arguments):
        try:
            async with lock:
                result = await asyncio.to_thread(answer, builder, name, arguments)
        except (OSError, ValueError, KeyError, TypeError, AssertionError,
                OverflowError, RecursionError, subprocess.SubprocessError):
            result = dict(status="retain", reason="unrecognized_input_or_product", candidates=[])
        result.update(service_schema=SCHEMA, service_sha256=SERVICE, dependencies=ADAPTERS,
                      actual_compiler=builder.identity, fallback="original",
                      execution_authorized=False, replacement_enabled=False, product_executed=False)
        return types.CallToolResult(
            isError=result["status"] not in ("guide", "candidates", "built", "matched"),
            structuredContent=result,
            content=[types.TextContent(type="text", text=wire(result).decode("ascii"))])

    async with stdio_server() as (reader, writer):
        await server.run(reader, writer, server.create_initialization_options())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--compiler", type=Path, required=True)
    args = cli.parse_args()
    with TemporaryDirectory(prefix="hia-context-products-") as path:
        asyncio.run(serve(Builder(args.compiler.resolve(strict=True), Path(path))))
