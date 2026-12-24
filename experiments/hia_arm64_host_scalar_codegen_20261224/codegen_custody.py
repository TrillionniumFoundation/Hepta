"""Exact historical codegen source and separate complete Dot-1565 archive."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
import hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_portable_compiler_aarch64_20261224"))
from source_custody import exact_archive_tree,owner_guard,need
HISTORICAL="historical-1549"
CURRENT="dot-1565"
PROFILES={
 HISTORICAL:("50fa70272c8f5528172b644b21d3d5630890e451","7525e5bbc2edd81efe5c127950244954aa06df04","f2c57e3149d2b5f034aa798ef83269e48df419b3bb646ab551e773bae8c88091",2313,None),
 CURRENT:("f00783298c8670f0db0db1a15880c57b33cc3ba8","a7efa0e08a61ccfb3992469cd00f920c466f5470","9edb27027d2959549683db6edf3f26326fa8f61e45e1c02934b05f8e4599badd",2311,5292),
}
sha=lambda b:hashlib.sha256(b).hexdigest()
def argument(parser):
    parser.add_argument("--source-profile",choices=tuple(PROFILES),default=HISTORICAL)

def verify_checkout(repo,profile):
    head,tree,contract_sha,count,archive=PROFILES[profile]
    if archive is None:
        def git(*args):return subprocess.check_output(["git","-C",str(repo),*args],timeout=20).decode().strip()
        need(git("rev-parse","HEAD","HEAD^{tree}").splitlines()==[head,tree] and not git("status","--porcelain=v1","--untracked-files=all"),"exact historical clean checkout")
    else:
        need(exact_archive_tree(repo)==(tree,archive),"exact complete Dot codegen archive tree")
    contract=(repo/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()
    need(sha(contract)==contract_sha,"exact codegen source support contract")
    files=json.loads(contract)["source_identity"]["files"]
    need(len(files)==count and all(sha((repo/k).read_bytes())==v for k,v in files.items()),"all codegen source support members exact")
    return {"source_profile":profile,"source_head":head,"source_tree":tree,"contract_sha256":contract_sha,"source_files":count,"archive_files":archive}

def enter_source(repo,profile):
    sys.dont_write_bytecode=True
    identity=verify_checkout(repo,profile)
    sys.path.insert(0,str(repo))
    owner_guard()
    return identity
