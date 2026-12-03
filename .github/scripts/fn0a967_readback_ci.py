"""Independent CI custody for the fixed F299 artifacts; never a producer."""
from __future__ import annotations
import argparse, hashlib, json, os, stat, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request
from pathlib import Path

REPO = "TrillionniumFoundation/Hepta"
HEAD = "299fd1af52044dbd68e9710a7235744d09a159fd"
TREE = "37823d85a410062d908d28e2c9e92928deebde8a"
BASE = HEAD
BASE_TREE = TREE
RUN = 47074984224
ARTIFACTS = (
 ("delivery", 15703138497, "hia-native-source-derivation-delivery", 510274,
  "5d96c9dbf57f1e64014e17913bc803495559d12d7516bd32711a684de5915f92"),
 ("evidence", 15704232990, "hia-native-source-derivation-evidence", 54298770,
  "420c6866377d6af71a21066947854233f99e0e59742dacfd9b03c51b2f140769"),
)
SCRIPTS = {
 "read_fn0a967_transport.py": (9901, "042c142127f906db965c4269953651000376ec7886993c17eaa6342c9adc2ec0"),
 "read_fn0a967_semantics.py": (33731, "4207026f9166a465353cec1606bf90cbcc20736c367571a3c84f9d3c0e45d2af"),
}
EXPECTED_PATHS = {
 ".github/scripts/read_fn0a967_transport.py",
 ".github/scripts/read_fn0a967_semantics.py",
 ".github/scripts/fn0a967_readback_ci.py",
 ".github/workflows/hia-fn0a967-delivery-readback.yml",
 "README.md",
}

def pairs(rows):
    out = {}
    for key, value in rows:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out

def parse(raw):
    return json.loads(raw, object_pairs_hook=pairs)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def ident(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

def read(path, maximum=8 << 20):
    path = Path(path)
    assert path.is_absolute() and ".." not in path.parts
    parent = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for name in path.parts[1:-1]:
            following = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=parent)
            os.close(parent)
            parent = following
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        try:
            before = os.fstat(fd)
            assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            assert before.st_uid == os.geteuid() and 0 <= before.st_size <= maximum
            chunks, length = [], 0
            while True:
                data = os.read(fd, min(1 << 20, maximum + 1 - length))
                if not data:
                    break
                length += len(data)
                assert length <= maximum
                chunks.append(data)
            raw = b"".join(chunks)
            assert len(raw) == before.st_size and ident(os.fstat(fd)) == ident(before)
            assert ident(os.stat(path.name, dir_fd=parent, follow_symlinks=False)) == ident(before)
            return raw, before
        finally:
            os.close(fd)
    finally:
        os.close(parent)

def write(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(fd)
    finally:
        os.close(fd)
    assert read(path)[0] == raw

def dump(path, value):
    write(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode())

def git(root, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(root), *args],
                                   timeout=30)

def identity(root, expected_head, expected_tree=None):
    value = {"head": git(root, "rev-parse", "HEAD").decode().strip(),
             "tree": git(root, "rev-parse", "HEAD^{tree}").decode().strip(),
             "status": git(root, "status", "--porcelain").decode()}
    assert value["head"] == expected_head and value["status"] == ""
    if expected_tree is not None:
        assert value["tree"] == expected_tree
    return value

def observer_identity(root):
    value = identity(root, os.environ["GITHUB_SHA"])
    files = {}
    for row in git(root, "ls-tree", "-r", "-z", "HEAD").split(b"\0"):
        if not row:
            continue
        metadata, name = row.split(b"\t", 1)
        mode, kind, expected_oid = metadata.decode().split()
        name = name.decode()
        assert kind == "blob" and mode == "100644" and name in EXPECTED_PATHS
        raw, info = read(root / name)
        actual_oid = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        assert actual_oid == expected_oid and stat.S_IMODE(info.st_mode) == 0o644
        files[name] = {**pin(raw), "git_blob": actual_oid, "fd_identity": list(ident(info))}
    assert set(files) == EXPECTED_PATHS
    for name, (length, digest) in SCRIPTS.items():
        item = files[".github/scripts/" + name]
        assert (item["bytes"], item["sha256"]) == (length, digest)
    return {**value, "files": files}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, new_url):
        return None

def signed_url_allowed(url):
    parsed = urllib.parse.urlsplit(url)
    host = parsed.hostname or ""
    assert parsed.scheme == "https" and parsed.username is None and parsed.password is None
    assert parsed.port in (None, 443) and parsed.fragment == ""
    assert host.endswith((".blob.core.windows.net", ".githubusercontent.com",
                          ".s3.amazonaws.com")) or host == "objects.githubusercontent.com"
    return url

def api(path, *, redirect=False):
    url = "https://api.github.com/repos/" + REPO + "/" + path
    token = os.environ["GITHUB_TOKEN"]
    assert token and "\n" not in token and "\r" not in token
    request = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "hepta-fixed-artifact-readback",
    })
    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(request, timeout=30) as response:
            assert not redirect and response.status == 200
            raw = response.read((1 << 20) + 1)
            assert len(raw) <= 1 << 20
            return parse(raw)
    except urllib.error.HTTPError as error:
        if redirect and error.code in (301, 302, 303, 307, 308):
            # The credential-bearing request ends at api.github.com. The
            # original transport receives only this URL, without the token.
            return signed_url_allowed(error.headers["Location"])
        raise RuntimeError("fixed GitHub API request refused: " + str(error.code)) from None

def prepare(root, observer, base):
    root.mkdir(mode=0o700, parents=False, exist_ok=False)
    source = observer_identity(observer)
    base_before = identity(base, BASE, BASE_TREE)
    assert not (Path(git(base, "rev-parse", "--absolute-git-dir").decode().strip()) /
                "objects/info/alternates").exists()
    run = api("actions/runs/" + str(RUN))
    assert run["id"] == RUN and run["head_sha"] == HEAD
    assert run["status"] == "completed" and run["conclusion"] == "success"
    assert run["repository"]["full_name"] == REPO and run["repository"]["id"] == 1432132756
    assert run["path"] == ".github/workflows/hia-native-source-derivation.yml"
    request = {"head": HEAD, "run": RUN, "output": str(root / "original-artifacts"),
               "artifacts": []}
    public = []
    for kind, number, name, size, digest in ARTIFACTS:
        meta = api("actions/artifacts/" + str(number))
        assert (meta["id"], meta["name"], meta["size_in_bytes"], meta["digest"]) == (
            number, name, size, "sha256:" + digest)
        assert meta["expired"] is False
        assert meta["workflow_run"]["id"] == RUN and meta["workflow_run"]["head_sha"] == HEAD
        assert meta["workflow_run"]["repository_id"] == 1432132756
        url = api("actions/artifacts/" + str(number) + "/zip", redirect=True)
        request["artifacts"].append({"kind": kind, "official": meta, "download_url": url})
        public.append({"kind": kind, "official": meta})
    dump(root / "input-private.json", request)
    # The clean-source reader consumes only public official metadata.
    semantic_path = root / "input-public.json"
    semantic_metadata = {"head": HEAD, "run": RUN, "artifacts": public}
    dump(semantic_path, semantic_metadata)
    semantic_raw, _ = read(semantic_path)
    assert parse(semantic_raw) == semantic_metadata
    dump(root / "prepare.json", {
        "schema": "hepta.F299.independent-ci-source-readback-prepare.v1",
        "semantic_stage_status": "READY_FOR_ORIGINAL_SEMANTIC_GATE_WITH_FROZEN_FACTS",
        "observer": source, "base": base_before, "original_run": run,
        "artifacts": public, "private_download_urls_exported": False,
        "semantic_metadata": pin(semantic_raw),
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        "production_authority_changed": False,
    })
    print(json.dumps({"prepared": True, "head": HEAD, "run": RUN,
                      "artifacts": [r[1] for r in ARTIFACTS]}, sort_keys=True))

def finish(root, observer, base, stage, returncode, start_ns):
    out = root / "original-artifacts"
    report_path = out / ("report.json" if stage == "transport" else "semantic-readback-v2/report.json")
    result = {"schema": "hepta.F299.independent-ci-stage-admission.v1",
              "stage": stage, "passed": False, "returncode": returncode,
              "original_fn": HEAD, "original_tree": TREE, "original_run": RUN,
              "work_budget_seconds": 300, "outer_timeout_cleanup_seconds": 3,
              "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
              "compiler_executed": False, "production_authority_changed": False}
    try:
        assert returncode == 0, ("actual reader exit", returncode)
        preparation = parse(read(root / "prepare.json")[0])
        semantic_path = root / "input-public.json"
        assert pin(read(semantic_path)[0]) == preparation["semantic_metadata"]
        assert observer_identity(observer) == preparation["observer"]
        assert identity(base, BASE, BASE_TREE) == preparation["base"]
        assert not (out / "failure.json").exists()
        assert not (out / "semantic-readback-v2/failure.json").exists()
        assert not any("late" in p.name.lower() for p in out.iterdir())
        if stage == "semantics":
            assert not any("late" in p.name.lower() for p in (out / "semantic-readback-v2").iterdir())
        raw, _ = read(report_path)
        report = parse(raw)
        assert report["passed"] is True and report.get("late_outcome", False) is False
        assert report["whole_cold_qualified"] is False and report["whole_native_delivery_qualified"] is False
        if stage == "semantics":
            assert report["source"] == {"head": HEAD, "tree": TREE, "tracked_status": ""}
            assert (report["source_count"], report["source_bytes"]) == (1897, 342980715)
            assert report["seven_stage_passed"] is True and len(report["delivery_members"]) == 13
            assert report["all_actual_Git_tree_objects_reconstructed"] is True
            assert report["source_fd_and_Git_whole_bytes_verified"] is True
            assert report["all_zip_members_crc_sha256_verified"] is True
            assert report["native_frame"]["cases"] == 2814
            assert report["complete_Fn_checkout_qualified"] is True and report["source_overlays_used"] is False
            assert report["actual_Fn_tree_entries"] == report["source_fd_files"] == 8591
            assert report["complete_tracked_source_bytes"] == 562972600
            assert report["preseed_complete_calls"] == 53
            assert report["frontend_complete_calls_each"] == 55 and report["frontend_products_each"] == 25
            assert len(report["complete_git_batch_receipts"]) == 2
            assert all(r["count"] == 8591 and r["bytes"] == 562972600 and r["returncode"] == 0
                       and r["broken_pipe"] is False and r["stderr"]["bytes"] == 0
                       for r in report["complete_git_batch_receipts"])
        logs = {}
        for name in ("stdout", "stderr"):
            data, info = read(root / (stage + "." + name), 16 << 20)
            logs[name] = {**pin(data), "fd_identity": list(ident(info))}
        elapsed_ns = time.monotonic_ns() - start_ns
        assert 0 <= elapsed_ns <= 300_000_000_000
        result.update(passed=True, output_complete=True, report=pin(raw),
                      captured_logs=logs, elapsed_ns=elapsed_ns)
    except BaseException as error:
        result.update(passed=False, status="HOLD", error_type=type(error).__name__,
                      error=str(error), elapsed_ns=time.monotonic_ns() - start_ns)
    dump(root / (stage + "-admission.json"), result)
    if time.monotonic_ns() - start_ns > 300_000_000_000:
        dump(root / (stage + "-late-outcome.json"), {
            "passed": False, "status": "HOLD", "stage": stage,
            "elapsed_ns": time.monotonic_ns() - start_ns})
        raise TimeoutError("complete stage admission exceeded original 300 seconds")
    print(json.dumps(result, sort_keys=True), flush=True)
    if time.monotonic_ns() - start_ns > 300_000_000_000:
        dump(root / (stage + "-late-after-output.json"), {
            "passed": False, "status": "HOLD", "stage": stage,
            "elapsed_ns": time.monotonic_ns() - start_ns})
        raise TimeoutError("flushed stage output exceeded original 300 seconds")
    if not result["passed"]:
        raise SystemExit(1)

def main():
    assert sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=("prepare", "finish"))
    ap.add_argument("--root", required=True, type=Path)
    ap.add_argument("--observer", required=True, type=Path)
    ap.add_argument("--base", required=True, type=Path)
    ap.add_argument("--stage", choices=("transport", "semantics"))
    ap.add_argument("--returncode", type=int)
    ap.add_argument("--start-ns", type=int)
    args = ap.parse_args()
    for path in (args.root, args.observer, args.base):
        assert path.is_absolute() and ".." not in path.parts
    if args.action == "prepare":
        prepare(args.root, args.observer, args.base)
    else:
        assert args.stage is not None and args.returncode is not None and args.start_ns is not None
        finish(args.root, args.observer, args.base, args.stage, args.returncode, args.start_ns)

if __name__ == "__main__":
    main()
