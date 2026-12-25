"""Compare all adapted scalar exports with the independent Core interpreter, one process per trap."""
from hashlib import sha256
import json
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory

PIN = "31ee3bf8893e77efc850dc32b4e14b85afbb7fac"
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
        return [[i] for i in range(256)]
    if params == ["bool"]:
        return [[False], [True]]
    if params == ["i32", "i32"]:
        return [[a, b] for a in (-(1 << 31), -257, -7, -1, 0, 1, 7, 257, (1 << 31) - 1)
                for b in (-13, -2, -1, 1, 2, 13) if not (a == -(1 << 31) and b == -1)]
    pool = {"usize": [0, 1, 2, 3, 7, 8, 15, 16, 31, 63],
            "u8": [0, 1, 2, 7, 63, 127, 128, 254, 255], "bool": [False, True],
            "u32": [0, 1, 2, 7, 17, 63, 256, 65535, 1 << 31, (1 << 32) - 1],
            "u64": [0, 1, 2, 7, 17, 63, 256, 65535, 1 << 63, (1 << 64) - 1]}
    values = [[pool[p][(i + j * 3) % len(pool[p])] for j, p in enumerate(params)] for i in range(10)]
    if len(params) == 5:
        values.extend([[16, 0, 0, 0, 0], [16, 0, 1, 2, 3], [16, 1, 0, 3, 4], [8, 0, 0, 3, 3]])
    return values


def check(repo, tool, manifest, folder):
    raw = manifest.read_bytes()
    require(digest(raw) == "138a38f8cac97363c9b2c6beab5207255c1258be8c9d0483ba85834340d9589b", "imports")
    expected = "0cf71b5834c3b33abe3e11d705b5995414d6fec86163f0a7a0ab622b35a25585"
    require(digest(tool.read_bytes()) == expected, "pinned C3 entry")
    require(subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"]).decode().strip() == PIN
            and not subprocess.check_output(["git", "-C", repo, "status", "--porcelain"]), "clean sources")
    folder.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(repo))
    from hepta.hia_program import verify_program, execute_program
    from hepta.hia_program_runtime import HIAProgramTrap, HIAProgramBudgetExceeded
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_program_native import _inspect_object
    from tools.qualify_hia_selfhost import observe_native_tool
    from tools.hia_selfhost_process_owner import run_owned
    observer = repo / "tools/hia_selfhost_exports_child.py"

    def call(action, source):
        job = subprocess.run([tool, action], input=source, capture_output=True, timeout=25,
                             cwd=folder, env={"PATH": "", "LANG": "C"})
        require(job.returncode == 0 and job.stdout and not job.stderr, "native " + action)
        return job.stdout

    rows = {}
    for item in json.loads(raw)["rows"]:
        if item["status"] != "native-reproduced":
            continue
        name = item["path"]
        data = (repo / name).read_bytes()
        require(digest(data) == item["raw"], "source")
        original = assemble_program(data) if data.startswith(b"hia-") else verify_program(data)
        doc = original.as_dict()
        doc["schema"] = "hepta.hia.program.v8"
        doc.setdefault("exports", sorted(original.scalar_entrypoints))
        checked = verify_program(doc)
        require(checked.sha256 == item["target_core"] and original.sha256 == item["source_core"]
                and checked.scalar_entrypoints == original.scalar_entrypoints, "checked import")
        view = call("render-assembly", checked.canonical_bytes)
        require(digest(view) == item["assembly_sha256"] and view == render_assembly(checked).encode(),
                "canonical import " + name)
        binary = call("compile", checked.canonical_bytes)
        require(digest(binary) == item["emitted"] and binary == call("assemble", view), "ELF " + name)
        obj = folder / (item["emitted"] + ".o")
        obj.write_bytes(binary)
        require(set(_inspect_object(binary, tuple(item["api"]))["defined"]) == checked.scalar_entrypoints,
                "object inventory")
        positive, traps, answers, coverage = [], [], [], {}
        reasons, unexecuted = {}, []
        for fn in original.as_dict()["functions"]:
            key = fn["name"]
            if key not in original.scalar_entrypoints:
                continue
            typ, = fn["returns"]
            args_set = scores([a["type"] for a in fn["params"]])
            coverage[key] = len(args_set)
            for args in args_set:
                call_row = {"function": key, "arguments": [int(x) % (1 << 64) for x in args],
                            "return_type": typ}
                try:
                    output = execute_program(original, key, args)
                except HIAProgramBudgetExceeded as error:
                    require(str(error).startswith("E_HIA_BUDGET_STEPS"), "unexpected reference limit")
                    unexecuted.append(call_row)
                    continue
                except HIAProgramTrap as error:
                    reason = str(error).split(":")[0]
                    require(reason in ("E_HIA_TRAP_BOUNDS", "E_HIA_TRAP_OVERFLOW"), "trap class " + key + str(error))
                    reasons[reason] = reasons.get(reason, 0) + 1
                    traps.append(call_row)
                    continue
                require(output["status"] == "returned" and not output["resources"]["live_owners"]
                        and not output["resources"]["live_local_loans"], "VM completion " + key)
                answers.append({"function": key, "value": int(output["values"][0])})
                positive.append(call_row)
        require(sorted(coverage) == item["api"] and
                sorted({one["function"] for one in positive + traps}) == item["api"], "export domain")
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
            rows[name] = {"core": original.sha256, "adapted": checked.sha256, "calls": coverage,
                          "object": item["emitted"], "linked": pin,
                          "returned": len(positive),
                          "sigill": len(traps), "reference_traps": reasons,
                          "not_executed_reference_step_limit": unexecuted, "observations_sha256": digest(
                              json.dumps([positive, answers, traps], sort_keys=True).encode())}
            print(Path(name).name, len(positive), len(traps), file=sys.stderr, flush=True)
    require(len(rows) == 27 and digest(tool.read_bytes()) == expected, "complete set")
    return {"hepta": PIN, "compiler": C3, "compat": digest(raw), "entry": expected, "observer": digest(observer.read_bytes()),
            "driver": digest(Path(__file__).read_bytes()), "rows": rows, "general_safety_proved": False,
            "hosted_import": True}


if __name__ == "__main__":
    print(json.dumps(check(*(Path(a).resolve() for a in sys.argv[1:])), sort_keys=True, indent=2))
