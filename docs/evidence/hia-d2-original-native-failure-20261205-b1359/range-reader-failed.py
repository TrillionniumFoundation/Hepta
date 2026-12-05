"""Read four exact members of an already whole-hashed original D2 ZIP."""
import base64
from hashlib import sha1, sha256
import gzip
import io
import json
import os
import resource
import signal
import sys
import time
import traceback
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

SIZE = 280729004
ARTIFACT = 15904576143
started = time.monotonic_ns()
deadline = started + 120_000_000_000

def require(value, message):
    if not value:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def no_children():
    try:
        os.waitpid(-1, os.WNOHANG)
    except ChildProcessError:
        return True
    return False

def check_time():
    if time.monotonic_ns() >= deadline:
        raise TimeoutError("original member read deadline")

class OriginalRangeFile:
    def __init__(self, url, etag):
        require(urllib.parse.urlsplit(url).scheme == "https", "https required")
        self.url, self.etag, self.pos = url, etag, 0
        self.cache_start, self.cache = -1, b""
        self.observations = []
        self.total = 0
    def seekable(self):
        return True
    def readable(self):
        return True
    def tell(self):
        return self.pos
    def seek(self, offset, whence=0):
        value = offset if whence == 0 else self.pos + offset if whence == 1 else SIZE + offset
        require(whence in (0, 1, 2) and 0 <= value <= SIZE, "seek outside exact ZIP")
        self.pos = value
        return value
    def read(self, count=-1):
        check_time()
        if count < 0:
            count = SIZE - self.pos
        count = min(count, SIZE - self.pos)
        require(count <= 2 << 20, "one read exceeds finite range bound")
        if not count:
            return b""
        if self.cache_start <= self.pos and self.pos + count <= self.cache_start + len(self.cache):
            start = self.pos - self.cache_start
            out = self.cache[start:start + count]
            self.pos += len(out)
            return out
        first = self.pos
        last = min(SIZE - 1, first + max(count, 65536) - 1)
        headers = {"Range": "bytes=" + str(first) + "-" + str(last)}
        if self.etag:
            headers["If-Match"] = self.etag
        with urllib.request.urlopen(urllib.request.Request(self.url, headers=headers), timeout=20) as response:
            require(response.status == 206, "server did not honor exact Range")
            require(response.headers.get("Content-Range") == "bytes " + str(first) + "-" + str(last) + "/" + str(SIZE),
                    "original byte range differs")
            if self.etag:
                require(response.headers.get("ETag") == self.etag, "original ETag differs")
            raw = response.read(last - first + 2)
            require(len(raw) == last - first + 1, "range body length differs")
        self.total += len(raw)
        require(self.total <= 4 << 20 and len(self.observations) < 64, "finite HTTP read budget exceeded")
        self.observations.append({"first": first, "last": last, **pin(raw)})
        self.cache_start, self.cache = first, raw
        self.pos += count
        return raw[:count]

def main():
    require(sys.platform == "linux", "Linux reader required")
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    signal.signal(signal.SIGALRM, lambda a, b: (_ for _ in ()).throw(TimeoutError("member read deadline")))
    signal.alarm(120)
    require(no_children(), "unexpected child before read")
    request_raw = sys.stdin.buffer.read((1 << 20) + 1)
    require(0 < len(request_raw) <= 1 << 20, "request bound")
    request = json.loads(request_raw)
    intent = request["intent"]
    require(intent["artifact"] == ARTIFACT and intent["size"] == SIZE, "original artifact differs")
    require(intent["model_requests"] == intent["native_executions"] == intent["filesystem_writes"] == 0, "read-only intent differs")
    argv = Path("/proc/self/cmdline").read_bytes().split(b"\0")
    require(argv.count(b"-c") == 1 and pin(argv[argv.index(b"-c") + 1]) == intent["reader"], "reader pin differs")
    source = OriginalRangeFile(request["url"], intent["original_etag"])
    captured = {}
    with zipfile.ZipFile(source) as archive:
        entries = archive.infolist()
        require(len(entries) == 2137 and len(entries) == len({x.filename for x in entries}), "original member directory differs")
        for expected in intent["members"]:
            check_time()
            info = archive.getinfo(expected["name"])
            require(info.filename == expected["name"] and info.file_size == expected["bytes"]
                    and info.compress_size == expected["compressed_bytes"] and info.CRC == expected["crc32"]
                    and info.external_attr == expected["external_attr"], "original member metadata differs")
            raw = archive.read(info)
            require(pin(raw)["bytes"] == expected["bytes"] and pin(raw)["sha256"] == expected["sha256"],
                    "member bytes differ from prior whole-ZIP observation")
            captured[info.filename] = raw
    require(no_children(), "unexpected child after read")
    report = {"schema": "hepta.d2-formal-original-four-members.v1", "artifact": ARTIFACT,
        "prior_original_whole_read_job": "1a243a0dd27-e37d-c6d2",
        "whole_zip_sha256": "13689e15856c153d4783db2be5c1258337daa92451841db3ae914d8818395256",
        "read_wall_ns": str(time.monotonic_ns() - started), "range_requests": source.observations,
        "HTTP_bytes": source.total, "filesystem_writes": 0, "native_executions": 0, "model_requests": 0,
        "no_children_before": True, "no_children_after": True, "members": {}}
    for name, raw in captured.items():
        compressed = gzip.compress(raw, compresslevel=9, mtime=0)
        report["members"][name] = {"original": pin(raw), "gzip": pin(compressed),
                                  "gzip_base64": base64.b64encode(compressed).decode()}
    packed = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    require(len(packed) <= 1 << 20, "complete original output bound")
    signal.alarm(0)
    sys.stdout.buffer.write(packed)
    sys.stdout.buffer.flush()

try:
    main()
except BaseException as exc:
    print(json.dumps({"schema": "hepta.original-member-read-failure.v1", "type": type(exc).__name__,
        "frames": [{"file": Path(x.filename).name, "line": x.lineno, "function": x.name}
                   for x in traceback.extract_tb(exc.__traceback__)],
        "elapsed_ns": str(time.monotonic_ns() - started)}), flush=True)
    raise SystemExit(1)
