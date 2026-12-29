"""Run two independent stdio SDK servers. Recompute the manifest and ZIP hashes on the client."""
from __future__ import annotations

import argparse
import asyncio
from base64 import b64decode,b64encode
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from mcp import ClientSession
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from client import review,start
from portable import (PROFILE,AUTHORITY,ROUTES,SELECTORS,APPLE,WINDOWS,X64,ARM,ANDROID,REPORTS,SEEDS,
                      checked,encoded,check,pin,src,core_for,evidence,Rejected,win,apple)

NAMES = ["hia_portable_"+k for k in ("targets","inspect","build","check")]


def product_digests(refs,plan):
    out = {X64:refs["x64"][plan]["fold"]["object"],ARM:refs["arm"][plan]["fold"]["object_sha256"],
           ANDROID:refs["android"][plan]["library"]["sha256"]}
    for t,p in APPLE.items():
        out[t] = refs["apple"][plan]["fold"]["targets"][apple.TARGETS[p][0]]["archive"]
    for t,m in WINDOWS.items():
        out[t] = refs["windows"][plan][win.TARGETS[m][0]]["library"]
    return out


async def session(assembler,work,refs):
    async with stdio_client(start(assembler,work)) as streams,ClientSession(*streams) as client:
        hello = await client.initialize()
        catalog = (await client.list_tools()).tools
        check([t.name for t in catalog]==NAMES,"tool_names")
        catalog_hash = pin(encoded([t.model_dump(mode="json",exclude_none=True) for t in catalog]))
        calls,outputs,aliases = [],[],[]

        async def call(i,args,reason=None):
            response = await client.call_tool(NAMES[i],args)
            result = response.structuredContent
            check(bool(response.isError)==(reason is not None),"unanticipated_outcome",
                  tool=NAMES[i],expected=reason,answer=str(result)[:180])
            if reason=="protocol":
                check(not result,"protocol_rejection")
            else:
                check(result==json.loads(response.content[0].text) and result["schema"]==PROFILE
                      and all(result[k] is False for k in AUTHORITY),"response_scope")
                if reason:
                    check(result["status"]=="rejected" and result["reason"]==reason and
                          "bundle_base64" not in result and "artifacts" not in result,"diagnostic",
                          expected=reason,answer=str(result)[:180])
                else:
                    check(result["status"]==("available","admitted","verified","rechecked")[i],"status")
            calls.append(dict(tool=NAMES[i],input=pin(encoded(args)),output=pin(encoded(result)),
                              outcome=reason or result["status"]))
            return result

        async def build(req,do_review=True):
            result = await call(2,req)
            data,claim,report = review(req,result)
            expected = product_digests(refs,req["plan"])
            check(report["identity"]==guide["identity"] and
                  all(r["sha256"]==expected[r["target"]] for r in result["artifacts"]),"artifact_match")
            if do_review:
                reply = await call(3,claim)
                check(all(reply[k]==result[k] for k in ("bundle_sha256","manifest_sha256",
                      "core_sha256","source_sha256","plan","artifacts")) and "bundle_base64" not in reply,
                      "recheck")
            outputs.append(len(result["artifacts"]))
            return result,claim,report

        guide = await call(0,{})
        check(guide["targets"]==list(ROUTES.values()) and len(guide["templates"])==5,"first_turn")
        demo = guide["example_build"]
        check(demo["source"].encode()==win.source(),"same Android sample source")
        # Start with the published example exactly as a new agent would.
        result,claim,sample = await build(demo)
        sample_hash = claim["bundle_sha256"]
        zero = "0"*64
        await call(3,dict(claim,bundle_sha256=zero),"bundle_mismatch")
        await call(3,dict(claim,manifest_sha256=zero),"manifest_mismatch")
        await call(3,dict(claim,targets=[SELECTORS[0]]),"manifest_mismatch")
        blob = b64decode(result["bundle_base64"])
        bad = b64encode(blob[:-1]+bytes((blob[-1]^1,))).decode()
        try:
            review(demo,dict(result,bundle_base64=bad))
        except Rejected as e:
            check(e.fields["reason"]=="client_bundle","client mutation")
        else:
            raise ValueError("altered download accepted")

        for fields,reason in (
            (dict(source_sha256=zero),"stale_source"),(dict(core_sha256=zero),"stale_core"),
            (dict(plan="a-b"),"plan_mismatch"),(dict(targets=[SELECTORS[0]]*2),"duplicate_target"),
            (dict(targets=[dict(SELECTORS[0],target="unknown")]),"unknown_target"),
            (dict(targets=[dict(SELECTORS[0],abi="arm64-v8a")]),"abi_mismatch"),
            (dict(targets=[]),"protocol"),(dict(targets=[dict(SELECTORS[0],host="example")]),"protocol"),
            (dict(path="sample"),"protocol"),(dict(execute=True),"protocol"),(dict(deploy=True),"protocol"),
            (dict(object_base64="AA=="),"protocol"),(dict(plan="a*b"),"protocol")):
            await call(2,dict(demo,**fields),reason)
        mix = (HERE/"mix.hepta").read_text(encoding="ascii")
        for old,new,reason,line in (
              ("int.add.wrap","missing.op","E_HIA_OPCODE",5),("int.add.wrap","int.mul.wrap","operation",5),
              ("red,green","green,red","operand_order",5),("ret(result)","ret(sum)","return_value",10),
              ("entry(start)","entry(start) ","canonical_source_required",0)):
            error = await call(1,{"source":mix.replace(old,new)},reason)
            if line:
                check(error["line"]==line and error["column"]==3,"mapped_location")
        for t in SELECTORS:
            await build(dict(demo,targets=[t]))
        _,_,reversed_report = await build(dict(demo,targets=SELECTORS[::-1]))
        check(reversed_report==sample,"canonical_target_order")
        for plan,row in refs["arm"].items():
            canonical = src.asm.render_assembly(core_for(plan)).encode()
            check(pin(canonical)==row["source"]["sha256"],"canonical_source")
            for v,raw in enumerate((canonical,src.compact(canonical)),1):
                req = (await call(1,dict(source=raw.decode())))["proposed_build"]
                check(req["plan"]==plan and req["core_sha256"]==row["core"] and
                      req["source_sha256"]==pin(raw) and req["targets"]==SELECTORS,"actual_source")
                if plan=="a+b" and v==2:
                    check(req==demo,"guide_template")
                await build(req,do_review=v==2)
        for original in [*guide["templates"],mix]:
            text = original.replace("cross_input","alias").replace("begin","block0").replace("answer","total")
            req = (await call(1,dict(source=text)))["proposed_build"]
            _,claim,report = await build(req)
            check(req["core_sha256"]!=report["reference_core_sha256"],"renamed_subject")
            aliases.append(dict(source=pin(text.encode()),core=req["core_sha256"],plan=req["plan"],
                                reference=report["reference_core_sha256"],bundle=claim["bundle_sha256"]))
        check(not list(work.iterdir()),"unexpected_workspace_files")
        return dict(catalog=catalog_hash,protocol=hello.protocolVersion,calls=calls,sample=sample_hash,
                    mix=aliases[-1]["bundle"],renamed=aliases,client_mutation_rejected=True,
                    returned_artifacts=sum(outputs),outcomes=dict(Counter(r["outcome"] for r in calls)))


async def run(assembler):
    checked(assembler,SEEDS["x86"])
    refs = evidence()
    sessions = []
    for _ in range(2):
        with TemporaryDirectory(prefix="hia-trial-") as tmp:
            sessions.append(await session(assembler,Path(tmp),refs))
    check(sessions[0]==sessions[1],"restart_mismatch")
    with TemporaryDirectory(prefix="hia-refusal-") as folder:
        result = subprocess.run([sys.executable,"-IB",HERE/"stdio_agent.py","--assembler",HERE/"mix.hepta"],
                                input=b"",capture_output=True,cwd=folder,env={"PATH":""},timeout=30)
        check(result.returncode!=0 and b"identity " in result.stderr and not result.stdout,"startup_identity")
    observed = sessions[0]
    check(observed["outcomes"]["verified"]==140 and observed["returned_artifacts"]==1064,"trial_count")
    return dict(schema="hia.experimental.portable-combine-agent.v1",status="PASS",sdk=version("mcp"),
                processes=2,requests=2*len(observed["calls"]),startup_refusals=1,
                identical_session=observed,reports={k:h for k,(_,h) in REPORTS.items()},
                scripts={k:pin((HERE/k).read_bytes()) for k in
                         ("portable.py","stdio_agent.py","client.py","trial_agent.py","mix.hepta")},
                **AUTHORITY)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembler",type=Path)
    parser.add_argument("report",type=Path)
    args = parser.parse_args()
    doc = asyncio.run(run(args.assembler.resolve(strict=True)))
    raw = json.dumps(doc,sort_keys=True,indent=2).encode()+b"\n"
    with args.report.open("xb") as out:
        out.write(raw)
    print(pin(raw),doc["requests"],doc["identical_session"]["outcomes"])
