"""One fresh, pinned Lean active-frame component qualification; no HIA execution."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BINDING = ROOT / "audit/ACTIVE_FRAME_BINDING.json"
SOURCE_PATHS = (
    ".github/workflows/hia-private-active-frames-38b4.yml",
    "audit/PLAN.md",
    "audit/ACTIVE_FRAME_BINDING.json",
    "audit/check_private_active_frames.py",
    "formal/HiaPrivateActiveFrames.lean",
    "formal/proof-dependencies.txt",
    "formal/toolchain-lock.json",
    "tools/hia_selfhost_process_owner.py",
    "tools/install_hia_proof_checker.py",
)
FIELDS = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
          "st_size", "st_mtime_ns", "st_ctime_ns")
MAX_FILE = 1024 * 1024 * 1024
MAX_TOTAL = 2 * 1024 * 1024 * 1024
ARCHIVE_SIZE = 343842845
ARCHIVE_SHA = "6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe"
LEAN_SHA = "92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023"
OMEGA_SHA = "4b2613345cb64b57ac4f8a0183f43e1afe4138ef8eaed2158e9d053107262491"
QUALIFIED = (
    "HiaPrivateCallStack.call_window",
    "HiaPrivateCallStack.call_preserves_entry",
    "HiaPrivateCallStack.prologue_restores_reserve",
    "HiaPrivateCallStack.accepted_frame_is_mapped",
    "HiaPrivateCallStack.frame_slot_is_mapped",
    "HiaPrivateCallStack.saved_rbp_word_is_mapped",
    "HiaPrivateCallStack.header_words_are_mapped",
    "HiaPrivateCallStack.inadequate_reserve_counterexample",
    "HiaPrivateCallStack.packed_guard_exact",
    "HiaPrivateCallStack.packed_debit_exact",
    "HiaPrivateCallStack.budget_fits_u64",
    "HiaPrivateCallStack.charge_fits_positive_imm32",
    "HiaPrivateCallStack.frame_base_return_arithmetic",
    "HiaPrivateCallStack.store_outside_unchanged",
    "HiaPrivateCallStack.store_preserves_mapping",
    "HiaPrivateCallStack.call_model_effect_is_safe",
    "HiaPrivateCallStack.sample_call_displacement",
    "HiaPrivateCallStack.sample_file_offset_target",
    "HiaPrivateCallStack.sample_guard_charge",
    "HiaPrivateCallStack.affine_loaded_target",
    "HiaPrivateCallReturn.decode_encode64",
    "HiaPrivateCallReturn.decode64_bounded",
    "HiaPrivateCallReturn.read8_write8",
    "HiaPrivateCallReturn.write8_outside",
    "HiaPrivateCallReturn.read8_write8_disjoint",
    "HiaPrivateCallReturn.applyWrites_preserves_header_byte",
    "HiaPrivateCallReturn.applyWrites_preserves_saved_words",
    "HiaPrivateCallReturn.local_frame_writes_avoid_header",
    "HiaPrivateCallReturn.call_push_initialize_header",
    "HiaPrivateCallReturn.call_guard_push_initialize_header",
    "HiaPrivateCallReturn.initialized_saved_words",
    "HiaPrivateCallReturn.frame_allocation_preserves_header",
    "HiaPrivateCallReturn.protected_return_effect_restores",
    "HiaPrivateCallReturn.epilogue_steps_admitted",
    "HiaPrivateCallReturn.saved_rbp_corruption_counterexample",
    "HiaPrivateCallReturn.return_address_corruption_counterexample",
    "HiaPrivateCallComposition.mapped_window_access",
    "HiaPrivateCallComposition.body_ready_call_window_access",
    "HiaPrivateCallComposition.accepted_saved_rbp_window_access",
    "HiaPrivateCallComposition.accepted_prologue_restores_body_ready",
    "HiaPrivateCallComposition.accepted_local_frame_is_below_saved_header",
    "HiaPrivateCallComposition.accepted_metadata_windows_access",
    "HiaPrivateCallComposition.metadata_writes_preserve_saved_words",
    "HiaPrivateCallComposition.mapped_little_endian_store_projects",
    "HiaPrivateCallComposition.numeric_body_ready_does_not_supply_mapping",
    "HiaPrivateCallComposition.protected_return_restores_numeric_body_ready",
    "HiaPrivateActiveFrames.local_low_is_below_metadata",
    "HiaPrivateActiveFrames.accepted_frame_has_valid_geometry",
    "HiaPrivateActiveFrames.call_layout_is_adjacent",
    "HiaPrivateActiveFrames.descending_push",
    "HiaPrivateActiveFrames.descending_implies_active_separation",
    "HiaPrivateActiveFrames.local_span_no_wrap",
    "HiaPrivateActiveFrames.owned_span_avoids_separated_frame",
    "HiaPrivateActiveFrames.caller_owned_output_avoids_all_active_headers",
    "HiaPrivateActiveFrames.external_root_avoids_all_active_headers",
    "HiaPrivateActiveFrames.checked_subspan",
    "HiaPrivateActiveFrames.checked_store_retains_permissions_and_separation",
    "HiaPrivateActiveFrames.bounded_trace_is_safe",
    "HiaPrivateActiveFrames.strong_trace_supplies_both_header_footprints",
    "HiaPrivateActiveFrames.safe_trace_preserves_all_four_words",
    "HiaPrivateActiveFrames.checking_only_callee_header_misses_ancestor",
    "HiaPrivateActiveFrames.checking_only_return_words_misses_budget",
    "HiaPrivateActiveFrames.bounds_and_writability_do_not_authorize_metadata_alias",
    "HiaPrivateActiveFrames.legal_caller_output_is_inside_stack_and_separated",
    "HiaPrivateActiveFrames.inventory_frame_bounds",
    "HiaPrivateActiveFrames.parameter_pair_geometry",
    "HiaPrivateActiveFrames.parameter_pair_is_local",
    "HiaPrivateActiveFrames.parameter_pair_safe_for_active_frames",
    "HiaPrivateActiveFrames.parameter_length_word_address",
    "HiaPrivateActiveFrames.parameter_words_inherit_checked_contract",
    "HiaPrivateActiveFrames.private_call_staging_result_layout",
    "HiaPrivateActiveFrames.private_call_output_safe_for_active_frames",
    "HiaPrivateSpillReload.younger_writes_avoid_active_protected",
    "HiaPrivateSpillReload.classified_trace_is_safe",
    "HiaPrivateSpillReload.spill_initializes_two_words",
    "HiaPrivateSpillReload.classified_body_reloads_spilled_values",
    "HiaPrivateSpillReload.reloaded_budget_exact_guard_and_debit",
    "HiaPrivateSpillReload.result_word_preserves_active_protected_byte",
    "HiaPrivateSpillReload.return_rdx_role_counterexample",
)

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def parse(raw):
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))

def raw_file(path, maximum=1024 * 1024):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_size <= maximum, "file extent/type")
        raw = stream.read(maximum + 1)
        after = os.fstat(stream.fileno())
    require(len(raw) == before.st_size and len(raw) <= maximum, "file EOF/size")
    require(tuple(getattr(before, k) for k in FIELDS) ==
            tuple(getattr(after, k) for k in FIELDS), "file changed while reading")
    return raw

def dump(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)

def fingerprint(path, maximum=MAX_FILE):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    h = hashlib.sha256()
    total = 0
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_size <= maximum, "fingerprint type/size")
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            total += len(chunk)
            require(total <= maximum, "fingerprint bounded EOF")
            h.update(chunk)
        after = os.fstat(stream.fileno())
    fields = {key: getattr(before, key) for key in FIELDS}
    require(fields == {key: getattr(after, key) for key in FIELDS} and total == before.st_size,
            "fingerprint changed")
    require(fields == {key: getattr(path.stat(follow_symlinks=False), key) for key in FIELDS},
            "fingerprint pathname changed")
    return {"bytes": total, "sha256": h.hexdigest(), "identity": fields}

def source_inventory():
    binding = parse(raw_file(BINDING, 65536))
    require(binding["schema"] == "hepta.hia.private-active-frame-binding.v1", "binding schema")
    pins = binding["files"]
    require(set(pins) == set(SOURCE_PATHS) - {"audit/ACTIVE_FRAME_BINDING.json"}, "finite source domain")
    found = {}
    for name in SOURCE_PATHS:
        value = fingerprint(ROOT / name, 256 * 1024)
        if name in pins:
            require({k: value[k] for k in ("bytes", "sha256")} == pins[name], "source pin: " + name)
        found[name] = value
    return found

def tools_inventory():
    result = {}
    for label, command in (("python", sys.executable), ("tar", "tar"), ("zstd", "zstd")):
        pathname = shutil.which(command, path="/usr/bin:/bin") if "/" not in command else command
        require(pathname is not None, "required existing host tool missing: " + label)
        resolved = Path(pathname).resolve(strict=True)
        result[label] = {"resolved": str(resolved), **fingerprint(resolved)}
    return result

def checker_inventory(checker):
    prefix = checker / "lean-4.19.0-linux"
    installation = parse(raw_file(checker / "installation.json", 65536))
    require(installation["archive_sha256"] == ARCHIVE_SHA and
            installation["lean_binary_sha256"] == LEAN_SHA, "installation lock")
    require(Path(installation["executable"]) == prefix / "bin/lean", "installation executable")
    files = {}
    total = 0
    for current, directories, names in os.walk(prefix, followlinks=False):
        require(len(directories) + len(names) <= 2048, "checker directory fanout")
        for directory in directories:
            require(not (Path(current) / directory).is_symlink(), "checker directory symlink")
        for name in names:
            item = Path(current) / name
            relative = item.relative_to(prefix).as_posix()
            original = item.lstat()
            if stat.S_ISLNK(original.st_mode):
                link = os.readlink(item)
                resolved = item.resolve(strict=True)
                require(resolved.is_relative_to(prefix), "checker symlink outside archive profile")
                value = fingerprint(resolved)
                require({k: getattr(original, k) for k in FIELDS} ==
                        {k: getattr(item.lstat(), k) for k in FIELDS} and os.readlink(item) == link,
                        "checker symlink changed")
                value.update(link=link, resolved=resolved.relative_to(prefix).as_posix(),
                             link_identity={k: getattr(original, k) for k in FIELDS})
            else:
                require(stat.S_ISREG(original.st_mode), "checker special file")
                value = fingerprint(item)
            total += value["bytes"]
            require(total <= MAX_TOTAL and len(files) < 2048, "checker finite domain")
            files[relative] = value
    require(len(files) == installation["installed_files"], "checker member count differs")
    dependencies = raw_file(ROOT / "formal/proof-dependencies.txt").decode().splitlines()
    required = {"bin/lean"} | {"lib/lean/" + line for line in dependencies if line and not line.startswith("#")}
    require(required <= set(files), "checker missing selected dependencies")
    require(all(name in required or (name.startswith("lib/") and ".so" in Path(name).name)
                for name in files), "checker extra file")
    require(files["bin/lean"]["sha256"] == LEAN_SHA, "Lean binary pin")
    require(files["lib/lean/Lean/Elab/Tactic/Omega.olean"]["sha256"] == OMEGA_SHA, "Omega pin")
    return {"schema": "hepta.hia.checker-new-physical-inventory.v1",
            "archive_sha256": ARCHIVE_SHA, "file_count": len(files),
            "total_resolved_content_bytes": total, "files": files,
            "installation": fingerprint(checker / "installation.json", 65536),
            "historical_809_inventory_used": False}

def install_worker(output, resources):
    before = source_inventory()
    dump(output / "INSTALL_SOURCE_BEFORE.json", before)
    tools_before = tools_inventory()
    dump(output / "HOST_TOOLS_BEFORE.json", tools_before)
    lock = parse(raw_file(ROOT / "formal/toolchain-lock.json"))
    require(lock["archive_sha256"] == ARCHIVE_SHA and lock["lean_binary_sha256"] == LEAN_SHA,
            "fixed lock")
    archive = resources / "input/lean-4.19.0-linux.tar.zst"
    total = 0
    h = hashlib.sha256()
    with urllib.request.urlopen(lock["url"], timeout=30) as incoming, archive.open("xb") as outgoing:
        while chunk := incoming.read(1024 * 1024):
            total += len(chunk)
            require(total <= ARCHIVE_SIZE, "archive exceeds exact fixed extent")
            outgoing.write(chunk)
            h.update(chunk)
    require(total == ARCHIVE_SIZE and h.hexdigest() == ARCHIVE_SHA, "complete archive identity")
    archive_identity = fingerprint(archive, ARCHIVE_SIZE)
    require(archive_identity["bytes"] == ARCHIVE_SIZE and archive_identity["sha256"] == ARCHIVE_SHA,
            "private archive readback")
    dump(output / "ARCHIVE_INPUT.json", {"url": lock["url"], **archive_identity})
    command = [sys.executable, "-I", "-S", "-B", str(ROOT / "tools/install_hia_proof_checker.py"),
               "--destination", str(resources / "checker"), "--archive", str(archive)]
    dump(output / "INSTALL_COMMAND.json", {"argv": command})
    with (output / "INSTALL_CHILD.stdout.log").open("xb") as out, \
            (output / "INSTALL_CHILD.stderr.log").open("xb") as err:
        completed = subprocess.run(command, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=out,
                                   stderr=err, close_fds=True, check=False)
    dump(output / "INSTALL_CHILD_RESULT.json", {"returncode": completed.returncode})
    require(completed.returncode == 0, "original installer failed")
    after = source_inventory()
    dump(output / "INSTALL_SOURCE_AFTER.json", after)
    require(before == after and tools_before == tools_inventory(), "installer inputs changed")
    return 0

def parse_axiom_reports(stdout, names):
    """Parse whole bounded Lean records, including its three-axiom line wrapping.

    Never discard an unknown line or concatenate arbitrary diagnostics. A
    continuation is legal only inside one open list, has leading indentation,
    and must form a complete comma-separated whitelist of foundational names.
    """
    require(isinstance(stdout, str) and len(stdout) <= 64 * 1024, "axiom output bound")
    require(len(names) == len(set(names)), "duplicate expected theorem")
    checked = {}
    pending_name = None
    parts = []
    record_lines = 0
    record_chars = 0
    atom = r"(?:propext|Quot\.sound|Classical\.choice)"
    list_grammar = atom + r"(?:,[ \t\n]*" + atom + r")*"
    for line in stdout.split("\n"):
        if pending_name is None:
            if not line.strip(" \t"):
                continue
            empty = re.fullmatch(r"'([^']+)' does not depend on any axioms", line)
            if empty is not None:
                name = empty.group(1)
                require(name in names and name not in checked, "unexpected/repeated axiom declaration")
                checked[name] = []
                continue
            header = re.fullmatch(r"'([^']+)' depends on axioms: \[(.*)", line)
            require(header is not None, "unexpected Lean output (including a warning/error)")
            pending_name = header.group(1)
            require(pending_name in names and pending_name not in checked,
                    "unexpected/repeated axiom declaration")
            parts = [header.group(2)]
            record_lines = 1
            record_chars = len(line)
        else:
            require(re.fullmatch(r"[ \t]+[^\r\n]*", line) is not None and line.strip(" \t"),
                    "invalid axiom continuation")
            parts.append(line)
            record_lines += 1
            record_chars += len(line) + 1
        require(record_lines <= 4 and record_chars <= 1024, "axiom record bound")
        record = "\n".join(parts)
        if "]" not in record:
            continue
        require(record.endswith("]") and record.count("]") == 1, "invalid axiom-list close")
        body = record[:-1].strip(" \t\n")
        require(body == "" or re.fullmatch(list_grammar, body) is not None,
                "malformed or nonfoundational axiom list")
        axioms = [] if body == "" else [part.strip(" \t\n") for part in body.split(",")]
        require(len(axioms) == len(set(axioms)) <= 3, "repeated/excess axiom")
        checked[pending_name] = axioms
        pending_name = None
        parts = []
    require(pending_name is None, "unterminated axiom record")
    require(set(checked) == set(names), "missing axiom checks")
    return checked

def proof_worker(output, resources):
    import resource
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_AS, (4 * 1024**3, 4 * 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 * 1024**2, 16 * 1024**2))
    resource.setrlimit(resource.RLIMIT_NOFILE, (128, 128))
    before = source_inventory()
    dump(output / "PROOF_SOURCE_BEFORE.json", before)
    checker_before = checker_inventory(resources / "checker")
    dump(output / "CHECKER_BEFORE.json", checker_before)
    code = raw_file(ROOT / "formal/HiaPrivateActiveFrames.lean").decode("utf-8")
    require(not re.search(r"\b(sorry|admit|native_decide)\b|^\s*axiom\b", code, re.M),
            "disallowed proof admission")
    names = list(QUALIFIED)
    require(re.findall(r"^#print axioms (\S+)$", code, re.M) == names, "all declared axiom checks")
    require(re.findall(r"^theorem (\w+)", code, re.M) == [name.rsplit(".", 1)[1] for name in QUALIFIED], "theorem inventory")
    lean = resources / "checker/lean-4.19.0-linux/bin/lean"
    command = [str(lean), "-o", str(output / "HiaPrivateActiveFrames.olean"),
               str(ROOT / "formal/HiaPrivateActiveFrames.lean")]
    dump(output / "LEAN_COMMAND.json", {"argv": command, "single_new_module": True})
    started = time.monotonic_ns()
    with (output / "LEAN.stdout.log").open("xb") as out, \
            (output / "LEAN.stderr.log").open("xb") as err:
        completed = subprocess.run(command, cwd=ROOT / "formal", stdin=subprocess.DEVNULL,
                                   stdout=out, stderr=err, close_fds=True, check=False)
    elapsed = time.monotonic_ns() - started
    dump(output / "LEAN_CHILD_RESULT.json",
         {"returncode": completed.returncode, "elapsed_ns": elapsed})
    checker_after = checker_inventory(resources / "checker")
    dump(output / "CHECKER_AFTER.json", checker_after)
    after = source_inventory()
    dump(output / "PROOF_SOURCE_AFTER.json", after)
    stdout = raw_file(output / "LEAN.stdout.log", 8 * 1024**2).decode("utf-8")
    stderr = raw_file(output / "LEAN.stderr.log", 8 * 1024**2).decode("utf-8")
    checked = parse_axiom_reports(stdout, names)
    require(completed.returncode == 0 and stderr == "", "Lean did not finish successfully")
    require(set(checked) == set(names), "missing axiom checks")
    require(checker_before == checker_after and before == after, "proof inputs changed")
    emitted = fingerprint(output / "HiaPrivateActiveFrames.olean", 8 * 1024**2)
    require(emitted["bytes"] > 0, "empty compiled proof")
    dump(output / "PROOF_RESULT.json", {
        "status": "PASS_NEW_ACTIVE_FRAME_COMPONENT_ONLY", "lean_returncode": completed.returncode,
        "lean_elapsed_ns": elapsed, "theorems_checked": len(checked), "axioms": checked,
        "olean": emitted, "checker_files": checker_before["file_count"],
        "checker_content_bytes": checker_before["total_resolved_content_bytes"],
        "unrecovered_older_draft_used": False, "historical_inventory_reused": False,
        "prior_qualified_stack_source_used": True, "prior_stack_olean_reused": False,
        "prior_stack_source_commit": "4a5882bc72869269f904c8b18fcca46b2a00acff",
        "prior_qualified_call_return_source_used": True, "prior_call_return_olean_reused": False,
        "prior_call_return_source_commit": "76af5b6c6f8ba1de6cececcb4c5121809638e53b",
        "prior_call_return_source_bytes": 40302,
        "prior_call_return_source_sha256": "7046a82e96e88200b422fa197f39fbc8f01dcc886b7c4a898cac6bf2dac4175d",
        "new_active_frame_declarations": 26, "new_spill_reload_declarations": 7,
        "borrowed_root_authenticity_established": False, "finite_body_recognizer_proved": False,
        "all_function_body_footprints_proved": False, "actual_guard_refinement_proved": False,
        "physical_mappings_established": False, "caller_budget_value_restored_proved": False,
        "all_127_functions_refined": False, "x86_instruction_semantics_proved": False,
        "loaded_final_image_binding_proved": False,
    })
    return 0

def load_owner():
    path = ROOT / "tools/hia_selfhost_process_owner.py"
    spec = importlib.util.spec_from_file_location("private_active_frame_owner", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def successful(receipt):
    return (receipt.get("status") == "OWNED_PROCESS_COMPLETED" and receipt.get("returncode") == 0
            and receipt.get("exit_observed_before_deadline") is True
            and not receipt.get("timed_out") and not receipt.get("owner_error")
            and not receipt.get("event_overflow")
            and receipt.get("cleanup", {}).get("complete") is True
            and receipt["cleanup"].get("observed_echild") is True
            and receipt["cleanup"].get("leader_reaped") is True
            and receipt["cleanup"].get("remaining_direct_children") == []
            and receipt["cleanup"].get("errors") == [])

def driver(output):
    require(sys.platform == "linux" and sys.version_info[:2] == (3, 12), "fixed Linux/Python profile")
    temporary = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(output.parent.resolve(strict=True) == temporary, "fresh runner-temp output only")
    output.mkdir(mode=0o700, exist_ok=False)
    resources = temporary / "hia-private-active-frames-38b4-resources"
    resources.mkdir(mode=0o700, exist_ok=False)
    for name in ("input", "home", "tmp"):
        (resources / name).mkdir(mode=0o700)
    before = source_inventory()
    dump(output / "SOURCE_BEFORE.json", before)
    for name in SOURCE_PATHS:
        target = output / "source" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = raw_file(ROOT / name, 256 * 1024)
        with target.open("xb") as stream:
            stream.write(raw)
    head = os.environ["GITHUB_SHA"]
    require(re.fullmatch(r"[0-9a-f]{40}", head) is not None and os.environ["GITHUB_RUN_ATTEMPT"] == "1",
            "single fresh commit attempt only")
    dump(output / "RUN_BINDING.json", {"head": head, "run_id": os.environ["GITHUB_RUN_ID"],
         "attempt": 1, "python": sys.version, "source_file_count": len(before),
         "new_physical_checker_identity": True})
    env = {"PATH": "/usr/bin:/bin", "HOME": str(resources / "home"),
           "TMPDIR": str(resources / "tmp"), "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
           "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    owner = load_owner()
    final = {"status": "FAILED_OR_INCOMPLETE", "install_seconds": 180,
             "proof_seconds": 60, "cleanup_seconds": 3}
    try:
        for phase, budget in (("install", 180), ("proof", 60)):
            command = [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
                       "--" + phase + "-worker", "--output", str(output), "--resources", str(resources)]
            receipt = owner.run_owned(command, cwd=ROOT, env=env,
                stdout_path=output / (phase + ".stdout.log"),
                stderr_path=output / (phase + ".stderr.log"),
                receipt_path=output / (phase + ".owner.json"),
                qualification_seconds=budget, cleanup_seconds=3)
            dump(output / (phase + ".owner-return.json"), receipt)
            require(successful(receipt), phase + " owner not complete")
        result = parse(raw_file(output / "PROOF_RESULT.json"))
        require(result["status"] == "PASS_NEW_ACTIVE_FRAME_COMPONENT_ONLY" and result["theorems_checked"] == 79,
                "proof result scope")
        final.update(status="PASS_NEW_ACTIVE_FRAME_COMPONENT_ONLY", theorems_checked=79,
                     checker_files=result["checker_files"],
                     checker_content_bytes=result["checker_content_bytes"])
    except BaseException as error:
        final["error"] = type(error).__name__ + ": " + str(error)[:512]
    finally:
        try:
            after = source_inventory()
            dump(output / "SOURCE_AFTER.json", after)
            require(before == after, "driver source inputs changed")
            tools_after = tools_inventory()
            dump(output / "HOST_TOOLS_AFTER.json", tools_after)
            if (output / "HOST_TOOLS_BEFORE.json").exists():
                require(parse(raw_file(output / "HOST_TOOLS_BEFORE.json")) == tools_after,
                        "host executable identity changed")
        except BaseException as error:
            final.update(status="FAILED_OR_INCOMPLETE", postcheck_error=str(error)[:512])
        dump(output / "FINAL.json", final)
    print(json.dumps(final, sort_keys=True))
    return 0 if final["status"] == "PASS_NEW_ACTIVE_FRAME_COMPONENT_ONLY" else 1

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--install-worker", action="store_true")
    mode.add_argument("--proof-worker", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--resources", type=Path)
    args = parser.parse_args()
    if args.install_worker:
        return install_worker(args.output, args.resources)
    if args.proof_worker:
        return proof_worker(args.output, args.resources)
    return driver(args.output)

if __name__ == "__main__":
    raise SystemExit(main())
