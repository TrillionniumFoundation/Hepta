"""Explicit exact original stock CFG source or separate current source archive."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
import hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_portable_compiler_aarch64_20261224"))
from source_custody import exact_archive_tree,owner_guard,need
from run_capped import read_ready
HISTORICAL="historical-1566"
CURRENT="dot-1575"
PROFILES={
 HISTORICAL:("bca8590b310e795c38eca7c2dd2e3c5877118846","34da867f25882b8562377ec213132a8eafcccb3e","028164a8702ec2e875dcc1c6fab773c42e060143af94cf49cc9d853729754072",2303,None),
 CURRENT:("7afe529cd62b74cd432a7d368c2963f5d266a511","a973a9d8227bc22f205f86b9be1be9d4d18dbfb0","9c9a49dfca727d2af1caf8516554c671152c48e9f94d958244f314e0921db0c6",2328,5346),
}
sha=lambda b:hashlib.sha256(b).hexdigest()
PACKET_DSO="1ceb46f5c28a2f5873117684289e58e93381883de15b1efabd30a5b32abdef21"
CONTAINER_DSO="7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374"
OBSERVER_PROFILES={"historical":"36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f","dot-gcc14-named-objects":"0ff5e251f21334b80f6371bc9a731bbfdf55e686b1c7b6360e4e75f86566840e"}
ORIGINAL_CORE="6d12cde262303eef512f11d01daf979d1fba7794ee16871e8401d238aca5cec0"
ORIGINAL_OBJECT="5f53f6c6191351fdd6025db0c663510eb66e701812b6937df2e51205d573f6b5"
ORIGINAL_ELF="88147f0fa07d857d6dd135389e81ae5371151752c34500f1b42c7019c557a3b0"
def argument(parser,root):
    parser.add_argument("--checkout",type=Path,default=root)
    parser.add_argument("--source-profile",choices=tuple(PROFILES),default=HISTORICAL)
    parser.add_argument("--helper-profile",choices=tuple(OBSERVER_PROFILES),default="historical")

def verify_checkout(repo,profile):
    head,tree,contract_sha,count,archive=PROFILES[profile]
    if archive is None:
        def git(*args):return subprocess.check_output(["git","-C",str(repo),*args],timeout=20).decode().strip()
        need(git("rev-parse","HEAD","HEAD^{tree}").splitlines()==[head,tree] and not git("status","--porcelain=v1","--untracked-files=all"),"exact historical clean checkout")
    else:
        need(exact_archive_tree(repo)==(tree,archive),"exact complete Dot stock CFG archive tree")
    contract=(repo/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()
    need(sha(contract)==contract_sha,"exact full stock CFG source support")
    files=json.loads(contract)["source_identity"]["files"]
    need(len(files)==count and all(sha((repo/k).read_bytes())==v for k,v in files.items()),"all stock CFG support members exact")
    return {"source_profile":profile,"source_head":head,"source_tree":tree,"contract_sha256":contract_sha,"source_files":count,"archive_files":archive}

def enter_source(repo,profile):
    sys.dont_write_bytecode=True
    identity=verify_checkout(repo,profile)
    sys.path.insert(0,str(repo));owner_guard()
    return identity

def helper_identity(repo,helpers,profile):
    """Original object identities with a separately named prior actual observer build."""
    values={"observer":OBSERVER_PROFILES[profile],"packet":PACKET_DSO,"container":CONTAINER_DSO}
    need(sha((helpers/"observer").read_bytes())==values["observer"],"exact selected observer identity")
    need(sha((helpers/"arm64_scalar_packet.so").read_bytes())==PACKET_DSO,"exact original packet DSO")
    if profile!="historical":
        raw=(repo/"experiments/hia_arm64_host_scalar_codegen_20261224/evidence/dot1565-actual-chain.json").read_bytes()
        need(sha(raw)=="36ac8e237ef52e1a308fcf30e7fe9ab0204ca96d4d47f25eb1f7e2223ef5c5a9","exact prior current actual helper evidence")
        r=json.loads(raw);need(json.loads((helpers/"build.json").read_bytes())==r["source_build"],"exact prior actual helper build identity")
        need(sha((helpers/"arm64_object_container.so").read_bytes())==CONTAINER_DSO,"exact original container DSO")
    return {"helper_profile":profile,**values}
