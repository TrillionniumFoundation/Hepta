"""Transport the retained old-1889 capsule and qualify owned-input rebuilding.

This is an external CI observer. The original receipt paths are mounted in an
outer transport namespace. The product's inner namespace exposes only the new
installation and output, using the frozen installed-input profile.
"""
from hashlib import sha1, sha256
import argparse
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import time
import tarfile
import traceback

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from tools import hia_installed_native_inputs as m

SOURCE_HEAD = "81635e24f56c18120f7430bece161452324a6718"
ORIGINAL = "/home/qq/hia-audit-38b4-20261213/native-unified-1889-prepared-v1-38b4/frozen-81635e24-v1"
POST_SHA = "01fae7a860c21fb8a087f45774e489f3850b2d34db03eb2a71bc5f70799eaa2c"
CONSTRUCTION_SHA = "c9a2799b968863e09794264f43b8cc914d1018fbbc01926a4c072f6310ef248c"
INVENTORY_SHA = "d608d7e5763f3bbe03d05e2103568a443cdeafd1f08cdfbda81711a82663bff3"
ARCHIVE_SHA = "02b98a03fd5692e8c3bd944ba3eeb016673070add01e43ecfc9f5201125f3f87"
PROFILE_SHA = "375423c86654bbb0dca405469769bd6e1c038201b93f17c4764361478a813c2e"
EVIDENCE = "docs/audit/evidence/core03-installed-native-inputs-v1-38b4/transport"


def assemble(output, expected_parts_sha):
    parts_raw = (ROOT / EVIDENCE / "PARTS.json").read_bytes()
    m.require(sha256(parts_raw).hexdigest() == expected_parts_sha, "external capsule-index commitment differs")
    parts = m.read_json(parts_raw)
    m.require(parts.get("complete") is True and parts["source_head"] == SOURCE_HEAD
              and parts["part_count"] == parts["published_parts"] == len(parts["parts"]) == 61
              and parts["archive"] == {"bytes": 63813660, "sha256": ARCHIVE_SHA},
              "complete original capsule commitment differs")
    archive = output / "payload.tar.xz"
    digest, count = sha256(), 0
    with archive.open("xb") as stream:
        for index, row in enumerate(parts["parts"]):
            expected_path = EVIDENCE + "/payload/part-" + str(index).zfill(3) + ".bin"
            m.require(row["index"] == index and row["offset"] == count and row["path"] == expected_path,
                      "capsule parts are not contiguous and exact")
            raw = (ROOT / expected_path).read_bytes()
            m.require(m.pin(raw) == {key: row[key] for key in ("bytes", "sha256")},
                      "complete capsule part differs")
            m.require(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"],
                      "capsule Git object identity differs")
            stream.write(raw)
            digest.update(raw)
            count += len(raw)
        stream.flush()
        os.fsync(stream.fileno())
    m.require(count == 63813660 and digest.hexdigest() == ARCHIVE_SHA, "whole capsule differs")
    os.chmod(archive, 0o400)
    return archive



def retained_capsule(source, output):
    """Copy the already retained exact capsule; this grants no public-parts claim."""
    original = m.capture(source, mode=0o400)
    m.require(m.pin(original[0]) == {"bytes": 63813660, "sha256": ARCHIVE_SHA},
              "retained original capsule commitment differs")
    target = output / "payload.tar.xz"
    m.create(target, original[0])
    m.require(m.capture(source, mode=0o400) == original,
              "retained original capsule changed during transport")
    return target, {"schema": "hepta.audit.same-retained-capsule-transport.v1",
                    "source": str(source.absolute()), "source_pin": m.pin(original[0]),
                    "source_physical_identity": list(original[1]),
                    "complete_byte_copy_verified": True,
                    "public_capsule_parts_verified_at_launch": False}


def read_inventory(archive):
    raw = (ROOT / EVIDENCE / "INVENTORY.json").read_bytes()
    m.require(sha256(raw).hexdigest() == INVENTORY_SHA, "independent complete inventory differs")
    inventory = m.read_json(raw)
    m.require(inventory["source_head"] == SOURCE_HEAD and inventory["original_prefix"] == ORIGINAL
              and inventory["file_count"] == len(inventory["files"]) == 1897
              and inventory["source_count"] == 1889 and inventory["total_bytes"] == 683934198
              and inventory["archive"] == m.pin(archive.read_bytes()), "capsule inventory identity differs")
    return inventory


def unpack(archive, output, inventory, physical):
    output.mkdir(mode=0o700)
    found = set()
    with tarfile.open(archive, "r|xz") as tar:
        for item in tar:
            m.require(item.isfile() and item.name.startswith("retained/"), "non-regular archive member")
            relative = m.relative(item.name[len("retained/"):])
            m.require(relative in inventory["files"] and relative not in found, "foreign/duplicate capsule member")
            row = inventory["files"][relative]
            m.require(item.size == row["bytes"] and item.mode == row["mode"]
                      and row["mode"] in (0o400, 0o500, 0o644), "capsule member extent/mode differs")
            destination = output / item.name
            destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            digest, count = sha256(), 0
            source = tar.extractfile(item)
            m.require(source is not None, "capsule member stream missing")
            with destination.open("xb") as target:
                while block := source.read(1048576):
                    count += len(block)
                    m.require(count <= row["bytes"], "capsule member grew")
                    digest.update(block)
                    target.write(block)
                target.flush()
                os.fchmod(target.fileno(), row["mode"])
                os.fsync(target.fileno())
            m.require(count == row["bytes"] and digest.hexdigest() == row["sha256"], "capsule member SHA differs")
            physical[relative] = m.identity(destination.stat(follow_symlinks=False))
            found.add(relative)
    m.require(found == set(inventory["files"]), "capsule omitted declared inputs")
    proof = {"schema": "hepta.audit.installed-input-capsule-unpack.v1", "passed": True,
             "inventory": {"bytes": 478942, "sha256": INVENTORY_SHA},
             "file_count": len(found), "total_bytes": inventory["total_bytes"],
             "physical_sha256": sha256(m.json_bytes(physical)).hexdigest(),
             "source_head": SOURCE_HEAD, "source_count": 1889}
    return inventory, physical, proof


def outer_command(payload, work, arguments):
    return ["/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--new-session",
            "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib", "--ro-bind", "/lib64", "/lib64",
            "--proc", "/proc", "--dev", "/dev", "--dir", "/tmp",
            "--ro-bind", str(ROOT), "/candidate", "--ro-bind", str(payload), ORIGINAL,
            "--bind", str(work), "/work", "--chdir", "/candidate", "--clearenv",
            "--setenv", "PATH", "/usr/bin", "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
            "/usr/bin/python3", "-I", "-S", "-B", "/candidate/tools/hia_installed_native_inputs.py",
            *arguments]



def stable_stream_pin(path, maximum=None):
    """Hash a whole descriptor-bound regular file without retaining its body."""
    path = Path(path).absolute()
    parent, descriptor = m.open_directory(path.parent), None
    try:
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                             dir_fd=parent)
        before = os.fstat(descriptor)
        m.require(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
                  and before.st_nlink == 1 and before.st_size >= 0,
                  "observer requires one owned regular file: " + str(path))
        m.require(maximum is None or before.st_size <= maximum,
                  "observer file exceeds its declared extent: " + str(path))
        digest, count = sha256(), 0
        while block := os.read(descriptor, min(1048576, before.st_size - count + 1)):
            digest.update(block)
            count += len(block)
            m.require(count <= before.st_size, "observer file grew: " + str(path))
        after = os.fstat(descriptor)
        final = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        m.require(count == before.st_size and m.identity(before) == m.identity(after) == m.identity(final),
                  "observer file identity changed while read: " + str(path))
        return {"bytes": count, "sha256": digest.hexdigest()}, m.identity(before)
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(parent)


def prepare_outer_owner(output):
    """Select a separate CI owner; the product's 1830+3 owner is untouched."""
    original_path = ROOT / "tools/hia_selfhost_process_owner.py"
    original = m.capture(original_path, mode=0o644)
    m.require(m.pin(original[0]) == {
        "bytes": 17601,
        "sha256": "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"},
        "complete original outer supervisor differs")
    edits = (
        (b'SCHEMA = "hepta.hia.selfhost-process-owner.v1"\n',
         b'SCHEMA = "hepta.audit.installed-inputs-observer-owner.v1"\n'),
        (b"QUALIFICATION_SECONDS = 180\n", b"QUALIFICATION_SECONDS = 1920\n"),
    )
    selected = original[0]
    for before, after in edits:
        m.require(selected.count(before) == 1, "outer owner declaration is not unique")
        selected = selected.replace(before, after, 1)
    inverse = selected
    for before, after in reversed(edits):
        m.require(inverse.count(after) == 1, "outer owner inverse is not unique")
        inverse = inverse.replace(after, before, 1)
    m.require(inverse == original[0], "complete original owner inverse differs")
    selected_path = output / "outer-owner.py"
    m.create(selected_path, selected)
    selected_capture = m.capture(selected_path, mode=0o400)
    spec = importlib.util.spec_from_file_location("hia_installed_inputs_outer_owner", selected_path)
    m.require(spec is not None and spec.loader is not None, "outer owner module loader unavailable")
    owner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(owner)

    def guard():
        m.require(m.capture(original_path, mode=0o644) == original
                  and m.capture(selected_path, mode=0o400) == selected_capture,
                  "complete original or selected outer owner changed")
        m.require(owner.SCHEMA == "hepta.audit.installed-inputs-observer-owner.v1"
                  and owner.QUALIFICATION_SECONDS == 1920 and owner.CLEANUP_SECONDS == 3,
                  "independent outer owner declarations changed")

    guard()
    relation = {"schema": owner.SCHEMA, "original_source": m.pin(original[0]),
                "selected_source": m.pin(selected), "complete_byte_inverse_verified": True,
                "changed_declarations": ["SCHEMA", "QUALIFICATION_SECONDS"],
                "stage_seconds": [600, 180, 1920], "cleanup_seconds": 3,
                "product_qualification_seconds": 1830, "product_cleanup_seconds": 3,
                "product_profile_changed": False}
    return owner, guard, relation


def run_observed(command, *, label, timeout, owner, source_guard, log_dir, report, cwd):
    row = {"label": label, "argv": command, "outer_observer_timeout": timeout,
           "outer_observer_cleanup_seconds": 3, "started_ns": time.monotonic_ns(),
           "returncode": None, "terminal_status": None, "timed_out": None}
    report["commands"].append(row)
    stdout, stderr = log_dir / (label + ".stdout"), log_dir / (label + ".stderr")
    receipt = log_dir / (label + ".OWNER.json")
    owned, original_error = None, None
    try:
        source_guard()
        owned = owner.run_owned(command, cwd=cwd,
            env={"PATH": "/usr/bin", "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"},
            stdout_path=stdout, stderr_path=stderr, receipt_path=receipt,
            qualification_seconds=timeout, cleanup_seconds=3)
        row["owner"] = owned
        row["returncode"] = owned.get("returncode")
        row["terminal_status"] = owned.get("status")
        row["timed_out"] = owned.get("timed_out")
        m.require(owned.get("status") == "OWNED_PROCESS_COMPLETED"
                  and owned.get("returncode") == 0
                  and owned.get("supervisor_returncode") == 0
                  and owned.get("exit_observed_before_deadline") is True
                  and owned.get("cleanup", {}).get("complete") is True
                  and owned.get("cleanup", {}).get("observed_echild") is True,
                  "original native profile failed: " + label)
    except BaseException as error:
        original_error = error
        row["error"] = traceback.format_exc()
        raise
    finally:
        errors = []
        for key, path in (("stdout", stdout), ("stderr", stderr),
                          ("owner_receipt", receipt),
                          ("owner_stdout", Path(str(receipt) + ".stdout.log")),
                          ("owner_stderr", Path(str(receipt) + ".stderr.log"))):
            try:
                row[key] = stable_stream_pin(path)[0]
            except BaseException:
                errors.append({"item": key, "path": str(path), "error": traceback.format_exc()})
        try:
            source_guard()
        except BaseException:
            errors.append({"item": "outer_owner_source", "error": traceback.format_exc()})
        row["finished_ns"] = time.monotonic_ns()
        row["evidence_complete"] = not errors
        row["observation_errors"] = errors
        if errors and original_error is None:
            raise RuntimeError("outer native stage evidence incomplete: " + label)


def observe_payload_after(payload, inventory, physical):
    """Attempt every declared input even when earlier reads or stages failed."""
    result = {"schema": "hepta.audit.installed-input-transport-after.v1", "passed": False,
              "attempted": inventory is not None, "expected_files": 0, "observed_files": 0,
              "files": {}, "errors": []}
    if inventory is None:
        result["errors"].append({"item": "inventory", "error": "complete inventory was not admitted"})
        return result
    result["expected_files"] = len(inventory["files"])
    for name, expected in sorted(inventory["files"].items()):
        row = {"passed": False, "content_complete": False}
        result["files"][name] = row
        try:
            actual, identity = stable_stream_pin(payload / name, expected["bytes"])
            row.update(pin=actual, physical=list(identity), content_complete=True)
            expected_pin = {key: expected[key] for key in ("bytes", "sha256")}
            row["content_equal"] = actual == expected_pin
            row["physical_equal"] = name in physical and identity == tuple(physical[name])
            row["mode_equal"] = stat.S_IMODE(identity[m.FILE_FIELDS.index("st_mode")]) == expected["mode"]
            row["passed"] = row["content_equal"] and row["physical_equal"] and row["mode_equal"]
            result["observed_files"] += 1
            if not row["passed"]:
                result["errors"].append({"item": name, "error": "complete content, mode or physical identity differs"})
        except BaseException:
            row["error"] = traceback.format_exc()
            try:
                row["physical_after_error"] = list(m.identity((payload / name).stat(follow_symlinks=False)))
            except BaseException:
                row["physical_error"] = traceback.format_exc()
            result["errors"].append({"item": name, "error": row["error"]})
    # The declared bytes are all checked above; also reject new or redirected
    # paths. Unexpected paths do not become additional admitted payload.
    try:
        actual_names, actual_directories, unexpected_directories = set(), set(), []
        expected_directories = {str(parent) for name in inventory["files"]
                                for parent in Path(name).parents if str(parent) != "."}
        for base, directories, files in os.walk(payload, followlinks=False):
            for name in directories:
                path = Path(base) / name
                actual_directories.add(str(path.relative_to(payload)))
                if path.is_symlink():
                    unexpected_directories.append(str(path.relative_to(payload)))
            for name in files:
                actual_names.add(str((Path(base) / name).relative_to(payload)))
        result["exact_file_set"] = (actual_names == set(inventory["files"])
                                    and actual_directories == expected_directories
                                    and not unexpected_directories)
        result["extra_directories"] = sorted(actual_directories - expected_directories)
        result["missing_directories"] = sorted(expected_directories - actual_directories)
        result["extra_files"] = sorted(actual_names - set(inventory["files"]))
        result["missing_files"] = sorted(set(inventory["files"]) - actual_names)
        result["redirected_directories"] = unexpected_directories
        if not result["exact_file_set"]:
            result["errors"].append({"item": "file_set", "error": "transport path inventory differs"})
    except BaseException:
        result["errors"].append({"item": "file_set", "error": traceback.format_exc()})
    result["passed"] = (not result["errors"] and result["observed_files"] == result["expected_files"])
    return result


def finish_report(report, output, payload, inventory, physical, original_error):
    """Record final observations without replacing an existing stage failure."""
    errors = []
    try:
        after = observe_payload_after(payload, inventory, physical)
        report["transport_preserved"] = after["passed"]
        after_raw = m.json_bytes(after)
        m.create(output / "transport/PAYLOAD_AFTER.json", after_raw)
        report["transport_after"] = m.pin(after_raw)
        if not after["passed"]:
            errors.append("complete transported input observation failed")
    except BaseException:
        report["transport_preserved"] = False
        errors.append(traceback.format_exc())
    if errors:
        report["passed"] = False
    report["final_observation_errors"] = errors
    try:
        m.create(output / "RESULT.json", m.json_bytes(report))
    except BaseException:
        report["passed"] = False
        errors.append("RESULT publication failed: " + traceback.format_exc())
    try:
        print(json.dumps(report, sort_keys=True), flush=True)
    except BaseException:
        report["passed"] = False
        errors.append("stdout publication failed: " + traceback.format_exc())
    if errors and original_error is None:
        raise RuntimeError("final installed-input observation failed; see retained RESULT")


def host_rebuild_command(work, arguments):
    """Observe rebuilding on the host; the product creates its one native sandbox."""
    m.require(len(arguments) == 7
              and arguments[:4] == ["rebuild", "--installed", "/work/installed", "--manifest-sha256"]
              and m.digest(arguments[4])
              and arguments[5:] == ["--output", "/work/rebuild"],
              "host rebuild observer accepts only the exact owned-input invocation")
    work = Path(work).absolute()
    return [sys.executable, "-I", "-S", "-B",
            str(ROOT / "tools/hia_installed_native_inputs.py"), "rebuild",
            "--installed", str(work / "installed"), "--manifest-sha256", arguments[4],
            "--output", str(work / "rebuild")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    transport = parser.add_mutually_exclusive_group(required=True)
    transport.add_argument("--parts-sha256")
    transport.add_argument("--retained-capsule", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--rebuild-observer", choices=("transport-namespace", "host-owned-inputs"),
                        default="transport-namespace")
    args = parser.parse_args()
    os.umask(0o077)
    output = args.output.absolute()
    m.require(not output.exists(), "new CI observer output required")
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.audit.installed-native-inputs-full.v1", "passed": False,
              "profile": m.PROFILE, "source_head": SOURCE_HEAD, "source_count": 1889,
              "current_1913_qualification_granted": False, "production_activated": False,
              "qualification_seconds": 1830, "cleanup_seconds": 3, "commands": [],
              "rebuild_observer": args.rebuild_observer}
    inventory, physical, original_error = None, {}, None
    payload, work = output / "transport/unpacked/retained", output / "work"
    try:
        profile = (ROOT / "tools/hia_installed_native_inputs.py").read_bytes()
        m.require(sha256(profile).hexdigest() == PROFILE_SHA, "reviewed profile source differs")
        for name in ("transport", "work", "logs"):
            (output / name).mkdir(mode=0o700)
        if args.retained_capsule is not None:
            archive, transport_proof = retained_capsule(args.retained_capsule, output / "transport")
            report["transport_profile"] = "same-retained-capsule-v1"
            report["retained_capsule_transport"] = transport_proof
        else:
            archive = assemble(output / "transport", args.parts_sha256)
            report["transport_profile"] = "public-git-parts-v1"
            report["public_parts_sha256"] = args.parts_sha256
        inventory = read_inventory(archive)
        inventory, physical, proof = unpack(archive, output / "transport/unpacked", inventory, physical)
        m.create(output / "transport/UNPACK.json", m.json_bytes(proof))
        owner, owner_guard, relation = prepare_outer_owner(output)
        report["outer_owner_source"] = relation
        def run(label, arguments, timeout):
            command = (host_rebuild_command(work, arguments)
                       if label == "rebuild" and args.rebuild_observer == "host-owned-inputs"
                       else outer_command(payload, work, arguments))
            run_observed(command, label=label, timeout=timeout,
                         owner=owner, source_guard=owner_guard, log_dir=output / "logs",
                         report=report, cwd=ROOT)
        run("install", ["install", "--post-receipt", ORIGINAL + "/chain/qualification.json",
            "--post-sha256", POST_SHA, "--construction-receipt", ORIGINAL + "/construction/qualification.json",
            "--construction-sha256", CONSTRUCTION_SHA, "--output", "/work/installed",
            "--evidence", "/work/install-evidence"], 600)
        installed_raw = (work / "installed/installation.json").read_bytes()
        expected = sha256(installed_raw).hexdigest()
        installed = m.read_json((work / "install-evidence/RESULT.json").read_bytes())
        m.require(installed["passed"] is True and installed["manifest"] == m.pin(installed_raw),
                  "complete installed input commitment differs")
        report["installation_manifest"] = m.pin(installed_raw)
        run("verify", ["verify", "--installed", "/work/installed", "--manifest-sha256", expected], 180)
        run("rebuild", ["rebuild", "--installed", "/work/installed", "--manifest-sha256", expected,
                        "--output", "/work/rebuild"], 1920)
        result_raw = (work / "rebuild/RESULT.json").read_bytes()
        result = m.read_json(result_raw)
        m.require(result["passed"] is True and result["manifest_sha256"] == expected
                  and result["owner"]["qualification_seconds"] == 1830
                  and result["owner"]["cleanup_seconds"] == 3
                  and result["owner"]["cleanup"]["observed_echild"] is True
                  and result["owner"]["cleanup"]["complete"] is True
                  and result["child"]["owned_inputs_only"] is True
                  and result["child"]["source_count"] == 1889, "full installed rebuild did not pass")
        report.update(passed=True, complete_owned_installation=True, original_inputs_unavailable=True,
                      actual_installed_native_rebuild=True, exact_package_rebuilt=True,
                      installation_preserved=True, transport_preserved=True,
                      result=m.pin(result_raw), package=result["child"]["package"])
    except BaseException as error:
        original_error = error
        report["error"] = traceback.format_exc()
        raise
    finally:
        finish_report(report, output, payload, inventory, physical, original_error)


if __name__ == "__main__":
    main()
