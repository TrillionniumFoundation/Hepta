"""Replay complete component buffers through a genuinely linked Darwin entry."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import tarfile
import time


def record(path):
    raw = path.read_bytes()
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--archive-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    assert platform.system() == "Darwin" and platform.machine() == "arm64"
    assert record(args.archive)["sha256"] == args.archive_sha256
    os.umask(0o022)
    output = args.output.resolve(); output.mkdir()
    corpus = output / "inputs"; corpus.mkdir()
    with tarfile.open(args.archive, "r:gz") as stream:
        members = stream.getmembers()
        assert len(members) == len({member.name for member in members})
        assert sum(member.size for member in members) <= 64 << 20
        for member in members:
            assert member.isfile() and Path(member.name).name == member.name
            assert 0 <= member.size <= 4 << 20
            raw = stream.extractfile(member).read()
            assert len(raw) == member.size
            (corpus / member.name).write_bytes(raw)
    manifest = json.loads((corpus / "corpus.json").read_bytes())
    assert manifest["schema"] == "hepta.hia.aarch64-macho-corpus.v1"
    assert record(corpus / "macho-owner.o") == manifest["object"]
    assert record(corpus / "darwin_observer.c") == manifest["observer"]
    assert record(corpus / "SDK_HEADERS.json") == manifest["sdk_headers"]
    sdk = Path(subprocess.check_output(["/usr/bin/xcrun", "--show-sdk-path"], text=True).strip())
    headers = json.loads((corpus / "SDK_HEADERS.json").read_bytes())
    assert headers["schema"] == "hepta.hia.aarch64-macho-primary-layout-inputs.v1"
    for name, expected in headers["files"].items():
        assert record(sdk / name) == expected, name
    names = {row["name"] for row in manifest["cases"]}
    assert len(names) == len(manifest["cases"]) == 41
    assert {path.name for path in corpus.iterdir()} == {
        "corpus.json", "macho-owner.o", "darwin_observer.c", "SDK_HEADERS.json",
        *(row["input"] for row in manifest["cases"]),
        *(row["expected"] for row in manifest["cases"])}
    executable = output / "darwin-hia-observer"
    command = ["/usr/bin/xcrun", "clang", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
               str(corpus / "darwin_observer.c"), str(corpus / "macho-owner.o"), "-o", str(executable)]
    started = time.monotonic()
    build = subprocess.run(command, capture_output=True, timeout=30)
    (output / "link.stdout").write_bytes(build.stdout); (output / "link.stderr").write_bytes(build.stderr)
    assert build.returncode == 0, build.stderr
    signature = subprocess.run(["/usr/bin/codesign", "--verify", "--strict", str(executable)],
                               capture_output=True, timeout=30)
    (output / "signature.stdout").write_bytes(signature.stdout)
    (output / "signature.stderr").write_bytes(signature.stderr)
    assert signature.returncode == 0, signature.stderr
    executable_identity = record(executable)
    rows = []
    for case in manifest["cases"]:
        source = corpus / case["input"]; expected = corpus / case["expected"]
        assert record(source)["sha256"] == case["input_sha256"]
        assert record(expected)["sha256"] == case["expected_sha256"]
        folder = output / case["name"]; folder.mkdir()
        destination = folder / "output.bin"
        begin = time.monotonic()
        run = subprocess.run([str(executable), str(source), str(destination), str(case["capacity"]),
                              str(case["workspace_size"])], capture_output=True, timeout=20)
        (folder / "stdout").write_bytes(run.stdout); (folder / "stderr").write_bytes(run.stderr)
        assert run.returncode == 0 and not run.stderr, (case["name"], run.returncode, run.stderr)
        receipt = json.loads(run.stdout)
        assert receipt["return_u64"] == case["expected_return"]
        assert receipt["source_unchanged"] and receipt["workspace_unchanged"]
        assert receipt["boundary_canaries_unchanged"]
        assert receipt["cpu_seconds"] == 10 and receipt["descriptors"] == 32
        assert receipt["file_bytes"] == 16 << 20 and receipt["core_bytes"] == 0
        assert receipt["darwin_address_limit_claimed"] is False
        assert destination.read_bytes() == expected.read_bytes(), case["name"]
        assert record(source)["sha256"] == case["input_sha256"]
        rows.append({"name": case["name"], "elapsed_seconds": time.monotonic() - begin,
                     "complete_output": record(destination), "receipt": receipt})
    refused = []
    for name, capacity, workspace in (("negative", "-1", "0"), ("leading-zero", "00", "0"),
                                     ("output-limit", "4194305", "0"),
                                     ("workspace-limit", "512", "1048577")):
        destination = output / (name + ".must-not-exist")
        run = subprocess.run([str(executable), str(corpus / "valid-4.input"), str(destination),
                              capacity, workspace], capture_output=True, timeout=20)
        assert run.returncode == 2 and not destination.exists(), name
        (output / (name + ".stderr")).write_bytes(run.stderr)
        refused.append(name)
    assert record(executable) == executable_identity
    assert record(corpus / "macho-owner.o") == manifest["object"]
    result = {"schema": "hepta.hia.aarch64-macho-darwin-component.v1", "status": "PASS",
              "platform": platform.platform(), "machine": platform.machine(),
              "archive": record(args.archive), "source": manifest["source"],
              "aarch64_flat_image": manifest["aarch64_image"], "macho_object": manifest["object"],
              "observer_source": manifest["observer"], "executable": executable_identity,
              "link_command": command, "clang": subprocess.check_output(["/usr/bin/xcrun", "clang", "--version"], text=True),
              "sdk": str(sdk), "primary_layout_headers": headers,
              "complete_buffer_cases": rows, "observer_refusals": refused,
              "elapsed_seconds": time.monotonic() - started,
              "original_20_second_call_limits_preserved": True,
              "hia_macho_packer_executed_natively_on_darwin_arm64": True,
              "compiler_fixed_point_qualified": False, "all_public_export_abi_qualified": False,
              "native_only_executable_linker_claimed": False, "whole_delivery_qualified": False}
    (output / "QUALIFICATION.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": "PASS", "cases": len(rows), "refusals": len(refused),
                      "elapsed_seconds": result["elapsed_seconds"],
                      "report": record(output / "QUALIFICATION.json")}))


if __name__ == "__main__":
    main()
