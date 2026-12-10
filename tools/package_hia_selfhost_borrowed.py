"""Package an explicitly pinned four-role compiler as optional wheel data.

This byte-only packager does not compile code, select a default, or grant cold
qualification. The companion hia-core wheel owns all Python and source data.
The optional wheel owns only its exact manifest and complete native container.
"""
from __future__ import annotations

import argparse
import base64
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import stat
import zipfile

from hepta.hia_selfhost_borrowed_native import NativeBorrowedCompiler, PROFILE

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/package_hia_selfhost_borrowed.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
RESOURCE = "hepta/_data/native/selfhost_borrowed_bytes"
DISTRIBUTION = "hia_selfhost_borrowed_component-0.1.0.dist-info"
WHEEL = "hia_selfhost_borrowed_component-0.1.0-py3-none-linux_x86_64.whl"


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def record_bytes(files, distribution):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    record = distribution + "/RECORD"
    for name in sorted(set(files) | {record}):
        if name == record:
            writer.writerow((name, "", ""))
        else:
            raw = files[name]
            digest = base64.urlsafe_b64encode(sha256(raw).digest()).rstrip(b"=").decode("ascii")
            writer.writerow((name, "sha256=" + digest, str(len(raw))))
    return stream.getvalue().encode("utf-8")


def read_wheel(path):
    """Check exact canonical members and the complete wheel RECORD."""
    raw = Path(path).read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("duplicate wheel member")
        files = {}
        for info in archive.infolist():
            name = info.filename
            if (not name or name == "." or "\\" in name or "\0" in name or Path(name).is_absolute()
                    or ".." in Path(name).parts or str(Path(name)) != name or info.is_dir()
                    or stat.S_ISLNK(info.external_attr >> 16)):
                raise ValueError("noncanonical wheel member")
            files[name] = archive.read(info)
    records = [name for name in files if name.endswith(".dist-info/RECORD")]
    if len(records) != 1:
        raise ValueError("exactly one wheel RECORD required")
    record = records[0]
    distribution = record.removesuffix("/RECORD")
    # CSV order is not semantic; every path, size and digest is exact.
    observed = list(csv.reader(io.StringIO(files[record].decode("utf-8"))))
    expected = list(csv.reader(io.StringIO(record_bytes(files, distribution).decode("utf-8"))))
    if (any(len(row) != 3 for row in observed) or len(observed) != len(expected)
            or sorted(observed) != sorted(expected)):
        raise ValueError("wheel RECORD differs from complete member bytes")
    return raw, files


def package(manifest, expected_sha256, output):
    selected = NativeBorrowedCompiler(manifest, expected_sha256)
    output = Path(output).absolute()
    output.mkdir(mode=0o700)
    manifest_capture, executable_capture, *_ = selected._snapshots
    value = json.loads(manifest_capture.raw)
    files = {
        RESOURCE + "/manifest.json": manifest_capture.raw,
        RESOURCE + "/" + value["executable_path"]: executable_capture.raw,
        DISTRIBUTION + "/METADATA": (
            "Metadata-Version: 2.1\nName: hia-selfhost-borrowed-component\nVersion: 0.1.0\n"
            "Summary: Explicit native borrowed-byte compiler component data\n"
            "Requires-Python: >=3.11\nRequires-Dist: hia-core==0.3.0\n\n"
            "Select the packaged manifest and its exact SHA256 explicitly.\n"
            "No default selection or whole-delivery qualification is supplied.\n").encode(),
        DISTRIBUTION + "/WHEEL": (
            "Wheel-Version: 1.0\nGenerator: hia-explicit-borrowed-component\n"
            "Root-Is-Purelib: true\nTag: py3-none-linux_x86_64\n").encode(),
    }
    files[DISTRIBUTION + "/RECORD"] = record_bytes(files, DISTRIBUTION)
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, raw in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, raw)
    raw = stream.getvalue()
    selected._check()
    if (ROOT / SELF).read_bytes() != EXECUTED_SOURCE:
        raise ValueError("executed borrowed packager changed")
    wheel = output / WHEEL
    with wheel.open("xb") as handle:
        handle.write(raw)
    observed_raw, observed_files = read_wheel(wheel)
    if observed_raw != raw or observed_files != files:
        raise ValueError("packaged borrowed component changed during publication")
    selected._check()
    if (ROOT / SELF).read_bytes() != EXECUTED_SOURCE:
        raise ValueError("executed borrowed packager changed during publication")
    report = {
        "schema": "hepta.hia.selfhost-borrowed-component-package.v1", "passed": True,
        "scope": "EXPLICIT_BORROWED_COMPONENT_PACKAGE_ONLY", "profile": PROFILE,
        "wheel": {"name": wheel.name, **pin(raw)},
        "manifest_resource": RESOURCE + "/manifest.json",
        "manifest_sha256": selected.manifest_sha256,
        "native_container": pin(executable_capture.raw),
        "components": value["components"], "sources": value["sources"],
        "producer": {SELF: pin(EXECUTED_SOURCE)},
        "members": {name: pin(content) for name, content in sorted(files.items())},
        "native_compilation_performed": False, "default_profile_changed": False,
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        "terminal_inputs_unchanged": True,
    }
    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return wheel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(package(args.manifest, args.manifest_sha256, args.output))


if __name__ == "__main__":
    main()
