"""Rebuild the prior census with a separate compiler and verify the new call domain."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

PIN = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
C3 = "cc1db1d9129abef63c5e5690f4f8edd1e2e2cc3fd74df5c0b037ad9df59c2638"
COMPAT = "138a38f8cac97363c9b2c6beab5207255c1258be8c9d0483ba85834340d9589b"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def check(repo, compiler, census, compat, out):
    require(subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"]).decode().strip() == PIN
            and not subprocess.check_output(["git", "-C", repo, "status", "--porcelain"])
            and digest(compiler.read_bytes()) == C3 and digest(compat.read_bytes()) == COMPAT, "source pins")
    sys.path.insert(0, str(repo))
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_program_native import _inspect_object
    from tools.qualify_hia_selfhost import invoke

    data = json.loads(compat.read_bytes())
    require(digest(census.read_bytes()) == data["census_sha256"], "original native census")
    entries = {r["path"]: r for r in json.loads(census.read_bytes())["rows"]}
    failed = {r["path"]: r for r in data["rows"]}
    out.mkdir(mode=0o700, exist_ok=False)
    result, counts = {}, Counter()

    def priority(path):
        return 0 if failed.get(path, {}).get("canonical_diagnostic", {}).get("first_error") == 16 else 1

    for name in sorted(entries, key=priority):
        r = entries[name]
        control = failed.get(name)
        raw = (repo / name).read_bytes()
        require(digest(raw) == r["input_sha256"], name)
        if control is not None and "target_core" in control:
            original = assemble_program(raw) if r["action"] == "assemble" else verify_program(raw)
            body = original.as_dict()
            body["schema"] = "hepta.hia.program.v8"
            if "exports" not in body:
                body["exports"] = sorted(original.scalar_entrypoints)
            checked = verify_program(body)
            require(checked.sha256 == control["target_core"] and checked.scalar_entrypoints ==
                    original.scalar_entrypoints, "candidate Core mismatch")
            text = render_assembly(checked).encode()
        else:
            text = raw if r["action"] == "assemble" else render_assembly(verify_program(raw)).encode()
        with TemporaryDirectory(dir=out) as temp:
            receipt, binary = invoke(temp, "c3", compiler, text)
            require(receipt["status"] == "returned" and receipt["source_unchanged"]
                    and receipt["artifact_sha256"] == C3 and receipt["abi_status"] == 0
                    and not receipt["forbidden_compiler_modules_loaded"], "invocation " + name)
            n = receipt["core_u32"]
            if n in (4294967294, 4294967295):
                entry = {"exit": n, "code": receipt["workspace_header"]["40"],
                         "unchanged_output": receipt["output_unchanged"]}
            else:
                require(0 < n <= len(binary), "bad count")
                entry = {"sha256": digest(binary[:n]), "bytes": n}
            if not control:
                require(entry.get("sha256") == r["sha256"], "original output changed " + name)
                group = "preserved-original"
            elif control["status"] == "native-reproduced":
                require(entry.get("sha256") == control["emitted"], "converted output changed " + name)
                group = "preserved-import"
            elif not priority(name) and "sha256" in entry:
                require(original.canonical_bytes == checked.canonical_bytes == verify_program(raw).canonical_bytes,
                        "input changed")
                inv = _inspect_object(binary[:n], tuple(control["api"]))
                require(set(inv["defined"]) == set(control["api"]), "scalar ABI")
                (out / (entry["sha256"] + ".o")).write_bytes(binary[:n])
                group = "new-shared-call"
            else:
                why = control.get("canonical_diagnostic", control.get("raw_diagnostic"))
                require("exit" in entry and why, "unexpected other acceptance")
                group = "still-refused"
            entry.update(group=group, source_sha256=digest(text))
            counts[group] += 1
            result[name] = entry
            if len(result) % 50 == 0 or not priority(name):
                print(len(result), Path(name).name, group, entry.get("code"), flush=True)
    require(len(result) == 391 and digest(compiler.read_bytes()) == C3, "scope")
    summary = {"hepta": PIN, "compiler": C3, "driver": digest(Path(__file__).read_bytes()),
               "raw_manifest": data["census_sha256"], "adapter_manifest": COMPAT,
               "counts": dict(counts), "rows": result, "generated_objects_executed": False}
    (out / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(dict(counts), flush=True)


if __name__ == "__main__":
    check(*(Path(a).resolve() for a in sys.argv[1:]))

