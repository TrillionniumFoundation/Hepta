"""Local MCP interface for an explicitly requested whole-loop optimization."""
from __future__ import annotations

import argparse
import asyncio
from base64 import b64encode
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from typed_portable import analyze, check, Rejected, pin, encoded, AUTHORITY, LIMIT
from server import HASH, tool
from trial_core_loop import rebuild
import check_loop as loop
import core_loop as bound
import loop_policy as policy

PROFILE = "hepta.hia.agent-loop.v1"
PREFIX = "hia_loop_"
TEXT = {"type":"string","minLength":1,"maxLength":LIMIT}
CONTEXT = dict(target="x86_64-linux-gnu",abi="sysv",rows=loop.N,record_bytes=48)
INSPECT = dict(source=TEXT,mode={"type":"string","enum":list(loop.base.MODES)})
BUILD = dict(INSPECT,**{k:{"const":v} for k,v in CONTEXT.items()},width={"type":"integer","enum":[32,64]},
             plan={"type":"string","pattern":"^a([+-][b-f]){1,5}$","maxLength":11},
             source_sha256=HASH,core_sha256=HASH,strategy={"type":"string","enum":list(loop.STRATEGIES)})
DIGESTS = ("object_sha256","image_sha256","receipt_sha256")
VERIFY = dict(BUILD,**{k:HASH for k in DIGESTS})

CATALOG = [
    tool(PREFIX+"guide","Start here. Read the batch contract, grammar and limitations.",{}),
    tool(PREFIX+"inspect","Inspect a complete HIA program with a caller-specified reduction. "
         "Get a suggestion and an editable build request.",INSPECT),
    tool(PREFIX+"build","Build one explicitly chosen strategy. Return an object and shared library "
         "after binding both to the program and loop contract.",BUILD),
    tool(PREFIX+"check","Repeat the build and proofs. Compare three client-computed digests.",VERIFY),
]


def proposed(source,mode,strategy):
    raw,core,width,plan = analyze(source)
    check(mode in loop.base.MODES and strategy in loop.STRATEGIES,"explicit_choice")
    return dict(source=source,source_sha256=pin(raw),core_sha256=core.sha256,plan=plan,
                width=width,mode=mode,strategy=strategy,**CONTEXT)


def receipt(req,obj,lib):
    raw,core,w,plan = analyze(req["source"])
    check(encoded(req)==encoded(proposed(req["source"],req["mode"],req["strategy"])),"request_identity")
    verified = bound.bind(core,w,plan,req["mode"],req["strategy"],policy.record_bytes(),obj,lib)
    return dict(proof=verified,source_sha256=pin(raw),compiler=loop.COMPILER,
                emitter=loop.PRODUCER,linker=loop.LINKER,checker=pin(Path(bound.__file__).read_bytes()),
                reduction_checker=pin(Path(loop.__file__).read_bytes()))


class Loop:
    def __init__(self,assembler):
        compiler = loop.fixed(assembler.resolve(strict=True),loop.COMPILER,2<<20)
        with TemporaryDirectory() as work:
            self.selector = policy.build_selector(compiler,Path(work))
            self.emit,self.link = rebuild(compiler,Path(work))
        policy.record_bytes()

    def dispatch(self,name,args):
        if name==PREFIX+"guide":
            check(not args,"unexpected_fields")
            example = (HERE/"mix.hepta").read_text("ascii").replace("u8","u32")
            analyze(example)
            return dict(status="available",example=dict(source=example,mode="stream"),context=CONTEXT,
                syntax="Canonical HIA v1/v2 Core v8 combine, 2..6 u32 or u64 operands, "
                       "left fold with int.add.wrap or int.sub.wrap.",
                input="Exactly 32768 immutable 8-byte-aligned rows, six little-endian u64 words each. "
                      "Use the low width bits. Row and one-past addresses must not wrap.",
                reductions=dict(stream="start v=0, then v += combine(row)",
                                chain="start v=0x12345678, then v=combine(v XOR row[0], row[1], ...)"),
                strategies=list(loop.STRATEGIES),selector=policy.SELECTOR,policy=policy.POLICY,
                note="Modulo the input width. The caller must opt into the batch ABI and reduction. "
                     "Offline suggestions confer no performance or deployment claim.")
        check(name in (PREFIX+"inspect",PREFIX+"build",PREFIX+"check"),"unknown_tool")
        spec = INSPECT if name==PREFIX+"inspect" else BUILD if name==PREFIX+"build" else VERIFY
        check(set(args)==set(spec),"fields")
        raw,core,w,plan = analyze(args["source"])
        mode = args["mode"]
        check(mode in loop.base.MODES,"mode")
        with TemporaryDirectory() as work:
            wd = Path(work)
            if name==PREFIX+"inspect":
                hint = policy.recommend(self.selector,core,w,plan,mode,wd)
                return dict(status="suggested",hint=hint,selector=policy.SELECTOR,policy=policy.POLICY,
                            proposed_build=proposed(args["source"],mode,hint["strategy"]))
            req = {k:args[k] for k in BUILD}
            check(encoded(req)==encoded(proposed(args["source"],mode,args["strategy"])),"request_identity")
            packet = bound.request(core,w,plan,mode,req["strategy"])
            obj = loop.invoke(self.emit,packet,wd)
            lib = loop.invoke(self.link,obj,wd)
        report = receipt(req,obj,lib)
        result = dict(receipt=report,object_sha256=pin(obj),image_sha256=pin(lib),
                      receipt_sha256=pin(encoded(report)))
        if name==PREFIX+"check":
            check(all(result[k]==args[k] for k in DIGESTS),"client_digest_mismatch")
            return dict(result,status="rechecked")
        return dict(result,status="verified",object_base64=b64encode(obj).decode(),
                    image_base64=b64encode(lib).decode())


async def serve(assembler):
    backend = Loop(assembler)
    app = Server("hia-agent-loop",version="1.0.0",instructions="Start with hia_loop_guide.")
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
    asyncio.run(serve(**vars(parser.parse_args())))
