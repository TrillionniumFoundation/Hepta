"""Verify and execute one new Agent-produced scalar artifact, without rebuilding it.

The independent task oracle is ((x XOR 90) + 17) modulo 256.
Proof receipts are retained context, not execution permission: this consumer
reruns the supplied-byte verifier and binds the actual loaded executable bytes.
"""
import argparse, ctypes, _ctypes, hashlib, json, os
from pathlib import Path
import subprocess, sys, time

EXPECTED_HEAD = "89028d51093ad1f2aa4010bda62d7ae2c4285cb6"
EXPECTED_TREE = "305d8545846ddbabdd9d759a038f41f1becb44ff"
HIGH_WORDS = (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00)

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta-root", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    SOURCE = args.hepta_root.resolve()
    started = time.monotonic()
    deadline = started + 120
    def remaining():
        value = deadline - time.monotonic()
        require(value > 0, "original 120-second consumer deadline exhausted")
        return value
    def git(*argv):
        r = subprocess.run(["/usr/bin/git", "--no-replace-objects", "-C", str(SOURCE), *argv],
                           capture_output=True, timeout=min(10, remaining()), check=False)
        require(r.returncode == 0, "frozen source inspection failed")
        return r.stdout
    def snapshot():
        require(git("rev-parse", "HEAD").decode().strip() == EXPECTED_HEAD, "wrong source HEAD")
        require(git("rev-parse", "HEAD^{tree}").decode().strip() == EXPECTED_TREE, "wrong source tree")
        require(git("status", "--porcelain", "--untracked-files=all") == b"", "source is not clean")
        paths = [p.decode() for p in git("ls-files", "-z").split(b"\0") if p]
        require(len(paths) == 3114, "complete source inventory count differs")
        hashes = {}
        for name in paths:
            remaining()
            p = SOURCE / name
            require(p.is_file() and not p.is_symlink(), "source must be ordinary files")
            hashes[name] = sha(p.read_bytes())
        return hashes
    require(not args.output.exists(), "each consumer observation requires a new evidence directory")
    args.output.mkdir(parents=True)
    report = {
        "schema": "hepta.hia.audit.fresh-agent-consumer.v1",
        "status": "STARTED", "source": EXPECTED_HEAD, "tree": EXPECTED_TREE,
        "task": "((x XOR 90) + 17) modulo 256", "export": "hia_audit_transform",
        "whole_budget_seconds": 120, "core_cases": 0, "native_calls": 0,
        "compiler_or_linker_invoked": False, "automatic_retry": False,
        "old_receipt_used_as_execution_authority": False,
        "original_errors": [], "cleanup": {}
    }
    def save():
        p = args.output / "summary.json.writing"
        p.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        p.replace(args.output / "summary.json")
    save()
    try:
        before_source = snapshot()
        (args.output / "source-before.json").write_text(json.dumps(before_source, sort_keys=True) + "\n")
        metadata = json.loads((args.inputs / "issued-inputs.json").read_bytes())
        require(metadata["source"] == EXPECTED_HEAD, "input source does not bind final Hepta")
        core = (args.inputs / "program.core.json").read_bytes()
        obj = (args.inputs / "program.o").read_bytes()
        final_path = args.inputs / "program.so"
        final = final_path.read_bytes()
        for name, data in (("core", core), ("object", obj), ("final", final)):
            require(sha(data) == metadata[name + "_sha256"], "MCP-issued " + name + " bytes differ")
        report["issued_inputs_sha256"] = sha((args.inputs / "issued-inputs.json").read_bytes())
        report["input_hashes"] = {name: sha(data) for name, data in (("core",core),("object",obj),("final",final))}
        sys.path.insert(0, str(SOURCE))
        from hepta.hia_program import verify_program, execute_program
        from hepta.hia_safe_core import validate_safe_core_artifact, SELFHOST_SCALAR_ARTIFACT_PROFILE
        from hepta.hia_safe_core_selfhost_elf import SELFHOST_SCALAR_LAYOUT
        from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
        from hepta.hia_native_differential import _pin_native_artifact
        checked = verify_program(core)
        doc = checked.as_dict()
        require(doc["schema"] == "hepta.hia.program.v8" and len(doc["functions"]) == 1,
                "expected one explicit primitive-v8 function")
        fn = doc["functions"][0]
        require(fn["name"] == "hia_audit_transform" and len(fn["params"]) == 1
                and fn["params"][0]["type"] == "u8" and fn["returns"] == ["u8"],
                "task function interface differs")
        expected = [((x ^ 90) + 17) % 256 for x in range(256)]
        (args.output / "expected.json").write_text(json.dumps(expected) + "\n")
        for value, answer in enumerate(expected):
            remaining()
            got = execute_program(checked, fn["name"], [value], max_steps=128)
            require(got["status"] == "returned" and got["values"] == [answer],
                    "Core differs from independent user-task oracle")
            report["core_cases"] += 1
        validation = validate_safe_core_artifact(core, obj, final, artifact_layout=SELFHOST_SCALAR_LAYOUT,
            timeout_ms=max(100, min(15000, int(remaining() * 1000) - 3000)),
            query_directory=args.output / "fresh-independent-queries")
        (args.output / "fresh-independent-proof.json").write_text(json.dumps(validation, indent=2, sort_keys=True)+"\n")
        require(validation["ok"] and validation["profile"] == SELFHOST_SCALAR_ARTIFACT_PROFILE
                and [q["result"] for q in validation["obligations"]] == ["sat"] + ["unsat"] * 4,
                "fresh finite final-byte proof did not complete")
        report["fresh_independent_obligations"] = 5
        report["proof_property"] = validation.get("property")
        original, _, descriptor = _pin_native_artifact(final_path)
        library = None
        try:
            require(original == final, "pinned bytes differ from proved bytes")
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            function = getattr(library, fn["name"])
            function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
            before = bind_loaded_safe_core_artifact(obj, final, fn["name"], descriptor, function,
                                                    artifact_layout=SELFHOST_SCALAR_LAYOUT)
            require(before["image_binding"] == validation["image_binding"], "loaded bytes differ from proof")
            (args.output / "loaded-before.json").write_text(json.dumps(before, indent=2, sort_keys=True)+"\n")
            with (args.output / "observations.jsonl").open("x") as observations:
                for high in HIGH_WORDS:
                    for low, answer in enumerate(expected):
                        remaining()
                        value = function(high | low)
                        observations.write(json.dumps({"argument_u64":high | low,"expected_u64":answer,
                                                       "actual_rax_u64":value},sort_keys=True)+"\n")
                        report["native_calls"] += 1
                        require(value == answer, "complete actual RAX differs from independent task oracle")
            after = bind_loaded_safe_core_artifact(obj, final, fn["name"], descriptor, function,
                                                   artifact_layout=SELFHOST_SCALAR_LAYOUT)
            require(before == after, "actual loaded executable mapping changed during observation")
            (args.output / "loaded-after.json").write_text(json.dumps(after, indent=2, sort_keys=True)+"\n")
            report["actual_loaded_bytes_stable"] = True
        finally:
            try:
                if library is not None:
                    _ctypes.dlclose(library._handle)
                    report["cleanup"]["library_closed"] = True
            finally:
                os.close(descriptor)
                report["cleanup"]["descriptor_closed"] = True
        after_source = snapshot()
        require(before_source == after_source, "source changed during consumer")
        (args.output / "source-after.json").write_text(json.dumps(after_source, sort_keys=True)+"\n")
        require(final_path.read_bytes() == final and (args.inputs / "program.o").read_bytes() == obj
                and (args.inputs / "program.core.json").read_bytes() == core, "retained inputs changed")
        require(report["core_cases"] == 256 and report["native_calls"] == 1024, "finite denominator incomplete")
        report.update(status="PASS", full_source_stable=True, source_files=3114,
                      whole_language_soundness_proved=False, model_weights_attested=False,
                      universal_agent_learnability_proved=False, performance_benchmark=False)
    except BaseException as error:
        report["status"] = "FAIL"
        report["original_errors"].append({"type":type(error).__name__,"message":str(error)})
        raise
    finally:
        report["wall_seconds"] = time.monotonic() - started
        save()
        print(json.dumps({"status":report["status"],"core_cases":report["core_cases"],
                          "native_calls":report["native_calls"],"wall_seconds":report["wall_seconds"]}))
if __name__ == "__main__":
    main()
