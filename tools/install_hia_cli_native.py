"""Record an existing matching-source cold CLI bundle in one installed package.

This is an explicit, create-only installation operation. It does not build a
compiler, execute a native image or activate a Worker/device. The ordinary
console entry keeps its existing native control/format and foreign owners.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import json
import os
import stat
from pathlib import Path

from hepta.hia_cli_installation import (
    SCHEMA, SUBDIRECTORY, MEMBERS, FOREIGN_OWNERS, _admit_payload,
    _admit_installation, _capture_package, _read, _recheck, _require, _native,
)
from hepta.hia_cli_native import CLI_PROFILE
from tools.build_hia_cli_native import owner_sources
from tools.build_hia_json_preflight import admit_cold_build, current_sources


def _publication_support():
    _require(os.name == "posix"
             and all(hasattr(os, name) for name in ("O_DIRECTORY", "O_NOFOLLOW", "O_CLOEXEC"))
             and {os.open, os.mkdir, os.stat}.issubset(os.supports_dir_fd)
             and os.stat in os.supports_follow_symlinks,
             "native CLI installation requires directory-relative no-follow publication")


@contextmanager
def _directory(path):
    """Hold ordinary directory components; never follow a substituted symlink."""
    path = Path(path)
    _require(path.is_absolute() and ".." not in path.parts, "ordinary absolute installation directory required")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    with ExitStack() as held:
        descriptor = os.open("/", flags)
        held.callback(os.close, descriptor)
        for component in path.parts[1:]:
            descriptor = os.open(component, flags, dir_fd=descriptor)
            held.callback(os.close, descriptor)
        yield descriptor


def _write_new(root_descriptor, relative, raw):
    allowed = {"bundle/" + name for name in MEMBERS} | {"installation.json"}
    _require(relative in allowed, "native CLI installation output is outside its closed member set")
    components = relative.split("/")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    with ExitStack() as held:
        descriptor = os.dup(root_descriptor)
        held.callback(os.close, descriptor)
        for component in components[:-1]:
            try:
                os.mkdir(component, mode=0o700, dir_fd=descriptor)
            except FileExistsError:
                pass
            descriptor = os.open(component, flags, dir_fd=descriptor)
            held.callback(os.close, descriptor)
        output = os.open(components[-1],
                         os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                         0o400, dir_fd=descriptor)
        held.callback(os.close, output)
        with os.fdopen(output, "w+b", closefd=False) as stream:
            os.fchmod(output, 0o400)
            stream.write(raw)
            stream.flush()
            os.fsync(output)
            stream.seek(0)
            _require(stream.read(len(raw) + 1) == raw, "native CLI installation write differs")
            identity = os.fstat(output)
            _require(stat.S_ISREG(identity.st_mode) and identity.st_nlink == 1
                     and identity.st_size == len(raw),
                     "native CLI installation output is not its complete single-link file")
            _require(_native(os.stat(components[-1], dir_fd=descriptor, follow_symlinks=False))
                     == _native(identity) == _native(os.fstat(output)),
                     "native CLI installation output changed during publication")


def install(bundle_manifest, package_root, *, compiler, cold_report):
    """Bind the original cold admission to exact installed source and both images.

    The input bundle is consumed as existing bytes. No development bypass,
    helper fallback, ambient target selection or native execution is provided.
    An incomplete installation cannot choose hosted CLI. Once the final record
    has been written, failures leave it for explicit inspection; each later
    ordinary invocation still admits every recorded source and artifact.
    """
    manifest = Path(bundle_manifest).absolute()
    package = Path(package_root).absolute()
    _require(manifest.name == "manifest.json" and manifest.resolve(strict=True) == manifest,
             "native CLI installation requires its ordinary bundle manifest")
    _require(package.name == "hepta" and package.is_dir()
             and not package.is_symlink() and package.resolve(strict=True) == package,
             "native CLI installation requires an ordinary installed hepta package")
    destination = package / SUBDIRECTORY
    try:
        destination.lstat()
    except FileNotFoundError:
        pass
    else:
        raise ValueError("native CLI installation must be new")
    _publication_support()
    compiler = Path(compiler).absolute()
    cold_report = Path(cold_report).absolute()
    held = {compiler: _read(compiler, 64 << 20), cold_report: _read(cold_report, 16 << 20)}
    compiler_raw, cold_raw = held[compiler][0], held[cold_report][0]
    sources = admit_cold_build(compiler_raw, cold_raw)
    author = Path(__file__).resolve(strict=True)
    held[author] = _read(author, 1 << 20)
    _require(sources.get("tools/install_hia_cli_native.py") == sha256(held[author][0]).hexdigest(),
             "native CLI installation author differs from the cold source")
    original_owners = owner_sources()
    _require(current_sources() == sources, "native CLI installation cold source changed")
    payload = {}
    for name, limit in MEMBERS.items():
        path = manifest.parent / name
        held[path] = _read(path, limit)
        payload[name] = held[path][0]
    owners, assemblies, package_capture = _capture_package(package, CLI_PROFILE)
    held.update(package_capture)
    build = _admit_payload(payload, owners, assemblies)
    _require(build["source_manifest"] == sources
             and build["owner_sources_before"] == original_owners
             and build["owner_sources_after"] == original_owners
             and build["compiler_sha256"] == sha256(compiler_raw).hexdigest()
             and build["cold_report_sha256"] == sha256(cold_raw).hexdigest(),
             "native CLI installation bundle differs from the original full cold admission")
    record = {
        "schema": SCHEMA,
        "members": {name: sha256(raw).hexdigest() for name, raw in payload.items()},
        "owner_sources": {name: sha256(raw).hexdigest() for name, raw in owners.items()},
        "compiler_sha256": build["compiler_sha256"],
        "cold_report_sha256": build["cold_report_sha256"],
        "selected_owner": "native-cli-control-format",
        "retained_foreign_owners": FOREIGN_OWNERS,
        "whole_cli_native": False,
        "whole_core_native": False,
        "worker_native": False,
    }
    rendered = (json.dumps(record, sort_keys=True, indent=2) + "\n").encode()
    _recheck(held)
    _require(owner_sources() == original_owners and current_sources() == sources,
             "native CLI installation source changed before publication")
    with _directory(package) as package_descriptor, ExitStack() as held_directories:
        _require(_native(os.fstat(package_descriptor)) == _native(package.lstat()),
                 "native CLI installation package directory changed")
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        data_descriptor = os.open("_data", flags, dir_fd=package_descriptor)
        held_directories.callback(os.close, data_descriptor)
        os.mkdir("hia-native-cli", mode=0o700, dir_fd=data_descriptor)
        destination_descriptor = os.open("hia-native-cli", flags, dir_fd=data_descriptor)
        held_directories.callback(os.close, destination_descriptor)
        for name, raw in payload.items():
            _write_new(destination_descriptor, "bundle/" + name, raw)
        _recheck(held)
        _require(owner_sources() == original_owners and current_sources() == sources,
                 "native CLI installation source changed before recording selection")
        marker = destination / "installation.json"
        _write_new(destination_descriptor, "installation.json", rendered)
        admitted = _admit_installation(package)
        _require(admitted is not None and admitted[0] == destination / "bundle/manifest.json",
                 "native CLI installation did not read back its exact ordinary selection")
        _recheck(held)
        _require(owner_sources() == original_owners and current_sources() == sources,
                 "native CLI installation source changed before return")
    return marker


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-manifest", type=Path, required=True)
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--cold-report", type=Path, required=True)
    args = parser.parse_args()
    print(install(args.bundle_manifest, args.package_root,
                  compiler=args.compiler, cold_report=args.cold_report))


if __name__ == "__main__":
    main()
