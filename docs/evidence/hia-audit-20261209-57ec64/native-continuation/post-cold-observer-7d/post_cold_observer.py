#!/usr/bin/env python3
"""Admit an existing fixed-7d native cold result, then run the original tail.

This is a NEW external audit observer, not an execution of the original whole
hia_native_cold_chain.main. It never manufactures preparation/build/export
qualification reports. All original cold and tail assertions are retained.
"""
from pathlib import Path
from hashlib import sha1, sha256
from datetime import datetime, timezone
import argparse
import ast
import copy
import json
import os
import re
import stat
import struct
import sys
import traceback


HEAD = "7dffa867f8fa6cea68ecc1eafb373196850c0468"
TREE = "130667e9d57b92df699d141ce003bfbfa786fa96"
PROFILE_PIN = {"bytes": 3927, "sha256": "977f7d059f66be915f7efbab6a5ca845dc201478bed26b896c656387b630c5a6"}
OBSERVER_SCHEMA = "hepta.audit.existing-cold-continuation.v1"


def pin(raw):
    return dict(bytes=len(raw), sha256=sha256(raw).hexdigest())


def git_blob(raw):
    return sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def physical(path):
    s = path.stat(follow_symlinks=False)
    return [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def first_read(path):
    """Load the pinned original reader without first executing its code."""
    assert path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)), str(path)
    before = physical(path)
    assert stat.S_ISREG(before[2]) and before[3] == os.geteuid() and before[4] == 1
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read()
        after = os.fstat(stream.fileno())
    fields = lambda s: [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink,
                        s.st_size, s.st_mtime_ns, s.st_ctime_ns]
    assert before == fields(opened) == fields(after) == physical(path)
    assert len(raw) == before[5]
    return raw


def dump(node):
    return ast.dump(node, annotate_fields=True, include_attributes=False)


def module(nodes):
    return ast.Module(body=copy.deepcopy(nodes), type_ignores=[])


def extract_original(raw, source_name):
    """Select complete contiguous original blocks; alter one input path only."""
    tree = ast.parse(raw, filename=source_name)
    mains = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main"]
    assert len(mains) == 1
    main = mains[0]
    runs = [n for n in main.body if isinstance(n, ast.FunctionDef) and n.name == "run"]
    tries = [n for n in main.body if isinstance(n, ast.Try)]
    assert len(runs) == len(tries) == 1
    body = tries[0].body
    cold_calls = [i for i, n in enumerate(body)
                  if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "cold_raw" for t in n.targets)]
    stops = [i for i, n in enumerate(body)
             if isinstance(n, ast.If) and dump(n.test) == dump(ast.parse("args.stop_after_cold", mode="eval").body)]
    assert len(cold_calls) == len(stops) == 1 and cold_calls[0] < stops[0]
    cold = module(body[cold_calls[0] + 1:stops[0]])
    original_post = module(body[stops[0] + 1:])
    assert isinstance(cold.body[0], ast.Assert)
    assert dump(cold.body[0].test) == dump(ast.parse('regular(cold / "final-cold.json") == cold_raw', mode="eval").body)
    assert isinstance(cold.body[-1], ast.Expr) and isinstance(original_post.body[-1], ast.Expr)
    original_expr = ast.parse('args.build / "bootstrap"', mode="eval").body

    class BootstrapPath(ast.NodeTransformer):
        def __init__(self, reverse=False):
            self.reverse, self.count = reverse, 0

        def visit_BinOp(self, node):
            if not self.reverse and dump(node) == dump(original_expr):
                self.count += 1
                return ast.copy_location(ast.Name(id="bootstrap", ctx=ast.Load()), node)
            return self.generic_visit(node)

        def visit_Name(self, node):
            if self.reverse and node.id == "bootstrap":
                self.count += 1
                return ast.copy_location(copy.deepcopy(original_expr), node)
            return node

    forward = BootstrapPath()
    post = ast.fix_missing_locations(forward.visit(copy.deepcopy(original_post)))
    backward = BootstrapPath(reverse=True)
    reverse = ast.fix_missing_locations(backward.visit(copy.deepcopy(post)))
    assert forward.count == backward.count == 1 and dump(reverse) == dump(original_post)
    run = module(runs)
    assert dump(run.body[0]) == dump(runs[0])
    assert not any(isinstance(n, ast.Name) and n.id == "args" for n in ast.walk(post))
    assert runs[0].args.kwonlyargs[0].arg == "timeout"
    assert dump(runs[0].args.kw_defaults[0]) == dump(ast.Constant(value=360))
    calls = [n for n in ast.walk(post) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "run"]
    call_audit = []
    for call in calls:
        budget = [k.value.value for k in call.keywords if k.arg == "timeout"]
        call_audit.append(dict(label_expression=ast.unparse(call.args[0]), observer_seconds=budget[0] if budget else 360))
    assert call_audit == [
        {"label_expression": "'post-bootstrap'", "observer_seconds": 360},
        {"label_expression": "'ordinary-release'", "observer_seconds": 1830},
        {"label_expression": "'installed-source-rebuild'", "observer_seconds": 1830},
        {"label_expression": "'depot-' + operation", "observer_seconds": 360},
    ]
    blocks = {"run": run, "cold": cold, "post": post}
    audit = dict(
        source_file=source_name,
        source_pin=pin(raw),
        selection="Entire original run function; contiguous cold readback; entire contiguous tail after original stop switch.",
        original_main_executed=False,
        original_startup_and_cold_invocation_executed=False,
        original_preparation_build_export_reports_created=False,
        excluded_original_control_flow="Original fresh-cold startup and stop-after-cold return; neither is an assertion in the admitted cold/tail blocks.",
        sole_tail_change={"before": 'args.build / "bootstrap"', "after": "bootstrap", "occurrences": 1},
        reverse_tail_ast_identical=True,
        blocks={name: dict(ast_sha256=sha256(dump(block).encode()).hexdigest(),
                           top_level_statements=len(block.body),
                           assertion_count=sum(isinstance(n, ast.Assert) for n in ast.walk(block)))
                for name, block in blocks.items()},
        calls=call_audit,
        qualification_wall_limit_seconds=180,
        cleanup_wall_limit_seconds=3,
        ordinary_release_timeout_seconds=1800,
        python=sys.version,
    )
    return blocks, audit


def fixed_inputs(directory, git_manifest_path):
    profile_raw = first_read(directory / "fixed-inputs.json")
    assert pin(profile_raw) == PROFILE_PIN
    profile = json.loads(profile_raw)
    assert profile["schema"] == "hepta.audit.fixed-post-cold-observer-inputs.v1"
    assert profile["head"] == HEAD and profile["tree"] == TREE
    records = {directory / "fixed-inputs.json": (pin(profile_raw), physical(directory / "fixed-inputs.json"))}
    contents = {}
    for name, expected in profile["files"].items():
        path = directory / name
        raw = first_read(path)
        assert pin(raw) == {k: expected[k] for k in ("bytes", "sha256")}
        assert git_blob(raw) == expected["git_blob"]
        contents[name] = raw
        records[path] = (pin(raw), physical(path))
    manifest_raw = first_read(git_manifest_path)
    assert pin(manifest_raw) == profile["git_manifest"]
    original = contents["original_hia_native_cold_chain.py"]
    namespace = {"__name__": "fixed_7d_external_observer", "__file__": str(directory / "original_hia_native_cold_chain.py")}
    exec(compile(original, namespace["__file__"], "exec"), namespace)
    git = namespace["read_json"](manifest_raw)
    assert git["commit"] == HEAD and git["tree"] == TREE and len(git["files"]) == 9501
    for expected in [*profile["files"].values(), *profile["bootstrap"].values()]:
        tracked = git["files"][expected["source_path"]]
        assert tracked["bytes"] == expected["bytes"] and tracked["git_blob"] == expected["git_blob"]
    records[git_manifest_path] = (pin(manifest_raw), physical(git_manifest_path))
    records[Path(__file__).absolute()] = (pin(first_read(Path(__file__).absolute())), physical(Path(__file__).absolute()))
    blocks, audit = extract_original(original, namespace["__file__"])
    return profile, contents, git, namespace, blocks, audit, records


def require_directory(path):
    assert path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)), str(path)
    s = path.stat(follow_symlinks=False)
    assert stat.S_ISDIR(s.st_mode) and s.st_uid == os.geteuid(), str(path)
    assert not stat.S_IMODE(s.st_mode) & 0o022, str(path)


def atomic_json(path, body, *, create_only=False):
    temporary = path.with_name(path.name + ".next")
    raw = (json.dumps(body, indent=2, sort_keys=True) + "\n").encode()
    with temporary.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    if create_only:
        assert not path.exists(), str(path)
    os.replace(temporary, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def source_packet(sources, git):
    packet = bytearray(b"HIASXM01" + struct.pack("<3Q", len(sources), 1, 0))
    for name, digest in sorted(sources.items()):
        name_raw = name.encode("ascii")
        assert re.fullmatch(rb"[A-Za-z0-9_./-]+", name_raw)
        assert all(p not in (b"", b".", b"..", b".git", b"__pycache__") for p in name_raw.split(b"/"))
        packet += struct.pack("<2Q", len(name_raw), git["files"][name]["bytes"]) + bytes.fromhex(digest) + name_raw
    return bytes(packet)


def main():
    if sys.flags.optimize:
        raise RuntimeError("Assertions must remain enabled; do not invoke Python with -O/-OO.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--git-manifest", type=Path, required=True)
    parser.add_argument("--check-reuse-only", action="store_true", help="Static input/AST check only; execute no native command and claim no native PASS.")
    for name in ("native-source", "bootstrap", "toolchain", "cold", "cold-stdout", "cold-stderr", "cold-trace", "cold-execution-record", "output"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--stop-after-cold-admission", action="store_true", help="Still admit all 60 phases and complete evidence, then stop without constructing a new post-bootstrap.")
    args = parser.parse_args()
    directory = Path(__file__).absolute().parent
    profile, contents, git, namespace, blocks, audit, fixed_records = fixed_inputs(directory, args.git_manifest)
    if args.check_reuse_only:
        print(json.dumps(dict(schema="hepta.audit.original-readback-reuse-check.v1", static_reuse_check_passed=True,
                              native_commands_executed=0, native_qualification_claimed=False, audit=audit), indent=2, sort_keys=True))
        return
    for name in ("native_source", "bootstrap", "toolchain", "cold", "cold_stdout", "cold_stderr", "cold_trace", "cold_execution_record", "output"):
        assert getattr(args, name) is not None and getattr(args, name).is_absolute(), name
    native_source, bootstrap, toolchain, cold, output = (getattr(args, n) for n in ("native_source", "bootstrap", "toolchain", "cold", "output"))
    for path in (native_source, bootstrap, toolchain, cold):
        require_directory(path)
    require_directory(output.parent)
    assert not output.exists() and not output.is_symlink()
    assert not any(output.is_relative_to(p) or p.is_relative_to(output) for p in (native_source, bootstrap, toolchain, cold, directory))
    assert not any(p.is_relative_to(native_source) for p in (directory, args.git_manifest, args.cold_execution_record, args.cold_stdout, args.cold_stderr, args.cold_trace))
    output.mkdir(mode=0o700, exist_ok=False)
    report = dict(schema=OBSERVER_SCHEMA, passed=False, status="ADMITTING_EXISTING_COLD", source_head=HEAD, source_tree=TREE,
                  native_source=str(native_source), bootstrap=str(bootstrap), toolchain=str(toolchain), cold_storage=str(cold),
                  qualification_scope="New external observer: existing physical cold admission and, if requested, original native tail.",
                  original_whole_cold_chain_main_executed=False,
                  original_preparation_build_export_reports={name: {"status": "MISSING_NOT_EXECUTED_BY_THIS_ROUTE", "created_by_observer": False}
                                                            for name in ("preparation/report.json", "build/qualification.json", "export/qualification.json")},
                  whole_cold_qualified=False, whole_native_delivery_qualified=False, whole_stack_rewritten_in_hia=False,
                  production_activated=False, installed_whole_source_rebuild_passed=False,
                  native_product_construction_installation_and_rebuild=False,
                  qualification_wall_limit_seconds=180, cleanup_wall_limit_seconds=3, ordinary_release_timeout_seconds=1800,
                  resource_observation_affects_admission=False, commands=[], started_utc=datetime.now(timezone.utc).isoformat(),
                  driver=dict(path=str(Path(__file__).absolute()), **pin(first_read(Path(__file__).absolute()))),
                  original_reader_reuse=audit, fixed_profile=PROFILE_PIN, fixed_git_manifest=profile["git_manifest"])

    def save():
        atomic_json(output / "qualification.json", report)

    save()
    regular, read_json = namespace["regular"], namespace["read_json"]
    records = dict(fixed_records)

    def capture(path, maximum=67108864, *, mode=None):
        raw = regular(path, maximum, mode=mode)
        current = (pin(raw), physical(path))
        if path in records:
            assert records[path] == current, str(path)
        else:
            records[path] = current
        return raw

    try:
        contract_path = native_source / profile["support_contract"]["path"]
        contract_raw = capture(contract_path, mode=0o400)
        assert pin(contract_raw) == {k: profile["support_contract"][k] for k in ("bytes", "sha256")}
        contract = read_json(contract_raw)
        sources = dict(contract["source_identity"]["files"])
        assert len(sources) == 1910 and profile["support_contract"]["path"] not in sources
        sources[profile["support_contract"]["path"]] = sha256(contract_raw).hexdigest()
        native = contract["native_cold_qualification"]
        assert native["schema"] == "hepta.hia.selfhost-cold-replay.v2"
        assert native["qualification_wall_limit_seconds"] == 180 and native["cleanup_wall_limit_seconds"] == 3
        assert len(native["phase_plan_catalog"]) == 60

        def check_sources():
            for name, digest in sources.items():
                path = native_source / name
                raw = capture(path, mode=0o400)
                assert sha256(raw).hexdigest() == digest, name
                tracked = git["files"][name]
                assert len(raw) == tracked["bytes"] and git_blob(raw) == tracked["git_blob"], name
                assert raw[:4] != b"\x7fELF" and path.suffix.lower() not in (".py", ".pyc", ".rs", ".flat", ".so", ".o", ".elf", ".whl")
            actual = set()
            for path in native_source.rglob("*"):
                assert not path.is_symlink(), str(path)
                if path.is_dir():
                    require_directory(path)
                else:
                    actual.add(path.relative_to(native_source).as_posix())
            assert actual == set(sources)
            assert {p.name for p in bootstrap.iterdir()} == set(profile["bootstrap"])
            for path, (expected, witness) in list(records.items()):
                if path.is_relative_to(native_source):
                    continue  # Every source above was just fully reread and witnessed.
                assert physical(path) == witness, str(path)
                assert pin(regular(path, expected["bytes"])) == expected, str(path)

        check_sources()
        for name, expected in profile["bootstrap"].items():
            raw = capture(bootstrap / name, mode=0o500)
            assert pin(raw) == {k: expected[k] for k in ("bytes", "sha256")}
            assert git_blob(raw) == expected["git_blob"]
        expected_source_manifest = source_packet(sources, git)
        assert namespace["manifest"](expected_source_manifest) == {
            n: dict(bytes=git["files"][n]["bytes"], sha256=h) for n, h in sources.items()}
        sm = capture(toolchain / "source.manifest.hiasxm", 1048576)
        tm = capture(toolchain / "toolchain.manifest.hiasxm", 1048576)
        build_receipt = capture(toolchain / "build.receipt", 128)
        pre_plan = read_json(contents["pre-build-plan.json"])
        installed = {r["path"]: r for r in pre_plan["publications"] if r["flags"] == 1}
        assert len(pre_plan["stages"]) == 7 and pre_plan["maximum_stage_imports"] <= 64
        assert len(build_receipt) == 128 and build_receipt[:8] == b"HIATBOK1"
        assert struct.unpack_from("<7Q", build_receipt, 8) == (1, 7, len(sources), len(installed), len(sm), len(tm), 0)
        assert sm == expected_source_manifest
        assert build_receipt[64:96] == sha256(sm).digest() and build_receipt[96:128] == sha256(tm).digest()
        tool_rows = namespace["manifest"](tm)
        assert set(tool_rows) == set(installed)
        for name, expected in tool_rows.items():
            assert pin(capture(toolchain / name, mode=installed[name]["mode"])) == expected, name
        assert capture(toolchain / "hia-cold-build") == capture(bootstrap / "hia-cold-build")
        report["construction_input_readback"] = dict(
            scope="Physical constructor receipt/manifests/member bytes and modes only; original preparation/build/export harness reports remain absent.",
            source_manifest=pin(sm), tool_manifest=pin(tm), receipt=pin(build_receipt), installed_count=len(tool_rows))
        post_plan_raw = contents["post-build-plan.json"]
        post_plan, release_format = namespace["admit_release_plan"](post_plan_raw, pin(post_plan_raw), "auto")
        assert release_format == "collection" and len(post_plan["stages"]) == 1 and post_plan["maximum_stage_imports"] <= 64
        report["release_format"] = release_format
        report["release_profile_basis"] = dict(path=str(directory / "post-build-plan.json"), **pin(post_plan_raw), requested="auto", declared=release_format)
        cold_record_raw = capture(args.cold_execution_record)
        cold_record = read_json(cold_record_raw)
        assert cold_record["schema"] == "hepta.audit.native-entry-execution.v1"
        assert cold_record["source_head"] == HEAD and cold_record["source_tree"] == TREE
        assert cold_record["label"] == "full-cold"
        expected_argv = list(map(str, [toolchain / "hia-cold", "--source", native_source, "--output", cold,
                                      "--toolchain", toolchain, "--bundle", toolchain / "cold-bundle.hiadat"]))
        expected_trace_argv = ["/usr/bin/strace", "-D", "-f", "--seccomp-bpf", "-e", "trace=execve,execveat", "-o", str(args.cold_trace), "--", *expected_argv]
        assert cold_record["argv"] == expected_argv and cold_record["trace_argv"] == expected_trace_argv
        assert type(cold_record["returncode"]) is int and cold_record["returncode"] == 0
        assert cold_record["observed_entry_process_terminal"] is True and cold_record["observer_timeout"] is False
        assert type(cold_record["observer_timeout_seconds"]) is int and cold_record["observer_timeout_seconds"] == 360
        assert type(cold_record["observer_cleanup_seconds"]) is int and cold_record["observer_cleanup_seconds"] == 3
        assert type(cold_record["elapsed_ns"]) is int and cold_record["elapsed_ns"] > 0
        cold_raw = capture(args.cold_stdout)
        cold_stderr = capture(args.cold_stderr)
        cold_trace = capture(args.cold_trace, args.cold_trace.stat(follow_symlinks=False).st_size)
        for name, path, raw in (("stdout", args.cold_stdout, cold_raw), ("stderr", args.cold_stderr, cold_stderr), ("trace", args.cold_trace, cold_trace)):
            assert cold_record[name] == dict(path=str(path), **pin(raw)), name
        assert not cold_stderr
        trace_text = cold_trace.decode("utf-8")
        execs = [line for line in trace_text.splitlines() if re.search(r"(?:^|\s)execve\(", line)]
        assert len(execs) == 1 and str(toolchain / "hia-cold") in execs[0], execs
        assert all("execveat(" not in line or "AT_EMPTY_PATH" in line or "<unfinished ...>" in line for line in trace_text.splitlines())
        assert capture(cold / "final-cold.json") == cold_raw
        report["existing_cold_execution"] = dict(record=dict(path=str(args.cold_execution_record), **pin(cold_record_raw)),
                                                  original_record=cold_record, native_descendants_only=True, execve=1,
                                                  execveat=trace_text.count("execveat("))
        check_sources()
        atomic_json(output / "input-witnesses.json", {str(p): dict(**expected, physical_identity=witness) for p, (expected, witness) in records.items()}, create_only=True)
        namespace.update(native_source=native_source, source=native_source, head=HEAD, sources=sources,
                         contract=contract, native=native, toolchain=toolchain, cold=cold, cold_raw=cold_raw,
                         output=output, bootstrap=bootstrap, expected_source_manifest=expected_source_manifest,
                         post_plan=post_plan, collection_mode=True, release_format=release_format,
                         package_limit=namespace["COLLECTION_LIMIT"], installer_name="hia-release-set",
                         report=report, save=save, check_sources=check_sources, cold_storage=None)
        exec(compile(blocks["run"], str(directory / "original_hia_native_cold_chain.py"), "exec"), namespace)
        exec(compile(blocks["cold"], str(directory / "original_hia_native_cold_chain.py"), "exec"), namespace)
        assert report["whole_cold_qualified"] is True and len(report["phases"]) == 60
        cold_admission = copy.deepcopy(report)
        cold_admission.update(schema="hepta.audit.existing-cold-admission.v1", passed=True, status="EXISTING_COLD_FULL_60_PHASE_READBACK_PASS",
                              qualification_scope="Complete existing cold physical readback under fixed original reader; no new cold execution or original whole harness claim.",
                              completed_utc=datetime.now(timezone.utc).isoformat())
        atomic_json(output / "cold-admission.json", cold_admission, create_only=True)
        report["cold_admission_checkpoint"] = dict(path=str(output / "cold-admission.json"), **pin(first_read(output / "cold-admission.json")))
        if args.stop_after_cold_admission:
            report.update(passed=True, status="EXISTING_COLD_FULL_60_PHASE_READBACK_PASS",
                          remaining_scope="Post-bootstrap, release, install, installed rebuild, wheel/default-hook, whole Worker and actual installed MCP are separate gates.",
                          completed_utc=datetime.now(timezone.utc).isoformat())
            save()
            return
        assert Path("/usr/bin/strace").is_file() and os.access("/usr/bin/strace", os.X_OK), "Original tracing dependency is required; trace checks are never skipped."
        report["status"] = "RUNNING_ORIGINAL_NATIVE_TAIL"
        save()
        exec(compile(blocks["post"], str(directory / "original_hia_native_cold_chain.py"), "exec"), namespace)
        assert report["passed"] is True and report["installed_whole_source_rebuild_passed"] is True
        report.update(status="EXISTING_COLD_AND_ORIGINAL_TAIL_PASS", completed_utc=datetime.now(timezone.utc).isoformat())
        save()
    except BaseException:
        report.update(passed=False, status="FAILED", error=traceback.format_exc(), completed_utc=datetime.now(timezone.utc).isoformat())
        save()
        raise


if __name__ == "__main__":
    main()
