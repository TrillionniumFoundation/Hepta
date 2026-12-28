"""Replay the frozen 411 files with the revised HIA punctuation classifier."""
import ctypes
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
import run
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from tests.test_hia_bootstrap_components import reference_tokens


def main():
    manifest = (HERE / "results/files.jsonl").read_bytes()
    rows = [json.loads(s) for s in manifest.splitlines()]
    source = (ROOT / run.COMPONENTS).read_bytes()
    prefix, sep, _ = source.partition(b"fn lex_assembly(")
    run.require(sep and prefix.endswith(b"end\n"), "function boundary")
    program = assemble_program(prefix)
    image = emit_program_machine(program, foreign_buffer_exports=(("count_tokens", run.LIMIT),))
    run.require(image.target == "x86_64-unknown-linux-gnu", "wrong target")
    fixed, total = {}, 0
    with tempfile.TemporaryDirectory(dir=HERE) as scratch:
        tmp = Path(scratch)
        tree, paths = run.snapshot(tmp)
        run.require(paths == [row["path"] for row in rows] and len(paths) == 411, "corpus")
        (tmp / "counter.o").write_bytes(image.object_bytes)
        run.command("ld", "-shared", "-z", "noexecstack", "--no-undefined", "-o", "counter.so",
                    "counter.o", "-lc", cwd=tmp)
        count = ctypes.CDLL(str(tmp / "counter.so")).count_tokens
        count.argtypes = [ctypes.c_char_p, ctypes.c_uint64]
        count.restype = ctypes.c_uint64
        for path, row in zip(paths, rows, strict=True):
            raw = (tree / path).read_bytes()
            run.require(run.digest(raw) == row["sha256"] and len(raw) == row["bytes"], path)
            old = row["oracle"]
            run.require(all(row[k] == old for k in run.LANGS), "reference disagreement")
            actual = count(raw, len(raw))
            if old == run.INVALID:
                run.require(raw[row["invalid_token_start"]] == 42, "unexpected refusal")
                expected = len(reference_tokens(raw))
                fixed[path] = {"core_sha256": assemble_program(raw).sha256, "tokens": expected}
            else:
                expected = old
            run.require(actual == expected and actual < run.INVALID, path)
            total += actual
        run.require(len(fixed) == 2, "missing witness")
        changed = []
        for i, (raw, old) in enumerate(run.controls()):
            if b"*" in raw:
                try:
                    expected = len(reference_tokens(raw))
                except ValueError:
                    expected = run.INVALID
            else:
                expected = old
            if expected != old:
                changed.append(raw.hex())
            run.require(count(raw, len(raw)) == expected, f"control {i}")
        run.require(sorted(changed) == sorted([b"*".hex(), b"a*".hex(), b"1*".hex()]), changed)
        print(json.dumps({"input_commit": run.REV, "input_manifest_sha256": run.digest(manifest),
            "component_sha256": run.digest(source), "prefix_core_sha256": program.sha256,
            "counter_object_sha256": run.digest(image.object_bytes), "checked": len(rows),
            "controls": i + 1, "changed_control_hex": changed, "total_tokens": total,
            "newly_lexed": fixed, "unchanged_files": len(rows) - len(fixed)},
            indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
