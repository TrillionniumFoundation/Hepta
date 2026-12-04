"""Read only D21 selected evidence carriers; never execute any captured artifact."""
from __future__ import annotations
import argparse, base64, hashlib, io, json, tarfile
from pathlib import Path, PurePosixPath

INDEX_SHA256 = "16dcb683e5c3d0bcf4e202f0bc8330617ef0690e9fe256ce0d80409d58373b23"
def pin(raw: bytes) -> dict:
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
def safe_name(value: str) -> str:
    p = PurePosixPath(value)
    if not value or p.is_absolute() or any(x in ("", ".", "..") for x in p.parts) or p.as_posix() != value:
        raise ValueError("unsafe relative path")
    return value
def matches(raw: bytes, expected: dict) -> None:
    actual = pin(raw)
    for key in ("bytes", "sha256", "git_blob"):
        if key in expected and actual[key] != expected[key]:
            raise ValueError("byte identity mismatch: " + key)

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("custody", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    index_raw = (args.custody / "index.json").read_bytes()
    if hashlib.sha256(index_raw).hexdigest() != INDEX_SHA256:
        raise ValueError("unrecognized original index")
    index = json.loads(index_raw)
    if index["schema"] != "hepta.hia.d21-independent-selected-data-index.v1":
        raise ValueError("index schema")
    if index["artifact_executed"] is not False or index["two_original_consumed_development_JSON_raw_gaps_remain_OPEN"] is not True:
        raise ValueError("scope boundary changed")
    chunks = []
    offset = 0
    for number, part in enumerate(index["parts"]):
        name = safe_name(part["path"])
        raw = (args.custody / name).read_bytes()
        matches(raw, part)
        carrier = json.loads(raw)
        expected = {
            "archive_bytes": index["archive"]["bytes"],
            "archive_sha256": index["archive"]["sha256"],
            "artifact_executed": False,
            "bytes": part["decoded_bytes"], "offset": offset, "part": number,
            "schema": "hepta.hia.d21-independent-selected-data-carrier.v1",
            "sha256": part["decoded_sha256"],
        }
        if {k: carrier[k] for k in expected} != expected or part["offset"] != offset:
            raise ValueError("carrier ordering or metadata")
        decoded = base64.b64decode(carrier["data_base64"], validate=True)
        if base64.b64encode(decoded).decode("ascii") != carrier["data_base64"]:
            raise ValueError("noncanonical base64")
        matches(decoded, {"bytes": part["decoded_bytes"], "sha256": part["decoded_sha256"]})
        chunks.append(decoded)
        offset += len(decoded)
    archive = b"".join(chunks)
    matches(archive, index["archive"])
    expected_members = {safe_name(x["path"]): x for x in index["members"]}
    if len(expected_members) != len(index["members"]) or len(expected_members) != 46:
        raise ValueError("duplicate or changed member set")
    decoded_files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for entry in tar.getmembers():
            name = safe_name(entry.name)
            if not entry.isfile() or name not in expected_members or name in decoded_files:
                raise ValueError("unexpected archive member")
            stream = tar.extractfile(entry)
            if stream is None:
                raise ValueError("missing member content")
            raw = stream.read()
            matches(raw, expected_members[name])
            decoded_files[name] = raw
    if set(decoded_files) != set(expected_members) or sum(map(len, decoded_files.values())) != index["decoded_bytes"]:
        raise ValueError("incomplete original selected data")
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "selected-data.tar.xz").write_bytes(archive)
    for name, raw in decoded_files.items():
        target = args.output / "selected" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(raw)
        if target.read_bytes() != raw:
            raise ValueError("output readback mismatch")
    report = {
        "schema": "hepta.hia.d21-selected-carrier-readback.v1",
        "passed": True, "index": pin(index_raw), "archive": pin(archive),
        "members": [dict(path=name, **pin(raw)) for name, raw in sorted(decoded_files.items())],
        "decoded_bytes": sum(map(len, decoded_files.values())),
        "artifact_executed": False,
        "two_original_consumed_development_JSON_raw_gaps_remain_OPEN": True,
        "whole_native_delivery_qualified": False,
    }
    report_raw = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    (args.output / "readback.json").write_bytes(report_raw)
    print(json.dumps({"passed": True, "members": len(decoded_files),
        "decoded_bytes": report["decoded_bytes"], "report": pin(report_raw)}, sort_keys=True))
if __name__ == "__main__":
    main()

