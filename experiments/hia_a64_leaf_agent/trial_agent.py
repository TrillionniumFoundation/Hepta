"""Replay two isolated SDK stdio processes against every previously qualified ARM64 pair."""
from __future__ import annotations

import argparse
import asyncio
from base64 import b64decode
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from a64_backend import (BINS, BRIDGE, LEAF, OBSERVATION, PROFILE, SCOPE, SEEDS, TARGET, TOOLS,
                         checked, core_for, pin, src)
from trial import check, encoded

NAMES = ["hia_asm_guide","hia_asm_build","hia_asm_fold"]


def check_artifact(a,row,key,source,obj=True):
    ref = row[key]
    subject = dict(entry_symbol="combine",core_sha256=row["core"],object_sha256=ref["object_sha256"],
                   final_image_sha256=ref["image_sha256"],text_sha256=ref["text_sha256"])
    check(a["subject"]==subject and a["queries"]==ref["queries"] and a["source_sha256"]==source
          and a["prior_qemu_calls"]==ref["calls"] and a["text_bytes"]==ref["instructions"]*4
          and a["linker_sha256"]==BINS["link.arm"] and a["assembler_sha256"]==SEEDS["status"]
          and a["evidence_sha256"]==OBSERVATION and a["emitter_sha256"]==BINS["object.arm"],
          "different ARM64 evidence")
    if obj:
        data = b64decode(a["object_base64"],validate=True)
        check(pin(data)==ref["object_sha256"] and len(data)==a["object_bytes"],"different object")
    else:
        check("object_base64" not in a,"unexpected artifact")


async def session(assembler,qemu,doc,work):
    params = StdioServerParameters(command=sys.executable,cwd=str(work),env={"PATH":""},
        args=["-IB",str(HERE/"stdio_agent.py"),"--assembler",str(assembler),"--qemu",str(qemu)])
    async with stdio_client(params) as (read,write),ClientSession(read,write) as client:
        hello = await client.initialize()
        tools = (await client.list_tools()).tools
        check([t.name for t in tools]==NAMES,"tool catalog")
        catalog = pin(encoded([t.model_dump(mode="json",exclude_none=True) for t in tools]))
        rows = []

        async def call(which,args,error=None):
            out = await client.call_tool(NAMES[which],args)
            check(bool(out.isError)==(error is not None),(which,error,str(out.content)[:200]))
            result = out.structuredContent
            if error=="protocol":
                check(not result and len(out.content)==1,"protocol refusal")
            else:
                check(result==json.loads(out.content[0].text) and result["schema"]==PROFILE,"MCP response")
                check(all(result[k] is False for k in SCOPE),"authority")
                if error:
                    check(result["reason"]==error and result["status"]=="rejected" and
                          "candidate" not in result and "artifact" not in result,
                          (error,str(result)[:250]))
                else:
                    check(result["status"] in ("available","verified") and result["target"]==TARGET,
                          "unverified response")
            outcome = error or result.get("decision",result["status"])
            rows.append(dict(tool=NAMES[which],outcome=outcome,input=pin(encoded(args)),output=pin(encoded(result))))
            return result

        guide = await call(0,{})
        check(guide["evidence_sha256"]==OBSERVATION and guide["emulator_sha256"]==TOOLS["qemu"]
              and guide["assembler_sha256"]==SEEDS["status"] and guide["abi"]=="AAPCS64","guide")
        templates = {x["plan"]:x for x in guide["templates"]}
        check(len(templates)==5,"templates")
        for row in doc["rows"]:
            plan = row["plan"]
            original = src.asm.render_assembly(core_for(plan)).encode()
            check(pin(original)==row["source"]["sha256"],"measured source")
            for short,raw in enumerate((original,src.compact(original))):
                args = dict(target=TARGET,source=raw.decode(),source_sha256=pin(raw))
                size = row["fold"]["instructions"]*4
                folded = dict(args,plan=plan,max_text_bytes=size)
                if short and plan in templates:
                    check(folded==templates[plan],"guide template")
                if short and plan=="a+b":
                    check(args==guide["example_build"] and folded==guide["example_fold"],"first call")
                built = await call(1,args)
                check_artifact(built["artifact"],row,"ordinary",pin(raw))
                result = await call(2,folded)
                check(result["decision"]=="candidate" and result["plan"]==plan
                      and result["text_byte_delta"]==size-built["artifact"]["text_bytes"]
                      and result["candidate"]["caller_query"]==doc["caller_query"],"proposal")
                check_artifact(result["original"],row,"ordinary",pin(raw),False)
                check_artifact(result["candidate"],row,"fold",pin(raw))
                if short and plan in templates:
                    over = await call(2,dict(folded,max_text_bytes=size-1))
                    check(over["decision"]=="neither_fits","budget")
                    check_artifact(over["candidate"],row,"fold",pin(raw),False)
                    check_artifact(over["original"],row,"ordinary",pin(raw),False)
                    different = await call(2,dict(folded,plan=plan.replace("+","-",1)),"unproved_fold")
                    bad = different["counterexample"]
                    check(different["verdict"]=="refuted" and bad["actual"]!=bad["expected"],"model")
        demo = guide["example_fold"]
        await call(2,dict(demo,source_sha256="0"*64),"stale_source")
        await call(2,dict(demo,plan="a+c"),"fold_arguments")
        await call(2,dict(demo,plan="a+b+c"),"fold_arguments")
        for args in (dict(demo,max_text_bytes=True),dict(demo,max_text_bytes=0),
                     dict(demo,target="x86_64-unknown-linux-gnu"),dict(demo,target="aarch64-linux-android"),
                     dict(demo,qemu="other"),dict(demo,execute=True),dict(demo,object_base64="AAAA"),
                     dict(demo,plan="a*b")):
            await call(2,args,"protocol")
        for before,after,reason in (("combine","renamed","unsupported_core"),
                                    ("int.add.wrap","int.mul.wrap","unsupported_core"),
                                    ("int.add.wrap","missing.op","E_HIA_OPCODE"),
                                    ("entry(begin)","entry(begin) ","unapproved_spelling")):
            changed = demo["source"].replace(before,after)
            out = await call(2,dict(demo,source=changed,source_sha256=pin(changed.encode())),reason)
            if reason=="E_HIA_OPCODE":
                check((out["line"],out["column"])==(5,3),"source diagnostic")
        check(not list(work.iterdir()),"server output files")
        return dict(catalog=catalog,names=NAMES,protocol=hello.protocolVersion,calls=rows,
                    counts=dict(Counter(r["outcome"] for r in rows)))


async def replay(args):
    assembler,qemu = [p.resolve(strict=True) for p in (args.assembler,args.qemu)]
    checked(assembler,SEEDS["status"])
    checked(qemu,TOOLS["qemu"])
    doc = json.loads(checked(LEAF/"observation.json",OBSERVATION))
    observed = []
    for _ in range(2):
        with TemporaryDirectory(prefix="hia-agent-client-") as tmp:
            observed.append(await session(assembler,qemu,doc,Path(tmp)))
    check(observed[0]==observed[1],"different after process restart")
    with TemporaryDirectory(prefix="hia-agent-refusal-") as tmp:
        for a,b in ((qemu,qemu),(assembler,assembler)):
            test = subprocess.run([sys.executable,"-IB",HERE/"stdio_agent.py","--assembler",a,"--qemu",b],
                      cwd=tmp,capture_output=True,env={"PATH":""},timeout=30,input=b"")
            check(test.returncode!=0 and b"identity " in test.stderr and not test.stdout,"identity")
    count = len(observed[0]["calls"])
    check(count==274 and observed[0]["counts"]["verified"]==124
          and observed[0]["counts"]["candidate"]==124,"inventory")
    return dict(schema="hia.experimental.aapcs64-agent.v1",status="PASS",reference=OBSERVATION,
                sdk=version("mcp"),independent_servers=2,requests=2*count,startup_refusals=2,
                identical_sessions=observed[0],scripts={key:pin((HERE/key).read_bytes()) for key in
                  ("a64_backend.py","stdio_agent.py","trial_agent.py")},
                shared={key:pin((BRIDGE/key).read_bytes()) for key in ("backend.py","server.py","trial.py")},
                generated_code_executed=False,deployment=False,network=False)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("assembler","qemu","report"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    doc = asyncio.run(replay(args))
    raw = json.dumps(doc,sort_keys=True,indent=2).encode()+b"\n"
    with args.report.open("xb") as f:
        f.write(raw)
    print(pin(raw),doc["requests"],doc["identical_sessions"]["counts"])
