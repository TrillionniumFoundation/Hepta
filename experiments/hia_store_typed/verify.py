"""Reconcile two sealed installations, their build traces and original test owners."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
HOST = "33c3a026adbe7e2c163dce1897e73e898da5aade"
SOURCE = "439ec91e217a13deec50d91043088c2dd1ffaeb1"
SUITE = "b42e9d16c3f9bad68024451948e8b3bc25a6ad4febbdccfcccb9f58f800dc6d1"
FILES = ("build.sh", "typed_frame.hepta", "request.sh", "generate.py", "controls.py")
COMMANDS = {"direct":1, "elf_embed_image":1, "filter":1, "frame":5, "linker":1,
            "publish":1, "seed":4, "sqlite_component_adapters":2, "transport":1}
UTILS = {"cat":3, "chmod":3, "cp":8, "dirname":1, "install":9, "mkdir":2,
         "realpath":5, "sha256sum":38, "timeout":17}
REQ = {"command":1, "digest":3, "seed":4}
RUTILS = {"chmod":1, "cp":2, "install":1, "mkdir":1, "realpath":3, "sha256sum":10, "timeout":8}
CASES = (
    "direct_migration_batch", "direct_native_cli",
    "initializer_refuses_existing_names_without_creating_a_stage",
    "typed_records_never_dispatch_sql_operations", "public_tools_with_no_sqlite_connection",
    "public_worker_reopens_native_state_with_exact_replay", "public_worker_rejects_ambient_native_selection",
    "fresh_initialization_is_serialized_and_never_replaces_prior_data",
    "connection_cannot_move_to_replacement_namespace", "public_worker_accepts_store_via_existing_helper_profile",
)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pin(f):
    need(f.is_file() and not f.is_symlink(), f.name)
    return sha256(f.read_bytes()).hexdigest()


def trace(path, commands, utils):
    counts = Counter()
    for line in path.read_text().splitlines():
        need("connect(" not in line and "execveat(" not in line, "unexpected transport")
        if "execve(" in line:
            found = re.match(r'^\s*\d+\s+execve\("([^"]+)",', line)
            need(found is not None and " = -1" not in line, "execve failure")
            counts[found[1]] += 1
    hosts = {"/bin/bash": 1, **{"/usr/bin/" + k: n for k, n in utils.items()}}
    need(counts == {**hosts, **{"./"+k: v for k,v in commands.items()}}, "process list")
    return pin(path)


def inventory(out):
    result = {}
    for p in sorted(out.rglob("*")):
        need(not p.is_symlink(), "symlink in replay")
        if p.is_file():
            result[str(p.relative_to(out))] = [p.stat().st_size, pin(p)]
    return result


def test_report(folder):
    for f in ("stdout","err","req.out","req.err"):
        need((folder/f).read_bytes() == b"", f)
    need((folder/"result").read_bytes() == b"0\n", "exit status")
    raw = (folder/"stderr").read_text()
    rows = raw.splitlines()
    for i, name in enumerate(CASES):
        owner = "NativeStoreArgv" if i < 3 else "InstalledAgentStore"
        need(rows[i] == f"test_{name} (__main__.{owner}.test_{name}) ... ok", name)
    need(rows[10:12] == ["","-"*70] and rows[13:] == ["","OK"], "suite termination")
    seconds = re.fullmatch(r"Ran 10 tests in (\d+\.\d+)s", rows[12])
    need(seconds is not None, "test count")
    release = folder/"out/release"
    need(release.stat().st_mode & 0o7777 == 0o500, "directory mode")
    members = sorted(release.iterdir())
    need(len(members) == 10, "member count")
    for f in members:
        need(f.stat().st_mode & 0o7777 == (0o400 if f.name.endswith(".bin") else 0o500), f.name)
    expected = "".join(f"{pin(f)}  {f.name}\n" for f in members)
    need((folder/"before").read_text() == (folder/"after").read_text() == expected, "release drift")
    return dict(tests_sha256=pin(folder/"stderr"), seconds=seconds[1],
                build_trace=trace(folder/"processes.log",COMMANDS,UTILS),
                request_trace=trace(folder/"req.log",REQ,RUTILS))


def validate(data):
    need(data["host"] == HOST and data["source"] == SOURCE and data["suite"] == SUITE, "source pins")
    need(data["commands"] == [COMMANDS, REQ] and data["utilities"] == [UTILS, RUTILS], "owners")
    need(data["controls"] == dict(valid=5, refused=186,
        digest="b836479510602a94619b104a3e215cd17a39cb059f5eac691c6fa704e42bdda8"), "fixture controls")
    need(data["inputs"] == {k:pin(HERE/k) for k in FILES}, "driver pins")
    need(data["cases"] == list(CASES) and len(data["observations"]) == 2, "suite")
    for key in ("build_trace", "request_trace"):
        need(len({row[key] for row in data["observations"]}) == 2, "distinct builds")
    expected = {name:sha for name,sha in re.findall(r"^check release/(\S+) ([0-9a-f]{64})$",
                                                    (HERE/"build.sh").read_text(), re.MULTILINE)}
    members = {k[8:]:v[1] for k,v in data["products"].items() if k.startswith("release/")}
    need(len(expected) == 10 and members == expected, "release pins")
    need(data["helper"]["manifest.json"][1] ==
         "d3c6e2cd00f19f2fb1905ba6e6d4bab181f7f9ecef1d1054d0ae93873d02e456", "manifest")
    need(data["helper"]["worker-request.image.bin"] ==
         [496871,"8b5bfa9c4a7a2e2dbe1ee66adab7a16484a62d33387bb5d146316992d91dfcc2"], "image")


def check(root, host):
    import subprocess
    def git(*args):
        return subprocess.check_output(["git","-C",str(host),*args]).strip()
    need(git("rev-parse","HEAD").decode() == HOST and not git("status","--porcelain"), "host checkout")
    left, right = root/"first", root/"second"
    products, helper = inventory(left/"out"), inventory(left/"request")
    need(products == inventory(right/"out") and helper == inventory(right/"request"), "build drift")
    need(pin(left/"controls.json") == pin(right/"controls.json"), "control drift")
    data = dict(source=SOURCE, host=HOST, suite=pin(host/"tests/test_hia_agent_store_runtime.py"),
                products=products, helper=helper, inputs={k:pin(root/"driver"/k) for k in FILES},
                commands=[COMMANDS,REQ], utilities=[UTILS,RUTILS], cases=list(CASES),
                controls=json.loads((left/"controls.json").read_bytes()),
                observations=[test_report(folder) for folder in (left,right)])
    validate(data)
    print(json.dumps(data,sort_keys=True,indent=2))


if __name__ == "__main__":
    if len(sys.argv) == 3:
        check(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
    elif len(sys.argv) == 1:
        saved = HERE/"observed.json"
        need(pin(saved) == "665713bb8f373366f1540c566df253242ca2c88ca213f61e090481a6c1fc2c78", "record identity")
        validate(json.loads(saved.read_bytes()))
        print("Two sealed Stores, 25 HIA commands, 10 original tests and 186 frame refusals each")
    else:
        raise SystemExit("usage: verify.py [WORK HOST]")
