"""Construct a real native sealed-config service component for public binding.

The original qualified service supplies its unchanged native bridge and audit
images. Every service policy module, including the new bootstrap, is freshly
compiled by the pinned native roots; the original native packer performs the
composition. This diagnostic is explicitly narrower than a full cold release.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct

from tools import generate_hia_mcp_service as service
from tools import generate_hia_mcp_service_sealed_config as profile
from tools.qualify_hia_mcp_request_history_seed import HistorySeeds, native_call

ROOT = Path(__file__).resolve().parents[1]


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def complete_prefix(parts, prefix, holes):
    result = bytearray(prefix)
    size = len(prefix) + sum(map(len, parts))
    struct.pack_into("<2Q", result, 96, size, size)
    target = len(prefix)
    for role, part in zip(service.ROLES, parts, strict=True):
        at = holes[role]
        struct.pack_into("<I", result, at, target - at - 4)
        target += len(part)
    for role, part in zip(("bridge", "audit"), parts[-2:], strict=True):
        struct.pack_into("<I", result, holes[role + "_size"], len(part))
        result[holes[role + "_pin"]:holes[role + "_pin"] + 32] = hashlib.sha256(part).digest()
    return bytes(result)


def admitted_parts(raw, expected_sha, prefix, holes):
    if hashlib.sha256(raw).hexdigest() != expected_sha or len(raw) <= len(prefix):
        raise ValueError("complete original native service identity differs")
    starts = [holes[role] + 4 + struct.unpack_from("<I", raw, holes[role])[0]
              for role in service.ROLES]
    ends = starts[1:] + [len(raw)]
    if starts[0] != len(prefix) or any(a >= b for a, b in zip(starts, ends, strict=True)):
        raise ValueError("original service component extents differ")
    parts = [raw[a:b] for a, b in zip(starts, ends, strict=True)]
    if complete_prefix(parts, prefix, holes) + b"".join(parts) != raw:
        raise ValueError("complete original native service template differs")
    if any(not part.startswith(b"\x7fELF\x02\x01\x01") for part in parts[-2:]):
        raise ValueError("original bridge or audit is not the fixed native ELF")
    return parts


def build(source, bootstrap, baseline, expected_sha, output):
    source = source.resolve(strict=True)
    baseline = baseline.resolve(strict=True)
    expected = profile.outputs(source)
    for name, raw in expected.items():
        if (source / name).read_bytes() != raw:
            raise ValueError("sealed service generated source differs: " + name)
    prefix, holes = service.template()
    original = baseline.read_bytes()
    parts_before = admitted_parts(original, expected_sha, prefix, holes)
    paths = {role: (profile.SOURCE if role == "bootstrap" else
                    service.COMPANIONS.get(role, "examples/hia_bootstrap/mcp_service_" + role + ".hepta"))
             for role in service.ROLES if role not in ("bridge", "audit")}
    paths["packer"] = "examples/hia_bootstrap/mcp_service_packer.hepta"
    buffers = {path: (source / path).read_bytes() for path in paths.values()}
    seeds = HistorySeeds(source, bootstrap, output)
    report = {"schema": "hepta.hia.mcp.sealed-config-native-component.v1",
              "profile": profile.PROFILE, "passed": False,
              "scope": "native service component; original fixed bridge and audit retained",
              "whole_cold_qualified": False, "installed_worker_qualified": False,
              "public_runtime_dispatch_qualified": False,
              "original_service": {"path": str(baseline), **pin(original)},
              "original_component_images": {role: pin(part)
                  for role, part in zip(service.ROLES, parts_before, strict=True)},
              "retained_bridge_and_audit": {role: pin(part)
                  for role, part in zip(("bridge", "audit"), parts_before[-2:], strict=True)},
              "sources_before": {path: pin(raw) for path, raw in buffers.items()},
              "profile_files": {name: pin(raw) for name, raw in expected.items()},
              "images": {}, "refusals": []}
    try:
        images = {}
        for role, path in paths.items():
            raw = seeds.compile(buffers[path], "div-word")
            if not 0 < len(raw) <= 1048576:
                raise ValueError("service native image outside its original capacity: " + role)
            images[role] = raw
            (output / (role + ".flat")).write_bytes(raw)
            report["images"][role] = {"source": path, "source_pin": pin(buffers[path]), "image": pin(raw)}
            print("NATIVE_SEALED_SERVICE_COMPILED", role, len(raw), flush=True)
        parts = [images[role] for role in service.ROLES[:-2]] + parts_before[-2:]
        extra = b"".join(hashlib.sha256(part).digest() for part in parts_before[-2:])
        wire = struct.pack("<8s" + "Q" * len(parts), b"HIAMSP03", *map(len, parts)) + extra + b"".join(parts)
        status, elf = native_call(images["packer"], wire, 67108864)
        if status != len(elf) or elf != complete_prefix(parts, prefix, holes) + b"".join(parts):
            raise ValueError("fresh native service composition differs from complete independent template")
        for label, invalid in (("truncated", wire[:-1]), ("trailing", wire + b"\0"),
                               ("wrong-magic", b"\0" * 8 + wire[8:])):
            status, emitted = native_call(images["packer"], invalid, 67108864)
            if status != 4294967295 or emitted:
                raise ValueError("original native service packer refusal differs: " + label)
            report["refusals"].append({"case": label, "status": status, "output_bytes": len(emitted)})
        target = output / "hia-mcp-service-sealed-config-v1"
        target.write_bytes(elf)
        target.chmod(0o500)
        report["sources_after"] = {path: pin((source / path).read_bytes()) for path in buffers}
        if report["sources_after"] != report["sources_before"] or baseline.read_bytes() != original:
            raise ValueError("component inputs changed during native construction")
        if profile.outputs(source) != expected:
            raise ValueError("profile inputs changed during native construction")
        report.update(passed=True, executable={"path": str(target), **pin(elf)},
                      source_stable=True, complete_native_template_equal=True)
        return report
    finally:
        seeds.save()
        (output / "component.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    for name in ("bootstrap", "baseline-service", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--baseline-service-sha256", required=True)
    args = parser.parse_args()
    report = build(args.source, args.bootstrap, args.baseline_service,
                   args.baseline_service_sha256, args.output.resolve())
    print(json.dumps({name: report[name] for name in ("passed", "scope", "executable")}, sort_keys=True))


if __name__ == "__main__":
    main()
