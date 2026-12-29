"""Local MCP client. Accept an explicit target set and save only a rechecked, immutable build."""
from __future__ import annotations

import argparse
import asyncio
from base64 import b64decode,b64encode
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile,ZIP_STORED

from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from portable import (PROFILE, AUTHORITY, SELECTORS, ROUTES, ANDROID, LIMIT, encoded, record, pin,
                      analyze, selected, check, Rejected, android, header)


def start(assembler,work):
    return StdioServerParameters(command=sys.executable,cwd=str(work),env={"PATH":""},
            args=["-IB",str(HERE/"stdio_agent.py"),"--assembler",str(assembler.resolve(strict=True))])


def review(req,reply):
    raw,core,plan = analyze(req["source"])
    targets = selected(req["targets"])
    check(req["core_sha256"]==core.sha256==reply["core_sha256"] and
          req["source_sha256"]==pin(raw)==reply["source_sha256"] and
          req["plan"]==plan==reply["plan"],"client_subject")
    encoded_zip = reply["bundle_base64"]
    check(len(encoded_zip)<=88000,"client_extent")
    blob = b64decode(encoded_zip,validate=True)
    check(b64encode(blob).decode("ascii")==encoded_zip and len(blob)==reply["bundle_bytes"]<=65536 and
          pin(blob)==reply["bundle_sha256"],"client_bundle")
    expected = {"source.hepta":raw,"core.json":core.canonical_bytes}
    n = (len(plan)+1)//2
    if any(t!=ANDROID for t in targets):
        expected["include/HIACombine.h"] = header(n)
    if ANDROID in targets:
        expected["targets/"+ANDROID+"/org/hepta/hia/HiaCombine.java"] = android.java(n)
    paths = ["targets/"+t+"/"+ROUTES[t]["filename"] for t in targets]
    with ZipFile(BytesIO(blob)) as z:
        names = sorted([*paths,*expected,"manifest.json"])
        check(z.namelist()==names and all(e.compress_type==ZIP_STORED and
              e.file_size==e.compress_size<=65536 and e.external_attr==0o100644<<16
              for e in z.infolist()),"client_zip_inventory")
        files = {k:z.read(k) for k in names}
    check(android.archive(files)==blob and all(files[k]==v for k,v in expected.items()),"client_contents")
    manifest = files.pop("manifest.json")
    report = json.loads(manifest)
    check(pin(manifest)==reply["manifest_sha256"] and encoded(report)+b"\n"==manifest and
          report["files"]=={k:record(v) for k,v in files.items()},"client_manifest")
    check(report["schema"]==PROFILE and report["arity"]==n and
          all(report[k]==reply[k] for k in ("source_sha256","core_sha256","plan")) and
          all(report[k] is False for k in AUTHORITY),"client_binding")
    for t,path,brief,artifact in zip(targets,paths,reply["artifacts"],report["artifacts"],strict=True):
        check(brief==dict(target=t,abi=ROUTES[t]["abi"],path=path,**record(files[path])) and
              dict(artifact,**brief)==artifact and dict(artifact,**ROUTES[t])==artifact and
              artifact["core_sha256"]==core.sha256,"client_artifact")
    observed = dict(bundle_sha256=pin(blob),manifest_sha256=pin(manifest))
    return blob,dict(req,**observed),report


async def build(args,work):
    async with stdio_client(start(args.assembler,work)) as streams,ClientSession(*streams) as session:
        await session.initialize()

        async def call(name,fields):
            message = await session.call_tool("hia_portable_"+name,fields)
            body = message.structuredContent
            check(body and body["schema"]==PROFILE and json.loads(message.content[0].text)==body and
                  all(body[k] is False for k in AUTHORITY),"protocol")
            if message.isError:
                raise Rejected(body["reason"],**{k:body[k] for k in
                    ("line","column","expected","detail","operation","suggested_source") if k in body})
            return body

        guide = await call("targets",{})
        check(guide["targets"]==list(ROUTES.values()),"catalog")
        if args.list:
            return guide
        with args.source.open("rb") as f:
            raw = f.read(LIMIT+1)
        check(0<len(raw)<=LIMIT and raw.isascii(),"ascii_source_required")
        inspected = await call("inspect",dict(source=raw.decode("ascii")))
        req = inspected["proposed_build"]
        check(req["source"]==raw.decode("ascii") and req["source_sha256"]==pin(raw) and
              req["targets"]==SELECTORS,"proposal_binding")
        if args.inspect:
            return inspected
        check(req["plan"]==args.plan,"plan_mismatch",expected=req["plan"])
        if args.target:
            check(len(set(args.target))==len(args.target),"duplicate_target")
            req["targets"] = [r for r in SELECTORS if r["target"] in args.target]
        reply = await call("build",req)
        blob,claim,report = review(req,reply)
        check(report["identity"]==guide["identity"],"identity_changed")
        final = await call("check",claim)
        check(final["status"]=="rechecked" and all(final[k]==reply[k] for k in
              ("bundle_sha256","manifest_sha256","artifacts","source_sha256","core_sha256","plan")),
              "client_recheck")
        check(not list(work.iterdir()),"unexpected_files")
        if args.verify:
            with args.verify.open("rb") as f:
                check(f.read(len(blob)+1)==blob,"local_file_mismatch")
        else:
            with args.output.open("xb") as f:
                f.write(blob)
        return final


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--assembler",type=Path,required=True)
    p.add_argument("--source",type=Path)
    p.add_argument("--plan")
    choices = p.add_mutually_exclusive_group()
    choices.add_argument("--target",choices=list(ROUTES),action="append")
    choices.add_argument("--all",action="store_true")
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument("--list",action="store_true")
    action.add_argument("--inspect",action="store_true")
    action.add_argument("--output",type=Path)
    action.add_argument("--verify",type=Path)
    args = p.parse_args()
    if not args.list and not args.source:
        p.error("--source is required")
    if (args.verify or args.output) and (not args.plan or not (args.target or args.all)):
        p.error("choose --plan and either --target or --all")
    with TemporaryDirectory(prefix="hia-client-") as tmp:
        try:
            result = asyncio.run(build(args,Path(tmp)))
        except* Rejected as err:
            result = err.exceptions[0]
            while isinstance(result,BaseExceptionGroup):
                result = result.exceptions[0]
            result = result.fields
    print(json.dumps(result,sort_keys=True,indent=2))
    sys.exit(2 if result["status"]=="rejected" else 0)
