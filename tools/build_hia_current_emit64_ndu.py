"""Construct the synchronized-base NDU source successor without cold qualification.

The three named current sources are read physically. The complete retained v99
contract remains an input, never a fabricated current receipt. The original
21-role, five-product and eight-publication boundaries, native pack comparisons
and 120/180 second component limits remain enforced. This development observer
does not modify source, install products, or grant whole-release acceptance.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import gzip
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import time
import traceback
from types import FunctionType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

SOURCE_BASE = '62e2f964eee0d70fad1e8008377222e1eb5da619'
OWNED_PATHS = frozenset(("tools/build_hia_current_emit64_ndu.py",))
RANK = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
PREDECESSOR = "docs/hia_current_composition_ndu_evidence/predecessor-contract.json"
PREVIOUS = {"bytes": 18012, "sha256": "e97cb10f04a6eaf8e715d19c7f36b57305fce187688957f25af1a6a0bbae3630"}
SOURCE_CHANGES = {'examples/hia_bootstrap/core_admission.hepta': {'bytes': 449947,
                                                 'sha256': '43bc2e8bb490f50327427b760d0ffd5d4367cbc286bd1080e1f266ef8be5d8e3'},
 'examples/hia_bootstrap/json_canonical.hepta': {'bytes': 113760,
                                                 'sha256': 'a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092'},
 'examples/hia_bootstrap/selfhost.hepta': {'bytes': 477501,
                                           'sha256': '18382c05e9ec42e0fdad06f03be6c4aacfd164dbd190b0a6b8a35a11df93dd23'}}
SELFHOST = "examples/hia_bootstrap/selfhost.hepta"
ROOT_RECEIPT = {'bytes': 1933, 'sha256': '08071317c377e5dfaff2defd9d2532787f8cf238b87db13fcd8afb47868e11c4'}
AUTHORITY = {'bytes': 115470, 'sha256': '4d7df54ab5947f0a41b29fc1d3198080ee245e3020aad0b48688f5e36be847d3'}
CHANGED_PRODUCTS = frozenset(("normalizer", "proof", "context"))


def require(condition, message):
    if not condition:
        raise ValueError("current NDU source preparation: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def source_declaration(previous_raw, sources):
    """Declare new physical inputs; old products remain comparison constraints."""
    require(pin(previous_raw) == PREVIOUS, "complete retained v99 contract differs")
    old = json.loads(previous_raw)
    require(canonical(old) == previous_raw, "retained contract encoding differs")
    require(type(sources) is dict and len(sources) == 89
            and set(sources) == set(old["source_files"]), "complete 89-source domain differs")
    changed = set()
    for name, expected in old["source_files"].items():
        actual = pin(sources[name])
        if name in SOURCE_CHANGES:
            require(actual == SOURCE_CHANGES[name], "declared complete current source differs: " + name)
        else:
            require(actual["sha256"] == expected, "undeclared physical source changed: " + name)
        if actual["sha256"] != expected:
            changed.add(name)
    require(changed == set(SOURCE_CHANGES), "exact three-source successor differs")
    current = deepcopy(old)
    current["source_files"] = {name: sha256(sources[name]).hexdigest() for name in old["source_files"]}
    return current


def _identity(value, ceiling):
    require(type(value) is dict and set(value) == {"bytes", "sha256"}
            and type(value["bytes"]) is int and 0 < value["bytes"] <= ceiling
            and type(value["sha256"]) is str and len(value["sha256"]) == 64
            and all(c in "0123456789abcdef" for c in value["sha256"]),
            "complete bounded product identity required")
    return dict(value)


def successor_contract(previous_raw, sources, compiler, builder, products, records, roles):
    """Declare observed identities before two complete original constructions."""
    current = source_declaration(previous_raw, sources)
    old = json.loads(previous_raw)
    require(type(products) is dict and set(products) == set(old["products"]),
            "complete five-product inventory differs")
    proposed = {name: _identity(value, 16 << 20) for name, value in products.items()}
    changed = {name for name, value in proposed.items()
               if value != {key: old["products"][name][key] for key in ("bytes", "sha256")}}
    require(changed == CHANGED_PRODUCTS, "undeclared complete NDU product change")
    require(roles == old["rank_roles"] and len(roles) == 21,
            "all 21 retained complete rank roles must match actual construction")
    require(type(records) is bytes and len(records) == 192, "complete immutable identity records differ")
    expected_records = b"".join(struct.pack("<8sQQ32sQ", b"HIANKI01", kind,
        proposed[name]["bytes"], bytes.fromhex(proposed[name]["sha256"]), 0)
        for kind, name in ((0, "normalizer"), (1, "proof"), (3, "threshold")))
    require(records == expected_records, "immutable records are not the complete declared products")
    compiler = _identity(compiler, 1 << 20)
    builder = _identity(builder, 1 << 20)
    current["predecessor_contract_sha256"] = PREVIOUS["sha256"]
    current["current_construction"].update(
        compiler=compiler, source_builder=builder, normalizer=proposed["normalizer"])
    current["context_construction"].update(context=proposed["context"], immutable_records=pin(records))
    for name in sorted(CHANGED_PRODUCTS):
        current["products"][name].update(proposed[name])
    current["qualification_scope"] = (
        "Current three-source development construction only. Current source, compiler, builder and "
        "three dependent product identities are explicitly bound. No historical, cold, ordinary release, "
        "installation, wheel or Worker qualification is transferred.")
    require(set(current) == set(old), "contract field inventory differs")
    for key in ("schema", "rank_roles", "native_protocols", "source_kit_transport"):
        require(current[key] == old[key], "independent retained boundary changed: " + key)
    for key in ("packer", "payload", "policy", "required_exact_constructions"):
        require(current["context_construction"][key] == old["context_construction"][key],
                "retained context component changed: " + key)
    for key in ("private_sha", "domain", "required_independent_constructions", "required_native_pack_calls"):
        require(current["current_construction"][key] == old["current_construction"][key],
                "retained construction boundary changed: " + key)
    return current


def git_read(root, *args):
    env = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
           "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.check_output(["/usr/bin/git", "--no-replace-objects", "-C", str(root), *args],
                                   env=env, timeout=30)


def ordinary_read(path):
    path = Path(path)
    require(path.is_absolute() and all(not part.is_symlink() for part in (path, *path.parents)),
            "physical input contains a symlink: " + str(path))
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
            "ordinary unaliased physical input required: " + str(path))
    raw = path.read_bytes()
    after = path.lstat()
    stamp = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mode, s.st_nlink, s.st_mtime_ns, s.st_ctime_ns)
    require(stamp(before) == stamp(after), "physical input changed during capture: " + str(path))
    return raw, after


def source_snapshot(root, expected_head, *, reference_files=None, strict=True):
    """Read every original Git member, including after a failed construction."""
    root = Path(root)
    rows, errors = [], []
    if reference_files is None:
        members = []
        entries = git_read(root, "ls-tree", "-r", "-z", "--full-tree", expected_head).split(b"\0")
        for entry in entries:
            if entry:
                metadata, name = entry.split(b"\t", 1)
                mode, kind, expected = metadata.decode().split()
                members.append((name.decode(), mode, kind, expected))
    else:
        members = [(row["path"], row["expected_mode"], "blob", row["expected_git_blob"])
                   for row in reference_files]
    for name, mode, kind, expected in members:
        row = {"path": name, "expected_mode": mode, "expected_git_blob": expected}
        try:
            require(kind == "blob" and mode in ("100644", "100755"), "unsupported source member")
            raw, info = ordinary_read(root / name)
            actual = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            actual_mode = "100755" if stat.S_IMODE(info.st_mode) == 0o755 else (
                "100644" if stat.S_IMODE(info.st_mode) == 0o644 else oct(stat.S_IMODE(info.st_mode)))
            row.update(mode=actual_mode, git_blob=actual, **pin(raw))
            require(actual == expected and actual_mode == mode, "physical source differs from Git")
        except BaseException as error:
            row["error"] = type(error).__name__ + ": " + str(error)
            errors.append({"path": name, "error": row["error"]})
        rows.append(row)
    state = {}
    for key, command in (
        ("head", ("rev-parse", "HEAD")), ("tree", ("rev-parse", "HEAD^{tree}")),
        ("index", ("ls-files", "--stage", "-z")), ("status", ("status", "--porcelain=v1")),
        ("unknown", ("ls-files", "--others", "-z")),
    ):
        try:
            raw = git_read(root, *command)
            state[key] = pin(raw) if key == "index" else raw.decode().strip() if key in ("head", "tree") else raw.decode()
        except BaseException as error:
            state[key] = {"error": type(error).__name__ + ": " + str(error)}
            errors.append({"state": key, "error": state[key]["error"]})
    if state.get("head") != expected_head or state.get("status") != "" or state.get("unknown") != "":
        errors.append({"state": "closed_source", "error": "HEAD, index or unknown source inventory differs"})
    result = {"schema": "hepta.audit.current-ndu-source-snapshot.v1",
              "reference": expected_head, "files": rows, "state": state, "errors": errors,
              "all_original_members_attempted": True}
    if strict:
        require(not errors, "source snapshot failed: " + json.dumps(errors[:3], sort_keys=True))
    return result


def source_modification(before, after):
    """Separate a witnessed difference from an incomplete terminal observation."""
    if before is None or after is None:
        return None
    previous = {row["path"]: row for row in before["files"]}
    for row in after["files"]:
        old = previous.get(row["path"])
        if old is not None:
            for key in ("git_blob", "mode"):
                if type(old.get(key)) is str and type(row.get(key)) is str and old[key] != row[key]:
                    return True
    for key in ("head", "tree", "index", "unknown"):
        old = before["state"].get(key)
        current = after["state"].get(key)
        comparable = (type(old) is str and type(current) is str) if key != "index" else (
            type(old) is dict and type(current) is dict
            and set(old) == set(current) == {"bytes", "sha256"})
        if comparable and old != current:
            return True
    if before == after and not after["errors"]:
        return False
    return None


def finalize_capture(root, expected_head, before, captured, output, report,
                     original_error, loaded_sources, save):
    """Complete failure-path observations without replacing the original error."""
    errors = []

    def record(stage, error):
        errors.append({"stage": stage, "error": type(error).__name__ + ": " + str(error)})

    try:
        loaded_sources()
    except BaseException as error:
        record("loaded-source", error)
    after = None
    try:
        after = source_snapshot(root, expected_head,
                                reference_files=None if before is None else before["files"], strict=False)
        after_raw = canonical(after)
        report["source_after"] = {"files": len(after["files"]), "errors": len(after["errors"]), **pin(after_raw)}
        report["source_unchanged"] = before is not None and before == after and not after["errors"]
        if after["errors"] or not report["source_unchanged"]:
            record("source-comparison", ValueError("complete source/HEAD/index observation differs or no admitted baseline"))
        try:
            (Path(output) / "SOURCE_AFTER.json").write_bytes(after_raw)
        except BaseException as error:
            record("source-after-save", error)
    except BaseException as error:
        report["source_unchanged"] = False
        record("source-after", error)

    report["source_modified"] = source_modification(before, after)
    observations = []
    for path, expected in sorted(captured.items()):
        row = {"path": str(path), "before": pin(expected)}
        try:
            actual, _ = ordinary_read(path)
            row["after"] = pin(actual)
            require(actual == expected, "terminal captured bytes differ: " + str(path))
        except BaseException as error:
            row["error"] = type(error).__name__ + ": " + str(error)
            record("captured-input:" + str(path), error)
        observations.append(row)
    report["captured_inputs"] = {str(path): pin(raw) for path, raw in sorted(captured.items())}
    report["postflight"] = {
        "source_before_established": before is not None,
        "all_original_source_members_attempted": after is not None and after["all_original_members_attempted"],
        "all_captured_inputs_attempted": True,
        "captured_inputs": observations,
        "captured_inputs_unchanged": all("error" not in row for row in observations),
        "after_errors": errors,
        "original_error_preserved": original_error is not None,
    }
    report["passed"] = (original_error is None and report.get("construction_completed") is True
                        and not errors and report.get("source_unchanged") is True)
    try:
        save()
    except BaseException as error:
        report["passed"] = False
        record("final-evidence-save", error)
        if original_error is None:
            raise
        # A failed filesystem cannot carry its own new receipt. Keep the initial
        # exception and make this additional observation visible on the stream.
        try:
            print("NDU_POSTFLIGHT_SAVE_ERROR", type(error).__name__, str(error), file=sys.stderr, flush=True)
        except BaseException:
            pass
    if original_error is None:
        require(report["passed"], "complete terminal source/capture observation failed")


def build(source_root, root_receipt, output, expected_head):
    root = Path(source_root).resolve(strict=True)
    output = Path(output).absolute()
    require(root == ROOT and not output.is_relative_to(root), "selected executing source/output differs")
    require(type(expected_head) is str and len(expected_head) == 40
            and all(c in "0123456789abcdef" for c in expected_head), "exact source commit required")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    (output / "tmp").mkdir(mode=0o700)
    os.environ["TMPDIR"] = str(output / "tmp")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.dont_write_bytecode = True

    started = time.monotonic()
    phase, deadline = "admission", time.monotonic() + 180
    calls, captured = [], {}
    cas = output / "native-cas"
    cas.mkdir(mode=0o700)
    report = {
        "schema": "hepta.hia.current-composition-ndu-development.v1",
        "scope": "DEVELOPMENT_CONSTRUCTION_ONLY", "passed": False,
        "source_head": expected_head, "whole_cold_qualified": False,
        "whole_native_release_qualified": False, "installed_release_qualified": False,
        "worker_qualified": False, "historical_qualification_reused": False,
        "original_call_seconds": 120, "original_component_seconds": 180,
        "original_flat_observation_seconds": 20, "original_seed_call_seconds": 30,
        "phases": [], "products": [],
    }
    before = None
    original_error = None

    def git(*args):
        return git_read(root, *args)

    def take(path):
        path = Path(path)
        raw, _ = ordinary_read(path)
        require(path not in captured or captured[path] == raw, "captured input changed: " + str(path))
        captured[path] = raw
        return raw

    def source(name):
        if not name.startswith(("examples/", "tools/", "docs/", "hepta/")):
            name = "examples/hia_bootstrap/" + name
        require(not Path(name).is_absolute() and ".." not in Path(name).parts, "invalid source member")
        return take(root / name)

    def loaded_sources():
        for name, module in tuple(sys.modules.items()):
            filename = getattr(module, "__file__", None)
            if not filename:
                continue
            path = Path(filename).resolve()
            selected = name == "__main__" or name.split(".", 1)[0] in ("tools", "hepta", "tests")
            if selected:
                require(path.is_relative_to(root) and path.suffix == ".py", "loaded source is outside selected root: " + name)
                take(path)

    def retain(raw):
        row = pin(raw)
        target = cas / (row["sha256"] + ".gz")
        if target.exists():
            require(gzip.decompress(target.read_bytes()) == raw, "CAS collision")
        else:
            with target.open("xb") as stream:
                stream.write(gzip.compress(raw, compresslevel=1, mtime=0))
        return row

    def save():
        report.update(seconds=time.monotonic() - started, native_calls=len(calls))
        (output / "report.json").write_bytes(canonical(report))
        (output / "native-calls.json").write_bytes(canonical(calls))

    def remaining():
        left = deadline - time.monotonic()
        require(left > 0, "original component deadline reached")
        return left

    def begin(name):
        nonlocal phase, deadline
        phase, deadline = name, time.monotonic() + 180
        print("BEGIN_CURRENT_NDU_PREPARATION", name, flush=True)

    def finish():
        left = remaining()
        report["phases"].append({"name": phase, "passed": True, "seconds": 180 - left,
                                 "original_limit_seconds": 180})
        save()

    def native(program, operation, wire):
        loaded_sources()
        row = {"ordinal": len(calls), "phase": phase, "operation": operation,
               "program": retain(program), "input": retain(wire), "status": "intent"}
        calls.append(row)
        save()
        start = time.monotonic()
        call_error = None
        try:
            result = source_build._run_captured(program, operation, wire, output, timeout=min(120, remaining()))
            row.update(status="returned", returncode=result.returncode,
                       stdout=retain(result.stdout), stderr=retain(result.stderr))
            require(result.returncode == 0 and result.stderr == b"" and result.stdout,
                    "native component call refused at ordinal " + str(row["ordinal"]))
            remaining()
        except BaseException as error:
            call_error = error
            row.update(status="exception", error=type(error).__name__ + ": " + str(error))
            for key in ("stdout", "stderr"):
                raw = getattr(error, key, None)
                if type(raw) is bytes:
                    try:
                        row[key] = retain(raw)
                    except BaseException as retention_error:
                        row[key + "_retention_error"] = type(retention_error).__name__ + ": " + str(retention_error)
            raise
        finally:
            row["seconds"] = time.monotonic() - start
            try:
                save()
            except BaseException as save_error:
                row["save_error"] = type(save_error).__name__ + ": " + str(save_error)
                if call_error is None:
                    raise
        return result

    def call(program, operation, wire):
        return native(program, operation, wire).stdout

    def new_builds(declaration=None):
        def capture_sources(named):
            return {alias: take(declaration) if name == RANK and declaration is not None
                    else source(name) for alias, name in named.items()}

        def compile_sources(named):
            raw = capture_sources(named)
            frame = call(seed, "sources", source_build._named_source_request(raw))
            return frame, source_build._compiled_sources(frame, raw), raw
        return NativeReleaseSources(seed, compile_sources, capture_sources, call)

    def compile_flat(directory, label, compiler_path, raw, fill=0):
        require(remaining() >= 20, "insufficient time for the original flat observation")
        loaded_sources()
        compiler_raw = take(compiler_path)
        path, receipt = qualification.compile_stage(directory, label, compiler_path, raw, workspace_fill=fill)
        image = take(path)
        source_build._check_compile_receipt(receipt, compiler=compiler_raw, source=raw, produced=image)
        remaining()
        report.setdefault("compile_receipts", []).append({"label": label, "receipt": receipt})
        save()
        return path, image

    try:
        require(git("rev-parse", "HEAD").decode().strip() == expected_head, "source HEAD differs")
        report["source_tree"] = git("rev-parse", "HEAD^{tree}").decode().strip()
        changed = set(git("diff", "--name-only", "--no-renames", SOURCE_BASE, "HEAD", "--").decode().splitlines())
        require(changed == OWNED_PATHS, "source successor changes paths outside its one owned constructor")
        report["source_base"] = SOURCE_BASE
        before = source_snapshot(root, expected_head)
        (output / "SOURCE_BEFORE.json").write_bytes(canonical(before))
        report["source_before"] = {"files": len(before["files"]), **pin(canonical(before))}
        from tools import hia_native_cold_preseed as preseed
        from tools import build_hia_source_build as source_build
        from tools import qualify_hia_selfhost as qualification
        from tools.build_hia_native_store_release import NativeReleaseSources
        from tools.build_hia_core_static import source_constructor
        from tools.build_hia_nominal_constructor import TRANSPORT_ROLES
        from tools.build_hia_ndu_constructor_successor import discover_rank
        from tools.hia_ndu_rank_release import stage_ndu_rank, PUBLIC_PRODUCTS, PUBLIC_CONTRACT_PRODUCT
        from tools.hia_ndu_evaluator_release import stage_ndu_evaluator
        from tools.generate_hia_source_build import PACK_MAGIC, ROLE_NAMES
        authority_raw = source("docs/HIA_NATIVE_SOURCE_AUTHORITY.json")
        require(pin(authority_raw) == AUTHORITY and len(json.loads(authority_raw)["paths"]) == 1920,
                "complete current 1920-source authority differs")
        previous_raw = source(PREDECESSOR)
        require(pin(previous_raw) == PREVIOUS, "complete retained v99 contract differs")
        previous = json.loads(previous_raw)
        current_sources = {name: source(name) for name in previous["source_files"]}
        discovery = source_declaration(previous_raw, current_sources)
        (output / "predecessor-contract.json").write_bytes(previous_raw)
        (output / "discovery-source-declaration.json").write_bytes(canonical({
            "schema": "hepta.hia.ndu-development-source-comparison.v1",
            "qualification_claimed": False, "release_contract": False,
            "retained_product_constraints_with_current_inputs": discovery,
        }))
        receipt_raw = take(root_receipt)
        require(pin(receipt_raw) == ROOT_RECEIPT, "complete original seven-root input receipt differs")
        initial_roots = json.loads(receipt_raw)["bootstrap"]
        require(tuple(row["name"] for row in initial_roots) == preseed.ROOT_NAMES,
                "complete seven-root inventory differs")
        for row in initial_roots:
            path = Path(row["path"])
            require(pin(take(path)) == {key: row[key] for key in ("bytes", "sha256")}
                    and stat.S_IMODE(path.stat().st_mode) == 0o500,
                    "complete original root bytes/mode differ: " + row["name"])
        require(qualification.NATIVE_OBSERVER is None and qualification.NATIVE_LINKED_OBSERVER is None
                and qualification._RELEASE_FLAT_OBSERVER.get() is None,
                "unrequested global or context observer selection")
        report.update(predecessor_contract=PREVIOUS, source_domain=89, unchanged_source_count=86,
                      changed_sources=SOURCE_CHANGES, root_receipt=pin(receipt_raw))
        loaded_sources()
        begin("independent-native-compiler")
        boot = preseed.Builder(root, output / "compiler-bootstrap", root_receipt)
        boot.record.update(purpose="INDEPENDENT_COMPILER_B0_ONLY", partial_construction=True,
                           complete_entry_tool_preseed_executed=False)
        boot.save()
        original_invoke = boot.invoke

        def limited_seed(label, executable, raw, arguments=(), timeout=30):
            require(type(timeout) in (int, float) and 0 < timeout <= 30, "seed call budget differs")
            loaded_sources()
            take(executable)
            body = original_invoke(label, executable, raw, arguments, timeout=min(timeout, remaining()))
            take(executable)
            remaining()
            return body

        boot.invoke = limited_seed
        require(boot.profile("selfhost") == "word", "current compiler seed profile differs")
        first = boot.flat("selfhost")
        b0 = boot.publish("B0.flat", first, executable=False, inventory=False)
        generations = []
        compiler_path = b0
        compiler = first
        for number, fill in ((1, 0), (2, 0x5a), (3, 0)):
            compiler_path, compiler = compile_flat(output, "B" + str(number), compiler_path,
                                                   current_sources[SELFHOST], fill)
            generations.append(pin(compiler))
        require(generations[0] == generations[1] == generations[2],
                "three complete compiler generations differ")
        report["compiler_generations"] = generations
        report["compiler"] = pin(compiler)
        report["independent_seed_invocations"] = len(boot.record["invocations"])
        report["independent_seed_report"] = pin((output / "compiler-bootstrap/report.json").read_bytes())
        finish()

        begin("native-source-builder")
        source_raw = {name: source(name) for name in source_build.SOURCES[:3]}
        images = {}
        for label, name in (("policy", source_build.SOURCES[0]), ("packer", source_build.SOURCES[2])):
            images[label] = compile_flat(output, "source-" + label, compiler_path, source_raw[name])
        policy, packer = images["policy"][1], images["packer"][1]
        frame = struct.pack("<4Q", PACK_MAGIC, len(policy), len(compiler), len(packer)) + policy + compiler + packer
        require(len(frame) <= qualification.CAPACITY and remaining() >= 20, "source pack admission or time bound")
        pack_receipt, packed = qualification.invoke(output, "source-bootstrap-pack", images["packer"][0], frame)
        seed = source_build._check_pack_output(pack_receipt, packed, artifact=packer, source=frame)
        remaining()
        require(call(seed, "compile", current_sources[SELFHOST]) == compiler, "source builder compiler differs")
        wire = source_build._source_bundle([source_raw[name] for name in source_build.SOURCES[:3]])
        selected_sources = dict(zip(ROLE_NAMES, (source_raw[name] for name in source_build.SOURCES[:3]), strict=True))
        selected_images = dict(zip(ROLE_NAMES, (policy, compiler, packer), strict=True))
        original_rebuild = source_build._rebuild_source_seed
        require(original_rebuild.__closure__ is None, "original source-builder function has a new closure")

        def bounded_rebuild_call(program, operation, raw, directory):
            require(Path(directory) == output, "source-builder owned output changed")
            return native(program, operation, raw)

        # Only the call dispatcher belongs to this component deadline.  The
        # original function code, two-generation checks and return data remain.
        selected = FunctionType(original_rebuild.__code__,
                                dict(original_rebuild.__globals__, _run_captured=bounded_rebuild_call),
                                original_rebuild.__name__, original_rebuild.__defaults__)
        selected.__kwdefaults__ = deepcopy(original_rebuild.__kwdefaults__)
        seed, kit, seed_generations = selected(seed, wire, selected_sources, selected_images, output)
        require(source_build._rebuild_source_seed is original_rebuild, "original source-builder function changed")
        seed_path = output / "hia-source-build"
        seed_path.write_bytes(seed)
        seed_path.chmod(0o500)
        take(seed_path)
        (output / "sourcekit.bin").write_bytes(kit)
        report.update(source_builder=pin(seed), source_builder_generations=seed_generations,
                      pack_receipt=pack_receipt, private_rebuild_body_unchanged=True)
        finish()

        begin("current-discovery")
        admitted = {name: sha256(source(name)).hexdigest() for name in TRANSPORT_ROLES}
        builds = new_builds(root / PREDECESSOR)
        normalizer = take(source_constructor(output / "normalizer-discovery", (seed, builds, call), admitted))
        products, records, roles = discover_rank(builds, call, compiler, normalizer, canonical(discovery))
        declared = successor_contract(previous_raw, current_sources, pin(compiler), pin(seed),
                                      {name: pin(raw) for name, raw in products.items()}, records, roles)
        contract_raw = canonical(declared)
        declaration = output / "successor-contract.json"
        declaration.write_bytes(contract_raw)
        declaration.chmod(0o400)
        take(declaration)
        (output / "discovered-records.bin").write_bytes(records)
        report.update(successor_contract=pin(contract_raw),
                      discovered_products={name: pin(raw) for name, raw in products.items()},
                      actual_rank_roles=roles, changed_complete_products=sorted(CHANGED_PRODUCTS))
        finish()

        previous_products = None
        for ordinal in (1, 2):
            begin("original-complete-construction-" + str(ordinal))
            builds = new_builds(declaration)
            actual_normalizer = take(source_constructor(output / ("normalizer-" + str(ordinal)),
                                                        (seed, builds, call), admitted))
            require(actual_normalizer == normalizer, "independent normalizer constructions differ")
            work = output / ("construction-" + str(ordinal))
            work.mkdir(mode=0o700)
            published = {}

            def publish(path, *, expected):
                path = Path(path)
                raw = take(path)
                require(path.parent == work and path.name not in published
                        and sha256(raw).hexdigest() == expected, "complete native publication differs")
                published[path.name] = raw
                path.chmod(0o500 if raw.startswith(b"\x7fELF") else 0o400)

            stage_ndu_evaluator(work, seed, builds, call, compiler, publish)
            actual = stage_ndu_rank(work, seed, builds, call, compiler, actual_normalizer, publish)
            require(actual == products and len(published) == 8
                    and set(published) == {path.name for path in work.iterdir()}
                    and published[PUBLIC_CONTRACT_PRODUCT] == contract_raw,
                    "original complete eight-product construction differs")
            for name, public in PUBLIC_PRODUCTS.items():
                require(published[public] == products[name] and take(work / public) == products[name],
                        "published complete NDU product differs: " + name)
            require(previous_products is None or published == previous_products,
                    "two independent complete native constructions differ")
            previous_products = published
            report["products"].append({name: pin(raw) for name, raw in published.items()})
            finish()
        report.update(construction_completed=True,
                      independent_constructions=2, independent_normalizer_constructions=3,
                      all_eight_complete_products_equal=True,
                      original_stage_ndu_rank_unchanged=True, original_stage_ndu_evaluator_unchanged=True)
    except BaseException as error:
        original_error = error
        report.update(error=type(error).__name__ + ": " + str(error), traceback=traceback.format_exc())
        raise
    finally:
        finalize_capture(root, expected_head, before, captured, output, report,
                         original_error, loaded_sources, save)
    return declaration


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--root-receipt", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    print(build(args.source_root, args.root_receipt, args.output, args.expected_head))


if __name__ == "__main__":
    main()
