"""Exercise all u32 and u64 folds twice in independent SDK sessions."""
import asyncio
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from mcp import ClientSession
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from typed_client import call,parser,review,start
from typed_portable import (PREFIX,AUTHORITY,INDEX,SELECTORS,src,check,checked,request,pin,
                            encoded,proof,Rejected)
from typed_proof_trial import source


async def session(opts,index):
    with TemporaryDirectory() as wd:
        async with stdio_client(start(opts,wd)) as streams,ClientSession(*streams) as sdk:
            info = await sdk.initialize()
            tools = (await sdk.list_tools()).tools
            keys = ("targets","inspect","build","check")
            check([t.name for t in tools]==[PREFIX+k for k in keys],"catalog")
            logs,outputs,counts = [],[],Counter()

            async def ok(name,args):
                answer = await call(sdk,name,args)
                counts[name]+=1
                logs.append([name,pin(encoded(args)),pin(encoded(answer))])
                return answer

            async def refuse(name,args):
                response = await sdk.call_tool(PREFIX+name,args)
                answer = response.structuredContent
                check(response.isError and (answer is None or (answer["status"]=="rejected" and
                      answer["reason"]!="tool_or_proof_failure" and "bundle_base64" not in answer)),
                      "expected_rejection",operation=name)
                counts["refused"]+=1
                logs.append([name,pin(encoded(args)),"reject",answer and answer["reason"]])

            async def exercise(text,targets):
                req = (await ok("inspect",{"source":text}))["proposed_build"]
                check(req==request(text),"inspect")
                req["targets"] = targets
                built = await ok("build",req)
                data = review(req,built,index)
                guard = {k:built[k] for k in ("bundle_sha256","manifest_sha256")}
                confirm = await ok("check",dict(req,**guard))
                check(dict(confirm,status="verified",bundle_base64=built["bundle_base64"])==built,
                      "rechecked")
                outputs.append([req["plan"],req["width"],pin(data),len(targets)])
                return req,guard,built

            guide = await ok("targets",{})
            for w in (32,64):
                for i,plan in enumerate(proof.PLANS):
                    text = source(plan,w).decode()
                    if i%2:
                        text = src.asm.render_assembly(src.asm.assemble_program(text.encode()))
                    req,guard,built = await exercise(text,SELECTORS)
                    check(req["plan"]==plan and req["width"]==w,"profile")
                    await refuse("build",dict(req,width=96-w))
                    await refuse("build",dict(req,plan=proof.PLANS[(i+1)%62]))
            for t in SELECTORS:
                for sample in guide["examples"]:
                    req,guard,built = await exercise(sample,[t])
            bad = "0"*64
            for field in ("source_sha256","core_sha256"):
                await refuse("build",dict(req,**{field:bad}))
            for field in guard:
                await refuse("check",{**req,**guard,field:bad})
            for targets in ([],[SELECTORS[0]]*2,[dict(SELECTORS[0],abi="unknown")],
                            [dict(SELECTORS[0],target="unknown")]):
                await refuse("build",dict(req,targets=targets))
            sample = guide["examples"][0]
            for text in [sample.replace("u32","u8"),"not HIA",sample.replace("(red,green)","(green,red)"),
                         sample.replace("ret(result)","ret(red)")]:
                await refuse("inspect",dict(source=text))
            local = 0
            for changed in (dict(built,bundle_sha256=bad),dict(built,manifest_sha256=bad),
                            dict(built,receipt_sha256=bad),dict(built,artifacts=[])):
                try:
                    review(req,changed,index)
                except Rejected:
                    local+=1
            check(local==4,"client_refusals")
            check(await ok("build",req)==built,"retained")
            check(not list(Path(wd).iterdir()),"workspace")
            return dict(protocol=info.protocolVersion,tools=[t.name for t in tools],requests=len(logs),
                        counts=counts,transcript=pin(encoded(logs)),local_refusals=local,
                        reviewed=len(outputs),target_files=sum(row[-1] for row in outputs),
                        reviewed_index=pin(encoded(outputs)),after_refusal_identical=True)


async def run(opts):
    index = checked(opts.index,INDEX)
    a = await session(opts,index)
    b = await session(opts,index)
    check(a==b,"fresh_session")
    return dict(schema="hepta.hia.typed-mcp-session.v1",status="PASS",sdk=version("mcp"),
                sessions=2,requests=2*a["requests"],identical_session=a,
                scripts={k:pin((HERE/k).read_bytes()) for k in
                         ("typed_client.py","typed_stdio.py","typed_portable.py","typed_proof.py",
                          "typed_proof_trial.py","typed_trial.py")},**AUTHORITY)


if __name__=="__main__":
    print(json.dumps(asyncio.run(run(parser().parse_args())),sort_keys=True,indent=2))
