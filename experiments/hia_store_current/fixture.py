"""Private integration test fixture for the current Agent against an installed HIA WAL."""
from collections import Counter
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from threading import RLock
import types
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
OLD="27549d17f7603646caacb91298291e1c3ff8c7e7"
BASE="c3c44092470b22cca50bf97e709bd76947d97232"
PACKAGE="9029492b82f6edc177804ca1dcbb729f9b887dec8caa7505be0a8900efb139a8"
CODEC="3c052b120961811479859ff54ef1424291266ed038cce217f343a3170af026e5"
IMAGE="0ce9b620ae71bc0771323b6f17de7fa59e65885538a6b6d65980f307506375e7"
ADAPTER="15433269c6776179fcbd9a5adf74e09d586ab72c38b952f97d41cd8d17342a71"

MEMBERS={
    "hia-agent-artifact-capture": "bc9587f45ded0f2b0a61acd594b30934409feac669413145d5b0f7b386bac3f0",
    "hia-agent-batch-commit": "8fe2d7cf27c24d8b304e29ea5a3b761812b895afd0628c9a743eb29fdb5f7985",
    "hia-agent-store": "133d2faea38dca23389eaaa3e1616c8b3231cc93f3269738a9b35bd566e2041e",
    "hia-agent-store-init": "091475d6bb521c69541a10438f45fe17a28c58a36c6f3046c439516e6d0bd6e2",
    "hia-artifact": "0f67fba2c451059ede716a5e0a9293498e81aabc0a8813abf7060d7328dbe656",
    "hia-sqlite-agent-cost-sequence": "38e25a6d686369a2330914699bd232fa6042712d6257ff956e77ba8126037927",
    "module-0.bin": "dfc3c6707417f5c2f072b5928f3ad2807e7a9f9b52b46b9c9ba17779abdafd9d",
    "module-1.bin": "1f9e39e9bed039f96aed1dc2aa11888a8a8571dfc3c3532fbb7eeed64071b338",
    "module-2.bin": "42c32ac46151bdc95ccc68b38e19b50cfeaa69416f376eed7935ffaef8781cf6",
    "module-3.bin": "df0d20a814381c3a5a7b733e2c99bb66b6f7ad13c63a73ca6b44213644d18a39"
}


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def pin(path):
    need(path.is_file() and not path.is_symlink(),path.name)
    return sha256(path.read_bytes()).hexdigest()


def prepare(current,old,build,codec,work,*,standalone=True):
    import subprocess
    for path,commit in ((current,BASE),(old,OLD)):
        def git(*args):
            return subprocess.check_output(["git",*args],cwd=path,timeout=20).strip()
        need(git("rev-parse","HEAD")==commit.encode() and not git("status","--porcelain"),"checkout")
    need(pin(old/"hepta/hia_agent_store_native.py")==ADAPTER,"adapter")
    need(pin(build/"package")==PACKAGE,"package")
    need(pin(codec/"manifest.json")==CODEC and pin(codec/"agent-store-transport.image.bin")==IMAGE,"transport")
    need(not any(k.startswith("HEPTA_HIA_") for k in os.environ),"use a fresh process")
    release=build/"store"/PACKAGE
    pins={name:pin(release/name) for name in sorted(p.name for p in release.iterdir())}
    need(pins==MEMBERS,"release")
    selection=(release,*[pins[name] for name in ("hia-agent-store","hia-artifact","hia-agent-artifact-capture")])
    sys.path.insert(0,str(current))
    from hepta import hia_agent_service as current_service
    from hepta.hia_agent_store import AgentStore
    from hepta.hia_execution_budget import admitted_execution_budget,execution_budget_store
    pkg=types.ModuleType("original")
    pkg.__path__=[str(old/"hepta")]
    sys.modules["original"]=pkg
    from original.hia_agent_store_native import NativeStoreConnection,initialize_store,capture_release_image,release_identity
    from original.hia_agent_store_native import _TABLE_IDS,_Cursor
    from original.hia_agent_store_transport_native import NativeAgentStoreTransport,SELECTOR
    if standalone:
        os.environ[SELECTOR]=str(codec/"manifest.json")

    def check_codec(connection):
        if standalone:
            need(isinstance(connection.codec,NativeAgentStoreTransport),"native codec selection")
        else:
            need(connection.codec is None,"v4 worker does not authorize a custom codec selector")

    identity=release_identity(release)
    counters=Counter()
    class Connection(NativeStoreConnection):
        reading=False

        def _execute(self,sql,values):
            # The current slot observer needs one stable view. Use a serialized
            # native transaction, reject writes and roll it back on either exit.
            if sql=="SELECT 1 FROM sqlite_master WHERE type='table' AND name=?":
                # Expose the fixed schema of this ten-table private namespace.
                # DDL and managed owner operations remain unsupported.
                self.check_custody()
                need(len(values)==1 and type(values[0]) is str and len(_TABLE_IDS)==10,"schema lookup")
                counters["schema"]+=1
                return _Cursor([(1,)] if values[0] in _TABLE_IDS else [])
            if sql=="BEGIN":
                need(not values and not self.in_transaction,"nested observation")
                result=super()._execute("BEGIN IMMEDIATE",())
                self.reading=True
                counters["observations"]+=1
                return result
            if self.reading and sql in ("COMMIT","ROLLBACK"):
                need(not values,"observation bindings")
                try:
                    return super()._execute("ROLLBACK",())
                finally:
                    self.reading=False
            return super()._execute(sql,values)

        def _send(self,kind,*args,**kwargs):
            counters["sent"]+=1
            return super()._send(kind,*args,**kwargs)

        def _perform(self,specification,*args,**kwargs):
            check_codec(self)
            need(not self.reading or specification[0]!=1,"write during observation")
            counters["statements"]+=1
            return super()._perform(specification,*args,**kwargs)

    class TrialStore(AgentStore):
        def __init__(self,root):
            need(admitted_execution_budget() is None,"SQLite budget requires a separate connection")
            self.root=Path(root).absolute()
            need(self.root.is_relative_to(work) and self.root.resolve()==self.root and self.root!=work,"state root")
            self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
            parent=os.open(self.root,os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_RDONLY)
            try:
                fcntl.flock(parent,fcntl.LOCK_EX)
                info=os.fstat(parent)
                need(info.st_uid==os.geteuid() and info.st_mode & 0o077==0,"permissions")
                need(release_identity(release)==identity and all(pin(release/name)==v for name,v in pins.items()),"release drift")
                need(set(os.listdir(parent))<={"store","artifacts"},"incompatible state")
                if not os.path.lexists(self.root/"store"):
                    initializer=capture_release_image(release,"hia-agent-store-init",1<<20,pins["hia-agent-store-init"])
                    initialize_store(self.root,parent,initializer.raw)
                    counters["initialized"]+=1
                self.artifacts=self.root/"artifacts"
                self.artifacts.mkdir(mode=0o700,exist_ok=True)
                info=self.artifacts.lstat()
                need(stat.S_ISDIR(info.st_mode) and info.st_uid==os.geteuid() and not info.st_mode & 0o077,"artifacts")
                self.lock=RLock()
                self.db=Connection(self.root,*selection,lock=self.lock)
            finally:
                os.close(parent)
            try:
                check_codec(self.db)
                self.db.begin_immediate()
                self.db.rollback()
                self.execution_budgets=execution_budget_store(self,None)
                counters["opens"]+=1
                counters["native_transport"]+=int(standalone)
            except BaseException:
                self.db.close()
                raise

    return current_service,TrialStore,counters


def guarded(event,args):
    if event=="sqlite3.connect":
        raise AssertionError("SQLite connection in HIA Store trial")


def main(current,old,build,codec,work):
    work.mkdir(mode=0o700)
    tempfile.tempdir=str(work)
    sys.addaudithook(guarded)
    service,store,counters=prepare(current,old,build,codec,work)
    from tests.test_hia_agent_native_tools import NativeLifecycleTests,ArtifactContractTests
    with patch.object(service,"AgentStore",store):
        for suite,name in ((NativeLifecycleTests,"test_all_tools_and_full_u8_native_workload"),
                           (ArtifactContractTests,"test_file_capture_enforces_roots_regular_identity_and_expected_hash"),
                           (NativeLifecycleTests,"test_published_version_lease_survives_rollback_and_release_is_checked")):
            print(name,flush=True)
            suite(name).debug()
            print(json.dumps(counters,sort_keys=True),flush=True)


if __name__=="__main__":
    main(*(Path(v).resolve() for v in sys.argv[1:]))
