"""Check explicit native Page composition on retained installation inputs.

This external Linux observer uses the actual source builder and original
120-second work / 3-second cleanup owner. It never upgrades a partial Worker
installation, reuses a historical qualification, or compiles HIA with Python.
The original source/cold domain and independently authored Page input are
reported separately; whole delivery requires a fresh common candidate.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import traceback


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def records(raw):
    require(len(raw) >= 32 and raw[:8] == b"HIAPMT01", "Page table magic differs")
    version, count, size = struct.unpack_from("<3Q", raw, 8)
    require(version == 1 and size == len(raw) and 1 <= count <= 256, "Page table header differs")
    result, at = [], 32
    for _ in range(count):
        require(at + 64 <= len(raw), "Page table record is truncated")
        mode, role, pieces, ns, no, nv, size, flags = struct.unpack_from("<8Q", raw, at)
        require(size >= 64 and at + size <= len(raw), "Page record extent differs")
        cur = at + 64
        for _ in range(ns):
            require(cur + 24 <= at + size, "Page slot is truncated")
            _, _, n = struct.unpack_from("<3Q", raw, cur)
            cur += 24 + n
        for _ in range(no):
            require(cur + 16 <= at + size, "Page operation is truncated")
            kind, value = struct.unpack_from("<2Q", raw, cur)
            require(kind in (0, 1, 2, 3, 4), "Page operation kind differs")
            cur += 16 + (value if kind in (0, 4) else 0)
        validators = []
        for _ in range(nv):
            require(cur + 40 <= at + size, "Page validator is truncated")
            kind, a, b, c, n = struct.unpack_from("<5Q", raw, cur)
            validators.append((kind, a, b, c, raw[cur + 40:cur + 40 + n]))
            cur += 40 + n
        require(cur == at + size, "Page record has unconsumed bytes")
        result.append({"mode": mode, "role": role, "pieces": pieces, "flags": flags,
                       "validators": validators, "raw": raw[at:cur]})
        at = cur
    require(at == len(raw), "Page table has trailing bytes")
    require(len({(r["mode"], r["role"]) for r in result}) == len(result),
            "Page table repeats a mode/role")
    return result


def frame(mode, scheduler, page, table):
    parts = scheduler, page, table
    return b"HIAPMF01" + struct.pack("<3Q", mode, 0, len(parts)) + b"".join(
        struct.pack("<Q", len(raw)) + raw for raw in parts)


def qualify(args):
    source = args.source.resolve(strict=True)
    generated = args.generated.resolve(strict=True)
    installation = args.installation.resolve(strict=True)
    output = args.output.absolute()
    output.mkdir(mode=0o700)
    (output / "tmp").mkdir(mode=0o700)
    os.environ["TMPDIR"] = str(output / "tmp")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(source))
    from tools.qualify_hia_exec_release import Run, SECONDS, CLEANUP_SECONDS
    from tools.build_hia_source_build import _source_bundle, _compiled_sources
    from tools.hia_cold_compiler import read_cold_build_inputs
    from tools.build_hia_json_preflight import current_sources

    run = Run(output / "commands")
    report = {"schema": "hepta.hia.native-page-composition-qualification.v1",
              "scope": "finite native component on retained original inputs",
              "whole_installation_qualified": False, "whole_delivery_qualified": False,
              "commands": run.commands, "cases": [], "passed": False}
    def save():
        (output / "REPORT.json").write_bytes(encoded(report))
    def git(*argv):
        completed = subprocess.run(
            ["/usr/bin/git", "-C", str(source), *argv], capture_output=True, timeout=30,
            env=dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1"))
        require(completed.returncode == 0 and not completed.stderr, "source Git read failed")
        return completed.stdout
    try:
        require(SECONDS == 120 and CLEANUP_SECONDS == 3, "original owner budgets differ")
        head = git("rev-parse", "HEAD").strip().decode()
        require(head == args.source_head and git("status", "--porcelain", "--untracked-files=all") == b"",
                "original source is not the clean selected commit")
        report["original_source"] = {"path": str(source), "head": head,
                                     "tree": git("rev-parse", "HEAD^{tree}").strip().decode()}
        cold = read_cold_build_inputs(args.cold_report)
        require(cold.sources == current_sources(), "original source and cold domain differ")
        compiler = run.capture(cold.compiler)
        for path, raw in cold.generations:
            require(run.capture(path) == raw == compiler, "original B1/B2/B3 differ")
        report["cold"] = {"path": str(cold.report_path), **pin(run.capture(cold.report_path))}
        report["index"] = {"path": str(cold.location_path), **pin(run.capture(cold.location_path))}
        report["compiler"] = {"path": str(cold.compiler), **pin(compiler)}
        builder = args.source_builder.resolve(strict=True)
        builder_raw = run.capture(builder)
        require(builder_raw == run.capture(args.installed_source_builder),
                "source builder differs from actual installed member")
        report["source_builder"] = {"path": str(builder), **pin(builder_raw)}
        report["installed_source_builder"] = str(args.installed_source_builder)
        table_path = "examples/hia_bootstrap/artifact_page_manifest_tables.hiastd"
        original_table = run.capture(source / table_path)
        table = run.capture(generated / table_path)
        original_records, new_records = records(original_table), records(table)
        require(len(original_records) == 4 and len(new_records) == 5,
                "historical/native Page table domains differ")
        require([r["raw"] for r in original_records] == [r["raw"] for r in new_records[:4]],
                "historical Page records changed")
        old = next(r for r in new_records if (r["mode"], r["role"]) == (3, 0))
        native = next(r for r in new_records if (r["mode"], r["role"]) == (4, 0))
        require((1, 0, 2, 65536, b"") in old["validators"], "historical 64 KiB guard differs")
        sizes = [(b, c) for kind, a, b, c, extra in native["validators"]
                 if kind == 1 and a == 0 and extra == b""]
        require(len(sizes) == 1 and sizes[0][0] == sizes[0][1]
                and 2 <= sizes[0][0] <= 1 << 20, "native exact-extent guard differs")
        extent = sizes[0][0]
        scheduler = run.capture(installation / "schedulers.json")
        page = run.capture(installation / "page/manifest.json")
        require(len(scheduler) == extent, "actual complete scheduler does not match native domain")
        scheduler_record = json.loads(scheduler)
        runtime = scheduler_record["runtime_sha256"]
        require(type(runtime) is dict and all(cold.sources[path] == digest
                                             for path, digest in runtime.items()),
                "actual scheduler source map differs from original cold")
        authority_name = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
        require(run.capture(source / authority_name) == run.capture(generated / authority_name),
                "author's path authority differs from original component fixture")
        authority = json.loads(run.capture(source / authority_name))
        suffixes = {".hepta", ".S", ".s", ".inc", ".hiastd"}
        require(set(runtime) == {p for p in authority["paths"] if Path(p).suffix in suffixes},
                "scheduler native path map was reduced")
        report["authority"] = {"path": str(generated / authority_name),
                               **pin(run.capture(generated / authority_name)),
                               "paths": len(authority["paths"]), "native_runtime_paths": len(runtime)}
        report["original_inputs"] = {"scheduler": pin(scheduler), "page": pin(page)}
        report["tables"] = {"historical": pin(original_table), "native": pin(table),
                            "historical_records_unchanged": True, "native_exact_bytes": extent}
        paths = {
            "source_build_policy.hepta": generated / "examples/hia_bootstrap/source_artifact_page_manifest.hepta",
            "selfhost.hepta": source / "examples/hia_bootstrap/selfhost.hepta",
            "source_build_packer.hepta": source / "examples/hia_bootstrap/source_build_packer.hepta"}
        sources = {name: run.capture(path) for name, path in paths.items()}
        report["compiled_sources"] = {str(path): pin(sources[name]) for name, path in paths.items()}
        row, bundle, err = run.execute(
            "compile-native-domain-page", "component", builder,
            _source_bundle(list(sources.values()), names=tuple(sources)), arguments=("build",))
        run.success_owner(row, 0)
        require(err == b"", "native source builder wrote stderr")
        images = _compiled_sources(bundle, sources)
        require(images["selfhost.hepta"] == compiler, "leaf uses a different compiler")
        run.remember(output / "native-page.sourcekit", bundle)
        row, elf, err = run.execute("pack-native-domain-page", "component", builder, bundle,
                                    arguments=("pack",))
        run.success_owner(row, 0)
        require(err == b"" and elf[:4] == b"\x7fELF", "native Page packing failed")
        executable = run.remember(output / "native-page", elf)
        executable.chmod(0o500)
        report["native_executable"] = pin(elf)

        def expected(raw):
            return encoded(dict(schema="hepta.hia.artifact-page-worker-bundle.v1",
                target="linux-x86_64-lp64", abi="hia-byte-six-argument-v1",
                base_bundle="schedulers.json", base_bundle_sha256=sha256(raw).hexdigest(),
                page_bundle="page/manifest.json", page_bundle_sha256=sha256(page).hexdigest()))
        changed_scheduler = bytearray(scheduler)
        at = scheduler.index(next(iter(runtime.values())).encode())
        changed_scheduler[at] = ord("1") if changed_scheduler[at] == ord("0") else ord("0")
        changed_scheduler = bytes(changed_scheduler)
        changed_page = bytearray(page)
        changed_page[page.index(b"manifest_sha256") + len(b'manifest_sha256": "')] = ord("g")
        changed_table = bytearray(table)
        changed_table[-1] ^= 1
        cases = [
            ("native-complete-original", frame(4, scheduler, page, table), expected(scheduler)),
            ("native-complete-change-is-fully-bound", frame(4, changed_scheduler, page, table),
             expected(changed_scheduler)),
            ("legacy-65536-preserved", frame(3, b" " * 65536, page, table), expected(b" " * 65536)),
            ("legacy-65537-refused", frame(3, b" " * 65537, page, table), None),
            ("legacy-refuses-native-complete", frame(3, scheduler, page, table), None),
            ("native-refuses-legacy-size", frame(4, b" " * 65536, page, table), None),
            ("native-short-by-one", frame(4, scheduler[:-1], page, table), None),
            ("native-long-by-one", frame(4, scheduler + b" ", page, table), None),
            ("native-over-1MiB", frame(4, b" " * ((1 << 20) + 1), page, table), None),
            ("native-page-child-tampered", frame(4, scheduler, bytes(changed_page), table), None),
            ("native-table-tampered", frame(4, scheduler, page, bytes(changed_table)), None),
            ("native-historical-table-refused", frame(4, scheduler, page, original_table), None),
            ("unknown-mode-refused", frame(5, scheduler, page, table), None),
            ("native-frame-truncated", frame(4, scheduler, page, table)[:-1], None),
            ("native-frame-tail", frame(4, scheduler, page, table) + b"x", None),
        ]
        for label, request, wanted in cases:
            rc = 16 if wanted is None else 0
            row, out, err = run.execute(label, "component", executable, request, arguments=("build",))
            run.success_owner(row, rc)
            require(err == b"" and out == (b"" if wanted is None else wanted),
                    "actual native Page result differs: " + label)
            report["cases"].append({"id": label, "expected_returncode": rc,
                                    "input": pin(request), "stdout": pin(out), "passed": True})
            save()
        require(expected(scheduler) != expected(changed_scheduler), "complete input digest not bound")
        run.stable()
        require(git("status", "--porcelain", "--untracked-files=all") == b"",
                "original source changed during qualification")
        report["terminal_inputs_unchanged"] = True
        report["passed"] = True
    except BaseException:
        report["error"] = traceback.format_exc()
    finally:
        save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "generated", "installation", "source-builder",
                 "installed-source-builder", "cold-report", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source-head", required=True)
    args = parser.parse_args()
    result = qualify(args)
    print(json.dumps({"passed": result["passed"], "output": str(args.output),
                      "cases": len(result["cases"]), "commands": len(result["commands"]),
                      "whole_installation_qualified": False, "error": result.get("error")},
                     sort_keys=True))
    raise SystemExit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
