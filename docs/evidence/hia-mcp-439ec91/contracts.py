"""Check registered read-only contract artifacts using the selected clean Hepta frontend."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


HEAD="439ec91e217a13deec50d91043088c2dd1ffaeb1"
TREE="09fcacc9a08b6f51678bfe22a67bcd1b526547ab"
CATALOG="e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9"
MANIFEST="e9525cc95adda2b6a3600f56c1f710dad75708733dfd114104622cf754a68e53"
ARTIFACTS={
    "compiler": {
        "sha256": "d182764194579f7a23cb78f88c245dfe15dd5f3fe993ff237dc5cc95b23ff31f",
        "bytes": 605,
        "pages": 1,
        "schema": "hepta.hia.agent.compiler-profile.v1"
    },
    "target": {
        "sha256": "1b899b87637db6848c49d31e6df0b66cde994ee3d2a5a426141bc2468d080dd7",
        "bytes": 300,
        "pages": 1,
        "schema": "hepta.hia.agent.target-profile.v1"
    },
    "lowering": {
        "sha256": "863aec21c079762f40f6d77bf4bda1b05a7e4b5c0a90893b82044f7cc5a8723a",
        "bytes": 673,
        "pages": 1,
        "schema": "hepta.hia.agent.lowering-profile.v1"
    },
    "plans": {
        "sha256": "23e98ccecd37d9fa2884fb20baca238f91e6699a948c6b3b186dea5e1803aa94",
        "bytes": 7130,
        "pages": 1,
        "schema": "hepta.hia.agent.plan-profile.v1",
        "resources": [
            "plan",
            "plan_schema",
            "machine_plan_guide",
            "macro_policy",
            "macro_policy_guide"
        ]
    },
    "diagnostics": {
        "sha256": "7ea3ceb33212185929eab7f28875231db6a68f630abae9e0365f05fb8c458ccf",
        "bytes": 1383,
        "pages": 1,
        "schema": "hepta.hia.agent.diagnostics.v1",
        "resources": [
            "diagnostics"
        ]
    },
    "examples": {
        "sha256": "0e473d21aecff3eebb9760cd10debff8d3894014db379e2d85281d53a5ea33e9",
        "bytes": 1162,
        "pages": 1,
        "schema": "hepta.hia.agent.examples.v1",
        "resources": [
            "examples",
            "verification_examples",
            "checked_release"
        ]
    }
}


def check(ok,key):
    if not ok:
        raise ValueError(key)


def observe(root,artifacts):
    from jsonschema import Draft202012Validator
    check(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"interpreter")
    check(root.is_absolute() and root.resolve()==root and artifacts.is_absolute(),"paths")

    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",root,*args],text=True).strip()

    def source():
        check(git("rev-parse","HEAD","HEAD^{tree}").split()==[HEAD,TREE] and
              not git("status","--porcelain","--untracked-files=normal"),"checkout")

    source()
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from hepta.hia_program import verify_program
    docs={}
    for key,row in ARTIFACTS.items():
        raw=(artifacts/(key+".json")).read_bytes()
        check(len(raw)==row["bytes"] and sha256(raw).hexdigest()==row["sha256"],key)
        docs[key]=json.loads(raw)
        check(docs[key]["schema"]==row["schema"],key)
    for key in ("compiler","lowering","plans"):
        check(docs[key]["catalog_sha256"]==CATALOG,key)
    compiler=docs["compiler"]
    check(compiler["backend"]=="hia-direct" and
          all(compiler[k] is False for k in ("external_assembler","llvm_codegen","implicit_profitability_optimizer")),
          "compiler")
    check(docs["lowering"]["profitability_passes"]==[],"lowering")
    check(docs["target"]["triple"]=="x86_64-unknown-linux-gnu","target")
    sample=docs["examples"]
    admitted=assemble_program(sample["assembly"])
    native=verify_program(sample["core"])
    check(admitted.as_dict()==native.as_dict()==sample["core"],"assembly identity")
    check(render_assembly(native.as_dict())==sample["assembly"],"canonical spelling")
    broken=deepcopy(sample["core"])
    broken["functions"][0]["blocks"][0]["term"]["values"]=["unbound"]
    check("unbound" not in sample["assembly"],"negative control")
    try:
        verify_program(broken)
    except ValueError:
        pass
    else:
        raise ValueError("accepted undefined value")
    plan=docs["plans"]
    check(not plan["automatic_layout_search"] and not plan["unchecked_bytes"],"plan")
    Draft202012Validator.check_schema(plan["plan_schema"])
    gate=Draft202012Validator(plan["plan_schema"])
    ids=plan["supported_schemas"]
    check([s["properties"]["schema"]["const"] for s in plan["plan_schema"]["oneOf"]]==ids,"versions")
    model=json.dumps(sample["core"],separators=(",",":"),sort_keys=True).encode()
    core_digest=sha256(model).hexdigest()
    row={"schema":ids[0],"core_sha256":core_digest,"block_order":{"identity":["entry"]}}
    check(gate.is_valid(row) and not gate.is_valid(dict(row,block_order={"identity":["entry","entry"]}))
          and not gate.is_valid(dict(row,core_sha256="invalid")),"plan syntax")
    source()
    return dict(schema="hia.mcp.contract-consumer.v1",source_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                hepta=HEAD,tree=TREE,manifest_sha256=MANIFEST,catalog_sha256=CATALOG,artifacts=ARTIFACTS,
                example=sample["core"]["schema"],assembly_round_trip=True,undefined_reference_refused=True,
                compact_sorted_core_sha256=core_digest,diagnostic_codes=len(docs["diagnostics"]["codes"]),
                plan_versions=ids,invalid_plans_rejected=2,remote_program_submitted=False,target_executed=False)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("artifacts",type=Path)
    print(json.dumps(observe(**vars(p.parse_args())),sort_keys=True,indent=2))
