"""Exact historical HCFG6401 source and explicit current stock-CFG archive."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
import hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_aarch64_stock_pure_cfg_20261224"))
from cfg_custody import exact_archive_tree,owner_guard,need,helper_identity,OBSERVER_PROFILES
HISTORICAL="historical-1570"
CURRENT="dot-1596"
PROFILES={
 HISTORICAL:("bae00083c675d6a61e38ff0d7ceb23251eef0b52","ef291eb86fe83361536dc4c6c1e675734b5866a8","40bbf9c44594185b692589fa2ebd4a7c38b3cc7f28f4aee642d5c4be76f52c2e",2308,None),
 CURRENT:("ed665d39ef94f9fc1a2dde1f4adb2e6eebee7b30","8fbfb0380f417c528b85b6f07930ec5f512fba0e","bfb578bf195eb6f3271f7aea2a0b014f810c7e245e92dc5c6596e205105e3a7d",2335,5356),
}
sha=lambda b:hashlib.sha256(b).hexdigest()
SOURCE="c33c88273eb2dde5ea2dccf3c5e64559e912276bbd256aba49150d16d2b09fe7"
AUTHOR="b7e87bc0d52e432cc6c988a9268dd71dc9c819bbb5dbb668224f3762049bf4f8"
ORIGINAL_OBJECTS={"edge_swap":"e5b0b23199fd356a6daa7adc1563e2fa42372c6b28d075200434c69f69f5721c","hia_cfg_diamond":"540b08192adf82c402fe9d70abfcd2e0c21b2faf2fd2135537952bada02bb449"}
ORIGINAL_ELF="ad72b10fd0246c6c5a234e9e7e8497cebe557ee770bb3b13e8c9db9cfe4b2646"
def argument(parser,root):
    parser.add_argument("--checkout",type=Path,default=root)
    parser.add_argument("--source-profile",choices=tuple(PROFILES),default=HISTORICAL)
    parser.add_argument("--helper-profile",choices=tuple(OBSERVER_PROFILES),default="historical")
def verify_checkout(repo,profile):
    head,tree,contract_sha,count,archive=PROFILES[profile]
    if archive is None:
        def git(*args):return subprocess.check_output(["git","-C",str(repo),*args],timeout=20).decode().strip()
        need(git("rev-parse","HEAD","HEAD^{tree}").splitlines()==[head,tree] and not git("status","--porcelain=v1","--untracked-files=all"),"exact historical clean checkout")
    else:need(exact_archive_tree(repo)==(tree,archive),"exact complete current CFG archive tree")
    contract=(repo/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes();need(sha(contract)==contract_sha,"exact original/current CFG support contract")
    files=json.loads(contract)["source_identity"]["files"];need(len(files)==count and all(sha((repo/k).read_bytes())==v for k,v in files.items()),"all CFG source support members exact")
    need(sha((HERE/"arm64_pure_cfg.hepta").read_bytes())==SOURCE and sha((HERE/"author.py").read_bytes())==AUTHOR,"immutable authored HCFG6401 source and generator")
    return {"source_profile":profile,"source_head":head,"source_tree":tree,"contract_sha256":contract_sha,"source_files":count,"archive_files":archive}
def enter_source(repo,profile):
    sys.dont_write_bytecode=True
    identity=verify_checkout(repo,profile);sys.path.insert(0,str(repo));owner_guard()
    return identity
