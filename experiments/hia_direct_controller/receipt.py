"""Check the private outputs and retain only content identities, counts and timings."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
PKG="2fa9a1555c83ef0a483d7776b3cf57a856e9a95a509f472d9717a262c2c94d5e"
MAN="9a9e77ad95c8ef1211b41888d9b16630ea3099d20ea0eba6f426149172c7cf7e"


def need(value, label):
    if not value:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def collect(root, build, install, refusals, originals, schema, service):
    plans=read(HERE/"products.json")["products"]
    inventory=build/"inventory.sha256"
    need(digest(inventory)=="d15acc893cd55bfaabaf271a7bfaf691b93cfc0145d3edee7882f525b1bdf9c8","inventory")
    for row in inventory.read_text().splitlines():
        pin,name=row.split()
        need(digest(build/"store"/name)==pin,"store member")
    final=install/"controller"/PKG
    roles=read(final/"hia-controller.json")["files"]
    need(digest(final/"hia-controller.json")==MAN and len(roles)==19
         and all(digest(final/k)==v for k,v in roles.items()),"installed files")
    a=read(install/"qualification.json")
    r=read(refusals/"report.json")
    need(a["roles"]==roles and a["controller_manifest_sha256"]==MAN and a["controller_package_sha256"]==PKG
         and a["scratch_empty"] and a["independent_inventory_matches"] and not list((install/"scratch").iterdir())
         and a["rc"]==a["stderr_bytes"]==0 and a["stdout_bytes"]==96 and len(a["exec_records"])==87
         and a["status"]==r["status"]=="passed","installation")
    tools={Path(t["path"]).name:t["sha256"] for t in a["tools"]}
    need(len(tools)==3 and all(plans[k]["sha256"]==v for k,v in tools.items()),"install tools")
    need(a["component_sha256"]==r["component_sha256"]==plans["hia-controller-install"]["sha256"],"installer")
    rejected={}
    for row in r["cases"]:
        label=row["case"]
        need(row["rc"]!=0 and row["published_entries"]==row["stderr_bytes"]==row["stdout_bytes"]==0
             and not list((refusals/label/"controller").iterdir()),"refusal "+label)
        rejected[label]=row["rc"]
    need(r["count"]==len(rejected)==len(r["cases"])==36,"refusal coverage")
    files=dict(installation=install/"qualification.json",trace=install/"trace.log",
               refusals=refusals/"report.json",inventory=inventory,original=originals/"original.json",
               stateful=originals/"stateful.log",stdio=originals/"tests.log",schema=schema,service=service)
    for tool in ("install","install_refusals","stateful","stdio"):
        files[tool+"_driver"]=root/"tools"/("qualify_hia_controller_"+tool+".py")
    out=dict(package=PKG,manifest=MAN,installer=a["component_sha256"],roles=roles,
             tools=tools,seconds=a["elapsed"],exec_records=len(a["exec_records"]),refused=rejected,
             sha256={k:digest(v) for k,v in files.items()},observer=digest(Path(__file__)))
    print(json.dumps(out,sort_keys=True,indent=2))


if __name__=="__main__":
    collect(*map(Path,sys.argv[1:]))
