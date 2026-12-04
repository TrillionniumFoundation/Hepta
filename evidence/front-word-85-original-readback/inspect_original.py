"""Read the fixed, completed 85a artifact; never execute artifact code.

Every ZIP byte and member is hashed. The complete published AZ03 reader and
five pure prior semantic definitions decode retained journals and owner records.
This observer does not qualify native code, reconstruct missing records, replay
a request or change the original work/cleanup budget.
"""
import argparse
import ast
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import time
import types
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PINS = {
    "frozen_journal_reader.py": "2c1352da0155689e598f73d7f95003aad5675747619aa1652100a5a2f837a462",
    "analyze_91.original.py.txt": "31422b671856c51d728acac9db2f6263d5753adad26ffc0cd2e325c9bc283e55",
    "EXPECTED-SOURCES.json": "e7df2c572fe3c43cb1a0a1e7ccbfb1cea5d767325bb7ed0250f7b69800568f02",
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha(raw)}


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON field")
        result[key] = value
    return result


def read_json(raw):
    def invalid(value):
        raise ValueError("non-JSON numeric token: " + value)
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def physical(info):
    return tuple(getattr(info, key) for key in (
        "st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns"))


def put(output, name, value):
    raw = canonical(value)
    path = output / name
    with path.open("xb") as stream:
        stream.write(raw)
    return {"name": name, **pin(raw)}


def readers():
    raw = {}
    for name, digest in PINS.items():
        raw[name] = (HERE / name).read_bytes()
        require(sha(raw[name]) == digest, "fixed reader input changed: " + name)
    reader = types.ModuleType("fixed_journal_reader")
    reader.__file__ = str(HERE / "frozen_journal_reader.py")
    exec(compile(raw["frozen_journal_reader.py"], reader.__file__, "exec"), reader.__dict__)
    namespace = {"reader": reader, "struct": struct, "pin": pin}
    selected_names = {"inner_clock", "clock_controls", "TimedRecords", "signed", "owner"}
    tree = ast.parse(raw["analyze_91.original.py.txt"])
    definitions = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef))
                   and node.name in selected_names]
    require({node.name for node in definitions} == selected_names, "fixed semantic definitions differ")
    # No old top-level ZIP, Git, process or native operation is evaluated.
    exec(compile(ast.Module(body=definitions, type_ignores=[]), "<fixed-pure-semantics>", "exec"), namespace)
    analyze = types.FunctionType(reader.analyze.__code__,
        dict(reader.analyze.__globals__, Records=namespace["TimedRecords"]),
        reader.analyze.__name__, reader.analyze.__defaults__, reader.analyze.__closure__)
    controls = {"journal": reader.control_tests(), "clock": namespace["clock_controls"]()}
    return raw, reader, namespace["owner"], analyze, controls


def source_manifest(raw):
    require(len(raw) >= 32 and raw[:8] == b"HIASXM01", "source manifest header")
    count, version, reserved = struct.unpack_from("<3Q", raw, 8)
    require((count, version, reserved) == (1910, 1, 0), "fixed complete source domain")
    at, previous, rows = 32, b"", {}
    for _ in range(count):
        require(at + 48 <= len(raw), "truncated source descriptor")
        n, size = struct.unpack_from("<2Q", raw, at)
        digest = raw[at + 16:at + 48].hex()
        at += 48
        require(0 < n <= 4095 and at + n <= len(raw) and size <= 67108864, "source extent")
        name = raw[at:at + n]
        require(name > previous and re.fullmatch(rb"[A-Za-z0-9_./-]+", name) is not None,
                "source ordering/name")
        require(all(part not in (b"", b".", b"..", b".git", b"__pycache__")
                    for part in name.split(b"/")), "source path component")
        rows[name.decode("ascii")] = {"bytes": size, "sha256": digest}
        at += n
        previous = name
    require(at == len(raw), "source manifest suffix")
    return rows


def archive_members(raw, expected, physical_members, phase_prefix):
    require(len(raw) >= 64 and raw[:8] == b"HIAQAR01", "phase archive header")
    count, nodes, plan_size = struct.unpack_from("<3Q", raw, 8)
    require(0 < count <= 4096 and nodes == expected["node_count"]
            and raw[32:64].hex() == expected["plan_sha256"] and 32 <= plan_size <= 67108864,
            "phase archive complete planned domain")
    at, rows, previous = 64, {}, b""
    for _ in range(count):
        require(at + 176 <= len(raw), "phase archive member header truncated")
        n, size = struct.unpack_from("<2Q", raw, at)
        digest = raw[at + 16:at + 48].hex()
        name_raw = raw[at + 48:at + 176]
        require(0 < n < 128 and name_raw[n:] == bytes(128 - n) and name_raw[0] != 46
                and name_raw[:n] > previous
                and re.fullmatch(rb"[A-Za-z0-9_.-]+", name_raw[:n]) is not None,
                "phase archive member name")
        name = name_raw[:n].decode("ascii")
        require(name not in rows, "phase archive duplicate member")
        at += 176
        require(size <= len(raw) - at, "phase archive payload truncated")
        payload = raw[at:at + size]
        actual = pin(payload)
        require(actual == {"bytes": size, "sha256": digest}, "phase archive payload hash")
        other = physical_members.get(phase_prefix + name)
        if other is not None:
            require(actual == {key: other[key] for key in ("bytes", "sha256")},
                    "phase archive differs from retained ordinary member")
        rows[name] = {**actual, "ordinary_member_present": other is not None}
        previous = name_raw[:n]
        at += size
    require(at == len(raw), "phase archive suffix")
    require("evidence.hiaqj" in rows, "phase archive omitted its complete journal")
    return {"node_count": nodes, "plan_bytes": plan_size,
            "plan_sha256": expected["plan_sha256"], "members": rows}


def verify_complete_cold(report):
    """Strict projection of already-read bytes, never a native execution grant."""
    require(report['source_count'] == 1910 and report['planned_phases'] == 60
            and report['planned_nodes'] == 479882, 'complete current source and original phase domain')
    require(report['complete_expected_phase_journals'] == 60
            and report['complete_sealed_archives'] == 60
            and not report['absent_phases'] and not report['decode_errors']
            and not report['archive_errors'], 'all sixty original records and sealed archives required')
    for scope in ('construction', 'cold'):
        value = report['owners'][scope]
        words = value['header_words']
        require(type(value['returncode']) is int and value['returncode'] == 0
                and value['timed_out'] is False and value['echild'] is True
                and type(value['remaining']) is int and value['remaining'] == 0,
                'original owner did not finish with ECHILD')
        require(words[6:8] == [180, 3000000000] and words[9] == 0
                and words[10] == 0 and words[13] == 1 and words[24] == 0,
                'original complete owner words differ')
        require(type(value['work_ns']) is int and 0 < value['work_ns'] <= 180000000000
                and type(value['cleanup_ns']) is int and 0 <= value['cleanup_ns'] <= 3000000000,
                'original owner exceeded its existing bound')
    expected = {'bytes': 641344,
                'sha256': 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'}
    require(set(report['compiler_generations']) == {'B1', 'B2', 'B3'}
            and all(value == expected for value in report['compiler_generations'].values()),
            'actual three compiler images differ')
    return {'complete_original_cold_records_verified': True,
            'source_qualification_claimed': False, 'installation_authority_granted': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--controls-only", action="store_true")
    args = parser.parse_args()
    raw_sources, reader, owner, analyze, controls = readers()
    if args.controls_only:
        print(json.dumps({"controls": controls, "native_images_executed": 0}), flush=True)
        return
    require(args.zip is not None and args.output is not None and not args.output.exists(), "new readback output required")
    args.output.mkdir(mode=0o700, parents=False)
    expected = read_json(raw_sources["EXPECTED-SOURCES.json"])
    require(expected["source_count"] == 1910 and expected["planned_phases"] == 60
            and expected["planned_nodes"] == 479882, "fixed expected full domain changed")
    report = {"schema": "hepta.hia.front-word-85-original-artifact-readback.v1",
              "readback_complete": False, "qualification": False,
              "native_images_executed": 0, "jobs_replayed": 0, "budgets_changed": False,
              "source": expected["source"], "artifact": expected["artifact"],
              "reader_inputs": {name: pin(raw) for name, raw in raw_sources.items()},
              "reader_controls": controls, "phases": [], "phase_archives": [],
              "elapsed_sums_are_not_wall_time": True, "inner_elapsed_is_nested_not_additive": True}
    begin = time.monotonic_ns()
    original = args.zip.lstat()
    require(stat.S_ISREG(original.st_mode) and original.st_size == expected["artifact"]["bytes"], "original ZIP kind/extent")
    descriptor = os.open(args.zip, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        require(physical(os.fstat(descriptor)) == physical(original), "original ZIP opened identity")
        digest = hashlib.sha256()
        with os.fdopen(os.dup(descriptor), "rb") as stream:
            while block := stream.read(1 << 20):
                digest.update(block)
        require(digest.hexdigest() == expected["artifact"]["sha256"], "complete original ZIP digest")
        report["whole_zip_bytes_verified"] = True
        with os.fdopen(os.dup(descriptor), "rb") as stream, zipfile.ZipFile(stream) as archive:
            infos = archive.infolist()
            names = [info.filename for info in infos]
            require(len(names) == len(set(names)), "duplicate ZIP names")
            inventory = {}
            for info in infos:
                require(not info.filename.startswith("/") and all(part not in (".", "..", "")
                    for part in info.filename.rstrip("/").split("/")), "unsafe ZIP member path")
                mode = info.external_attr >> 16
                require(not stat.S_ISLNK(mode), "ZIP symlink member")
                h = hashlib.sha256()
                git = hashlib.sha1(b"blob " + str(info.file_size).encode() + b"\0")
                extent = 0
                with archive.open(info) as member:
                    while block := member.read(1 << 20):
                        extent += len(block)
                        h.update(block)
                        git.update(block)
                require(extent == info.file_size, "whole ZIP member extent")
                inventory[info.filename] = {"bytes": extent, "sha256": h.hexdigest(),
                    "git_blob": git.hexdigest(), "crc32": info.CRC, "compressed_bytes": info.compress_size,
                    "mode": mode, "is_directory": info.is_dir()}
            report["inventory"] = put(args.output, "COMPLETE-INVENTORY.json", inventory)
            report["whole_member_count"] = len(inventory)
            report["whole_member_bytes"] = sum(row["bytes"] for row in inventory.values())

            def unique_suffix(suffix):
                if suffix in inventory:
                    return suffix
                choices = [name for name in names if name == suffix or name.endswith("/" + suffix)]
                require(len(choices) == 1, "original member inventory differs: " + suffix)
                return choices[0]

            def read(name):
                raw = archive.read(name)
                require(pin(raw) == {key: inventory[name][key] for key in ("bytes", "sha256")},
                        "member changed after full inventory")
                return raw

            identity_name = unique_suffix("source-identity.json")
            identity = read_json(read(identity_name))
            require(identity == dict(expected["source"], tracked_status=""), "exact original source identity")
            report["source_identity"] = {"member": identity_name, "document": identity, **inventory[identity_name]}
            manifest_name = unique_suffix("preparation/source-manifest.hiasxm")
            manifest_raw = read(manifest_name)
            require(pin(manifest_raw) == expected["manifest"], "complete expected source manifest")
            source_rows = source_manifest(manifest_raw)
            require(source_rows == {name: {key: row[key] for key in ("bytes", "sha256")}
                    for name, row in expected["sources"].items()}, "full source manifest contents differ")
            catalog_name = unique_suffix("source-export/run/source/docs/HIA_COLD_PLAN_CATALOG.json")
            source_prefix = catalog_name[:-len("docs/HIA_COLD_PLAN_CATALOG.json")]
            full_source = {}
            for name, expected_row in expected["sources"].items():
                selected = source_prefix + name
                require(selected in inventory, "native exporter omitted original source: " + name)
                actual = inventory[selected]
                require(all(actual[key] == expected_row[key] for key in ("bytes", "sha256", "git_blob")),
                        "exported full source differs from frozen Git input: " + name)
                full_source[name] = {"member": selected, **actual, "expected_git_mode": expected_row["git_mode"]}
            report["source_readback"] = put(args.output, "SOURCE-READBACK.json", full_source)
            report["source_count"] = len(full_source)
            report["source_bytes"] = sum(row["bytes"] for row in full_source.values())
            catalog = read_json(read(catalog_name))
            plans = {row["id"]: row for row in catalog}
            require(len(catalog) == len(plans) == 60 and sum(row["node_count"] for row in catalog) == 479882,
                    "full original qualification domain changed")
            report["planned_phases"] = 60
            report["planned_nodes"] = 479882
            report["catalog"] = put(args.output, "PLAN-CATALOG.json", catalog)
            report["owners"] = {}
            for scope, suffix in (("construction", "build/toolchain/process-owner.receipt"),
                                  ("cold", "cold-chain/cold/process-owner.receipt")):
                name = unique_suffix(suffix)
                raw = read(name)
                report["owners"][scope] = {"member": name, "raw_hex": raw.hex(), **owner(raw)}
            put(args.output, "OWNERS.json", report["owners"])
            print(json.dumps({"owner_readback": {scope: {key: value[key] for key in
                  ("returncode", "work_ns", "cleanup_ns", "timed_out", "echild", "remaining")}
                  for scope, value in report["owners"].items()}, "qualification": False}), flush=True)
            records = {}
            for suffix in ("build/qualification.json", "preseed/report.json", "preparation/report.json",
                           "cold-chain/report.json", "cold-chain/qualification.json", "cold-chain/cold/final-cold.json",
                           "current-cold-readback.json", "ci-outcomes.json", "frontend-images.json"):
                choices = [name for name in names if name == suffix or name.endswith("/" + suffix)]
                if choices:
                    require(len(choices) == 1, "metadata duplicate: " + suffix)
                    name = choices[0]
                    records[suffix] = {"member": name, "original": read_json(read(name)), **inventory[name]}
            report["original_metadata"] = put(args.output, "ORIGINAL-METADATA.json", records)
            role_members = defaultdict(list)
            for name, row in inventory.items():
                if "/toolchain/roots/" in name and not row["is_directory"]:
                    role_members[row["sha256"]].append({"member": name, "bytes": row["bytes"]})
            report["full_role_members"] = dict(role_members)
            journals = [name for name in names if name.endswith("/evidence.hiaqj")]
            for name in sorted(journals):
                require(time.monotonic_ns() - begin < 1100 * 10**9, "read-only observation bound")
                phase = name.split("/")[-2]
                scope = "cold" if "/cold/qualification/" in name else "construction"
                row = {"scope": scope, "phase": phase, "member": name}
                raw = read(name)
                try:
                    row.update(analyze(raw))
                    if scope == "cold":
                        require(phase in plans, "unexpected cold journal phase")
                        row["expected_node_count"] = plans[phase]["node_count"]
                        row["complete_expected_records"] = (row["diagnostic_complete"]
                            and row["complete_records"] == row["expected_node_count"])
                except Exception as error:
                    row.update(diagnostic_error=type(error).__name__ + ": " + str(error),
                               diagnostic_complete=False, physical_bytes=len(raw), physical_sha256=sha(raw))
                runs = row.pop("runs", [])
                row["runs_file"] = put(args.output, scope + "-" + phase + "-runs.json", runs)
                native = defaultdict(lambda: {"calls": 0, "native_elapsed_ns": 0, "outer_elapsed_ns": 0})
                for run in runs:
                    inner = run.get("native_inner_clock")
                    if inner is not None:
                        item = native[inner["image_sha256"]]
                        item["calls"] += 1
                        item["native_elapsed_ns"] += inner["elapsed_ns"]
                        item["outer_elapsed_ns"] += run["elapsed_ns"]
                row["native_image_groups"] = dict(native)
                for digest, group in row.get("image_groups", {}).items():
                    group["artifact_members"] = role_members.get(digest, [])
                report["phases"].append(row)
                print(json.dumps({key: row[key] for key in ("scope", "phase", "complete_records",
                    "expected_node_count", "complete_run_records", "complete_target_elapsed_ns",
                    "diagnostic_complete", "complete_expected_records", "diagnostic_error") if key in row}), flush=True)
            for name in sorted(names):
                if "/cold/qualification/" not in name or not name.endswith(".hiaqar"):
                    continue
                phase = name.rsplit("/", 1)[1][:-7]
                row = {"member": name, "phase": phase, **inventory[name]}
                try:
                    require(phase in plans, "unexpected archive phase")
                    row.update(archive_members(read(name), plans[phase], inventory,
                                              name[:-7] + "/"))
                    row["complete_byte_inventory_verified"] = True
                except Exception as error:
                    row.update(complete_byte_inventory_verified=False,
                               error=type(error).__name__ + ": " + str(error))
                report["phase_archives"].append(row)
            cold = [row for row in report["phases"] if row["scope"] == "cold"]
            present = {row["phase"] for row in cold}
            report["absent_phases"] = [row["id"] for row in catalog if row["id"] not in present]
            report["complete_expected_phase_journals"] = sum(row.get("complete_expected_records", False) for row in cold)
            report["complete_sealed_archives"] = sum(row["complete_byte_inventory_verified"] for row in report["phase_archives"])
            report["decode_errors"] = [row["member"] for row in report["phases"] if "diagnostic_error" in row]
            report["archive_errors"] = [row["member"] for row in report["phase_archives"] if not row["complete_byte_inventory_verified"]]
            report["compiler_generations"] = {}
            for generation in ("B1", "B2", "B3"):
                member = unique_suffix("cold-chain/cold/qualification/base/" + generation + ".flat")
                report["compiler_generations"][generation] = pin(read(member))
            report["complete_cold_boundary"] = verify_complete_cold(report)
        require(physical(os.fstat(descriptor)) == physical(original) == physical(args.zip.lstat()), "original ZIP physical identity changed")
        require(all(sha((HERE / name).read_bytes()) == value for name, value in PINS.items()), "reader source changed")
        report["input_unchanged"] = True
        report["readback_complete"] = True
        report["observation_elapsed_ns"] = time.monotonic_ns() - begin
        report["source_qualification_claimed"] = False
        result = put(args.output, "READBACK.json", report)
        print(json.dumps({"report": result, "readback_complete": True,
              "complete_expected_phase_journals": report["complete_expected_phase_journals"],
              "complete_sealed_archives": report["complete_sealed_archives"],
              "absent_phases": report["absent_phases"], "decode_errors": report["decode_errors"],
              "archive_errors": report["archive_errors"], "qualification": False}), flush=True)
        require(not report["decode_errors"] and not report["archive_errors"], "read-only decoder errors retained")
    finally:
        os.close(descriptor)


if __name__ == "__main__":
    main()
