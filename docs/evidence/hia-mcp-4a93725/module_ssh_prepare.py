"""Build a private, source-bound transfer packet on the x86-64 Linux Worker.

Use an empty private current directory and a checked-out development chain.
Only the packet's digest is public. The packet includes private paths.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys


p = argparse.ArgumentParser(description=__doc__)
p.add_argument("stage", choices=("inputs", "m3", "core", "json"))
p.add_argument("--checkout", required=True, type=Path)
p.add_argument("--chain", required=True, type=Path)
p.add_argument("--controller-root", required=True, type=Path)
p.add_argument("--ssh-target", required=True)
args = p.parse_args()
if not __debug__ or sys.flags.optimize:
    p.error("run without -O")
os.umask(0o077)
root = Path.cwd()
h = args.checkout.resolve(strict=True)
chain = args.chain.resolve(strict=True)
mac = args.controller_root
if not mac.is_absolute() or mac == Path("/") or not args.ssh_target or args.ssh_target.startswith("-"):
    p.error("expected an absolute private controller directory and an existing SSH alias")
if root.stat().st_mode & 0o077 or root == Path("/") or h in root.parents or h == root:
    p.error("use an isolated private working directory outside the source tree")
os.chdir(h)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, data):
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


head = "4a937257d1763cead7844c905743bd5203fd2ba9"
assert subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == head
assert not subprocess.check_output(["git", "status", "--porcelain"])
sys.path.insert(0, str(h))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import execute_program, verify_program
from hepta.hia_agent_store import wire
from tools.hia_word_memory_cases import owned_program, expected
from tools.hia_selfhost_process_owner import run_owned


def inputs():
    directory = root / "inputs"
    directory.mkdir(mode=0o700)
    subjects = {}
    complete = assemble_program((h / "examples/hia_bootstrap/selfhost.hepta").read_bytes())
    for label, obj in (("word", verify_program(owned_program())), ("complete", complete)):
        doc = obj.as_dict()
        exports = doc.get("exports", sorted(obj.scalar_entrypoints))
        raw = obj.canonical_bytes
        path = directory / (label + ".json")
        save(path, raw)
        if label == "complete":
            oracle = execute_program(obj, "f66", [0])
            assert oracle["values"] == [0] and oracle["steps"] == 10
            cases = [dict(function="f66", arguments=[0], expected=dict(status="returned", values=[0]))]
        else:
            cases = []
            for mode in ("load", "store"):
                for order in ("le", "be"):
                    params = [17, 1, 0x12345678, 8]
                    value = expected(mode, order, *params)
                    cases.append(dict(function=mode + "_" + order, arguments=params,
                                      expected=dict(status="returned", values=[value])))
        subjects[label] = dict(core=sha(raw), size=len(raw), exports=exports, source=str(path),
                               wire=sha(wire({**doc, "exports": exports})),
                               workload=dict(schema="hepta.hia.agent.workload.v1",
                                             warmup_iterations=0, repetitions=1, cases=cases))
    save(root / "subjects.json", wire(subjects))
    print("subjects", [(k, v["core"], v["size"]) for k, v in subjects.items()])


if args.stage == "inputs":
    inputs()
    sys.exit(0)

stage = args.stage
suffix, name, label = {
    "m3": ("", "", "GENERATION"),
    "core": ("native-core-", "-core", "GENERATION_NATIVE_CORE"),
    "json": ("native-json-core-", "-json-core", "GENERATION_NATIVE_JSON_CORE"),
}[stage]
profile = "module-built-classic-v9-generational-" + suffix + "object-development-v1"
manifest = chain / stage / "installation-files" / ("module-generation" + name + "-manifest.json")
pin = sha(manifest.read_bytes())
reference = chain / (stage + "-worker")
local = json.loads((reference / "report.json").read_bytes())
assert local["status"] == "ACTUAL_INSTALLED_CURRENT_V9_" + label + "_WORKER_TOOL_PATH_PASS"
assert local["manifest_sha256"] == pin and local["checks"] and all(x is True for x in local["checks"].values())
assert local["complete_compiler"]["object_sha256"] == sha((reference / "complete-compiler.o").read_bytes())
dev = root / stage
dev.mkdir(mode=0o700)
for role in ("worker", "owner"):
    (dev / role).mkdir(mode=0o700)
argv = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker",
        "--selfhost-module-profile", profile, "--selfhost-compiler-manifest", str(manifest),
        "--selfhost-compiler-sha256", pin, "--installation-manifest"]
env = {"PATH": os.defpath, "TMPDIR": str(dev), "PYTHONDONTWRITEBYTECODE": "1"}
receipt = run_owned(argv, cwd=h, env=env, stdout_path=dev / "installation.json",
                    stderr_path=dev / "installation.err", receipt_path=dev / "owner.json",
                    qualification_seconds=45)
cleanup = receipt["cleanup"]
assert receipt["returncode"] == 0 and not receipt["timed_out"] and receipt["exit_observed_before_deadline"]
assert cleanup["complete"] and cleanup["observed_echild"] and cleanup["leader_reaped"]
assert not cleanup["remaining_direct_children"] and not cleanup["errors"]
assert not (dev / "installation.err").read_bytes()
pins = json.loads((dev / "installation.json").read_bytes())
assert pins == local["installation"]
assert pins["catalog_sha256"] == "e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9"
identity = dict(pins)
if stage != "m3":
    identity["selfhost_module_native_helpers_sha256"] = identity.pop("native_helpers_sha256")
host = dict(execution_mode="operator", ssh_target=args.ssh_target, platform="linux",
            remote_state_dir=str(dev / "owner"), allow_execute=True, allow_write=True,
            allow_job_network=True, allow_detached_fallback=False,
            allowed_read_path_prefixes=[str(h), str(root), str(manifest.parent),
                                        str(Path(sys.executable).parent), "/usr/bin"],
            allowed_write_path_prefixes=[str(dev)])
worker = dict(host="development", python_executable=sys.executable, working_directory=str(h),
              state_root=str(dev / "worker"), artifact_roots=[str(root / "inputs")],
              timeout_seconds=120, memory_max_bytes=1073741824, selfhost_module_profile=profile,
              selfhost_compiler_manifest=str(manifest), selfhost_compiler_sha256=pin, **identity)
config = dict(state_dir=str(mac / ("control4-" + stage)), controller_workspace_roots=[str(mac)],
              hosts={"development": host}, hia_worker=worker)
subjects = json.loads((root / "subjects.json").read_bytes())
for label, filename in (("word", "candidate.o"), ("complete", "complete-compiler.o")):
    artifact = (reference / filename).read_bytes()
    subjects[label]["expected"] = dict(sha256=sha(artifact), size=len(artifact))
    assert len(artifact) == (7496 if label == "word" else 629272)
    original = (root / "inputs" / (label + ".json")).read_bytes()
    assert len(original) == subjects[label]["size"] and sha(original) == subjects[label]["core"]
packet = wire(dict(config=config, subjects=subjects, pins=pins, stage=stage))
save(dev / "packet.json", packet)
print(stage, sha(packet), len(packet), pin, sha(wire(config)))
