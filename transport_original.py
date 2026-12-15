"""Transport one already completed cold ZIP as immutable data; execute no product code."""
from pathlib import Path
from hashlib import sha1, sha256
import base64, io, json, os, time, urllib.parse, urllib.request, zipfile

OUT = Path(os.environ["HIA_READBACK_OUTPUT"]).absolute()
OUT.mkdir(parents=True, mode=0o700, exist_ok=False)
START = time.monotonic()
ARCHIVE = {"bytes": 61946206, "sha256": "b653676ebd21aa70c5473f40b3b084438d8f2c4fa00735018b6aade9b0753c30"}
ARCHIVE_GIT = "5c1d865ef51db7f3a1233f8ad93f755eb5cc6559"
PART_BYTES = 16 << 20
DATA_TOKEN = os.environ.pop("HIA_DATA_TOKEN", None)

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def document(raw):
    return json.loads(raw, object_pairs_hook=object_pairs)

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode("utf-8")

def download():
    token = DATA_TOKEN
    require(isinstance(token, str) and bool(token), "missing fixed-data transport access")
    class Redirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            require(urllib.parse.urlsplit(newurl).scheme == "https", "non-HTTPS redirect")
            selected = super().redirect_request(request, fp, code, msg, headers, newurl)
            if selected is not None:
                selected.remove_header("Authorization")
            return selected
    request = urllib.request.Request(
        "https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/16842349300/zip",
        headers={"User-Agent": "Hepta-fixed-data-reader", "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28", "Authorization": "Bearer " + token})
    try:
        with urllib.request.build_opener(Redirect()).open(request, timeout=60) as response:
            raw = response.read(ARCHIVE["bytes"] + 1)
    except Exception:
        raise ValueError("fixed original artifact download failed") from None
    finally:
        request.remove_header("Authorization")
        token = None
    require(pin(raw) == ARCHIVE, "complete original artifact SHA differs")
    return raw

def publish_blob(raw):
    """Fixed raw-data transport. Never create commits, refs, subprocesses or native execution."""
    require(isinstance(DATA_TOKEN, str) and bool(DATA_TOKEN), "fixed-data token unavailable")
    require(0 <= len(raw) <= 32 << 20, "fixed-data blob exceeds transport bound")
    expected = blob(raw)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            raise ValueError("Git blob API redirect refused")
    opener = urllib.request.build_opener(NoRedirect())
    headers = {"User-Agent": "Hepta-fixed-data-transport", "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28", "Authorization": "Bearer " + DATA_TOKEN}
    request = urllib.request.Request(
        "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs",
        data=json.dumps({"content": base64.b64encode(raw).decode("ascii"), "encoding": "base64"}).encode(),
        headers={**headers, "Content-Type": "application/json"}, method="POST")
    try:
        with opener.open(request, timeout=60) as response:
            response_raw = response.read(65537)
        require(len(response_raw) <= 65536 and document(response_raw)["sha"] == expected,
                "Git blob response identity differs")
        read_request = urllib.request.Request(
            "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs/" + expected,
            headers=headers)
        with opener.open(read_request, timeout=60) as response:
            read_raw = response.read((len(raw) * 2) + (1 << 20) + 1)
        require(len(read_raw) <= (len(raw) * 2) + (1 << 20), "Git blob readback exceeds bound")
        value = document(read_raw)
        require(value["sha"] == expected and value["size"] == len(raw) and value["encoding"] == "base64",
                "Git blob readback metadata differs")
        encoded = "".join(value["content"].split())
        actual = base64.b64decode(encoded, validate=True)
        require(base64.b64encode(actual).decode("ascii") == encoded and actual == raw,
                "Git blob full raw data readback differs")
    except Exception:
        raise ValueError("fixed Git blob transport or complete readback failed") from None
    finally:
        request.remove_header("Authorization")
        headers.clear()
    return {**pin(raw), "git_blob": expected, "complete_git_readback": True}


report = {
    "schema": "hepta.audit.completed-cold-original-data-transport.v1",
    "status": "HOLD",
    "source_repository": "TrillionniumFoundation/Hepta",
    "original_run_id": 49458292500,
    "original_job_id": 152248736788,
    "artifact_id": 16842349300,
    "original_source_head": "19a1453e6b3c06feafd3def2b02bdb4302030d59",
    "original_source_tree": "917cc7e4328d8b85398cc3a306a66d098f73ec8d",
    "transport_runner_head": os.environ.get("GITHUB_SHA"),
    "native_executions": 0,
    "repository_code_executions": 0,
    "refs_changed": False,
    "archive_repacked": False,
    "archive_missing_three_hidden_source_files_preserved": True,
    "raw_zip_git_object_created": False,
    "original_qualification_changed": False,
    "runtime_pair_qualified": False,
    "parts": []
}
try:
    require(os.environ.get("GITHUB_REPOSITORY") == "TrillionniumFoundation/Hepta",
            "fixed transport repository differs")
    original = download()
    require(blob(original) == ARCHIVE_GIT, "complete original Git identity differs")
    report["archive"] = {**pin(original), "git_blob": ARCHIVE_GIT}
    with zipfile.ZipFile(io.BytesIO(original)) as archive:
        infos = archive.infolist()
        require(len(infos) == 2002 and len({i.filename for i in infos}) == 2002,
                "original member inventory differs")
        require(sum(i.file_size for i in infos) == 275128543,
                "original expanded size differs")
        require(archive.testzip() is None, "original ZIP member CRC differs")
        missing = [
            "cold.cold/source/.github/workflows/hia-core.yml",
            "cold.cold/source/.github/workflows/hia-formal.yml",
            "cold.cold/source/.github/workflows/hia-ndu-feedback.yml"
        ]
        require(not set(missing).intersection(i.filename for i in infos),
                "historical missing hidden source members differ")
    report["original_zip_members"] = 2002
    report["original_zip_expanded_bytes"] = 275128543
    report["original_zip_all_member_crc_verified"] = True
    report["missing_hidden_source_members"] = missing
    observed = sha256()
    for index, offset in enumerate(range(0, len(original), PART_BYTES)):
        part = original[offset:offset + PART_BYTES]
        published = publish_blob(part)
        report["parts"].append({
            "path": f"original-artifact.zip.part{index:03d}",
            "offset": offset,
            **published
        })
        observed.update(part)
        (OUT / "PROGRESS.json").write_bytes(wire(report))
        print(json.dumps({"part": index, **published}, sort_keys=True), flush=True)
    require(len(report["parts"]) == 4 and observed.hexdigest() == ARCHIVE["sha256"],
            "complete ordered original transport differs")
    report["original_full_byte_transport_complete"] = True
    report["status"] = "PASS"
except Exception as error:
    report["error_type"] = type(error).__name__
    report["error"] = str(error)
finally:
    report["elapsed_seconds"] = time.monotonic() - START
    raw = wire(report)
    (OUT / "RESULT.json").write_bytes(raw)
    final = publish_blob(raw)
    print(json.dumps({"result": final, "status": report["status"], "parts": report["parts"]}, sort_keys=True), flush=True)
    DATA_TOKEN = None
raise SystemExit(0 if report["status"] == "PASS" else 1)
