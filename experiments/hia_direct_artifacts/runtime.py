"""Replay upstream direct and typed Store cases in the pinned compatibility host."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

OLD="27549d17f7603646caacb91298291e1c3ff8c7e7"
TREE="36b436848ba5ccdaf2b76b0e8964144a91728e54"
SUITE="2735e0e47d8da777655db5b152bead3e2e4271b181abf1fb7cfc581aa693282c"
PACKAGE="9029492b82f6edc177804ca1dcbb729f9b887dec8caa7505be0a8900efb139a8"
SERVICE="3d9f7b971fed7fd344d0a0c4c7d558f7091a1acf04278b254ead83c2546fc43d"
MANIFEST="4a2b53cad3ad43ddc5c28b34bb7e93099b291dc52da2ca84ba7140ff411ecd28"
IMAGE="79cae843c3fa7080805b283be88eacaa9ef3cd735614aaa5cbfc6b31a9ec3997"
CASES="""test_direct_migration_batch
test_direct_native_cli
test_initializer_refuses_existing_names_without_creating_a_stage
test_typed_records_never_dispatch_sql_operations
test_public_tools_with_no_sqlite_connection
test_public_worker_reopens_native_state_with_exact_replay
test_fresh_initialization_is_serialized_and_never_replaces_prior_data
test_connection_cannot_move_to_replacement_namespace
test_public_worker_accepts_store_via_existing_helper_profile""".splitlines()


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def inspect(old,base,build):
    def git(*args):
        return subprocess.check_output(["git",*args],cwd=old,timeout=20).decode().strip()
    need(git("rev-parse","HEAD")==OLD and git("rev-parse","HEAD^{tree}")==TREE
         and not git("status","--porcelain"),"compatibility checkout")
    need(pin(old/"tests/test_hia_agent_store_runtime.py")==SUITE,"upstream tests")
    need(pin(build/"package")==PACKAGE and pin(build/"request/manifest.json")==MANIFEST and
         pin(build/"request/worker-request.image.bin")==IMAGE,"release or helper")
    r=build/"store"/PACKAGE
    pack=base/"base/control/native/store/hia-directory-package-build"
    select=base/"base/service/releases"/SERVICE/"hia-select"
    wire=(build/"package").read_bytes()
    result=subprocess.run([select,"verify",build/"store","1",PACKAGE],input=wire,
                          capture_output=True,check=True,timeout=20,env={"PATH":""})
    need(result.stdout==(build/"verified.json").read_bytes() and not result.stderr,"selection")
    packed=subprocess.run([pack,r],input=b"",capture_output=True,check=True,timeout=20,env={"PATH":""})
    need(packed.stdout==wire and packed.stderr==(PACKAGE+"\n").encode(),"repackage")
    products={p.name:pin(p) for p in r.iterdir() if p.is_file() and not p.is_symlink()}
    need(len(products)==10 and len(wire)==6206186,"product count")
    return products


def run(old,base,build,out):
    before=inspect(old,base,build)
    out.mkdir(mode=0o700)
    r=build/"store"/PACKAGE
    command=[sys.executable,"-B","-E","-s","-m","tests.test_hia_agent_store_runtime",
             "--executable",r/"hia-agent-store","--module-root",r,
             "--initializer",r/"hia-agent-store-init","--test-root",out,
             "--batch",r/"hia-agent-batch-commit","--cost-sequence",r/"hia-sqlite-agent-cost-sequence",
             "--worker-request-manifest",build/"request/manifest.json"]
    q=subprocess.run(command,cwd=old,capture_output=True,input=b"",timeout=245)
    (out/"suite.log").write_bytes(q.stderr)
    (out/"stdout").write_bytes(q.stdout)
    (out/"status").write_text(str(q.returncode)+"\n")
    lines=q.stderr.decode().splitlines()
    need(q.returncode==0 and q.stdout==b"" and len(lines)==14 and lines[-1]=="OK","suite")
    for i,name in enumerate(CASES):
        owner="NativeStoreArgv" if i<3 else "InstalledAgentStore"
        need(lines[i]==f"{name} (__main__.{owner}.{name}) ... ok",name)
    need(lines[9]==lines[12]=="" and lines[10]=="-"*70 and
         re.fullmatch(r"Ran 9 tests in [0-9]+\.[0-9]+s",lines[11]),"suite footer")
    need(inspect(old,base,build)==before,"product drift")
    return dict(source=OLD,tree=TREE,package=PACKAGE,manifest=MANIFEST,image=IMAGE,
                tests=SUITE,observer=pin(Path(__file__)),returncode=q.returncode,stdout_bytes=len(q.stdout),
                cases=CASES,log=pin(out/"suite.log"),products=before,active_service_changed=False)


if __name__=="__main__":
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
