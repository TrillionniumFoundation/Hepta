import binascii
import hashlib
import io
import json
from pathlib import Path
import sys
import time
import urllib.request
import zipfile

started = time.monotonic_ns()
root = Path("/home/agent/hia-wheel-diagnostics-restore-20261205-b1359")
root.mkdir(mode=0o700, parents=True, exist_ok=False)
urls = json.loads(sys.argv[1])
specs = json.loads(sys.argv[2])
reports = []
for spec in specs:
    begin = time.monotonic_ns()
    with urllib.request.urlopen(urls[spec["name"]], timeout=30) as response:
        raw = response.read(spec["bytes"] + 1)
    if len(raw) != spec["bytes"] or hashlib.sha256(raw).hexdigest() != spec["sha256"]:
        raise ValueError("original compressed archive identity differs")
    path = root / (spec["name"] + ".zip")
    with path.open("xb") as output:
        output.write(raw)
    members, selected, expanded = [], [], 0
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        if len({info.filename for info in infos}) != len(infos):
            raise ValueError("duplicate archive member")
        for info in infos:
            if info.file_size > 32 << 20:
                raise ValueError("member above explicit read bound")
            expanded += info.file_size
            if expanded > 64 << 20:
                raise ValueError("expanded archive above explicit read bound")
            content = archive.read(info)
            if len(content) != info.file_size or binascii.crc32(content) & 0xffffffff != info.CRC:
                raise ValueError("original expanded bytes or CRC differs")
            record = {"path": info.filename, "bytes": len(content),
                      "compressed_bytes": info.compress_size, "crc32": format(info.CRC, "08x"),
                      "sha256": hashlib.sha256(content).hexdigest(),
                      "git_blob": hashlib.sha1(b"blob " + str(len(content)).encode() + b"\0" + content).hexdigest()}
            members.append(record)
            needles = [word for word in (b".source-entry", b"captured-source entry failed",
                                          b"ORIGINAL_CHILD_CANARY") if word in content]
            if needles or ".source-entry" in info.filename:
                selected.append({"path": info.filename, "matched": [word.decode() for word in needles],
                                 "bytes": len(content), "sha256": record["sha256"],
                                 "preview": content[:16384].decode("utf-8", "backslashreplace")})
    report = {"schema": "hepta.hia.original-wheel-diagnostics-artifact-readback.v1",
              "original": spec, "source_job": 145460377429, "source_run": 47453318091,
              "all_members_crc_and_whole_sha256_verified": True,
              "member_count": len(members), "expanded_bytes": expanded, "members": members,
              "source_entry_paths": [item["path"] for item in members if ".source-entry" in item["path"]],
              "matching_members": selected, "wall_ns": time.monotonic_ns() - begin,
              "scope": "read-only re-audit of the same immutable original artifact after local environment replacement",
              "historical_build_replayed": False, "native_qualification": False}
    report_raw = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    (root / (spec["name"] + "-READBACK.json")).write_bytes(report_raw)
    reports.append({"name": spec["name"], "artifact_id": spec["artifact_id"],
                    "member_count": len(members), "expanded_bytes": expanded,
                    "source_entry_paths": report["source_entry_paths"],
                    "matching_members": [{"path": row["path"], "matched": row["matched"]}
                                         for row in selected],
                    "report": {"path": str(root / (spec["name"] + "-READBACK.json")),
                               "bytes": len(report_raw), "sha256": hashlib.sha256(report_raw).hexdigest(),
                               "git_blob": hashlib.sha1(b"blob " + str(len(report_raw)).encode() + b"\0" + report_raw).hexdigest()},
                    "wall_ns": report["wall_ns"]})
summary = {"schema": "hepta.hia.original-wheel-diagnostics-recovery.v1",
           "wall_ns": time.monotonic_ns() - started, "reports": reports,
           "native_build_replayed": False, "signed_download_urls_published": False}
(root / "RESULT.json").write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n")
print(json.dumps(summary, sort_keys=True))
