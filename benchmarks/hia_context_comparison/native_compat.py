"""Explicit import experiment. Never rewrite sources, widen exports or run generated objects."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

CENSUS = "5fa56f9138029466d8bf41417842c0f8f045f2cc0b3923f1c25922c0f008ecc4"
PIN = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(blob):
    return sha256(blob).hexdigest()


def adapt(checked):
    """Preserve the whole original callable scalar set on this closed input family."""
    from hepta.hia_program import verify_program
    from hepta.hia_core_upgrade import upgrade_core_to_v7
    from hepta.hia_schema import SCHEMA_V8

    old = checked.as_dict()
    if old["schema"] != SCHEMA_V8:
        intermediate, note = upgrade_core_to_v7(checked)
        require(note["ok"] and intermediate.as_dict() == {**old, "schema": "hepta.hia.program.v7"},
                "changed v7 operational payload")
    targets = checked.scalar_entrypoints
    require(targets, "no-public-scalar")
    expected = {**old, "schema": SCHEMA_V8}
    # In particular, do not derive API visibility by looking at erased nominal arguments.
    if "exports" not in expected:
        expected["exports"] = sorted(targets)
    after = verify_program(expected)
    require(after.as_dict() == expected and after.scalar_entrypoints == targets, "export or SSA change")
    return after


def probe(repo, census, flat, elf, compiler):
    sys.path.insert(0, str(repo))
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct

    def clean():
        def git(*args):
            return subprocess.check_output(["git", "-C", repo, *args])
        require(git("rev-parse", "HEAD").decode().strip() == PIN and not git("status", "--porcelain"),
                "clean source required")

    clean()
    raw = census.read_bytes()
    require(digest(raw) == CENSUS, "census")
    old = json.loads(raw)
    require(digest(compiler.read_bytes()) == old["compiler"], "B3 identity")
    from tools.qualify_hia_selfhost import invoke
    rows = []
    with TemporaryDirectory() as tmp:
        for name, p in (("flat", flat), ("elf", elf)):
            image = p.read_bytes()
            require(digest(image) == old["entries"][name]["sha256"], "entry identity")
            tool = Path(tmp) / name
            tool.write_bytes(image)
            tool.chmod(0o500)

        def call(profile, action, data):
            job = subprocess.run([str(Path(tmp) / profile), action], cwd=tmp, input=data,
                                 capture_output=True, timeout=25, env={"PATH": "", "LANG": "C"})
            if job.returncode:
                require(job.returncode in (2, 3) and not job.stdout and json.loads(job.stderr)["status"]
                        == "rejected", "native refusal")
            else:
                require(job.stdout and not job.stderr, "native output")
            return job

        def diagnostic(text):
            result, output = invoke(Path(tmp), "diag-" + str(len(rows)), compiler, text)
            require(result["status"] == "returned" and result["artifact_sha256"] == old["compiler"]
                    and result["input_sha256"] == digest(text), "B3 diagnostic process")
            data = result["workspace_header"]
            count = result["core_u32"]
            offset = data["104"]
            require(count in (4294967294, 4294967295) and offset <= len(text), "B3 diagnostic disagreement")
            line = text[:offset].count(b"\n") + 1
            column = offset - text.rfind(b"\n", 0, offset)
            return {"source_sha256": digest(text), "core_u32": count, "first_error": data["40"],
                    "byte_offset": offset, "line": line, "byte_column": column, "compiler_phase": data["48"],
                    "runner_sha256": result["runner_sha256"]}

        for entry in old["rows"]:
            if entry["status"] != "rejected":
                continue
            name = entry["path"]
            original = (repo / name).read_bytes()
            require(digest(original) == entry["input_sha256"], "source drift")
            again = call(entry["profile"], entry["action"], original)
            require(again.returncode == entry["exit"] and json.loads(again.stderr) == entry["diagnostic"],
                    "original negative control")
            row = {"path": name, "raw": digest(original), "original_exit": again.returncode}
            rows.append(row)
            if entry["schema"].endswith((".v8", ".v9")) and (
                    Path(name).stem in (
                    "agent_response_schema", "agent_schema", "agent_verify_response_schema",
                    "mcp_input_diagnostic", "mcp_sdk_request", "mcp_service_setup")):
                row["status"] = "separate-modules"
                row["raw_diagnostic"] = diagnostic(original)
                continue
            checked = (assemble_program(original, source_name=name) if entry["action"] == "assemble"
                       else verify_program(original))
            row.update(source_core=checked.sha256, nominal=checked.structured_bytes is not None,
                       source_schema=entry["schema"], scalar_count=len(checked.scalar_entrypoints))
            if not checked.scalar_entrypoints:
                row["status"] = "no-public-scalar"
                row["canonical_diagnostic"] = diagnostic(render_assembly(checked).encode())
                continue
            after = adapt(checked)
            functions = checked.as_dict()["functions"]
            row.update(target_core=after.sha256, api=sorted(checked.scalar_entrypoints),
                       max_results=max(len(f["returns"]) for f in functions),
                       max_block_parameters=max(len(b["params"]) for f in functions for b in f["blocks"]),
                       max_function_parameters=max(len(f["params"]) for f in functions),
                       explicit_exports_unchanged="exports" in checked.as_dict(),
                       input_already_canonical=original == after.canonical_bytes)
            for key, producer in (("x64", emit_program_machine), ("arm", emit_program_aarch64_direct)):
                original_view = checked
                if key == "arm" and checked.structured_bytes is not None:
                    original_view = verify_program(checked.as_dict())
                    require(original_view.canonical_bytes == checked.canonical_bytes
                            and original_view.scalar_entrypoints == checked.scalar_entrypoints,
                            "explicit nominal lowering changed public entry set")
                first = producer(original_view)
                second = producer(after)
                require(first.object_bytes == second.object_bytes and first.core_sha256 == original_view.sha256
                        and second.core_sha256 == after.sha256, "hosted reference image changed " + name)
                row[key] = digest(second.object_bytes)
            core = after.canonical_bytes
            asm = render_assembly(after).encode()
            require(assemble_program(asm).canonical_bytes == core, "host text mismatch")
            asm_job = call("elf", "assemble", asm)
            job = call("elf", "compile", core)
            row.update(json_exit=job.returncode, assembly_exit=asm_job.returncode)
            if job.returncode:
                if asm_job.returncode:
                    row["canonical_diagnostic"] = diagnostic(asm)
                row.update(status="assembly-only" if not asm_job.returncode else "native-refused")
                if not asm_job.returncode:
                    row.update(assembly_sha256=digest(asm), emitted=digest(asm_job.stdout), size=len(asm_job.stdout))
                continue
            require(job.stdout == asm_job.stdout, "two inputs disagree")
            require(job.stdout[:6] == b"\x7fELF\x02\x01" and job.stdout[16:20] == b"\x01\x00\x3e\x00", "ELF")
            view = call("elf", "render-assembly", core)
            require(not view.returncode and assemble_program(view.stdout).canonical_bytes == core,
                    "native text mismatch " + name)
            replay = call("elf", "assemble", view.stdout)
            require(replay.stdout == job.stdout and not replay.returncode, "reassembly mismatch")
            row.update(status="native-reproduced", size=len(job.stdout), emitted=digest(job.stdout),
                       assembly_sha256=digest(view.stdout), native_assembly_roundtrip=True)
    clean()
    return {"hepta": PIN, "census_sha256": CENSUS, "driver_sha256": digest(Path(__file__).read_bytes()),
            "counts": dict(Counter(r["status"] for r in rows)), "raw_failures_retained": len(rows),
            "hosted_import": True, "generated_code_executed": False, "rows": rows}


if __name__ == "__main__":
    require(sys.flags.isolated and sys.dont_write_bytecode
            and not any(k.startswith("HEPTA_HIA_") for k in os.environ), "use clean -I -B")
    print(json.dumps(probe(*(Path(a).resolve(strict=True) for a in sys.argv[1:])), sort_keys=True, indent=2))
