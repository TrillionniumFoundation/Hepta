"""Read one immutable original D2 formal artifact; execute no artifact member."""
import base64
from hashlib import sha1, sha256
import gzip
import io
import json
import os
from pathlib import Path, PurePosixPath
import resource
import signal
import stat
import sys
import time
import traceback
import urllib.parse
import urllib.request
import zipfile

HEAD = "5c3497f569949bc6ff2043a3bb0f25a5b00f226e"
TREE = "ff24da70108ed576e68c68a1d766f3e72bdb4839"
RUN = 47453318005
JOB = 145460376141
ARTIFACT = 15904576143
SIZE = 280729004
DIGEST = "13689e15856c153d4783db2be5c1258337daa92451841db3ae914d8818395256"
OBSERVER_ID = "hia-d2-original-formal-artifact-read-b1359-rog-v1"
started = time.monotonic_ns()
deadline = started + 180_000_000_000
def check_time():
    if time.monotonic_ns() >= deadline:
        raise TimeoutError("fixed read-only artifact deadline")


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def strict_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def doc(raw):
    return json.loads(raw, object_pairs_hook=strict_object,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode()


def safe_member(name):
    path = PurePosixPath(name)
    assert name and not path.is_absolute() and ".." not in path.parts
    assert path.name != "hia_current_native_agent_loaded.py", "excluded source"
    assert str(path) == name.rstrip("/")
    return path



def no_children():
    try:
        os.waitpid(-1, os.WNOHANG)
    except ChildProcessError:
        return True
    return False


def wanted(info):
    name = info.filename
    if not name.startswith("hia-formal-cold"):
        return False
    if info.file_size > 4 << 20:
        return False
    return (name.endswith((".json", ".stdout", ".stderr", ".stdout.log", ".stderr.log"))
            and "/preseed/work/" not in name and "/source/" not in name)


def read_archive(item):
    metadata = item["metadata"]
    assert metadata["id"] == ARTIFACT and metadata["size_in_bytes"] == SIZE
    assert metadata["digest"] == "sha256:" + DIGEST
    assert metadata["workflow_run"]["id"] == RUN and metadata["workflow_run"]["head_sha"] == HEAD
    url = item["download_url"]
    assert urllib.parse.urlsplit(url).scheme == "https"
    buffer = io.BytesIO()
    count, whole = 0, sha256()
    with urllib.request.urlopen(url, timeout=30) as response:
        identity = {key: response.headers.get(key) for key in ("Content-Length", "ETag", "Last-Modified")}
        while True:
            check_time()
            block = response.read(1 << 20)
            if not block:
                break
            count += len(block)
            assert count <= SIZE
            whole.update(block)
            buffer.write(block)
    assert count == SIZE and whole.hexdigest() == DIGEST
    print(json.dumps({"stage": "whole_original_zip", "bytes": count, "sha256": whole.hexdigest()}), flush=True)
    inventory, originals, expanded, retained_bytes = [], {}, 0, 0
    buffer.seek(0)
    with zipfile.ZipFile(buffer) as archive:
        infos = archive.infolist()
        assert len(infos) <= 10000 and len(infos) == len({x.filename for x in infos})
        for info in infos:
            safe_member(info.filename)
            assert not stat.S_ISLNK(info.external_attr >> 16)
            assert not info.flag_bits & 1
        for info in infos:
            check_time()
            if info.is_dir():
                continue
            assert info.file_size <= 512 << 20
            expanded += info.file_size
            assert expanded <= 8 << 30
            keep, parts, size, digest = wanted(info), [], 0, sha256()
            if keep:
                retained_bytes += info.file_size
                assert retained_bytes <= 32 << 20
            with archive.open(info) as member:
                while True:
                    check_time()
                    block = member.read(1 << 20)
                    if not block:
                        break
                    size += len(block)
                    digest.update(block)
                    if keep:
                        parts.append(block)
            assert size == info.file_size
            inventory.append({"name": info.filename, "bytes": size, "sha256": digest.hexdigest(),
                              "compressed_bytes": info.compress_size, "crc32": info.CRC,
                              "external_attr": info.external_attr, "retained": keep})
            if keep:
                raw = b"".join(parts)
                originals[info.filename] = raw
    view = buffer.getbuffer()
    assert len(view) == SIZE and sha256(view).hexdigest() == DIGEST
    view.release()
    buffer.close()
    assert originals, "No matching original cold receipts"
    print(json.dumps({"stage": "all_members_read", "members": len(inventory),
                      "expanded_bytes": expanded, "retained_members": len(originals),
                      "retained_bytes": retained_bytes}), flush=True)
    return inventory, originals, expanded, identity


def main():
    assert sys.platform == "linux"
    resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
    resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
    signal.signal(signal.SIGALRM, lambda a, b: (_ for _ in ()).throw(TimeoutError("original artifact read deadline")))
    signal.alarm(180)
    before = no_children()
    assert before
    request_raw = sys.stdin.buffer.read((1 << 20) + 1)
    assert 0 < len(request_raw) <= 1 << 20
    request = doc(request_raw)
    intent = request["intent"]
    assert intent["observer_id"] == OBSERVER_ID and intent["head"] == HEAD
    assert intent["tree"] == TREE and intent["run"] == RUN and intent["job"] == JOB
    assert intent["attempt"] == 1 and intent["host"] == "rog"
    assert intent["model_requests"] == intent["native_executions"] == intent["filesystem_writes"] == 0
    args = Path("/proc/self/cmdline").read_bytes().split(b"\0")
    assert args.count(b"-c") == 1
    assert pin(args[args.index(b"-c") + 1]) == intent["reader"]
    rows, originals, expanded, response_identity = read_archive(request["artifact"])
    original_rows = {}
    findings = []
    for name, raw in originals.items():
        original_rows[name] = {**pin(raw), "raw_base64": base64.b64encode(raw).decode()}
        if name.endswith((".stderr", ".stderr.log")) and raw:
            findings.append({"name": name, **pin(raw), "utf8_text": raw.decode("utf-8", "replace") if len(raw) <= 32768 else None})
        if name.endswith(".json"):
            try:
                value = doc(raw)
            except (ValueError, UnicodeDecodeError):
                continue
            if type(value) is dict:
                fields = {k: value[k] for k in ("schema", "status", "state", "passed", "returncode",
                    "exit_code", "timed_out", "elapsed_ns", "wall_ns", "qualification_seconds",
                    "cleanup_seconds", "cleanup", "work", "reason", "error", "errors") if k in value}
                if fields:
                    findings.append({"name": name, **pin(raw), "selected_original_fields": fields})
    pack_raw = encoded({"schema": "hepta.original-d2-formal-artifact-raw-members.v1",
                        "inventory": rows, "originals": original_rows})
    compressed = gzip.compress(pack_raw, compresslevel=9, mtime=0)
    assert len(compressed) <= 2 << 20
    check_time()
    after = no_children()
    assert after
    result = {"schema": "hepta.d2-formal-original-artifact-read.v1", "artifact": ARTIFACT,
        "head": HEAD, "tree": TREE, "run": RUN, "job": JOB, "attempt": 1,
        "zip": {"bytes": SIZE, "sha256": DIGEST, "digest_checked_before_and_after": True},
        "download_response_identity": response_identity, "member_count": len(rows),
        "expanded_bytes": expanded, "all_member_crc_sha256_complete": True,
        "retained_originals": {name: pin(raw) for name, raw in originals.items()},
        "original_member_pack": {"uncompressed": pin(pack_raw), "gzip": pin(compressed),
                                "encoding": "gzip-base64", "data": base64.b64encode(compressed).decode()},
        "diagnostic_findings": findings, "read_wall_ns": str(time.monotonic_ns() - started),
        "no_children_before": before, "no_children_after": after,
        "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "model_requests": 0, "native_executions": 0, "filesystem_writes": 0,
        "claims": {"original_failed_job_changed": False, "native_failure_fixed": False,
                   "installed_parent_qualified": False, "filesystem_physical_identity": False}}
    signal.alarm(0)
    print("RESULT " + encoded(result).decode().rstrip(), flush=True)

try:
    main()
except BaseException as exc:
    # No URL, request body, credential or HTTP response body enters failure output.
    frames = [{"file": Path(f.filename).name, "line": f.lineno, "function": f.name}
              for f in traceback.extract_tb(exc.__traceback__)]
    print(json.dumps({"schema": "hepta.d2-formal-original-artifact-read-failure.v1",
                      "type": type(exc).__name__, "frames": frames,
                      "elapsed_ns": str(time.monotonic_ns() - started),
                      "model_requests": 0, "native_executions": 0}), flush=True)
    raise SystemExit(1)
