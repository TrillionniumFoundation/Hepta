"""Offline consistency check for both v26 private installations."""
import hashlib
import json
from pathlib import Path
import runpy

D=Path(__file__).resolve().parent
PINS={"40e":"d664c82d935ce510d7e25c7cf0169b6db359d0d74634cefe864b8e95fa8ab0f9",
      "40f":"d1e9b0a6a79079e94f91dedaa2639870bc4a7341be50c7b4b6f5f64fdc621262"}


def pin(name):
    return hashlib.sha256((D/name).read_bytes()).hexdigest()


def need(ok,label):
    if not ok:
        raise ValueError(label)


def doc(name):
    return json.loads((D/(name+".json")).read_bytes())


def lines(name):
    return [line.split() for line in (D/(name+".list")).read_text().splitlines()]


def main():
    p=doc("products")
    old=doc("original")["files"]
    f=doc("compiled")
    need(pin("products.json")=="52f2ba91f32472545b8fb2ed1ca18a9eaaa37575540ac52ff22784ffdd47bb85"
         and p["driver"]==pin("reference.py") and p["inputs"]==pin("compiled.json")
         and p["original"]==pin("original.json"),"reference")
    need(len(f)==41 and all(r["code"]==0 and r["bytes"]>0 for r in f.values()),"sources")
    need(lines("sources")==[[n,r["source"],r["flat"]] for n,r in sorted(f.items())],"source pins")
    commands=p["commands"]
    products=p["products"]
    need(len(commands)==13 and len(products)==22 and set(commands)=={r["packer"] for r in products.values()}
         and set(f)==set(commands)|{m for r in products.values() for m in r["components"]},"coverage")
    need(lines("packers")==[[n,r["input"],r["command"]] for n,r in sorted(commands.items())],"packer pins")
    need(lines("roles")==[[chr(97+i),n,r["packer"],r["packet"],r["sha256"],*r["components"]]
                           for i,(n,r) in enumerate(sorted(products.items()))],"roles")
    for k in ("sources.list","packers.list","roles.list","frame.hepta"):
        need(pin(k) in (D/"build.sh").read_text(),"build binding "+k)
    changed={n for n in old if n in products and products[n]["sha256"]!=old[n]}
    need(changed=={"hia-agent-mcp-"+role+"-schema" for role in ("input","response","proof")},"schema delta")
    io=doc("stdio")
    need(io["stateful"]==58 and io["stdio"]==26 and io["script"]==pin("originals.py")
         and len(io["calls"])==681 and len({r["role"] for r in io["calls"]})==7,"cases")
    svc=doc("service")
    need(svc["script"]==pin("service.py") and len(svc["cases"])==7 and not svc["remote_worker"]
         and not svc["production"] and sum(r["audit"] for r in svc["cases"])==4
         and all(r["connects"]==0 for r in svc["cases"]),"service")
    prior=doc("install-40e")
    rows=list(runpy.run_path(str(D/"schemas.py"))["cases"]())
    need(len(rows)==362 and len(doc("instances"))==60,"schema inputs")
    for tag,ref in PINS.items():
        a=doc("install-"+tag)
        s=doc("schema-"+tag)
        need(pin("install-"+tag+".json")==ref and a["observer"]==pin("receipt.py"),"receipt pin")
        need(a["package"]==io["package"]==svc["package"] and a["manifest"]==io["manifest"]==svc["controller"]
             and a["exec_records"]==87 and a["refused"]==prior["refused"] and len(a["refused"])==36
             and all(v!=0 for v in a["refused"].values()),"acceptance")
        need(set(a["roles"])==set(old) and len(old)==19 and len(a["tools"])==3,"inventory")
        members=dict(a["roles"],**a["tools"])
        catalog=members.pop("HIA_AGENT_NATIVE_TOOL_CATALOG.json")
        members["hia-controller-install"]=a["installer"]
        need(members=={k:r["sha256"] for k,r in products.items()} and catalog==s["catalog"],"installed products")
        raw=(json.dumps(dict(files=a["roles"],schema="hepta.hia.mcp.controller.v26"),
                        separators=(",",":"),sort_keys=True)+"\n").encode()
        need(hashlib.sha256(raw).hexdigest()==a["manifest"],"manifest reconstruction")
        need(a["sha256"]["original"]==pin("stdio.json") and a["sha256"]["service"]==pin("service.json")
             and a["sha256"]["schema"]==pin("schema-"+tag+".json"),"suite bindings")
        need(s["script"]==pin("schemas.py") and s["instances"]==pin("instances.json")
             and s["current"]==a["manifest"] and s["total"]==sum(s["cases"].values())==len(rows)
             and s["original"]==(pin("original.json") if tag=="40e" else None)
             and s["transcript"]==doc("schema-40e")["transcript"],"schema conformance")
    need(lines("members")==[[k] for k in sorted(old)],"manifest input order")
    for name in ("manifest.hepta","members.list"):
        need(pin(name) in (D/"release.sh").read_text(),"release binding "+name)
    need(pin("release.sh")=="5801c14dacb1e047dd9b0fc5717daa4366b3ba5565bea6be560150c74c8f8595"
         and pin("build.sh")=="e36021ea8975a228520908e04a41d6eda1ef660bd2a856908210f30967be37cf"
         and pin("boundaries.sh")=="0660f51409e9cff8e660ef12c32e1d7dbae64bdc234f9f6783f4c14b76472cba","scripts")
    need(pin("first.log")=="eba1e42180a2a3d46bda28fd1ca6ca279b95ebfdc0393c82338390ad70b7a897"
         and pin("second.log")=="b82a3e2f9dbed8e3b02b7fd4f5c8d372c621fe66d1ee61b11882a719e9135d40","direct installations")
    expected=["PASS 41 source bodies, 13 packers, 22 executables and catalog",
              "PASS 22 repeated frames, 54 refusals","PASS 42 manifest refusals",
              svc["package"]+"  package",svc["controller"]+"  stage/hia-controller.json",
              "HIA_DIRECT_CONTROLLER_INSTALL_PASS","CONTROLLER_SERVICE_PASS "+pin("service.json"),
              "PASS 362 "+s["transcript"]+" "+pin("schema-40f.json"),
              "58 original stateful cases passed","CONTROLLER_ORIGINAL_PASS 681 "+pin("stdio.json")]
    for name in ("first.log","second.log"):
        need([r for r in (D/name).read_text().splitlines() if " UTC " not in r]==expected,name)
    need(pin("combined.sh")=="221a7a215331a6aaca55be98e96dc71b868898417c253b2c86cadf43614874ea"
         and pin("combined.log")=="781b460bd2d9857e233b20b0f8aee4d5e31e4e3d4b895a453d7377ce620ec499"
         and pin("trace-40e.json")=="a256ad2ce1d5ca011a10bae6a6a504416efcdc8d94bca1b7e69c2568bc5a1034"
         and pin("trace-40f.json")=="a1a2e673c8fc61db41c16fe20d0e8c532671b8aef4ce44bbcb0b5e440551ef90","combined build")
    x,y=doc("trace-40e"),doc("trace-40f")
    need(x.pop("private_trace")!=y.pop("private_trace") and x==y,"two distinct traces")
    need(x["observer"]==pin("trace.py") and x["log"]==pin("combined.log") and x["package"]==svc["package"]
         and x["suite"]==pin("stdio.json") and x["service"]==pin("service.json") and x["schema"]==pin("schema-40f.json")
         and x["connections"]==x["executable_descriptors"]==0
         and sum(x["host_attempts"].values())==3199 and sum(x["native_attempts"].values())==1096
         and x["total_attempts"]==4295,"native build coverage")
    print("Two v26 installations, 22 executables, 84 tests, 681 stdio calls, 362 schema cases and 7 service launches each.")


if __name__=="__main__":
    main()
