"""Author the sealed archive forward-read candidate; no qualification is inherited."""
import argparse
import ast
import base64
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import time
import traceback

HEAD = "11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9"
TREE = "59f4552d0794d6c2a206624d8858bc62b90de410"
ROOT_NAMES = ("hia-seed-assembly", "hia-seed-projector", "hia-seed-backend",
              "hia-seed-filter-pack", "hia-cold-qualification-driver",
              "hia-independent-subprocess", "hia-cold-process-owner")
EXTRAS = ("examples/hia_bootstrap/cold_build_plans/build-plan.json",
          "examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json")
ALLOWED = {"tools/generate_hia_cold_master_archive.py", "tests/test_hia_cold_archive_forward_read.py",
           "tools/hia_native_cold_prepare.py", "tests/test_hia_cold_codec_loops.py",
           "examples/hia_bootstrap/cold_master_archive.hepta", "docs/HIA_SELFHOST_CORE_SUPPORT.json"}


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def save(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    assert path.read_bytes() == raw
    return pin(raw)


def physical(path):
    a = path.lstat()
    assert stat.S_ISREG(a.st_mode) and a.st_nlink == 1 and not path.is_symlink(), str(path)
    raw = path.read_bytes()
    b = path.lstat()
    identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_uid,
                          s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    assert identity(a) == identity(b) and len(raw) == a.st_size, str(path)
    return raw, a


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--overlays", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    output = args.output.absolute()
    assert not output.is_relative_to(source)
    output.mkdir(mode=0o700)
    os.umask(0o022)
    env = {"PATH": str(Path(sys.executable).parent) + ":/usr/local/bin:/usr/bin:/bin",
           "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
           "PYTHONDONTWRITEBYTECODE": "1", "GIT_TERMINAL_PROMPT": "0",
           "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1"}
    if "LD_LIBRARY_PATH" in os.environ:
        env["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
    def git(*parts):
        return subprocess.check_output(["/usr/bin/git", "-C", str(source), *parts],
                                       env=env, timeout=60)
    def inventory(entries, require_git):
        result = []
        for row in entries:
            raw, info = physical(source / row["path"])
            mode = row["mode"]
            assert mode in ("100644", "100755")
            assert stat.S_IMODE(info.st_mode) == (0o755 if mode == "100755" else 0o644), row["path"]
            item = {"path": row["path"], "mode": mode, **pin(raw)}
            if require_git:
                assert item["git_blob"] == row["git_blob"], row["path"]
            result.append(item)
        return result

    report = {"schema": "hepta.archive-forward.actual-native-source-authoring.v1",
              "passed": False, "base_commit": HEAD, "base_tree": TREE,
              "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
              "installed_package_qualified": False, "target_or_successor_compiler_used": False,
              "authoring_only": True, "stages": [],
              "author_script": pin(Path(__file__).read_bytes()), "python_version": sys.version}
    try:
        assert git("rev-parse", "HEAD").decode().strip() == HEAD
        assert git("rev-parse", "HEAD^{tree}").decode().strip() == TREE
        assert git("status", "--porcelain", "--untracked-files=all") == b""
        entries = []
        for record in git("ls-tree", "-rz", "--full-tree", HEAD).split(b"\0"):
            if not record:
                continue
            header, path = record.split(b"\t", 1)
            mode, kind, oid = header.decode("ascii").split()
            assert kind == "blob"
            entries.append({"path": path.decode("utf-8"), "mode": mode, "git_blob": oid})
        before = inventory(entries, True)
        assert len(before) == 8597
        # Every full physical file above already matches the exact F22 Git blob.
        report["before_bytes"] = sum(row["bytes"] for row in before)
        report["source_before"] = save(output / "source-before.json", before)
        report["before_files"] = len(before)
        by_name = {row["path"]: row for row in before}
        overlay_raw, _ = physical(args.overlays)
        overlays = json.loads(overlay_raw)
        assert overlays["base"] == HEAD and len(overlays["files"]) == 4
        assert {r["path"] for r in overlays["files"]} == {
            "tools/generate_hia_cold_master_archive.py", "tests/test_hia_cold_archive_forward_read.py",
            "tools/hia_native_cold_prepare.py", "tests/test_hia_cold_codec_loops.py"}
        report["overlays"] = pin(overlay_raw)
        for row in overlays["files"]:
            name = row["path"]
            path = source / name
            if row["before_blob"] is None:
                assert name not in by_name and not path.exists()
                mode = "100644"
            else:
                raw, _ = physical(path)
                assert pin(raw)["git_blob"] == row["before_blob"] == by_name[name]["git_blob"]
                mode = by_name[name]["mode"]
            raw = row["content"].encode("utf-8")
            ast.parse(raw)
            path.write_bytes(raw)
            path.chmod(0o755 if mode == "100755" else 0o644)
            assert physical(path)[0] == raw

        manifest_path = source / "native/bootstrap/linux-x86_64/manifest.json"
        manifest_raw, _ = physical(manifest_path)
        assert pin(manifest_raw)["git_blob"] == "c73bd2c42d194b5c2f90da10678c98e9a6d83ade"
        manifest = json.loads(manifest_raw)
        roots = []
        for name in ROOT_NAMES:
            row = manifest["executables"][name]
            path = manifest_path.parent / row["path"]
            raw, _ = physical(path)
            assert {k: pin(raw)[k] for k in ("bytes", "sha256")} == {k: row[k] for k in ("bytes", "sha256")}
            roots.append({"name": name, "path": str(path), **{k: row[k] for k in ("bytes", "sha256")}})
        root_receipt = output / "published-root-location-index.json"
        save(root_receipt, {"schema": "hepta.published-root-location-only.v1",
                           "location_only": True, "qualification_claimed": False,
                           "published_manifest": pin(manifest_raw), "bootstrap": roots})
        sys.path.insert(0, str(source))
        from tools.hia_selfhost_process_owner import run_owned
        def module(label, name, arguments=(), seconds=60):
            code = ("import sys,runpy;sys.path.insert(0," + repr(str(source))
                    + ");sys.argv=[" + repr(name) + "]+" + repr(list(arguments))
                    + ";runpy.run_module(" + repr(name) + ",run_name='__main__')")
            argv = [sys.executable, "-I", "-B", "-c", code]
            start = time.monotonic_ns()
            result = run_owned(argv, cwd=str(source), env=env,
                               stdout_path=output / (label + ".stdout"),
                               stderr_path=output / (label + ".stderr"),
                               receipt_path=output / (label + ".owner.json"),
                               qualification_seconds=seconds, cleanup_seconds=3)
            stage = {"label": label, "argv": argv, "authoring_only": True,
                     "wrapper_elapsed_ns": time.monotonic_ns() - start, "result": result}
            report["stages"].append(stage)
            save(output / (label + ".stage.json"), stage)
            print("ARCHIVE_FORWARD_AUTHORING_STAGE", label, result["status"], result["returncode"], flush=True)
            assert result["status"] == "OWNED_PROCESS_COMPLETED" and result["returncode"] == 0
            assert not result["timed_out"] and result["qualification_seconds"] == seconds
            cleanup = result["cleanup"]
            assert cleanup["complete"] and cleanup["observed_echild"] and cleanup["leader_reaped"]
            assert not cleanup["deadline_exceeded"] and cleanup["remaining_direct_children"] == []
            assert cleanup["errors"] == [] and cleanup["elapsed_ns"] <= 3_000_000_000

        archive = source / "examples/hia_bootstrap/cold_master_archive.hepta"
        packer = source / "examples/hia_bootstrap/cold_master_archive_packer.hepta"
        module("archive-source", "tools.generate_hia_cold_master_archive")
        first = physical(archive)[0]
        packer_first = physical(packer)[0]
        assert pin(packer_first)["git_blob"] == by_name["examples/hia_bootstrap/cold_master_archive_packer.hepta"]["git_blob"]
        module("archive-source-repeat", "tools.generate_hia_cold_master_archive")
        assert physical(archive)[0] == first and physical(packer)[0] == packer_first
        report["archive_source"] = pin(first)
        module("archive-source-controls", "unittest",
               ["tests.test_hia_cold_archive_forward_read", "tests.test_hia_cold_codec_loops", "-v"])
        module("native-preseed", "tools.hia_native_cold_preseed",
               ["--source", str(source), "--output", str(output / "preseed"),
                "--root-receipt", str(root_receipt)], 180)
        preseed = json.loads((output / "preseed/report.json").read_bytes())
        assert preseed["passed"] and preseed["target_or_successor_compiler_used"] is False
        module("native-source-prepare", "tools.hia_native_cold_prepare",
               ["--source", str(source), "--base", HEAD, "--preseed", str(output / "preseed"),
                "--output", str(output / "preparation")], 180)
        prepared = json.loads((output / "preparation/report.json").read_bytes())
        assert prepared["passed"] and prepared["source_count"] == 1897
        assert prepared["phase_count"] == 60 and prepared["qualification_nodes"] == 479882
        assert all(prepared[k] is False for k in (
            "whole_cold_qualified", "whole_native_delivery_qualified", "target_or_successor_compiler_used"))
        untracked = set(git("ls-files", "--others", "--exclude-standard").decode().splitlines())
        assert untracked == set(EXTRAS) | {"tests/test_hia_cold_archive_forward_read.py"}, untracked
        relocations = []
        for name in EXTRAS:
            path = source / name
            assert name not in by_name
            raw, _ = physical(path)
            dest = output / "development-metadata" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            assert not dest.exists()
            path.rename(dest)
            assert physical(dest)[0] == raw and not path.exists()
            relocations.append({"from": name, "to": str(dest), **pin(raw)})
        report["development_metadata_relocations"] = relocations
        all_entries = entries + [{"path": "tests/test_hia_cold_archive_forward_read.py",
                                 "mode": "100644", "git_blob": None}]
        after = sorted(inventory(all_entries, False), key=lambda r: r["path"])
        assert len(after) == 8598
        changed = []
        for row in after:
            old = by_name.get(row["path"])
            if old == row:
                continue
            assert row["path"] in ALLOWED, row["path"]
            oldraw = b"" if old is None else git("cat-file", "blob", old["git_blob"])
            newraw = physical(source / row["path"])[0]
            if old is not None:
                assert pin(oldraw) == {k: old[k] for k in ("bytes", "sha256", "git_blob")}
            changed.append({"path": row["path"], "mode": row["mode"],
                            "before": old, "after": row,
                            "before_base64": None if old is None else base64.b64encode(oldraw).decode(),
                            "after_base64": base64.b64encode(newraw).decode()})
        assert {r["path"] for r in changed} == ALLOWED
        old_contract = json.loads(git("cat-file", "blob", by_name["docs/HIA_SELFHOST_CORE_SUPPORT.json"]["git_blob"]))
        new_contract = json.loads(physical(source / "docs/HIA_SELFHOST_CORE_SUPPORT.json")[0])
        def leaves(before, after, path=()):
            if type(before) is not type(after):
                return [list(path)]
            if isinstance(before, dict):
                assert set(before) == set(after), path
                return [p for key in before for p in leaves(before[key], after[key], path + (key,))]
            if isinstance(before, list):
                assert len(before) == len(after), path
                return [p for index, value in enumerate(before) for p in leaves(value, after[index], path + (str(index),))]
            return [] if before == after else [list(path)]
        expected_leaf = ["source_identity", "files", "examples/hia_bootstrap/cold_master_archive.hepta"]
        assert leaves(old_contract, new_contract) == [expected_leaf]
        assert old_contract["source_identity"]["files"][expected_leaf[-1]] == by_name[expected_leaf[-1]]["sha256"]
        assert new_contract["source_identity"]["files"][expected_leaf[-1]] == pin(physical(archive)[0])["sha256"]
        report["contract_changed_leaves"] = [expected_leaf]
        for name in ("docs/HIA_NATIVE_SOURCE_AUTHORITY.json", "docs/HIA_COLD_PLAN_CATALOG.json",
                     "docs/HIA_NATIVE_SELFHOST_METADATA.json"):
            assert pin(physical(source / name)[0]) == {k: by_name[name][k] for k in ("bytes", "sha256", "git_blob")}
        assert git("rev-parse", "HEAD").decode().strip() == HEAD
        status = git("status", "--porcelain", "--untracked-files=all").decode()
        assert set(git("diff", "--name-only").decode().splitlines()) == ALLOWED - {"tests/test_hia_cold_archive_forward_read.py"}
        assert git("ls-files", "--others", "--exclude-standard").decode().splitlines() == ["tests/test_hia_cold_archive_forward_read.py"]
        report["source_after"] = save(output / "source-after.json", after)
        packet = {"schema": "hepta.archive-forward.complete-authoring-before-after.v1",
                  "base_commit": HEAD, "base_tree": TREE,
                  "all_tracked_source_before_after": True,
                  "before_inventory": report["source_before"], "after_inventory": report["source_after"],
                  "changed": changed}
        report["changes_packet"] = save(output / "candidate-source-changes.json", packet)
        report.update(passed=True, after_files=len(after),
                      before_bytes=sum(r["bytes"] for r in before),
                      after_bytes=sum(r["bytes"] for r in after),
                      changed=[{"path": r["path"], "before": r["before"], "after": r["after"]} for r in changed],
                      source_git_status=status, preparation=prepared)
        print("ARCHIVE_FORWARD_NATIVE_SOURCE_AUTHORING_PASS",
              json.dumps({"changes": len(changed), "archive_source": pin(first),
                          "whole_cold_qualified": False}, sort_keys=True), flush=True)
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        save(output / "report.json", report)


if __name__ == "__main__":
    main()
