"""Transport one fixed original cold ZIP to Git; execute no product or native code."""
from pathlib import Path
from hashlib import sha1, sha256
import base64
import json
import os
import time
import traceback
import urllib.parse
import urllib.request

REPOSITORY = "TrillionniumFoundation/Hepta"
ORIGINAL_RUN = 49484996190
ORIGINAL_JOB = 152337404135
ORIGINAL_RUNNER = "00c5f5ee9853474262e861d39a8173d9d4e5e582"
ARTIFACT_ID = 16855224432
ARCHIVE = {
    "bytes": 63003765,
    "sha256": "2fa87432cdce30dbafb9dcfbd35c96bf1e4ec4ccdb4cb02c51626317cdda9305",
    "git_blob": "9d9380604b21b86ed3f6facb52fd339ab8804d44",
}
SOURCE = "58062c5f39e73b652f1979e979e4a7908203dcc6"
SOURCE_TREE = "308d61456d9765d0cf095b9001f0f3b813edab7d"
PRIOR_FULL_READBACK = "d765d161c4e18e7803a765cacf633a79cd57d2ca"
OUT = Path(os.environ["HIA_READBACK_OUTPUT"]).absolute()
OUT.mkdir(parents=True, mode=0o700, exist_ok=False)
TOKEN = os.environ.pop("HIA_DATA_TOKEN", None)
START = time.monotonic()
REPORT = {
    "schema": "hepta.audit.fixed-original-cold-zip-transport.v1",
    "passed": False,
    "repository": REPOSITORY,
    "artifact_id": ARTIFACT_ID,
    "original_run": ORIGINAL_RUN,
    "original_job": ORIGINAL_JOB,
    "original_runner": ORIGINAL_RUNNER,
    "source": SOURCE,
    "source_tree": SOURCE_TREE,
    "prior_complete_archive_readback_blob": PRIOR_FULL_READBACK,
    "native_executed": False,
    "repository_code_executed": False,
    "cold_reexecuted": False,
    "refs_written": False,
    "commits_written": False,
    "qualification_transferred": False,
    "runtime_pair_qualified": False,
    "whole_native_release_qualified": False,
}

def require(value, message):
    if not value:
        raise ValueError(message)

def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(), "git_blob": blob(raw)}

def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON field")
        result[key] = value
    return result

def document(raw):
    return json.loads(raw, object_pairs_hook=pairs,
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError("non-finite JSON")))

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")

def save(name, raw):
    require(name in {"READBACK.json", "TRANSPORT.json"}, "unknown local report name")
    path = OUT / name
    with path.open("xb") as stream:
        stream.write(raw)
    require(path.read_bytes() == raw, "local report readback differs")
    return pin(raw)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        raise ValueError("Git API redirect refused")

class DownloadRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        require(urllib.parse.urlsplit(newurl).scheme == "https", "non-HTTPS artifact redirect")
        selected = super().redirect_request(request, fp, code, msg, headers, newurl)
        if selected is not None:
            selected.remove_header("Authorization")
        return selected

def headers():
    require(isinstance(TOKEN, str) and bool(TOKEN), "fixed transport access absent")
    return {
        "User-Agent": "Hepta-fixed-original-cold-zip-transport",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Authorization": "Bearer " + TOKEN,
    }

def artifact():
    prefix = "https://api.github.com/repos/" + REPOSITORY + "/actions/artifacts/" + str(ARTIFACT_ID)
    request = urllib.request.Request(prefix, headers=headers())
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=60) as response:
            metadata_raw = response.read(65537)
        require(len(metadata_raw) <= 65536, "artifact metadata exceeds bound")
        metadata = document(metadata_raw)
        require(metadata["id"] == ARTIFACT_ID and metadata["expired"] is False
            and metadata["size_in_bytes"] == ARCHIVE["bytes"]
            and metadata["workflow_run"]["id"] == ORIGINAL_RUN
            and metadata["workflow_run"]["head_sha"] == ORIGINAL_RUNNER,
            "original artifact metadata identity differs")
    except Exception:
        raise ValueError("fixed original artifact metadata read failed") from None
    finally:
        request.remove_header("Authorization")
    request = urllib.request.Request(prefix + "/zip", headers=headers())
    try:
        with urllib.request.build_opener(DownloadRedirect()).open(request, timeout=60) as response:
            raw = response.read(ARCHIVE["bytes"] + 1)
    except Exception:
        raise ValueError("fixed original artifact download failed") from None
    finally:
        request.remove_header("Authorization")
    require(pin(raw) == ARCHIVE, "complete original ZIP bytes differ")
    REPORT["original_artifact_metadata"] = {
        "id": metadata["id"], "name": metadata["name"], "bytes": metadata["size_in_bytes"],
        "workflow_run": metadata["workflow_run"]["id"],
        "runner_head": metadata["workflow_run"]["head_sha"],
        "expired": metadata["expired"],
    }
    return raw

def publish(name, raw):
    require(name in {"actions-original.zip", "READBACK.json"}, "unknown transport name")
    if name == "actions-original.zip":
        require(pin(raw) == ARCHIVE, "ZIP transport source differs")
    else:
        require(0 < len(raw) <= 32768 and raw == wire(REPORT)
            and REPORT["passed"] is True
            and REPORT["archive"]["complete_public_readback"] is True,
            "transport report differs from completed fixed operation")
    expected = pin(raw)
    opener = urllib.request.build_opener(NoRedirect())
    api = "https://api.github.com/repos/" + REPOSITORY + "/git/blobs"
    request = urllib.request.Request(api,
        data=json.dumps({"content": base64.b64encode(raw).decode("ascii"), "encoding": "base64"}).encode("utf-8"),
        headers={**headers(), "Content-Type": "application/json"}, method="POST")
    try:
        with opener.open(request, timeout=60) as response:
            result = response.read(65537)
        require(len(result) <= 65536 and document(result)["sha"] == expected["git_blob"],
                "created Git blob identity differs")
    except Exception:
        raise ValueError("fixed Git blob publication failed") from None
    finally:
        request.remove_header("Authorization")
    request = urllib.request.Request(api + "/" + expected["git_blob"], headers=headers())
    try:
        limit = 2 * len(raw) + (1 << 20)
        with opener.open(request, timeout=60) as response:
            reply = response.read(limit + 1)
        require(len(reply) <= limit, "Git blob response exceeds bound")
        result = document(reply)
        require(result["sha"] == expected["git_blob"] and result["size"] == len(raw)
            and result["encoding"] == "base64", "Git blob metadata differs")
        encoded = "".join(result["content"].split())
        actual = base64.b64decode(encoded, validate=True)
        require(base64.b64encode(actual).decode("ascii") == encoded
            and actual == raw and pin(actual) == expected,
            "complete original Git blob readback differs")
    except Exception:
        raise ValueError("fixed Git blob complete readback failed") from None
    finally:
        request.remove_header("Authorization")
    return {**expected, "complete_public_readback": True}

try:
    source_raw = Path(__file__).read_bytes()
    require(sha256(source_raw).hexdigest() == os.environ["HIA_READER_SHA256"],
            "fixed data-reader source differs")
    REPORT["reader"] = pin(source_raw)
    REPORT["transport_run"] = os.environ["GITHUB_RUN_ID"]
    REPORT["transport_runner"] = os.environ["GITHUB_SHA"]
    original = artifact()
    REPORT["archive"] = publish("actions-original.zip", original)
    REPORT["original_zip_unchanged"] = True
    REPORT["data_transport_seconds"] = time.monotonic() - START
    REPORT["passed"] = True
    report_raw = wire(REPORT)
    save("READBACK.json", report_raw)
    published_report = publish("READBACK.json", report_raw)
    final = {"passed": True, "READBACK.json": published_report, "actions-original.zip": REPORT["archive"]}
    save("TRANSPORT.json", wire(final))
    print("HIA_FIXED_ZIP_TRANSPORT " + json.dumps(final, sort_keys=True), flush=True)
except BaseException:
    REPORT["passed"] = False
    REPORT["error"] = traceback.format_exc()
    REPORT["data_transport_seconds"] = time.monotonic() - START
    if not (OUT / "READBACK.json").exists():
        save("READBACK.json", wire(REPORT))
    print("HIA_FIXED_ZIP_TRANSPORT_FAILED " + json.dumps(REPORT, sort_keys=True), flush=True)
finally:
    TOKEN = None
raise SystemExit(0 if REPORT["passed"] else 1)
