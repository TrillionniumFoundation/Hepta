"""Compare linked read-only calls with the independent Core interpreter, one process per trap."""
from hashlib import sha256
import json
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory

PIN = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
C3 = "cc1db1d9129abef63c5e5690f4f8edd1e2e2cc3fd74df5c0b037ad9df59c2638"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def scores(params):
    if not params:
        return [[]]
    if params == ["u8"]:
        return [[b] for b in range(256)]
    require(params == ["usize", "u8"], "outside fixture")
    return [[size, b] for size in (0, 1, 2, 3, 7) for b in (0, 1, 2, 3, 63, 127, 128, 254, 255)]



def check(repo, folder):
    raw = (folder / "summary.json").read_bytes()
    require(digest(raw) == "10e491aefa43dbac6c55dc47efe83b42cd9083c6f788a1492a1ac98a5695fd7f", "census")
    data = json.loads(raw)
    require(data["compiler"] == C3 and data["hepta"] == PIN
            and subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"]).decode().strip() == PIN
            and not subprocess.check_output(["git", "-C", repo, "status", "--porcelain"]), "clean sources")
    sys.path.insert(0, str(repo))
    from hepta.hia_program import verify_program, execute_program
    from hepta.hia_program_runtime import HIAProgramTrap
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program_native import _inspect_object
    from tools.qualify_hia_selfhost import observe_native_tool
    from tools.hia_selfhost_process_owner import run_owned
    observer = repo / "tools/hia_selfhost_exports_child.py"
    rows = {}
    for name, item in data["rows"].items():
        if item["group"] != "new-shared-call":
            continue
        checked = verify_program((repo / name).read_bytes())
        require(digest(render_assembly(checked).encode()) == item["source_sha256"], "source")
        positive, traps, answers = [], [], []
        for fn in checked.as_dict()["functions"]:
            if fn["name"] not in checked.scalar_entrypoints:
                continue
            require(fn["returns"] == ["u8"], "return type")
            for args in scores([a["type"] for a in fn["params"]]):
                call = {"function": fn["name"], "arguments": args, "return_type": "u8"}
                try:
                    output = execute_program(checked, fn["name"], args)
                except HIAProgramTrap as error:
                    require(str(error).startswith("E_HIA_TRAP_BOUNDS"), "trap class")
                    traps.append(call)
                    continue
                require(output["status"] == "returned" and not output["resources"]["live_owners"]
                        and not output["resources"]["live_local_loans"], "VM completion")
                answers.append({"function": fn["name"], "value": output["values"][0]})
                positive.append(call)
        obj = folder / (item["sha256"] + ".o")
        binary = obj.read_bytes()
        require(digest(binary) == item["sha256"] and set(_inspect_object(
            binary, tuple(sorted(checked.scalar_entrypoints)))["defined"]) == checked.scalar_entrypoints,
            "object inventory")
        with TemporaryDirectory(dir=folder) as work:
            tmp = Path(work)
            linked = tmp / "test.so"
            status = observe_native_tool(tmp, "link", "cc", ["-nostartfiles", "-shared",
                "-Wl,-z,defs,-z,noexecstack,-z,relro,-z,now,--build-id=none", obj, "-o", linked])
            require(status["returncode"] == 0 and obj.read_bytes() == binary, "link")
            pin = digest(linked.read_bytes())

            def run(tag, calls):
                root = tmp / tag
                root.mkdir()
                request = {"schema": "hepta.hia.scalar-export-observation.v1", "image": str(linked),
                           "image_sha256": pin, "calls": calls}
                wire = json.dumps(request, sort_keys=True).encode()
                path = root / "request.json"
                path.write_bytes(wire)
                state = run_owned([sys.executable, "-I", "-S", "-B", str(observer),
                    "--request", str(path), "--sha256", digest(wire)], cwd=str(root),
                    env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": str(root)},
                    stdout_path=root / "out", stderr_path=root / "err", receipt_path=root / "owner",
                    qualification_seconds=15)
                expected = (("QUALIFICATION_FAILED", -signal.SIGILL, 1) if tag.startswith("trap")
                            else ("OWNED_PROCESS_COMPLETED", 0, 0))
                observed = state["status"], state["returncode"], state["supervisor_returncode"]
                require(observed == expected and state["cleanup"]["complete"]
                        and state["exit_observed_before_deadline"] and not state["timed_out"]
                        and digest(linked.read_bytes()) == pin, "isolated execution " + str(observed))
                return state["returncode"], (root / "out").read_bytes()

            for start in range(0, len(positive), 1024):
                code, out = run("ok" + str(start), positive[start:start + 1024])
                require(code == 0, "native return " + name + " " + str(code))
                actual = json.loads(out)
                require(actual["status"] == "SCALAR_EXPORT_OBSERVATIONS_RETURNED"
                        and actual["image_sha256"] == pin and not actual["forbidden_compiler_modules_loaded"]
                        and actual["observations"] == answers[start:start + 1024], "value comparison")
            for i, trap in enumerate(traps):
                code, out = run("trap" + str(i), [trap])
                require(code == -signal.SIGILL and not out, "native trap " + name + " " + str(code))
            rows[name] = {"core": checked.sha256, "object": item["sha256"], "linked": pin,
                          "exports": sorted(checked.scalar_entrypoints), "returned": len(positive),
                          "bounds_sigill": len(traps), "observations_sha256": digest(
                              json.dumps([positive, answers, traps], sort_keys=True).encode())}
            print(Path(name).name, len(positive), len(traps), file=sys.stderr, flush=True)
    require(len(rows) == 11, "complete set")
    return {"hepta": PIN, "compiler": C3, "census": digest(raw), "observer": digest(observer.read_bytes()),
            "driver": digest(Path(__file__).read_bytes()), "rows": rows, "general_safety_proved": False}


if __name__ == "__main__":
    print(json.dumps(check(*(Path(a).resolve(strict=True) for a in sys.argv[1:])), sort_keys=True, indent=2))
