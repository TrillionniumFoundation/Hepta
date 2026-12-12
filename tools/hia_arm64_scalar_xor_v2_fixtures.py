"""Frozen legacy scalar workload plus the exact public fresh-Agent XOR program.

Fixture construction is pure data handling, without producer import or target
execution. Original v1 fixture bytes are preserved.
"""
from hashlib import sha256
import json
from pathlib import Path

from tools.qualify_hia_macos_arm64_scalar import (
    canonical, fixtures as legacy_fixtures, fixture_files as legacy_fixture_files,
)

ROOT = Path(__file__).resolve().parents[1]
FRESH_NAME = "hia_audit_transform"
FRESH_CORE_PATH = "examples/hia_portable_scalar_xor_v2/fresh_agent.core.hepta"
FRESH_CORE_SHA256 = "5d2a4740f61d881aa90e4cbbaea25cecb60281242da9ef50ab22c33cc91cab00"
LEGACY_FIXTURE_MAP_SHA256 = "7daf9dff3dfe8728d45de51a3f2c89cf018c959606ebf46096a909ea25071e16"
LEGACY_PROGRAMS, LEGACY_CASES = 11, 868
XOR_PROGRAMS, XOR_CASES = 1, 256
TOTAL_PROGRAMS, TOTAL_CASES = 12, 1124


def _require(condition, message):
    if not condition:
        raise ValueError("E_HIA_SCALAR_XOR_V2_FIXTURE: " + message)


def fresh_core_bytes():
    raw = (ROOT / FRESH_CORE_PATH).read_bytes()
    _require(len(raw) == 637 and sha256(raw).hexdigest() == FRESH_CORE_SHA256,
             "exact retained fresh-Agent Core bytes")
    return raw


def xor_cases():
    return [{"arguments": [value], "expected": ((value ^ 90) + 17) & 255}
            for value in range(XOR_CASES)]


def fixtures():
    workload = legacy_fixtures()
    _require(len(workload) == LEGACY_PROGRAMS
             and sum(len(row["cases"]) for row in workload) == LEGACY_CASES,
             "original eleven-program workload")
    document = json.loads(fresh_core_bytes())
    _require(document["functions"][0]["name"] == FRESH_NAME,
             "original fresh-Agent export name")
    _require(FRESH_NAME not in {row["name"] for row in workload},
             "separate new export")
    workload.append({"name": FRESH_NAME, "type": "u8", "document": document,
                     "cases": xor_cases(), "domain": "all-u8-xor-v2"})
    return workload


def fixture_files():
    files = legacy_fixture_files()
    identity = {name: sha256(raw).hexdigest() for name, raw in files.items()}
    _require(len(files) == 22 and sha256(canonical(identity)).hexdigest() == LEGACY_FIXTURE_MAP_SHA256,
             "all original twenty-two fixture bytes")
    files[FRESH_NAME + ".core.json"] = fresh_core_bytes()
    files[FRESH_NAME + ".cases.json"] = canonical(xor_cases())
    _require(len(files) == 24, "exact v2 fixture inventory")
    return files


def qualification_scope():
    return {
        "legacy": {"programs": LEGACY_PROGRAMS, "cases": LEGACY_CASES,
                   "fixture_map_sha256": LEGACY_FIXTURE_MAP_SHA256,
                   "producer": "original-v1"},
        "xor": {"programs": XOR_PROGRAMS, "cases": XOR_CASES, "export": FRESH_NAME,
                "core_file_sha256": FRESH_CORE_SHA256, "producer": "explicit-xor-v2",
                "domain": "all-u8"},
        "total_programs": TOTAL_PROGRAMS, "total_cases": TOTAL_CASES,
        "new_platform_execution_implied_by_historical_evidence": False,
    }


def legacy_object_identities(platform):
    _require(type(platform) is str and platform in ("macos", "android"),
             "one fixed original object format")
    path = ROOT / "examples" / "hia_portable_scalar_xor_v2" / (platform + "_v1_objects.json")
    document = json.loads(path.read_bytes())
    _require(document["public_commit"] == "6774d3f836d5b48f653fd31dee26d31c56e8c912"
             and document["tree"] == "41acdb97ee1ac5ed6aeffd01997f7f2579bed490",
             "reviewed original v1 source identity")
    objects = document["objects"]
    _require(type(objects) is dict, "plain original object identity map")
    for row in objects.values():
        _require(type(row) is dict and type(row.get("bytes")) is int
                 and 0 < row["bytes"] <= 65536
                 and type(row.get("sha256")) is str and len(row["sha256"]) == 64
                 and all(char in "0123456789abcdef" for char in row["sha256"]),
                 "exact original object byte length and SHA256")
    _require(set(objects) == {row["name"] + ".o" for row in legacy_fixtures()},
             "complete original eleven-object index")
    return objects
