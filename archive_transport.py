"""Lossless transport of two already executed, fixed Extended evidence ZIPs.
No product checkout, import, command, native image, Worker or qualification runs.
"""
from __future__ import annotations
import base64
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import sys
import time
import urllib.parse
import urllib.request
import zipfile

PLANS = {
    "generation": {
        "artifact_id": 16831300499,
        "source_run": 49434501930,
        "source_job": 152167830080,
        "bytes": 9780420,
        "sha256": "fbdd309806d276099273338161477dc7799a81cf38e013ab51890bc216039076",
        "git_blob": "9cc8d8561463a6a6b009475a5f85cf8bcada2d6a",
        "members": 378,
    },
    "contract": {
        "artifact_id": 16832258088,
        "source_run": 49439100882,
        "source_job": 152183615266,
        "bytes": 5798139,
        "sha256": "a062789243dcd096beb8c339502af81769ed8dda9f524efb706243b3509fc022",
        "git_blob": "24e529dd2fbdb02a9544fc8ccadd987824374c65",
        "members": 26,
    },
}
LIMIT_SECONDS = 180
REPOSITORY = "TrillionniumFoundation/Hepta"
CHUNK = 4096
PART = 524288

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

class PublicArtifactRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urlsplit(newurl)
        if target.scheme != "https" or target.username or target.password:
            raise ValueError("artifact redirect scheme")
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if target.hostname != "api.github.com":
            redirected.remove_header("Authorization")
            redirected.unredirected_hdrs.pop("Authorization", None)
        return redirected

def main():
    if len(sys.argv) != 3 or sys.argv[1] != "generation" or sys.argv[2] not in {"0", "1"}:
        raise ValueError("closed generation transport segment")
    name = sys.argv[1]
    segment = int(sys.argv[2])
    plan = PLANS[name]
    started = time.monotonic()
    before = Path(__file__).read_bytes()
    if hashlib.sha256(before).hexdigest() != os.environ["OBSERVER_SHA256"]:
        raise ValueError("observer source pin")
    output = Path(os.environ["RUNNER_TEMP"]) / ("extended-archive-transport-" + name + "-" + str(segment))
    output.mkdir(mode=0o700, exist_ok=False)
    token = os.environ.pop("GH_TOKEN", "")
    if not token:
        raise ValueError("read-only artifact credential absent")
    request = urllib.request.Request(
        "https://api.github.com/repos/" + REPOSITORY + "/actions/artifacts/" + str(plan["artifact_id"]) + "/zip",
        headers={"Accept": "application/vnd.github+json", "Authorization": "Bearer " + token,
                 "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "hepta-existing-evidence-transport"})
    opener = urllib.request.build_opener(PublicArtifactRedirect())
    raw = bytearray()
    with opener.open(request, timeout=45) as stream:
        while True:
            if time.monotonic() - started >= LIMIT_SECONDS:
                raise TimeoutError("transport original wall limit")
            piece = stream.read(min(1 << 20, plan["bytes"] + 1 - len(raw)))
            if not piece:
                break
            raw.extend(piece)
            if len(raw) > plan["bytes"]:
                raise ValueError("archive size bound")
    token = ""
    request = None
    archive = bytes(raw)
    del raw
    if pin(archive) != {key: plan[key] for key in ("bytes", "sha256", "git_blob")}:
        raise ValueError("whole original archive identity")
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        entries = zipped.infolist()
        if len(entries) != plan["members"] or len({row.filename for row in entries}) != len(entries):
            raise ValueError("original member inventory")
        if sum(row.file_size for row in entries) > 200 * 1024 * 1024:
            raise ValueError("original expanded bound")
        for row in entries:
            path = PurePosixPath(row.filename)
            if (path.is_absolute() or ".." in path.parts or "\\" in row.filename
                    or "\0" in row.filename or row.flag_bits & 1):
                raise ValueError("original member name or encryption")
        if zipped.testzip() is not None:
            raise ValueError("original member CRC")
    range_start = 0 if segment == 0 else 5 * 1024 * 1024
    range_end = min(5 * 1024 * 1024, len(archive)) if segment == 0 else len(archive)
    print("HEPTA_ARCHIVE_BEGIN " + json.dumps({"schema": "hepta.audit.original-archive-transport.v1",
          "name": name, "segment": segment, "range_start": range_start, "range_end": range_end,
          "original": plan, "observer": pin(before),
          "product_execution": False, "source_qualification_transferred": False},
          sort_keys=True, separators=(",", ":")), flush=True)
    for index, offset in enumerate(range(range_start, range_end, CHUNK), start=range_start // CHUNK):
        if time.monotonic() - started >= LIMIT_SECONDS:
            raise TimeoutError("transport original wall limit")
        piece = archive[offset:offset + CHUNK]
        row = {"index": index, "offset": offset, **pin(piece),
               "data_base64": base64.b64encode(piece).decode("ascii")}
        print("HEPTA_ARCHIVE_CHUNK " + json.dumps(row, sort_keys=True, separators=(",", ":")), flush=True)
    parts = [{"index": index, "offset": offset, **pin(archive[offset:offset + PART])}
             for index, offset in enumerate(range(0, len(archive), PART))]
    if Path(__file__).read_bytes() != before:
        raise ValueError("observer changed")
    result = {"schema": "hepta.audit.original-archive-transport-result.v1",
              "status": "PASS", "name": name, "segment": segment,
              "range_start": range_start, "range_end": range_end,
              "original": plan, "archive": pin(archive),
              "member_crc_observed": plan["members"], "observer": pin(before),
              "parts": parts, "wall_seconds": time.monotonic() - started,
              "wall_limit_seconds": LIMIT_SECONDS, "product_execution": False,
              "source_qualification_transferred": False}
    encoded = (json.dumps(result, sort_keys=True, indent=2) + "\n").encode()
    (output / "RESULT.json").write_bytes(encoded)
    (output / "archive_transport.py").write_bytes(before)
    print("HEPTA_ARCHIVE_END " + json.dumps({"result": result, "result_pin": pin(encoded)},
          sort_keys=True, separators=(",", ":")), flush=True)

if __name__ == "__main__":
    main()
