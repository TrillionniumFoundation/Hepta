#!/usr/bin/env python3
"""Build the HIA transport against exact original NDU Rust source bytes.

The source checkout is read-only. A separate workspace excludes unrelated
monorepo members and dev-only dependencies; all three production src trees
are copied from the pinned Git object and independently inventoried.
"""
from __future__ import annotations

import argparse
from hashlib import file_digest, sha1, sha256
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import time
import tomllib

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = ROOT / "rust/hia-ndu-bridge"


def _quote(value):
    return json.dumps(value)


def _children_cpu_ns():
    """Observed child CPU where getrusage exists; an unavailable clock is unknown."""
    try:
        import resource
    except ImportError:
        return None
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return round((usage.ru_utime + usage.ru_stime) * 1_000_000_000)


def _run_build_command(command, *, env, output):
    """Retain the compiler's original bytes on both success and failure."""
    directory = output / "command-evidence"
    directory.mkdir()
    started = time.monotonic_ns()
    launch_error = None
    code = None
    with (directory / "cargo.stdout").open("xb") as stdout, \
         (directory / "cargo.stderr").open("xb") as stderr:
        try:
            code = subprocess.run(command, env=env, stdout=stdout, stderr=stderr,
                                  check=False).returncode
        except OSError as error:
            launch_error = f"{type(error).__name__}: {error}"
    record = {"schema": "hepta.hia.ndu.build-command.v1", "argv": command,
              "cwd": str(Path.cwd()), "returncode": code,
              "wall_ns": time.monotonic_ns() - started,
              "launch_error": launch_error, "original_streams_retained": True}
    for name in ("stdout", "stderr"):
        path = directory / ("cargo." + name)
        with path.open("rb") as stream:
            checksum = file_digest(stream, "sha256").hexdigest()
        record[name] = {"path": str(path.relative_to(output)),
                        "bytes": path.stat().st_size, "sha256": checksum}
    with (directory / "cargo.json").open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return record


def _build_cost(started, parent_cpu, child_cpu, command, target_preexisting, *, completed):
    after_children = _children_cpu_ns()
    return {"schema": "hepta.hia.ndu.build-cost.v1", "completed": completed,
            "wall_ns": time.monotonic_ns() - started,
            "parent_cpu_ns": time.process_time_ns() - parent_cpu,
            "child_cpu_ns": (None if child_cpu is None or after_children is None
                             else after_children - child_cpu),
            "cargo_wall_ns": command["wall_ns"],
            "target_cache_at_start": "existing" if target_preexisting else "absent",
            "dependency_cache_state": "not independently measured; acquisition charged if incurred",
            "scope": "build() entry through pinned-source extraction, staging, Cargo, source/tool/binary validation and receipt preparation; excludes final receipt write, Python imports and caller startup",
            "fully_cold_machine_claim": False}


EXTRACTION_PROFILE = "exact_git_blob_scope_v1"
MAX_BLOB_BYTES = 16 * 1024 * 1024
MAX_SOURCE_BYTES = 64 * 1024 * 1024
MAX_SOURCE_MEMBERS = 4096
_HEX_SHA1 = re.compile(r"[0-9a-f]{40}\Z")


def _git_source_env():
    # Deliberately never let a missing scoped object trigger an unrelated
    # promisor fetch. The caller acquires the exact source closure first.
    return dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0")


def _scoped_tree_members(tree, paths):
    expected = {}
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        meta, raw_name = entry.split(b"\t", 1)
        mode, kind, raw_oid = meta.split()
        name, oid = raw_name.decode("utf-8"), raw_oid.decode("ascii")
        parts = name.split("/")
        if len(raw_name) > 1024 or any(ord(char) < 32 for char in name):
            raise ValueError("unsafe scoped upstream path characters")
        if (kind != b"blob" or mode not in (b"100644", b"100755") or
                not _HEX_SHA1.fullmatch(oid)):
            raise ValueError("unsupported pinned upstream tree member")
        if (any(part in ("", ".", "..") for part in parts) or "\\" in name
                or parts[0] != "codex-rs" or
                (name != "codex-rs/Cargo.toml" and
                 not any(name.startswith(path + "/") for path in paths))):
            raise ValueError("unexpected or unsafe scoped upstream path")
        if name in expected:
            raise ValueError("duplicate scoped upstream member")
        expected[name] = oid
        if len(expected) > MAX_SOURCE_MEMBERS:
            raise ValueError("pinned upstream source member count exceeds bound")
    if any("/".join(name.split("/")[:depth]) in expected
           for name in expected for depth in range(1, len(name.split("/")))):
        raise ValueError("scoped upstream file/directory path collision")
    required = {"codex-rs/Cargo.toml", *(path + "/Cargo.toml" for path in paths)}
    if not required <= set(expected):
        raise ValueError("pinned upstream manifest set is incomplete")
    return expected


def _scoped_git_members(checkout, commit, paths):
    """Read only exact scoped regular Git blobs, never an archive/attributes.

    Git archive may inspect unrelated root objects in a partial repository.
    Git object identity and exact inventory, not archive transformations or
    checkout bytes, are the authority for these source inputs.
    """
    env = _git_source_env()
    tree = subprocess.check_output(["git", "ls-tree", "-r", "-z", commit, *paths,
                                    "codex-rs/Cargo.toml"], cwd=checkout, env=env, timeout=30)
    expected = _scoped_tree_members(tree, paths)
    oids = sorted(set(expected.values()))
    request = ("\n".join(oids) + "\n").encode("ascii")
    checked = subprocess.check_output(["git", "cat-file", "--batch-check"], input=request,
                                      cwd=checkout, env=env, timeout=30).splitlines()
    if len(checked) != len(oids):
        raise ValueError("pinned upstream blob size inventory is incomplete")
    sizes = {}
    for oid, line in zip(oids, checked):
        fields = line.split()
        if (len(fields) != 3 or fields[0] != oid.encode("ascii") or fields[1] != b"blob"
                or not fields[2].isdigit()):
            raise ValueError("missing or nonregular pinned upstream blob")
        size = int(fields[2])
        if size > MAX_BLOB_BYTES:
            raise ValueError("pinned upstream blob exceeds bounded source size")
        sizes[oid] = size
    if sum(sizes[oid] for oid in expected.values()) > MAX_SOURCE_BYTES:
        raise ValueError("pinned upstream source closure exceeds bounded size")
    # Batch-check bounds the complete known blob stream before allocation;
    # independently validate each frame size, SHA-1, order and terminal extent.
    stream = subprocess.check_output(["git", "cat-file", "--batch"], input=request,
                                     cwd=checkout, env=env, timeout=30)
    blobs, pos = {}, 0
    for oid in oids:
        header = f"{oid} blob {sizes[oid]}\n".encode("ascii")
        if stream[pos:pos + len(header)] != header:
            raise ValueError("pinned upstream blob frame identity differs")
        pos += len(header)
        data = stream[pos:pos + sizes[oid]]
        pos += sizes[oid]
        if (len(data) != sizes[oid] or stream[pos:pos + 1] != b"\n" or
                sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() != oid):
            raise ValueError("pinned upstream blob bytes differ from Git identity")
        pos += 1
        blobs[oid] = data
    if pos != len(stream):
        raise ValueError("unexpected trailing scoped Git blob bytes")
    return {name: blobs[oid] for name, oid in expected.items()}


def build(checkout, output, *, cargo="cargo", adapter=None, release=False):
    started, parent_cpu = time.monotonic_ns(), time.process_time_ns()
    child_cpu = _children_cpu_ns()
    builder_digest = sha256(Path(__file__).read_bytes()).hexdigest()
    checkout, output = Path(checkout).resolve(), Path(output).resolve()
    adapter = ADAPTER if adapter is None else Path(adapter).resolve(strict=True)
    if output.exists():
        raise ValueError("build output must be a new directory")
    locked = json.loads((adapter / "upstream.json").read_text())
    commit = locked["commit"]
    observed = subprocess.check_output(["git", "rev-parse", commit + "^{commit}"], cwd=checkout, env=_git_source_env(), text=True).strip()
    if observed != commit:
        raise ValueError("upstream commit identity mismatch")
    original_tree = subprocess.check_output(["git", "rev-parse", commit + "^{tree}"],
                                            cwd=checkout, env=_git_source_env(), text=True).strip()
    if not _HEX_SHA1.fullmatch(original_tree):
        raise ValueError("upstream tree identity is not exact SHA-1")
    paths = ["codex-rs/" + name for name in locked["crates"]]
    members = _scoped_git_members(checkout, commit, paths)
    output.mkdir(parents=True)
    inventory, original_manifests = {}, {}
    for name, data in members.items():
        rel = Path(name)
        inventory[name] = sha256(data).hexdigest()
        if name == "codex-rs/Cargo.toml":
            upstream_workspace = tomllib.loads(data.decode())["workspace"]
            continue
        destination = output / Path(*rel.parts[1:])
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        if destination.name == "Cargo.toml" and len(rel.parts) == 3:
            original_manifests[rel.parts[1]] = tomllib.loads(data.decode())
    if set(original_manifests) != set(locked["crates"]):
        raise ValueError("pinned upstream crate manifest set is incomplete")
    required = set()
    for name, manifest in original_manifests.items():
        # Original Rust source is unchanged; this manifest contains precisely
        # the original production dependencies, not upstream dev/test targets.
        lines = ["[package]", f"name = {_quote(manifest['package']['name'])}",
                 'version = "0.0.0"', 'edition = "2024"', 'license = "Apache-2.0"',
                 "autobins = false", "autotests = false", "autoexamples = false", "",
                 "[lib]", f"name = {_quote(manifest['lib']['name'])}", 'path = "src/lib.rs"',
                 "doctest = false", "", "[features]"]
        for feature, values in manifest.get("features", {}).items():
            lines.append(feature + " = " + json.dumps(values))
        lines += ["", "[dependencies]"]
        for dep, spec in manifest.get("dependencies", {}).items():
            if "path" in spec:
                lines.append(dep + " = { path = " + _quote(spec["path"]) + " }")
            elif spec.get("workspace"):
                required.add(dep)
                extra = (", features = " + json.dumps(spec["features"])) if spec.get("features") else ""
                lines.append(dep + " = { workspace = true" + extra + " }")
            else:
                raise ValueError("unreviewed upstream dependency specification")
        (output/name/"Cargo.toml").write_text("\n".join(lines)+"\n")
    workspace = ['[workspace]', 'resolver = "2"', 'members = ["hia-ndu-bridge", "hepta-ndu", "hepta-contracts", "hepta-types"]',
                 '', '[workspace.dependencies]']
    for dep in sorted(required):
        spec = upstream_workspace["dependencies"][dep]
        if isinstance(spec, str):
            workspace.append(dep+" = "+_quote(spec))
        elif set(spec) <= {"version", "features", "default-features"}:
            fields = [key+" = "+json.dumps(value) for key,value in spec.items()]
            workspace.append(dep+" = { "+", ".join(fields)+" }")
        else:
            raise ValueError("upstream non-registry dependency requires explicit review")
    workspace += ['', '[profile.dev]', 'debug = 0', 'incremental = false']
    (output/"Cargo.toml").write_text("\n".join(workspace)+"\n")
    shutil.copytree(adapter, output/"hia-ndu-bridge")
    committed_lock = adapter/"Cargo.lock"
    if not committed_lock.is_file():
        raise ValueError("a committed isolated Cargo.lock is required")
    shutil.copy2(committed_lock, output/"Cargo.lock")
    adapter_files = {str(p.relative_to(adapter)): sha256(p.read_bytes()).hexdigest()
                     for p in sorted(adapter.rglob("*")) if p.is_file()}
    # Include embedded fixtures and generated manifests, not just Rust src/.
    build_inputs = {str(p.relative_to(output)): sha256(p.read_bytes()).hexdigest()
                    for p in sorted(output.rglob("*")) if p.is_file()}
    env = dict(os.environ, CARGO_INCREMENTAL="0", CARGO_PROFILE_DEV_DEBUG="0")
    command = [cargo, "build", "--manifest-path", str(output/"Cargo.toml"), "-p", "hia-ndu-bridge", "--locked"]
    if release:
        command.append("--release")
    target = Path(env.get("CARGO_TARGET_DIR", output/"target"))
    target_preexisting = target.exists()
    command_evidence = _run_build_command(command, env=env, output=output)
    if command_evidence["launch_error"] is not None or command_evidence["returncode"] != 0:
        failure = {"schema": "hepta.hia.ndu-build-failure.v1", "stage": "cargo",
                   "build_command_evidence": command_evidence,
                   "build_cost": _build_cost(started, parent_cpu, child_cpu, command_evidence,
                                             target_preexisting, completed=False),
                   "production_activation": False}
        with (output / "build-failure.json").open("x", encoding="utf-8") as stream:
            json.dump(failure, stream, indent=2, sort_keys=True)
            stream.write("\n")
        if command_evidence["launch_error"] is not None:
            raise RuntimeError("Cargo launch failed; see build-failure.json and command-evidence")
        raise subprocess.CalledProcessError(command_evidence["returncode"], command)
    binary = target/("release" if release else "debug")/"hia-ndu-bridge"
    # Re-read every original non-manifest byte after the build, including
    # include_str! fixtures, independently of the checkout and compiler.
    for name, digest in inventory.items():
        rel = Path(name)
        replaced_manifest = (name == "codex-rs/Cargo.toml"
                             or len(rel.parts) == 3 and rel.name == "Cargo.toml")
        if not replaced_manifest and sha256((output/Path(*rel.parts[1:])).read_bytes()).hexdigest() != digest:
            raise ValueError("upstream input changed during build")
    for name, digest in build_inputs.items():
        if sha256((output/name).read_bytes()).hexdigest() != digest:
            raise ValueError("isolated build input changed during build")
    for name, digest in adapter_files.items():
        if sha256((adapter/name).read_bytes()).hexdigest() != digest:
            raise ValueError("adapter source changed during build")
    if sha256(Path(__file__).read_bytes()).hexdigest() != builder_digest:
        raise ValueError("builder source changed during build")
    report = {"schema":"hepta.hia.ndu-build.v1", "upstream":locked,
              "original_source_files":inventory, "source_extraction":EXTRACTION_PROFILE,
              "original_git_tree_sha1":original_tree,
              "original_rust_sources_unchanged":True,
              "all_original_non_manifest_inputs_unchanged":True,
              "adapter_files":adapter_files, "build_inputs":build_inputs,
              "build_inputs_unchanged":True, "locked_dependencies":True,
              "isolated_production_manifests":True, "binary":str(binary),
              "binary_sha256":sha256(binary.read_bytes()).hexdigest(),
              "cargo_lock_sha256":sha256((output/"Cargo.lock").read_bytes()).hexdigest(),
              "cargo_version":subprocess.check_output([cargo,"--version"],text=True).strip(),
              "rustc_version":subprocess.check_output([env.get("RUSTC", "rustc"),"-vV"],env=env,text=True).strip(),
              "builder_sha256":builder_digest,
              "build_command":command,
              "build_command_evidence":command_evidence,
              "build_environment":{k:env.get(k,"") for k in ("RUSTFLAGS","CARGO_ENCODED_RUSTFLAGS","CARGO_BUILD_TARGET")},
              "production_activation":False}
    report["build_cost"] = _build_cost(started, parent_cpu, child_cpu, command_evidence,
                                      target_preexisting, completed=True)
    with (output/"build-receipt.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--cargo",default="cargo")
    args = parser.parse_args()
    result = build(args.upstream,args.output,cargo=args.cargo)
    print(json.dumps({key:result[key] for key in ("binary","binary_sha256","original_rust_sources_unchanged")},indent=2))


if __name__ == "__main__":
    main()
