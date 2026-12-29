"""Offline selection for one pinned scalar workload. No transport or publication."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.hia_managed_worker.client import Hold, digest, matches, require, wire
from experiments.hia_scalar_windows.scalar_coff import TARGET as WINDOWS_TARGET, emit_windows_scalar
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
from hepta.hia_core_api import build_profiles
from hepta.hia_ios_arm64_scalar import (
    emit_ios_arm64_scalar_object, emit_ios_simulator_arm64_scalar_object,
)
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_program_native import emit_program_machine
from tools.qualify_hia_macos_arm64_scalar import canonical, fixtures

AUDIT = ROOT / "experiments/hia_agent_audit"
COMMON = "hia-platform-observation.json"
EMU = "hia-linux-aarch64-observation.json"
ANDROID = "hia-android-physical-c075072.json"
IOS = "hia-ios-simulator-sdk-8eea349.json"
WIN = "hia-windows-scalar.json"
PINS = {
    COMMON: "c08b1e747dc1cb68c38813d41435db152895ac8ab6ad87791c8ccd708c6b0eec",
    EMU: "8cc679e7460bacae6e9d29e8850be0b59cb1ecf17c512760ce787470fd8ef04a",
    ANDROID: "dce9f0a6c45e933220c616b4785737637cec10dd4e0f49b45e9c4beb15450df4",
    IOS: "8865fa066a7ef3e3c5c2962e8a75a96cf0d57b07b785478abbee8ea11daab2fc",
    WIN: "4eedb2e1b462fcaddbe7c7f8e13e50a685acbb0238f0473a8ea06780ce1590e4",
}
LIMIT = 8192
QUERY = "hia.offline.scalar-device-query.v1"
POLICY = {"execution_authorized": False, "deployment_authorized": False,
          "app_delivery_qualified": False, "mcp_registered": False,
          "device_identity_verified": False, "arbitrary_programs_qualified": False}
# OS, architecture, ABI, environment and target version are all exact. The version
# marks the scope in the receipt, never an inferred version of a peer's OS.
ROUTES = {
    "linux-x64": (("linux", "x86_64", "sysv-gnu", "host", "unversioned"),
                  "native", emit_program_machine, "native_observed", COMMON),
    "linux-arm64": (("linux", "aarch64", "aapcs64-gnu", "host", "unversioned"),
                    "aarch64-direct", emit_program_aarch64_direct, "qemu_only", EMU),
    "macos-arm64": (("macos", "arm64", "darwin-arm64", "host", "minimum-13.0"),
                    "macos-arm64-scalar-object-hosted", emit_macos_arm64_scalar_object,
                    "native_observed", COMMON),
    "android-arm64": (("android", "aarch64", "arm64-v8a", "device", "api-36"),
                      "android-arm64-scalar-object-hosted", emit_android_arm64_scalar_object,
                      "native_observed", ANDROID),
    "ios-arm64": (("ios", "arm64", "darwin-arm64", "device", "minimum-16.0"),
                  "ios-arm64-scalar-object-hosted", emit_ios_arm64_scalar_object,
                  "sdk_link_only", IOS),
    "ios-simulator-arm64": (("ios", "arm64", "darwin-arm64", "simulator", "minimum-16.0"),
                            "ios-simulator-arm64-scalar-object-hosted",
                            emit_ios_simulator_arm64_scalar_object, "sdk_link_only", IOS),
    "windows-x64": (("windows", "x86_64", "msvc-x64", "host", "unversioned"),
                    None, emit_windows_scalar, "pe_link_and_linux_ms_abi_only", WIN),
}
FIELDS = ("os", "arch", "abi", "environment", "target_version")


def evidence():
    data = {}
    for name, expected in PINS.items():
        raw = (AUDIT / name).read_bytes()
        require(digest(raw) == expected, "observation changed: " + name)
        data[name] = json.loads(raw)
    common, android = data[COMMON], data[ANDROID]
    emu = next(r for r in data[EMU]["scalar_programs"] if r["backend"] == "aarch64-direct")
    require(data[EMU]["same_source_platform_observation_sha256"] == PINS[COMMON]
            and emu["native_execution"] is False, "emulator scope")
    require(android["device"]["abi"] == "arm64-v8a" and android["device"]["api"] == 36
            and android["device"]["emulator_detected"] is False
            and android["device_execution_terminal_observed"] is True, "Android observation")
    for item in (emu, common["linux_x86_64"], common["apple"]["stdout"]["macos"],
                 android["observation"]):
        require(item["all_expected_results"] is True and item["cases"] == 868
                and item["programs"] == 11, "execution observation")
    require(data[WIN]["windows_execution"] is False and data[WIN]["linked_functions_byte_identical"] == 11
            and data[WIN]["linux_ms_abi_calls_passed"] == {"gcc": 868, "clang": 868}, "PE scope")
    require(data[IOS]["executables_launched"] == 0 and len(data[IOS]["links"]) == 2, "iOS scope")
    return data


def manifest(data):
    profiles = build_profiles()
    workload = [{k: row[k] for k in ("name", "core_sha256", "source_sha256",
                                      "cases_sha256", "logical_calls")}
                for row in data[COMMON]["common_programs"]]
    routes = {}
    for key, (fields, backend, _, scope, receipt) in ROUTES.items():
        if receipt == WIN:
            target, fmt, args = WINDOWS_TARGET, "COFF", None
            require(target == data[WIN]["target"], "Windows target")
        else:
            profile = profiles[backend]
            target, fmt, args = profile["target"], profile["format"], profile["cli_arguments"]
            if receipt == IOS:
                link = next(r for r in data[IOS]["links"] if r["backend"] == backend)
                require(target == link["target"] and fmt == "MACHO64"
                        and link["minimum_os"] == "16.0" and link["linked_functions_byte_identical"] == 11
                        and link["platform"] == (7 if fields[3] == "simulator" else 2)
                        and link["cross_platform_link_rejected"] is True, "Apple SDK target")
            else:
                require(matches({"target": target, "format": fmt, "cli_arguments": args},
                                data[COMMON]["targets"][backend]), "public profile changed")
            require(args == ["--backend", backend, "--target", target, "--kind", "object"],
                    "object-only selection")
        routes[key] = {
            "device": dict(zip(FIELDS, fields, strict=True)), "target": target, "format": fmt,
            "backend": backend, "cli_arguments": args, "evidence_level": scope,
            "native_observation": scope == "native_observed", "evidence_file": receipt,
            "device_app_requires_signing": key in ("ios-arm64", "android-arm64"),
            "simulator_runtime_observed": False if key == "ios-simulator-arm64" else None,
            "experimental_only": backend is None,
        }
    return {"schema": "hia.offline.scalar-device-manifest.v1", "observations": dict(PINS),
            "workload": workload, "workload_sha256": digest(wire(workload)),
            "routes": routes, "policy": dict(POLICY)}


def replay(key, data, doc):
    """Regenerate the exact selected objects in memory. No output code is returned."""
    _, backend, emit, _, receipt = ROUTES[key]
    observed = data[COMMON]["common_programs"]
    result = []
    for sample, ref in zip(fixtures(), observed, strict=True):
        name = sample["name"]
        checked = verify_program(sample["document"])
        require(name == ref["name"] and checked.sha256 == ref["core_sha256"]
                and digest(render_assembly(sample["document"]).encode()) == ref["source_sha256"]
                and digest(canonical(sample["cases"])) == ref["cases_sha256"]
                and len(sample["cases"]) == ref["logical_calls"], "workload changed")
        if receipt == WIN:
            row = next(r for r in data[WIN]["cases"] if r["name"] == name)
            require(row["core_sha256"] == checked.sha256, "Windows Core")
            obj, text = row["object_sha256"], row["text_sha256"]
        elif receipt == IOS:
            row = data[IOS]["fixtures"][name]
            require(row["assembly_sha256"] == ref["source_sha256"], "Apple assembly")
            obj = row["ios_object_sha256" if key == "ios-arm64" else "sim_object_sha256"]
            text = row["text_sha256"]
        else:
            obj, text = ref["objects"][backend], ref["text_sha256_by_backend"][backend]
            if receipt == ANDROID:
                row = data[ANDROID]["programs"][name]
                require(row["core_sha256"] == checked.sha256 and row["cases_sha256"] == ref["cases_sha256"]
                        and row["object_sha256"] == obj and row["text_sha256"] == text, "Android object")
        image = emit(checked, target=doc["routes"][key]["target"])
        require(digest(image.object_bytes) == obj and digest(image.text_bytes) == text,
                "object or instructions changed: " + name)
        result.append({"name": name, "object_sha256": obj, "text_sha256": text})
    require(len(result) == 11, "expected eleven objects")
    return result


def query(doc, device, *, native=False):
    return {"schema": QUERY, "manifest_sha256": digest(wire(doc)), "device": device,
            "workload_sha256": doc["workload_sha256"], "require_native_observation": native}


def select(request):
    require(type(request) is dict and type(request.get("device")) is dict
            and type(request.get("require_native_observation")) is bool, "expected a device and boolean")
    data = evidence()
    doc = manifest(data)
    native = request["require_native_observation"]
    require(matches(request, query(doc, request["device"], native=native)), "request fields or pins")
    keys = [k for k, profile in doc["routes"].items() if matches(profile["device"], request["device"])]
    require(len(keys) == 1, "unknown or ambiguous device")
    key = keys[0]
    profile = doc["routes"][key]
    require(not native or profile["native_observation"], "no native observation on this target")
    objects = replay(key, data, doc)
    return {"schema": "hia.offline.scalar-device-selection.v1", "status": "matched",
            "request_sha256": digest(wire(request)), "manifest_sha256": request["manifest_sha256"],
            "profile_sha256": digest(wire(profile)), "workload_sha256": doc["workload_sha256"],
            "profile": profile, "route": key, "objects": objects, "policy": dict(POLICY)}


def decode(raw):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "duplicate request field")
        return result

    require(0 < len(raw) <= LIMIT, "query byte limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("describe", "select", "check"))
    args = parser.parse_args()
    try:
        if args.action == "select":
            response = select(decode(sys.stdin.buffer.read(LIMIT + 1)))
        else:
            data = evidence()
            doc = manifest(data)
            response = {"manifest_sha256": digest(wire(doc)), "manifest": doc}
            if args.action == "check":
                response["replayed_objects"] = {k: len(replay(k, data, doc)) for k in ROUTES}
            else:
                response["examples"] = {k: query(doc, v["device"]) for k, v in doc["routes"].items()}
        raw = wire(response)
    except (ValueError, TypeError, OSError, KeyError, RecursionError, StopIteration) as error:
        reason = str(error) if isinstance(error, Hold) else "malformed input or unavailable evidence"
        print(wire({"status": "refused", "reason": reason, "policy": POLICY}).decode())
        return 2
    sys.stdout.buffer.write(raw + b"\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
