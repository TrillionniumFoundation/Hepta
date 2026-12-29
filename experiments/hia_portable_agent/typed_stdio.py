"""Server for explicit, local, multi-target u32 and u64 library builds. No network or deployment mode."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

sys.path.insert(0,str(Path(__file__).resolve().parent))
from typed_portable import Typed, Rejected, PROFILE, AUTHORITY, LIMIT, ROUTES
from server import HASH, tool

TEXT = {"type":"string","minLength":1,"maxLength":LIMIT}
SELECT = {"type":"object","required":["target","abi"],"additionalProperties":False,
          "properties":{k:{"type":"string","minLength":1,"maxLength":64} for k in ("target","abi")}}
BUILD = dict(width={"type":"integer","enum":[32,64]},source=TEXT,source_sha256=HASH,core_sha256=HASH,
             plan={"type":"string","pattern":"^a([+-][b-f]){1,5}$","maxLength":11},
             targets={"type":"array","items":SELECT,"minItems":1,"maxItems":len(ROUTES)})
CATALOG = [
    tool("hia_typed_targets","Start here for explicit OS targets, ABI pairs, grammar, examples and limits.",{}),
    tool("hia_typed_inspect","Check complete HIA source. Obtain its digest, Core identity and proposed build.",
         dict(source=TEXT)),
    tool("hia_typed_build","Build the reviewed fold plan from its exact source. Return a verified ZIP as base64.",
         BUILD),
    tool("hia_typed_check","Rebuild from source and compare two client-computed hashes. No binary uploads.",
         dict(BUILD,bundle_sha256=HASH,manifest_sha256=HASH)),
]


async def serve(assembler,sources,index):
    backend = Typed(assembler,sources,index)
    app = Server("hia-typed-combine",version="1.0.0",instructions="Start with hia_typed_targets.")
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
        answer = dict(answer,schema=PROFILE,**AUTHORITY)
        return types.CallToolResult(isError=answer["status"]=="rejected",structuredContent=answer,
            content=[types.TextContent(type="text",text=json.dumps(answer,sort_keys=True,allow_nan=False))])

    async with stdio_server() as (reader,writer):
        await app.run(reader,writer,app.create_initialization_options())


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assembler",type=Path,required=True)
    parser.add_argument("--sources",type=Path,required=True)
    parser.add_argument("--index",type=Path,required=True)
    asyncio.run(serve(**vars(parser.parse_args())))
