"""Operator-pinned Linux AAPCS64 stdio tools. No listener or execution tool."""
import argparse
import asyncio
import json
from pathlib import Path
import sys

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

sys.path.insert(0,str(Path(__file__).resolve().parent))
from a64_backend import ARMBackend, PROFILE, Rejected, SCOPE, TARGET
from server import HASH, TEXT, tool

BUILD = {"target":{"type":"string","const":TARGET},"source":TEXT,"source_sha256":HASH}
CATALOG = [
    tool("hia_asm_guide","Read the finite ARM64 HIA grammar, source templates, limits and examples.",{}),
    tool("hia_asm_build","Build and prove an approved u8 combine export. Return its AArch64 object.",BUILD),
    tool("hia_asm_fold","Check a positional register plan against the same Core and linked function size limit.",
         dict(BUILD,plan={"type":"string","pattern":"^a([+-][b-f]){1,5}$","maxLength":11},
              max_text_bytes={"type":"integer","minimum":1,"maximum":65536})),
]


async def serve(args):
    backend = ARMBackend(args.assembler,args.qemu)
    app = Server("hia-local-aapcs64",version="1.0.0",instructions="Start with hia_asm_guide.")
    lock = asyncio.Lock()

    @app.list_tools()
    async def tools():
        return CATALOG

    @app.call_tool()
    async def call(name,arguments):
        async with lock:
            try:
                answer = backend.dispatch(name,arguments)
            except Rejected as error:
                answer = error.fields
            except Exception:
                answer = dict(status="rejected",reason="tool_or_proof_failure")
        answer = dict(answer,schema=PROFILE,**SCOPE)
        return types.CallToolResult(isError=answer["status"]=="rejected",structuredContent=answer,
            content=[types.TextContent(type="text",text=json.dumps(answer,sort_keys=True,allow_nan=False))])

    async with stdio_server() as (reader,writer):
        await app.run(reader,writer,app.create_initialization_options())


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assembler",type=Path,required=True)
    parser.add_argument("--qemu",type=Path,required=True)
    asyncio.run(serve(parser.parse_args()))
