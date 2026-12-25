"""Reconcile module reports with actual local files. Omit private pathnames."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


PIN = "8fe14b8a3b27d7c304fea0ba8533b61c44a50f12"
NAMES = ("agent_response_schema","agent_schema","agent_verify_response_schema",
         "mcp_input_diagnostic","mcp_sdk_request","mcp_service_setup")
BUDGET = {"CPU_seconds":10,"cleanup_seconds":3,"wall_seconds":20}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(b):
    return sha256(b).hexdigest()


def run(root, base, cold, out):
    def clean():
        require(subprocess.check_output(["git","-C",root,"rev-parse","HEAD"]).decode().strip()==PIN and
                not subprocess.check_output(["git","-C",root,"status","--porcelain"]), "checkout")
    clean()
    records = {}
    def capture(path, expected=None):
        data = path.read_bytes()
        sha = digest(data)
        require((expected is None or sha==expected) and records.setdefault(path,sha)==sha,path.name)
        return data

    def report(path):
        return json.loads(capture(path))
    primary = report(cold)
    nested = report(Path(primary['nested_report']))
    b3 = Path(primary['nested_report']).parent/'qualification.evidence/B3.image.bin'
    sys.path.insert(0,str(root))
    from tools.build_hia_json_preflight import admit_cold_build
    inventory = admit_cold_build(capture(b3),capture(cold))
    require(len(nested['checks'])==5173 and all(v is True for v in nested['checks'].values()),"cold")
    chains = []
    for folder,n in (("module1",124),("bool1",160)):
        file = base/folder/"chain.json"
        q = report(file)
        require(q["completed_native_calls"]==q["completed_admitted_native_calls"]==n
                and q["all_successor_products_equal"] is True and
                q["host_partition_Core_and_process_bridge_retained"] is True,folder)
        chains.append({"status":q["status"],"sha256":records[file],"calls":n})
    fixed_path = base/"w64fixed/report.json"
    fixed = report(fixed_path)
    require(fixed["status"]=="CURRENT_G3_WORD64_COMPLETE_SELFHOST_FIXED_POINT_PASS"
            and fixed["complete_function_bodies_preserved"] is True and
            fixed["original_native_calls_admitted"]==20, "word64")
    rows = []
    for name in NAMES:
        folder = base/("g3-"+name)
        path = folder/"report.json"
        q = report(path)
        relative = "examples/hia_bootstrap/"+name+".hepta"
        source = capture(root/relative,q["source_sha256"])
        require(source == subprocess.check_output(["git","-C",root,"show",PIN+":"+relative]),
                "source in pinned tree")
        if relative in inventory:
            require(inventory[relative]==q["source_sha256"], "cold member")
        require(q["baseline_chain_report_sha256"]==chains[0]["sha256"]
                and q["generations_report_sha256"]==chains[1]["sha256"],"lineage")
        part = q["partition"]
        require(q["all_160_predecessor_calls_admitted"] is True and q["budgets_per_owned_process"]==BUDGET
                and q["completed_native_calls"]==10 and q["target_image_executed"] is False
                and q["whole_Core_admission_retained_in_original_owner"] is True
                and part["parts"]==4 and part["original_function_bodies_changed"] is False
                and part["unreachable_functions_removed"] is False
                and len(part["body_sha256"])==part["counts"]["functions"], "source "+name)
        obj = []
        for i in range(4):
            raw = capture(folder/("module-%03d.o"%i))
            require(raw.startswith(b"\x7fELF"),"ELF object")
            obj.append(digest(raw))
        image = capture(folder/"compiled.elf",q["linked_image_sha256"])
        data = capture(folder/"compiled.linked",q["linked_payload_sha256"])
        require(data[:-256]==image and image.startswith(b"\x7fELF"),"linker payload")
        row = dict(path=relative,source=q["source_sha256"],report=records[path],
                   objects=obj,elf=digest(image),payload=digest(data),bytes=len(image),
                   counts=part["counts"],workspace=q["workspace_sha256"],
                   status=q["status"],compiler_calls=q["completed_native_calls"],
                   cold_member=relative in inventory,unchanged_bodies=True,callable_offset=q["entry"]["callable_offset"])
        if name.startswith("agent"):
            loc = base/("schema-"+name)
            bridge = report(loc/"bridge.json")
            actual = capture(loc/"consumer.classic.bin")
            require(bridge["completed_native_calls"]==25 and bridge["budgets_per_owned_process"]==BUDGET
                    and bridge["actual_HIA_packer_emitted_prefix_and_copy"] is True
                    and bridge["all_target_image_bytes_preserved"] is True
                    and actual[bridge["prefix_bytes"]:]==image,"schema bridge")
            row.update(classic=digest(actual),packer_calls=25)
        rows.append(row)
        print(name,len(image),row['counts'],flush=True)
    clean()
    for path,sha in records.items():
        require(digest(path.read_bytes())==sha,path.name)
    survey = dict(commit=PIN,cold=records[cold],compiler=records[b3],
                  cold_check_count=len(nested["checks"]),cold_ns=primary["wall_elapsed_ns"],
                  manifest_members=len(inventory),caller_budget=BUDGET,chains=chains,word64=fixed["status"],
                  word64_report=records[fixed_path],python_partition_and_process_bridge=True,
                  target_execution_observed_here=False,rows=rows,driver=digest(Path(__file__).read_bytes()))
    with out.open("x") as f:
        json.dump(survey,f,sort_keys=True,indent=2)
        f.write("\n")
    print(digest(out.read_bytes()))


if __name__=="__main__":
    run(*(Path(a).resolve() for a in sys.argv[1:]))
