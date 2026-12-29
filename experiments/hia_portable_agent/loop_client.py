"""Recheck and optionally save the selected object, image and receipt from local MCP."""
import argparse
import asyncio
from base64 import b64decode, b64encode
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from loop_stdio import (PROFILE, PREFIX, DIGESTS, AUTHORITY, LIMIT, proposed, receipt,
                        pin, encoded, check, loop, policy, analyze)


def start(assembler,work):
    return StdioServerParameters(command=sys.executable,cwd=str(work),env={"PATH":""},
        args=["-IB",str(HERE/"loop_stdio.py"),"--assembler",str(assembler.resolve(strict=True))])


async def call(session,kind,args):
    response = await session.call_tool(PREFIX+kind,args)
    result = response.structuredContent
    if response.isError:
        raise ValueError(result or response.content[0].text)
    check(result["schema"]==PROFILE and all(result[k]==v for k,v in AUTHORITY.items())
          and json.loads(response.content[0].text)==result,"response")
    return result


def suggestion(text,mode,reply):
    _,core,w,plan = analyze(text)
    hint = reply["hint"]
    expected = policy.verify(core,w,plan,mode,bytes.fromhex(hint["packet"]))
    req = proposed(text,mode,expected["strategy"])
    check(reply["status"]=="suggested" and reply["selector"]==policy.SELECTOR
          and reply["policy"]==policy.POLICY and encoded(hint)==encoded(expected)
          and encoded(req)==encoded(reply["proposed_build"]),"suggestion")
    return req


def review(req,reply):
    def decode(name):
        data = reply[name+"_base64"]
        check(type(data) is str and 0<len(data)<=88000,"extent")
        buf = b64decode(data,validate=True)
        check(b64encode(buf).decode()==data and pin(buf)==reply[name+"_sha256"],"digest")
        return buf
    obj,lib = decode("object"),decode("image")
    body = encoded(receipt(req,obj,lib))
    check(reply["status"]=="verified" and body==encoded(reply["receipt"])
          and pin(body)==reply["receipt_sha256"],"receipt")
    return {"fold_loop.o":obj,"fold_loop.so":lib,"receipt.json":body}


async def main(opts):
    with TemporaryDirectory() as work:
        async with stdio_client(start(opts.assembler,work)) as pipes,ClientSession(*pipes) as session:
            await session.initialize()
            if not opts.source:
                check(not any((opts.mode,opts.plan,opts.strategy,opts.output)),"source_required")
                return await call(session,"guide",{})
            with opts.source.open("rb") as f:
                raw = f.read(LIMIT+1)
            check(0<len(raw)<=LIMIT and opts.mode is not None,"source_and_mode")
            text = raw.decode("ascii")
            hint = await call(session,"inspect",dict(source=text,mode=opts.mode))
            req = suggestion(text,opts.mode,hint)
            if not opts.output:
                check(not opts.strategy and not opts.plan,"output_required")
                return hint
            check(opts.strategy in loop.STRATEGIES and opts.plan==req["plan"],"confirm_strategy_and_plan")
            req["strategy"] = opts.strategy
            result = await call(session,"build",req)
            files = review(req,result)
            digests = dict(zip(DIGESTS,map(pin,files.values()),strict=True))
            confirm = await call(session,"check",dict(req,**digests))
            check(confirm["status"]=="rechecked" and dict(confirm,status="verified",
                  **{k:v for k,v in result.items() if k.endswith("_base64")})==result,"recheck")
            opts.output.mkdir(mode=0o700)
            for name,buf in files.items():
                with (opts.output/name).open("xb") as f:
                    f.write(buf)
            return confirm


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--assembler",type=Path,required=True)
    cli.add_argument("--source",type=Path)
    cli.add_argument("--mode",choices=loop.base.MODES)
    cli.add_argument("--plan")
    cli.add_argument("--strategy",choices=loop.STRATEGIES)
    cli.add_argument("--output",type=Path)
    print(json.dumps(asyncio.run(main(cli.parse_args())),indent=2,sort_keys=True))
