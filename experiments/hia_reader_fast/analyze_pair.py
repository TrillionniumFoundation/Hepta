"""Audit all source, stage and order observations from a native comparison."""
import argparse
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE/"pair.py"))
A = P["X"]["A"]
need = A["need"]


def analyze(folder, observation):
    doc = json.loads((folder/"pair.json").read_bytes())
    cross = doc["cross"]
    language = cross["language"]
    A["pin"](HERE/"pair.py",doc["code"])
    A["pin"](HERE/"cross.py",cross["code"])
    ref = json.loads((observation/"results.json").read_bytes())
    inventory = A["validate"](ref)
    native = json.loads(A["pin"](HERE.parent/"hia_records_native/native.json", A["NATIVE"]))
    need(doc["schema"]=="hia.workspace.compact-lists-pair.v1" and language in ("cpp","rust") and
         cross["native_reference"]==A["NATIVE"] and cross["routes"][language]==native["routes"][language]
         and cross["routes"]["combined"]==ref["routes"]["combined"], "command bindings")
    need(all(ref["images"][k]==cross["images"][k] for k in ref["routes"]["combined"]), "HIA binary")
    need(len({i["sha256"] for i in cross["images"].values()})==8 and cross["commands_per_route"]==460
         and cross["workspaces_per_route"]==62, "inventory")
    data=A["stream"](folder,None)
    need(A["digest"](data)==doc["sha256"],"pair timings")
    rows=A["read"](data,0,inventory,P["schedule"](language))
    return A["summarize"](rows,language,("combined",))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records",type=Path,default=HERE)
    parser.add_argument("--observation",type=Path,default=HERE)
    args=parser.parse_args()
    print(json.dumps(analyze(args.records,args.observation),sort_keys=True,indent=2))
