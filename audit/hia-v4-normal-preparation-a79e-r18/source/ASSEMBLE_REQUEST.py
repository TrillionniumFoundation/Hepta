#!/usr/bin/env python3
"""Assemble one explicit H request; never submit it or change a reference."""
import argparse
import copy
import json
from pathlib import Path
import re
import sys

SCHEMA="hepta.audit.v4-normal-input-preparation.v1"
ROLES=("Core","Runtime","Carrier")
NAMES={"Core":"ordinary-core","Runtime":"ordinary-runtime","Carrier":"transport-core"}


def need(value,message):
    if not value:raise ValueError(message)


def canonical(value):
    need(type(value) is str and value.startswith("/") and "\0" not in value
         and all(x not in ("",".","..") for x in value.split("/")[1:]),"ordinary absolute path")
    return value


def selected(value):
    need(type(value) is dict and set(value)=={"commit","tree","parents","raw","rows","files","bytes"},
         "actual published identity is incomplete")
    need(all(re.fullmatch("[0-9a-f]{40}",value[k] or "") for k in ("commit","tree"))
         and type(value["parents"]) is list and value["parents"]
         and all(re.fullmatch("[0-9a-f]{40}",x) for x in value["parents"]),"actual complete ordered identity")
    for ref in (value["raw"],value["rows"]):
        need(type(ref) is dict and type(ref.get("bytes")) is int and ref["bytes"]>0
             and re.fullmatch("[0-9a-f]{64}",ref.get("sha256") or ""),"complete actual original pin")
    canonical(value["rows"]["path"])


def assemble(binding,stage):
    need(binding.get("schema")=="hepta.audit.v4-create-only-binding.v1" and binding.get("ready") is True,
         "ready:false cannot assemble an executable request")
    need(set(binding["final"])==set(ROLES),"all actual final identities")
    for value in binding["final"].values():selected(value)
    need(stage in ("export","inbox","import","tools","physical-Core","physical-Runtime","physical-Carrier"),
         "metadata-only stage required")
    if stage=="export":
        need(type(binding.get("donors")) is dict and set(binding["donors"])==set(ROLES),
             "three actual final normal donors required")
        for role in ROLES:
            donor=binding["donors"][role]
            need(type(donor) is dict and set(donor)=={"path","identity"},
                 "complete final normal donor required: "+role)
            canonical(donor["path"])
            selected(donor["identity"])
            def logical(value):
                return {**value,"rows":{key:value["rows"][key] for key in ("bytes","sha256")}}
            need(logical(donor["identity"])==logical(binding["final"][role]),
                 "actual final normal donor identity differs: "+role)
    key=binding["keys"][stage]
    need(type(key) is str and re.fullmatch("[A-Za-z0-9_.-]{8,160}",key),"explicit stable original request key required")
    remote="ai" if stage=="export" else "pocket"
    execution=binding["execution"][remote]
    script=binding["code"][remote+"_prepare"]
    target=copy.deepcopy(binding["final"])
    if remote=="pocket":
        for role in ROLES:
            target[role]["rows"]["path"]=binding["roots"]["pocket_inbox"]+"/incoming/"+role+".rows.json"
    root=binding["roots"][{"export":"ai_export","inbox":"pocket_inbox","import":"pocket_import","tools":"pocket_tools"}.get(stage,"pocket_import")]
    argv=["-I","-B",script["path"]]
    input_value={"schema":SCHEMA,"ready":True,"phase":stage,"root":root,
        "execution":execution,"implementation":script,"final":target,
        "donors":binding["donors"] if stage=="export" else None,
        "export":binding["actual_export"] if stage=="import" else None,
        "minimum_available_bytes":binding["minimum_available_bytes"]}
    if stage=="import":need(input_value["export"] is not None,"actual export/process/transfer originals required")
    if stage.startswith("physical-"):
        role=stage.removeprefix("physical-")
        workspace=binding["roots"]["pocket_import"]
        bundle=workspace+"/transport-core/ci/hia_current_installation_public"
        value=target[role]
        argv=["-I","-B",bundle+"/TRANSPORT_GIT.py","--schema","hepta.audit.bounded-checkout-git-transport.v2",
            "--root",workspace+"/"+NAMES[role],"--workspace",workspace,
            "--output",workspace+"/git-physical-"+role,"--scratch",workspace+"/git-physical-"+role+"-scratch",
            "--tmpdir",workspace+"/tmp","--expected-head",value["commit"],"--expected-tree",value["tree"],
            "--expected-parents-json",json.dumps(value["parents"],separators=(",",":"))]
        input_value=None
    elif stage=="tools":
        need(binding["actual_import_report"] is not None and binding["actual_git_reports"] is not None,
             "all real normal/Git metadata must finish first")
        script=binding["code"]["pocket_tools"]
        argv=["-I","-B",script["path"]]
        input_value={"schema":"hepta.audit.v4-original-tool-readmission.v1","ready":True,"root":root,
            "execution":execution,"implementation":script,"prepare_source":binding["code"]["pocket_prepare"],
            "final":target,"repositories":{role:binding["roots"]["pocket_import"]+"/"+NAMES[role] for role in ROLES},
            "import_report":binding["actual_import_report"],"git_reports":binding["actual_git_reports"],
            "python_report":binding["metadata_reports"]["python"],"rust_report":binding["metadata_reports"]["rust"],
            "cargo_seed":binding["metadata_reports"]["cargo_seed"],"rust_toolchain":binding["rust_toolchain"],
            "operator_root":binding["roots"]["operator"],"minimum_available_bytes":binding["minimum_available_bytes"]}
    environment={"HOME":execution["home"],"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8",
                 "TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1","PYTHONNOUSERSITE":"1",
                 "TMPDIR":execution["home"]+"/HeptaRuntimeTasks"}
    if stage=="export":
        # Same explicit AI metadata loader input as its observed original prep.
        # It is never forwarded to pocket4's strict original V4 process.
        environment["LD_LIBRARY_PATH"]=execution["python_prefix"]+"/lib"
    request={"host":execution["host"],"executable":execution["python"],"args":argv,
             "cwd":execution["home"],"env":environment,"timeout_seconds":240,"idempotency_key":key}
    if input_value is not None:request["stdin"]=json.dumps(input_value,sort_keys=True,separators=(",",":"))+"\n"
    return request


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--binding",type=Path,required=True)
    parser.add_argument("--stage",required=True)
    args=parser.parse_args()
    request=assemble(json.loads(args.binding.read_text()),args.stage)
    print(json.dumps(request,sort_keys=True,indent=2))


if __name__=="__main__":main()
