"""Transport the retained old-1889 capsule and qualify owned-input rebuilding.

This is an external CI observer. The original receipt paths are mounted in an
outer transport namespace. The product's inner namespace exposes only the new
installation and output, using the frozen installed-input profile.
"""
from hashlib import sha1, sha256
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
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


def unpack(archive, output):
    raw = (ROOT / EVIDENCE / "INVENTORY.json").read_bytes()
    m.require(sha256(raw).hexdigest() == INVENTORY_SHA, "independent complete inventory differs")
    inventory = m.read_json(raw)
    m.require(inventory["source_head"] == SOURCE_HEAD and inventory["original_prefix"] == ORIGINAL
              and inventory["file_count"] == len(inventory["files"]) == 1897
              and inventory["source_count"] == 1889 and inventory["total_bytes"] == 683934198
              and inventory["archive"] == m.pin(archive.read_bytes()), "capsule inventory identity differs")
    output.mkdir(mode=0o700)
    found, physical = set(), {}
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
             "inventory": m.pin(raw), "file_count": len(found), "total_bytes": inventory["total_bytes"],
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parts-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    output = args.output.absolute()
    m.require(not output.exists(), "new CI observer output required")
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.audit.installed-native-inputs-full.v1", "passed": False,
              "profile": m.PROFILE, "source_head": SOURCE_HEAD, "source_count": 1889,
              "current_1913_qualification_granted": False, "production_activated": False,
              "qualification_seconds": 1830, "cleanup_seconds": 3, "commands": []}
    try:
        profile = (ROOT / "tools/hia_installed_native_inputs.py").read_bytes()
        m.require(sha256(profile).hexdigest() == PROFILE_SHA, "reviewed profile source differs")
        for name in ("transport", "work", "logs"):
            (output / name).mkdir(mode=0o700)
        archive = assemble(output / "transport", args.parts_sha256)
        inventory, physical, proof = unpack(archive, output / "transport/unpacked")
        m.create(output / "transport/UNPACK.json", m.json_bytes(proof))
        payload, work = output / "transport/unpacked/retained", output / "work"
        def run(label, arguments, timeout):
            command = outer_command(payload, work, arguments)
            row = {"label": label, "argv": command, "outer_observer_timeout": timeout}
            report["commands"].append(row)
            with (output / "logs" / (label + ".stdout")).open("xb") as stdout, \
                    (output / "logs" / (label + ".stderr")).open("xb") as stderr:
                child = subprocess.run(command, stdout=stdout, stderr=stderr, timeout=timeout)
            row["returncode"] = child.returncode
            row["stdout"] = m.pin((output / "logs" / (label + ".stdout")).read_bytes())
            row["stderr"] = m.pin((output / "logs" / (label + ".stderr")).read_bytes())
            m.require(child.returncode == 0, "original native profile failed: " + label)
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
        after = {name: m.identity((payload / name).stat(follow_symlinks=False))
                 for name in inventory["files"]}
        m.require(after == physical, "original transported payload identity changed")
        report.update(passed=True, complete_owned_installation=True, original_inputs_unavailable=True,
                      actual_installed_native_rebuild=True, exact_package_rebuilt=True,
                      installation_preserved=True, transport_preserved=True,
                      result=m.pin(result_raw), package=result["child"]["package"])
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        m.create(output / "RESULT.json", m.json_bytes(report))
        print(json.dumps(report, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
