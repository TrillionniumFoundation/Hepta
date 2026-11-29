"""Verified PEP 517 source snapshots for the native build frontend.

A source distribution contains development inputs. Its installed wheel is
still produced by the native default backend. When extracted without Git,
the frontend creates a new local commit from the recorded exact bytes; that
commit is explicitly a new build identity, never the historical origin hash.
"""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import gzip
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
MARKER = "HIA_SOURCE_DISTRIBUTION.json"
SCHEMA = "hepta.hia.native-default-source-distribution.v1"
REQUIRED = (
    "pyproject.toml", "setup.py", "tools/hia_wheel_backend.py",
    "hepta/native/slot_mechanical_build.py", "hepta/native/slot_mechanical.c",
    "tools/hia_native_sdist.py", "tools/build_hia_native_distribution.py",
    "tools/build_hia_native_command_wheel.py",
    "docs/HIA_NATIVE_SOURCE_AUTHORITY.json", "docs/HIA_SELFHOST_CORE_SUPPORT.json",
)


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            _require(key not in result, "duplicate source distribution field")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique)


def _pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _safe(name):
    path = PurePosixPath(name)
    _require(not path.is_absolute() and str(path) == name
             and all(p not in ("", ".", "..", ".git", "__pycache__") for p in path.parts)
             and "\\" not in name and "\0" not in name,
             "source distribution member escapes its declared scope")
    return path


def is_portable_source(root=ROOT):
    root = Path(root).absolute()
    if not (root / MARKER).is_file():
        return False
    result = subprocess.run(["/usr/bin/git", "rev-parse", "--show-toplevel"], cwd=root,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0"),
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return result.returncode != 0 or Path(result.stdout.strip()) != root


def stamp_source_distribution(path, root=ROOT):
    """Bind the exact archive inputs before publishing the portable source marker."""
    path, root = Path(path).absolute(), Path(root).absolute()
    before = _pin(path.read_bytes())
    with tarfile.open(path, "r:gz") as archive:
        members = archive.getmembers()
        _require(members and len(members) <= 32768, "source distribution member domain differs")
        names = [m.name for m in members]
        _require(len(names) == len(set(names)), "source distribution has duplicate members")
        top = _safe(names[0]).parts[0]
        files = {}
        for member in members:
            rel = _safe(member.name)
            _require(rel.parts[0] == top, "source distribution has multiple roots")
            _require(member.isdir() or member.isfile(), "source distribution contains a redirected member")
            if member.isdir():
                continue
            _require(len(rel.parts) >= 2, "source distribution file has no project root")
            name = "/".join(rel.parts[1:])
            if name == MARKER:
                _require(_json(archive.extractfile(member).read()).get("schema") == SCHEMA,
                         "source distribution has an unrecognized existing marker")
                continue
            raw = archive.extractfile(member).read()
            _require(len(raw) == member.size, "source distribution member is truncated")
            original = root / name
            if original.exists():
                _require(not original.is_symlink() and original.is_file()
                         and original.read_bytes() == raw,
                         "source distribution changed a physical source: " + name)
            else:
                _require(name in ("PKG-INFO", "setup.cfg") or ".egg-info/" in name,
                         "source distribution invented an unrecognized input: " + name)
            files[name] = {**_pin(raw), "mode": member.mode & 0o777}
        _require(set(REQUIRED) <= set(files), "source distribution omitted the native frontend")
        contract = _json(archive.extractfile(top + "/docs/HIA_SELFHOST_CORE_SUPPORT.json").read())
        source_files = contract["source_identity"]["files"]
        for name, digest in source_files.items():
            _require(name in files and files[name]["sha256"] == digest,
                     "source distribution omitted or changed native authority: " + name)
        origin = subprocess.run(["/usr/bin/git", "rev-parse", "HEAD"], cwd=root,
            env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0"),
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        record = {
            "schema": SCHEMA, "default_wheel_profile": "complete-native-command-distribution",
            "reference_profile_requires_explicit_selection": True,
            "source_archive_contains_development_inputs": True,
            "origin_head": origin.stdout.strip() if origin.returncode == 0 else None,
            "origin_head_is_not_a_reconstructed_build_identity": True,
            "files": files,
        }
        marker = (json.dumps(record, sort_keys=True, indent=2) + "\n").encode()
        temporary = path.with_name(path.name + ".native-pending")
        with temporary.open("xb") as output:
            with gzip.GzipFile(filename="", fileobj=output, mode="wb", mtime=0) as compressed:
                with tarfile.open(fileobj=compressed, mode="w|", format=tarfile.PAX_FORMAT) as target:
                    for member in members:
                        if member.name != top + "/" + MARKER:
                            target.addfile(member, archive.extractfile(member) if member.isfile() else None)
                    extra = tarfile.TarInfo(top + "/" + MARKER)
                    extra.size, extra.mode, extra.mtime = len(marker), 0o644, 0
                    target.addfile(extra, io.BytesIO(marker))
        _require(_pin(path.read_bytes()) == before, "source distribution changed while being bound")
    os.replace(temporary, path)
    with tarfile.open(path, "r:gz") as archive:
        _require(archive.extractfile(top + "/" + MARKER).read() == marker,
                 "published source marker differs")
        for name, expected in files.items():
            info = archive.getmember(top + "/" + name)
            _require(info.isfile() and (info.mode & 0o777) == expected["mode"]
                     and _pin(archive.extractfile(info).read()) ==
                     {key: expected[key] for key in ("bytes", "sha256")},
                     "published source archive changed an input")
    return record


@contextmanager
def materialized_source(root=ROOT):
    root = Path(root).absolute()
    marker_path = root / MARKER
    marker = marker_path.read_bytes()
    record = _json(marker)
    _require(record.get("schema") == SCHEMA
             and record.get("default_wheel_profile") == "complete-native-command-distribution"
             and record.get("reference_profile_requires_explicit_selection") is True
             and record.get("origin_head_is_not_a_reconstructed_build_identity") is True
             and type(record.get("files")) is dict and set(REQUIRED) <= set(record["files"]),
             "unrecognized native source distribution")
    files = record["files"]
    captured = {}
    with TemporaryDirectory(prefix="hia-source-distribution-") as temporary:
        source = Path(temporary) / "source"
        source.mkdir(mode=0o700)
        for name, expected in files.items():
            _safe(name)
            _require(type(expected) is dict and set(expected) == {"bytes", "sha256", "mode"}
                     and type(expected["mode"]) is int and expected["mode"] in (0o400, 0o500, 0o600, 0o644, 0o700, 0o744, 0o755),
                     "source distribution member declaration differs")
            original = root / name
            _require(not any(p.is_symlink() for p in (original, *original.parents)),
                     "source distribution source is redirected")
            raw = original.read_bytes()
            _require(_pin(raw) == {key: expected[key] for key in ("bytes", "sha256")},
                     "source distribution source changed: " + name)
            captured[name] = _pin(raw)
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(raw)
            target.chmod(expected["mode"])
        (source / MARKER).write_bytes(marker)
        env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0",
                   GIT_AUTHOR_NAME="HIA source distribution", GIT_AUTHOR_EMAIL="source@hia.invalid",
                   GIT_COMMITTER_NAME="HIA source distribution", GIT_COMMITTER_EMAIL="source@hia.invalid",
                   GIT_AUTHOR_DATE="2000-01-01T00:00:00+0000",
                   GIT_COMMITTER_DATE="2000-01-01T00:00:00+0000")
        subprocess.run(["/usr/bin/git", "init", "--quiet"], cwd=source, env=env, check=True)
        subprocess.run(["/usr/bin/git", "add", "--all", "--force"], cwd=source, env=env, check=True)
        message = ("Materialize exact HIA source distribution for a new native build\n\n"
                   "Source marker SHA256: " + sha256(marker).hexdigest() + "\n"
                   "Historical origin: " + str(record["origin_head"]) + "\n")
        subprocess.run(["/usr/bin/git", "-c", "commit.gpgsign=false", "commit", "--quiet",
                        "-m", message], cwd=source, env=env, check=True)
        head = subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD"], cwd=source,
                                       env=env, text=True).strip()
        _require(head != record["origin_head"],
                 "materialized source must not impersonate its historical origin")
        try:
            yield source, {"source_marker_sha256": sha256(marker).hexdigest(),
                           "new_build_source_head": head, "origin_head": record["origin_head"],
                           "historical_commit_recovered": False}
        finally:
            _require(marker_path.read_bytes() == marker, "source marker changed during build")
            for name, expected in captured.items():
                _require(_pin((root / name).read_bytes()) == expected,
                         "source distribution input changed during build: " + name)


def run_portable_hook(hook, args, kwargs, root=ROOT):
    _require(hook in ("build_wheel", "build_editable", "build_sdist", "prepare_metadata_for_build_wheel", "get_requires_for_build_wheel", "get_requires_for_build_sdist"),
             "unsupported portable native build hook")
    with materialized_source(root) as (source, identity):
        result_path = source.parent / "hook-result.json"
        request = {"source": str(source), "hook": hook, "args": args, "kwargs": kwargs,
                   "result": str(result_path), "identity": identity}
        code = ("import json,sys\nfrom pathlib import Path\n"
                "r=json.loads(sys.argv[1]);sys.path.insert(0,r['source'])\n"
                "from tools import hia_wheel_backend as backend\n"
                "result=getattr(backend,r['hook'])(*r['args'],**r['kwargs'])\n"
                "Path(r['result']).write_text(json.dumps({'result':result,'source':r['identity']})+'\\n')\n")
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        environment.pop("PYTHONHOME", None)
        environment.pop("PYTHONPATH", None)
        subprocess.run([sys.executable, "-I", "-B", "-c", code, json.dumps(request)],
                       cwd=source, env=environment, check=True)
        result = _json(result_path.read_bytes())
        _require(result["source"] == identity, "portable build changed source identity")
        return result["result"]


def _git_source_inventory(root):
    """Bind the actual project root, tracked path set and build origin."""
    environment = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0")
    def git(*args):
        return subprocess.check_output(["/usr/bin/git", *args], cwd=root, env=environment)
    actual = Path(git("rev-parse", "--show-toplevel").decode().strip())
    _require(actual == root, "source snapshot Git root differs")
    head = git("rev-parse", "HEAD").decode().strip()
    _require(len(head) == 40 and all(c in "0123456789abcdef" for c in head),
             "source snapshot Git origin is not a complete commit")
    listing = git("ls-files", "--cached", "-z")
    _require(listing.endswith(b"\0"), "source snapshot tracked inventory is empty or truncated")
    names = tuple(part.decode("utf-8") for part in listing[:-1].split(b"\0"))
    _require(len(names) == len(set(names)), "source snapshot tracked inventory has duplicates")
    for name in names:
        _safe(name)
    return head, tuple(sorted(names))


def stage_source_snapshot(destination, root=ROOT):
    """Stage the complete declared development inputs for an explicit QA build."""
    from tools.hia_selfhost_contract import SOURCE_FILES
    from tools.build_hia_native_distribution import fingerprint
    root, destination = Path(root).absolute(), Path(destination).absolute()
    _require(destination.is_dir() and not any(destination.iterdir()),
             "source snapshot needs a new empty destination")
    origin, tracked = _git_source_inventory(root)
    names = sorted(set(tracked) | set(SOURCE_FILES) | set(REQUIRED))
    files, captures = {}, {}
    for name in names:
        _safe(name)
        original = root / name
        before = fingerprint(original)
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with original.open("rb") as inp, target.open("xb") as out:
            shutil.copyfileobj(inp, out, 1048576)
        target.chmod(before["mode"])
        _require(fingerprint(original) == before, "source input changed during staging")
        actual = fingerprint(target)
        _require({k: actual[k] for k in ("bytes", "sha256")} ==
                 {k: before[k] for k in ("bytes", "sha256")}, "staged source input differs")
        files[name] = {k: actual[k] for k in ("bytes", "sha256", "mode")}
        captures[name] = before
    record = {"schema": SCHEMA, "default_wheel_profile": "complete-native-command-distribution",
              "reference_profile_requires_explicit_selection": True,
              "source_archive_contains_development_inputs": True, "origin_head": origin,
              "origin_head_is_not_a_reconstructed_build_identity": True, "files": files}
    for name, before in captures.items():
        _require(fingerprint(root / name) == before, "source input changed at staging readback")
    _require(_git_source_inventory(root) == (origin, tracked),
             "source snapshot Git origin or complete tracked inventory changed")
    (destination / MARKER).write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    return record
