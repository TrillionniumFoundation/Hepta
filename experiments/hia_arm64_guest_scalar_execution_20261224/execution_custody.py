"""Exact historical source or separately pinned actual Dot-1568 generation custody."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
import hashlib,json,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_portable_compiler_aarch64_20261224"))
from source_custody import exact_archive_tree,owner_guard,need
HISTORICAL="historical-1562"
CURRENT="dot-1568"
PROFILES={
 HISTORICAL:("3cf54a79c8befd4ca574367153e5d934e3603d94","17c207440a0d6f11e460687667e732d1ff37fc4a","8d87143bcfabdf33809ae7e2c9e0aaba5da7b7f937e221c221bc211dd9dfa0bc",2299,None),
 CURRENT:("d1f299041235f7f8f5f473ae5f3c6d9c3b3daaf7","8eaacd0599f6916cfc8e1e3083bec150e850eb75","140d647ec116817ec6626da6ce931be21ca208bea64169d9e9a2ea74f01ea5d4",2321,5336),
}
sha=lambda b:hashlib.sha256(b).hexdigest()
SUPPORT={
 "android_arm64_scalar_observer.c":"230f72bae0ecec54b6860563a1752a29105cc8e2a5ed4ee723a9486dc14e0b7d",
 "android_arm64_scalar_observer.S":"2a449cd7c0f10fa6ae6f232feee20eb9b2731adcadc33fec16c7f3997643eb2f",
 "android_arm64_scalar_link.ld":"2ffc67e742725b167384334e5670ce534ef948eaff327da57145df9eaf5e0fa8",
 "hia_linux_proc_maps.h":"233825843ad9a2d6975239442671b4c4b30c2931fb2a447da9ca6a0a1bacde4f",
 "hia_linux_proc_maps_controls.c":"9f90d24cfe5876787139ae3f4631d90e0c4904d32338bef2d377d1fa7e3a968a",
 "qualify_hia_android_arm64_scalar.py":"62ec44c051b9dac450ff83771a867e5b7d14761c697bc8b7b2406d99e255a934",
 "qualify_hia_macos_arm64_scalar.py":"c5339cabb61cc1363aeba131506489d3f7599ce5f0c5d8364846044aab8d12e4",
}
EVIDENCE_DIR="experiments/hia_arm64_host_scalar_codegen_20261224/evidence"
FIXTURES="49273ba51e292434c4009368411c840882077693a73c4340e43f7c7afabdac12"
OBJECTS="192b79a40818e276210eccfc1a64d234df0ca3d4135fe33550f6bda1027b0d27"
CURRENT_GENERATION_RECEIPT="36ac8e237ef52e1a308fcf30e7fe9ab0204ca96d4d47f25eb1f7e2223ef5c5a9"
ORIGINAL_ELF="3cf9af8df43f78c304c3eca372f929d57979957e707109b0776064592a9e2a9e"
ORIGINAL_STDOUT="76f05616cce423e4d0652fed7783cf18c4c19c051ff15459c591bad1e3063b67"

def argument(parser,root):
    parser.add_argument("--checkout",type=Path,default=root)
    parser.add_argument("--source-profile",choices=tuple(PROFILES),default=HISTORICAL)
    parser.add_argument("--generated-root",type=Path,help="required exact retained fresh Dot generation build directory for dot-1568")

def verify_checkout(repo,profile):
    head,tree,contract_sha,count,archive=PROFILES[profile]
    if archive is None:
        def git(*args):return subprocess.check_output(["git","-C",str(repo),*args],timeout=20).decode().strip()
        need(git("rev-parse","HEAD","HEAD^{tree}").splitlines()==[head,tree] and not git("status","--porcelain=v1","--untracked-files=all"),"exact historical clean checkout")
    else:
        need(exact_archive_tree(repo)==(tree,archive),"exact current complete archive tree")
    contract=(repo/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()
    need(sha(contract)==contract_sha,"exact source support contract")
    files=json.loads(contract)["source_identity"]["files"]
    need(len(files)==count and all(sha((repo/k).read_bytes())==v for k,v in files.items()),"all source support members exact")
    need(all(sha((repo/"tools"/k).read_bytes())==v for k,v in SUPPORT.items()),"exact original stock caller and reference")
    return {"source_profile":profile,"source_head":head,"source_tree":tree,"contract_sha256":contract_sha,"source_files":count,"archive_files":archive}

def enter_source(repo,profile):
    sys.dont_write_bytecode=True
    identity=verify_checkout(repo,profile)
    sys.path.insert(0,str(repo));owner_guard()
    return identity

def admitted_objects(repo,profile,generated_root):
    """Return eleven exact pure fixture objects; current uses retained actual fresh raw output."""
    evidence=repo/EVIDENCE_DIR
    rb=(evidence/"original-fixture-reference-identities.json").read_bytes()
    ob=(evidence/"actual-generated-identities.json").read_bytes()
    need(sha(rb)==FIXTURES and sha(ob)==OBJECTS,"exact original fixture and object manifests")
    refs={r["name"]:r for r in json.loads(rb)}
    objects={r["path"]:r for r in json.loads(ob)}
    need(len(refs)==11 and len(objects)==22,"exact finite original fixture inventory")
    selected={};bindings={}
    if profile==CURRENT:
        need(generated_root is not None,"fresh current generated raw custody required")
        raw_receipt=(evidence/"dot1565-actual-chain.json").read_bytes()
        need(sha(raw_receipt)==CURRENT_GENERATION_RECEIPT,"exact actual public Dot generation receipt")
        receipt=json.loads(raw_receipt);g=generated_root.resolve()
        need(json.loads((g/"build.json").read_bytes())==receipt["source_build"],"exact actual current generation build identity")
        need(json.loads((g/"all-original-fixtures/summary.json").read_bytes())==receipt["actual_main_summary"],"exact actual current generation chain summary")
        rows={r["path"]:r for r in receipt["actual_51_new_raw_call_reports"]["all-original-fixtures"]}
        need(len(rows)==44,"exact actual original forty-four generated-chain calls")
    else:
        need(generated_root is None,"historical profile uses only committed original public blobs")
    for name,r in refs.items():
        need(name.startswith("hia_portable_") and name.isascii() and name.replace("_","").isalnum(),"finite exact scalar symbol")
        key="actual-generated/"+name+"-android.o";published=(evidence/key).read_bytes();want=objects[key]
        need(want=={"bytes":len(published),"sha256":sha(published),"path":key},"exact public original object bytes")
        need(r["files"]["reference.android.o"]=={"bytes":len(published),"sha256":sha(published)},"exact independent original object reference")
        if profile==CURRENT:
            path="all-original-fixtures/"+name+"/android";d=g/path
            rec=json.loads((d/"report.json").read_bytes());expected=rows[path+"/report.json"]
            need(dict(rec,path=path+"/report.json")==expected,"exact retained current raw container call receipt")
            inp=(d/"input.bin").read_bytes();out=(d/"output.bin").read_bytes();ws=(d/"workspace.bin").read_bytes();so=(d/"guest.stdout").read_bytes();se=(d/"guest.stderr").read_bytes()
            need((sha(inp),sha(out),sha(ws),sha(so),sha(se))==(rec["source_sha256"],rec["actual_output_sha256"],rec["actual_workspace_sha256"],rec["actual_stdout_sha256"],rec["actual_stderr_sha256"]),"exact current raw container inputs/outputs/workspace/terminal")
            need(rec["actual_exit"]==0 and rec["actual_result"]["core_u32"]==0 and rec["f0_handshake"] and rec["actual_guest_ready"] and not se and not rec["timed_out"] and all(v["exact"] for v in rec["actual_host_caps"].values()),"actual current container gate passed")
            size,=struct.unpack_from("<Q",out)
            need(size==len(published) and out[8:8+size]==published and out[8+size:]==b"\xa5"*(len(out)-8-size) and ws==struct.pack("<Q",8+size),"exact current container output and original tail/cursor")
            fresh=(d.parent/"android-actual.o").read_bytes()
            need(fresh==published,"exact fresh actual guest output equals published original, no re-emission")
            selected[name]=fresh
            bindings[name]={"source":"current_1568_actual_retained_guest_container_raw","actual_output_sha256":sha(out),"actual_workspace_sha256":sha(ws),"actual_object_sha256":sha(fresh)}
        else:
            selected[name]=published
            bindings[name]={"source":"historical_1562_committed_public_guest_object","actual_object_sha256":sha(published)}
    return refs,selected,bindings
