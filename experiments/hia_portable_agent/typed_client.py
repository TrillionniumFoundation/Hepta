"""Local SDK client with independent package revalidation. Writes only a new output file."""
import argparse
import asyncio
from base64 import b64decode,b64encode
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_STORED
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from typed_portable import (PREFIX, PROFILE, INDEX, LIMIT, AUTHORITY, SELECTORS, ROUTES, KEYS,
                            analyze, request, selected, interfaces, artifact_path, tool_identity,
                            manifest, check, checked, pin, android, encoded)


def start(opts,work):
    args = ["-IB",str(HERE/"typed_stdio.py")]
    for k in ("assembler","sources","index"):
        args += ["--"+k,str(getattr(opts,k).resolve(strict=True))]
    return StdioServerParameters(command=sys.executable,args=args,cwd=str(work),env={"PATH":""})


def review(req,reply,index):
    raw,core,w,plan = analyze(req["source"])
    ts = selected(req["targets"])
    expected = request(req["source"])
    for k in ("source_sha256","core_sha256","width","plan"):
        check(req[k]==reply[k]==expected[k],"client_binding",key=k)
    data = reply["bundle_base64"]
    check(len(data)<=88000,"client_extent")
    blob = b64decode(data,validate=True)
    check(b64encode(blob).decode()==data and len(blob)==reply["bundle_bytes"]<=65536 and
          pin(blob)==reply["bundle_sha256"],"client_archive")
    names = ["source.hepta","core.json","manifest.json",*interfaces(w,(len(plan)+1)//2,ts)]
    names.extend(artifact_path(t) for t in ts)
    with ZipFile(BytesIO(blob)) as archive:
        check(archive.namelist()==sorted(names) and all(
            e.compress_type==ZIP_STORED and e.file_size==e.compress_size<=65536
            and e.external_attr==0o100644<<16 for e in archive.infolist()),"client_inventory")
        products = {KEYS[t]:archive.read(artifact_path(t)) for t in ts}
    files,report = manifest(raw,core,w,plan,ts,products,tool_identity(w),index)
    check(android.archive(files)==blob and pin(files["manifest.json"])==reply["manifest_sha256"]
          and report["proof"]["receipt_sha256"]==reply["receipt_sha256"]
          and report["artifacts"]==reply["artifacts"],"client_replay")
    return blob


async def call(session,kind,args):
    response = await session.call_tool(PREFIX+kind,args)
    result = response.structuredContent
    if response.isError:
        raise ValueError(result or response.content[0].text)
    check(result["schema"]==PROFILE and all(result[k]==v for k,v in AUTHORITY.items())
          and json.loads(response.content[0].text)==result,"response")
    return result


async def main(opts):
    with TemporaryDirectory() as work:
        async with stdio_client(start(opts,work)) as pipes,ClientSession(*pipes) as session:
            await session.initialize()
            if not opts.source:
                check(opts.plan is None and opts.output is None and not opts.target,"source_required")
                return await call(session,"targets",{})
            raw = opts.source.read_bytes()
            check(0<len(raw)<=LIMIT,"source_extent")
            text = raw.decode("ascii")
            proposed = await call(session,"inspect",dict(source=text))
            req = request(text)
            check(proposed["proposed_build"]==req,"proposal_mismatch")
            if not opts.output:
                check(not opts.target and opts.plan is None,"output_required")
                return proposed
            check(opts.plan==req["plan"],"reviewed_plan_required")
            if opts.target:
                check(len(opts.target)==len(set(opts.target)),"duplicate_target")
                req["targets"] = [s for s in SELECTORS if s["target"] in opts.target]
            result = await call(session,"build",req)
            blob = review(req,result,checked(opts.index,INDEX))
            hashes = {k:result[k] for k in ("bundle_sha256","manifest_sha256")}
            confirmation = await call(session,"check",dict(req,**hashes))
            check(confirmation["status"]=="rechecked" and
                  dict(confirmation,status="verified",bundle_base64=result["bundle_base64"])==result,
                  "rebuild_failed")
            with opts.output.open("xb") as out:
                out.write(blob)
            return confirmation


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("assembler","sources","index"):
        cli.add_argument("--"+key,type=Path,required=True)
    return cli


if __name__=="__main__":
    cli = parser()
    cli.add_argument("--source",type=Path)
    cli.add_argument("--target",action="append",choices=list(ROUTES))
    cli.add_argument("--plan")
    cli.add_argument("--output",type=Path)
    print(json.dumps(asyncio.run(main(cli.parse_args())),indent=2,sort_keys=True))
