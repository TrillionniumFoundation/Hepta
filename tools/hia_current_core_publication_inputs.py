"""Explicit cold-publication inputs for the current-Core native pipeline.

This does not accept or synthesize COMPONENT_PRODUCTION/HIANAM evidence.
The independent ordinary seven-phase component builder remains unchanged.
Every production selection reopens the actual native-v2 cold inputs, current
source domain, complete toolchain inventory and retained construction receipts.
"""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path, PurePosixPath
import os
import re
import struct

from tools.hia_current_core_build_io import capture, json_bytes, parse_json, pin, require_pin
from hepta.hia_current_core_pipeline_protocol import IMAGE_LIMIT, ROLE_NAMES

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "hepta.hia.current-core-cold-publication-inputs.v1"
PLAN = "examples/hia_bootstrap/cold_build_plans/build-plan.json"
SOURCES = {role: "examples/hia_bootstrap/current_budgeted_core_" + role + ".hepta" for role in ROLE_NAMES}
PUBLICATIONS = {role: "components/current-budgeted-core/" + role + ".flat" for role in ROLE_NAMES}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked_path(value):
    require(type(value) is str and 0 < len(value) <= 4095 and "\0" not in value,
            "bounded original absolute path required")
    p = Path(value)
    require(p.is_absolute() and ".." not in p.parts and str(p) == value,
            "original location is not a normalized absolute path")
    return p


def relative_name(value):
    require(type(value) is str and 0 < len(value) <= 4095,
            "bounded manifest name required")
    try:
        value.encode("ascii")
    except UnicodeError as error:
        raise ValueError("native publication name is not ASCII") from error
    p = PurePosixPath(value)
    require(not p.is_absolute() and ".." not in p.parts and str(p) == value
            and "\0" not in value and "\\" not in value,
            "native publication name is redirected")
    return value


def source_manifest(raw):
    require(type(raw) is bytes and 32 <= len(raw) <= 4 << 20,
            "invalid bounded HIASXM01 input")
    require(raw[:8] == b"HIASXM01", "native source/tool manifest magic differs")
    count, version, reserved = struct.unpack_from("<3Q", raw, 8)
    require(1 <= count <= 16384 and version == 1 and reserved == 0,
            "native manifest count/version differs")
    result, at = {}, 32
    for _ in range(count):
        require(48 <= len(raw) - at, "native manifest row is truncated")
        size, extent = struct.unpack_from("<2Q", raw, at)
        require(1 <= size <= 4095 and size <= len(raw) - at - 48,
                "native manifest name is truncated")
        try:
            name = raw[at + 48:at + 48 + size].decode("ascii")
        except UnicodeError as error:
            raise ValueError("native manifest name is not ASCII") from error
        relative_name(name)
        require(name not in result, "native manifest repeats a path")
        result[name] = {"bytes": extent, "sha256": raw[at + 16:at + 48].hex()}
        at += 48 + size
    require(at == len(raw) and list(result) == sorted(result), "complete native manifest order/extent differs")
    return result


def construction_receipt(raw, source_raw, tool_raw, source_count, installed_count):
    require(type(raw) is bytes and len(raw) == 128 and raw[:8] == b"HIATBOK1",
            "complete original native construction receipt required")
    words = struct.unpack_from("<7Q", raw, 8)
    require(words == (1, 7, source_count, installed_count, len(source_raw), len(tool_raw), 0)
            and raw[64:96] == sha256(source_raw).digest()
            and raw[96:128] == sha256(tool_raw).digest(),
            "construction receipt does not bind both full manifests")


def construction_owner(raw):
    require(type(raw) is bytes and 256 <= len(raw) <= 1 << 20 and raw[:8] == b"HIACOR01",
            "complete original construction owner required")
    w = struct.unpack_from("<32Q", raw)
    require(w[16] <= 16384 and w[18] <= 4096 and len(raw) == 256 + w[16] * 40 + w[18] * 48,
            "construction owner record dimensions differ")
    require(w[6:8] == (180, 3000000000) and w[8] >= 2
            and w[1] == w[9] == 0 and w[11:14] == (1, 1, 1)
            and w[10] == w[14] == w[15] == w[17] == w[21] == w[24] == 0
            and w[22] == 1 and w[25:32] == (4096, 16384, 65536, 1, 0, 0, 0)
            and w[5] == w[4] + 180000000000 and w[4] <= w[19] <= w[5]
            and w[20] == w[19] + 3000000000 and w[19] <= w[23] <= w[20],
            "original 180+3 owner/cleanup/terminal fields differ")
    return {"nested_ns": w[19] - w[4], "cleanup_ns": w[23] - w[19]}


class CurrentCorePublicationInputs:
    """Fresh original-file capture, separate from all HIANAM/installed profiles."""
    def __init__(self, path, expected_sha256):
        require(type(expected_sha256) is str and re.fullmatch("[0-9a-f]{64}", expected_sha256),
                "exact publication-input record SHA256 required")
        self._files = {}
        self._cold = None
        self._sources = None
        primary = None
        try:
            self.path = checked_path(str(path))
            raw = self._read(self.path, 16384)
            require(sha256(raw).hexdigest() == expected_sha256, "publication-input record digest differs")
            value = parse_json(raw)
            require(type(value) is dict and set(value) == {
                "schema", "cold_report", "generation_index", "construction_report", "toolchain_root"}
                and value["schema"] == SCHEMA and json_bytes(value) == raw,
                "explicit publication record shape/canonical bytes differ")
            originals = {}
            for key in ("cold_report", "generation_index", "construction_report"):
                row = value[key]
                require(type(row) is dict and set(row) == {"path", "bytes", "sha256", "git_blob"},
                        "complete original input pin required")
                originals[key] = self._read(checked_path(row["path"]), 16 << 20)
                require_pin(originals[key], row)
            from tools.hia_cold_compiler import read_cold_build_inputs
            self._cold = read_cold_build_inputs(value["cold_report"]["path"],
                                               generation_index=value["generation_index"]["path"])
            require(self._cold.native and self._cold.report_bytes == originals["cold_report"]
                    and self._cold.location_bytes == originals["generation_index"],
                    "actual complete native-v2 cold admission is required")
            self._sources = self._cold.sources
            report = parse_json(originals["construction_report"])
            require(type(report) is dict and report.get("schema") ==
                    "hepta.hia.public-native-production-construction.v1"
                    and report.get("passed") is True and report.get("returncode") == 0
                    and type(report.get("returncode")) is int
                    and report.get("source_head") == self._cold.source_head
                    and report.get("target_or_successor_compiler_used") is False
                    and report.get("whole_cold_qualified") is False
                    and report.get("whole_native_delivery_qualified") is False
                    and report.get("current_source_hashes_preserved") is True,
                    "complete same-source original construction is required")
            root = checked_path(value["toolchain_root"])
            self.toolchain = root
            plan_raw = self._read(ROOT / PLAN, 16 << 20)
            plan = parse_json(plan_raw)
            require(type(plan) is dict, "current complete production plan must be an object")
            stages = plan.get("stages")
            require(type(stages) is list and len(stages) == 7
                    and type(plan.get("maximum_stage_imports")) is int
                    and 0 <= plan["maximum_stage_imports"] <= 64
                    and type(plan.get("publications")) is list,
                    "current complete seven-stage production plan required")
            installed = {}
            for row in plan["publications"]:
                require(type(row) is dict and type(row.get("flags")) is int
                        and row["flags"] in (0, 1), "publication selection flags differ")
                if row["flags"] == 1:
                    name = relative_name(row["path"])
                    require(name not in installed and type(row["mode"]) is int
                            and row["mode"] in (0o400, 0o500)
                            and type(row["max_bytes"]) is int and row["max_bytes"] > 0,
                            "current publication plan repeats or changes an owned role")
                    installed[name] = row
            sm = self._read(root / "source.manifest.hiasxm", 4 << 20)
            tm = self._read(root / "toolchain.manifest.hiasxm", 4 << 20)
            sm_rows, tm_rows = source_manifest(sm), source_manifest(tm)
            require(set(sm_rows) == set(self._sources)
                    and {n: row["sha256"] for n, row in sm_rows.items()} == self._sources,
                    "construction and complete current cold source domains differ")
            for name, row in sm_rows.items():
                actual = self._read(ROOT / name, max(row["bytes"], 1))
                require({"bytes": len(actual), "sha256": sha256(actual).hexdigest()} == row,
                        "complete current native source changed")
            require(set(tm_rows) == set(installed) and report.get("installed") == tm_rows,
                    "full original installed inventory differs from current publication plan")
            for name, row in tm_rows.items():
                actual = self._read(root / name, installed[name]["max_bytes"])
                captured = self._files[str(root / name)][1]
                require({"bytes": len(actual), "sha256": sha256(actual).hexdigest()} == row
                        and captured["mode"] == installed[name]["mode"],
                        "actual full toolchain member bytes/mode differ")
            receipt = self._read(root / "build.receipt", 128)
            construction_receipt(receipt, sm, tm, len(sm_rows), len(tm_rows))
            require(report.get("stdout") == {"bytes": len(receipt), "sha256": sha256(receipt).hexdigest()}
                    and report.get("source_manifest") == {"bytes": len(sm), "sha256": sha256(sm).hexdigest()}
                    and report.get("tool_manifest") == {"bytes": len(tm), "sha256": sha256(tm).hexdigest()}
                    and report.get("source_count") == len(sm_rows)
                    and report.get("installed_count") == len(tm_rows),
                    "actual manifest/receipt counts do not match original report")
            owner = self._read(root / "process-owner.receipt", 1 << 20)
            owner_result = construction_owner(owner)
            require(report.get("owner_receipt") == {"bytes": len(owner), "sha256": sha256(owner).hexdigest()}
                    and report.get("native_nested_ns") == owner_result["nested_ns"]
                    and report.get("native_cleanup_ns") == owner_result["cleanup_ns"],
                    "original owner and reported terminal times differ")
            actual_stages = []
            for stage in stages:
                folder = root / "build-evidence" / ("s" + str(stage["id"]))
                stage_receipt = self._read(folder / "driver.receipt", 64)
                # Bound this full original-file data read to 1 GiB. This does
                # not alter the native driver or its operation/work budgets.
                journal = self._read(folder / "evidence.hiaqj", 1 << 30)
                require(len(stage_receipt) == 64 and struct.unpack_from("<4Q", stage_receipt) ==
                        (int.from_bytes(b"HIAQOK01", "little"), stage["nodes"], stage["plan_bytes"], len(journal))
                        and stage_receipt[32:] == sha256(journal).digest(),
                        "complete actual stage journal/receipt differs")
                actual_stages.append({"id": stage["id"], "name": stage["name"], "nodes": stage["nodes"],
                    "plan_sha256": stage["plan_sha256"],
                    "receipt": {"bytes": len(stage_receipt), "sha256": sha256(stage_receipt).hexdigest()},
                    "journal": {"bytes": len(journal), "sha256": sha256(journal).hexdigest()}})
            require(report.get("stages") == actual_stages
                    and report.get("total_nodes") == sum(x["nodes"] for x in actual_stages),
                    "complete seven-stage retained observations differ")
            self.images = {}
            component_rows = {}
            for role in ROLE_NAMES:
                name = PUBLICATIONS[role]
                require(name in installed and installed[name]["name"] == "current-budgeted-core-" + role + ".flat"
                        and installed[name]["mode"] == 0o400 and installed[name]["max_bytes"] == IMAGE_LIMIT,
                        "current raw-flat role publication differs")
                image = self._files[str(root / name)][0]
                source = self._files[str(ROOT / SOURCES[role])][0]
                require(0 < len(image) <= IMAGE_LIMIT and self._sources.get(SOURCES[role]) == sha256(source).hexdigest(),
                        "actual raw-flat source/image bound differs")
                self.images[role] = image
                component_rows[role] = {"source": SOURCES[role], "source_pin": pin(source),
                    "publication": name, "image_pin": pin(image), "mode": 0o400,
                    "abi": "u64 entry(readptr,u64,writeptr,u64,workptr,u64)",
                    "production_domain": "native-seven-stage-toolchain-publication"}
            self.identity = {"schema": SCHEMA, "record": pin(raw), "source_head": self._cold.source_head,
                "cold_report": pin(originals["cold_report"]), "generation_index": pin(originals["generation_index"]),
                "construction_report": pin(originals["construction_report"]),
                "build_receipt": pin(receipt), "source_manifest": pin(sm), "tool_manifest": pin(tm),
                "owner_receipt": pin(owner), "components": component_rows,
                "hianam_production_claimed": False, "compiler_correctness_proved": False,
                "installed_worker_qualified": False}
        except BaseException as error:
            primary = error
            raise
        finally:
            try:
                self.check()
            except BaseException as changed:
                if primary is None:
                    raise
                primary.add_note("publication-input final capture failed: " + str(changed))

    def _read(self, path, maximum):
        path = checked_path(str(path))
        raw, observed = capture(path, maximum)
        key = str(path)
        if key in self._files:
            require((raw, observed) == self._files[key][:2], "recaptured input changed")
            self._files[key] = (raw, observed, min(maximum, self._files[key][2]))
        else:
            self._files[key] = (raw, observed, maximum)
        return raw

    def check(self):
        for name, (raw, observed, maximum) in self._files.items():
            require(capture(Path(name), maximum) == (raw, observed), "publication input changed after capture")
        if self._cold is not None:
            self._cold.unchanged()
            from tools.build_hia_json_preflight import current_sources
            require(current_sources() == self._sources, "current native source domain changed")

    def original_files(self):
        return {name: {"pin": pin(raw), "physical": observed} for name, (raw, observed, _) in self._files.items()}
