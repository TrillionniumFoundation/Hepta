"""Exercise 496 whole loops twice in independent SDK sessions."""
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
from loop_client import start, call, review, suggestion
from loop_stdio import PREFIX,DIGESTS,AUTHORITY,pin,encoded,loop,check,Rejected
from typed_proof_trial import source


async def session(opts):
    with TemporaryDirectory() as wd:
        async with stdio_client(start(opts,wd)) as streams,ClientSession(*streams) as sdk:
            info = await sdk.initialize()
            tools = (await sdk.list_tools()).tools
            keys = ("guide","inspect","build","check")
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
                      answer["reason"]!="tool_or_proof_failure" and not any(k.endswith("_base64") for k in answer))),
                      "expected_rejection",operation=name)
                counts["refused"]+=1
                logs.append([name,pin(encoded(args)),"reject",answer and answer["reason"]])

            choices,local = Counter(),0
            example = (await ok("guide",{}))["example"]
            await refuse("inspect",dict(source=example["source"]))
            await refuse("inspect",dict(example,mode="auto"))
            await refuse("inspect",dict(example,source="incomplete"))
            zero = "0"*64
            for w in (32,64):
                for i,plan in enumerate(loop.proof.PLANS):
                    text = source(plan,w).decode()
                    if i%2:
                        text = loop.render_assembly(loop.assemble_program(text.encode()))
                    for mode in loop.base.MODES:
                        hint = await ok("inspect",dict(source=text,mode=mode))
                        candidate = suggestion(text,mode,hint)
                        check(candidate["plan"]==plan and candidate["width"]==w,"business_program")
                        choices[candidate["strategy"]] += 1
                        for strategy in loop.STRATEGIES:
                            req = dict(candidate,strategy=strategy)
                            reply = await ok("build",req)
                            files = review(req,reply)
                            hashes = dict(zip(DIGESTS,map(pin,files.values()),strict=True))
                            confirm = await ok("check",dict(req,**hashes))
                            check(dict(confirm,status="verified",object_base64=reply["object_base64"],
                                  image_base64=reply["image_base64"])==reply,"independent_rebuild")
                            outputs.append([plan,w,mode,strategy,*hashes.values()])
                            if strategy==candidate["strategy"]:
                                check(all(hint["hint"][k]==hashes[k] for k in DIGESTS[:2]),"choice_identity")
                            if i==0:
                                for field in DIGESTS:
                                    await refuse("check",{**req,**hashes,field:zero})
                                    try:
                                        review(req,{**reply,field:zero})
                                    except Rejected:
                                        local += 1
                                    else:
                                        raise ValueError("client digest check")
                        await refuse("build",dict(req,core_sha256=zero))
                        await refuse("build",dict(req,width=96-w))
                        await refuse("build",dict(req,plan=loop.proof.PLANS[(i+1)%62]))
                        if i==0:
                            for bad in (dict(rows=1),dict(record_bytes=40),dict(target="aarch64-linux-gnu"),
                                        dict(abi="win64"),dict(source_sha256=zero),dict(strategy="auto"),
                                        dict(execute=True)):
                                await refuse("build",{**req,**bad})
            check(len(outputs)==496 and choices=={"split":244,"serial":4} and local==24,"coverage")
            check(await ok("build",req)==reply,"retained")
            check(not list(Path(wd).iterdir()),"workspace")
            return dict(protocol=info.protocolVersion,tools=[t.name for t in tools],requests=len(logs),
                        counts=counts,transcript=pin(encoded(logs)),local_refusals=local,
                        reviewed=len(outputs),recommendations=choices,
                        reviewed_index=pin(encoded(outputs)),after_refusal_identical=True)


async def run(opts):
    a = await session(opts)
    b = await session(opts)
    check(a==b,"fresh_session")
    return dict(schema="hepta.hia.agent-loop-trial.v1",status="PASS",sdk=version("mcp"),
                sessions=2,requests=2*a["requests"],identical_session=a,
                scripts={k:pin((HERE/k).read_bytes()) for k in
                         ("loop_stdio.py","loop_client.py","loop_trial.py","loop_policy.py",
                          "core_loop.py","check_loop.py","typed_portable.py")},**AUTHORITY)


if __name__=="__main__":
    print(json.dumps(asyncio.run(run(Path(sys.argv[1]))),sort_keys=True,indent=2))
