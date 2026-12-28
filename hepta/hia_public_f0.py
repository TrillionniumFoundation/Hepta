"""Explicit Linux x86-64 bootstrap emission. No user-supplied code or target calls."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile

HEAD = "93bea8ccc50e7114404e6299920811e754cd39bd"
TREE = "16d7d812d1000c4071715aee2e932605b4d7d296"
REVIEWED = ((HEAD, TREE),
            ("db96470bc69b6f1120a0f63c9037e58792eb025b", "82988798d8d606e6798427787742e06657e3530a"),
            ("221e5f3717945c52a911c1997aaa79b3f1468fb1", "b32d8817240884254ee511eb812d5bcb87e7301a"),
            ("f25d77c3cf910420afa2e5e6e53bda045d8c2884", "42201ac8b30b3e2c17e7cd60d8700943b3a8d896"),
            ("f68c664c60a8bcae03153f36d8aabfc41290cd5d", "2e835c84df2cfb86e63cc5b4be2fcc61f6ff0acf"))
SOURCE = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
ELF_SOURCE = "20aee8ba64e8e0895204b0c206f05693101de5a61177f90fcd857877a39c7e64"
CORE = "41ebd61dff2d86c168e1bf4c62ac5ff7ce10afa442d24840219fda36e7d9e767"
CLI = "2e2cc96f7f28563e1bc8bc3bae5fe38509d118a6706de85e1f47c6dbb5596673"
FLAT = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
OBJECT = "223fbfbb92e1c1f3eabdef1fb3ba9bef935cd046fe269c6787c90ce60fee3daa"
MANIFEST = "module-generation-json-core-manifest.json"
_ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8", "TZ": "UTC"}


def digest(data):
    return sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError("E_HIA_PUBLIC_F0: " + reason)


def check_checkout(root):
    require(sys.platform == "linux" and platform.machine() == "x86_64" and root.resolve(strict=True) == root,
            "absolute canonical Linux x86-64 bootstrap checkout required")

    def git(*args):
        return subprocess.check_output(["/usr/bin/git", "-C", str(root), *args],
            env=dict(_ENV, GIT_OPTIONAL_LOCKS="0"), timeout=20, stderr=subprocess.PIPE).decode().strip()

    revision = tuple(git("rev-parse", "HEAD", "HEAD^{tree}").splitlines())
    require(revision in REVIEWED
            and not git("status", "--porcelain"), "wrong bootstrap revision or modified source")
    return revision


def _bind_checkout(root, raw):
    """Match a whole reviewed pair to both the actual checkout and installed manifest."""
    revision = check_checkout(root)
    def unique(pairs):
        obj = dict(pairs)
        require(len(pairs) == len(obj), "duplicate manifest key")
        return obj

    data = json.loads(raw, object_pairs_hook=unique)
    require(type(data) is dict and data.get("checkout") == {
        "head": revision[0], "tree": revision[1], "root": str(root), "status": ""
    }, "manifest and reviewed checkout differ")
    return revision


def recheck_public_f0(data: bytes) -> dict:
    """Inspect the exact complete compiler object without trusting a prior receipt."""
    from .object_symbols import inspect_object_symbols
    require(type(data) is bytes and len(data) == 628688 and digest(data) == OBJECT
            and digest(data[64:64+628108]) == FLAT, "expected pinned public f0 ET_REL bytes")
    symbols = inspect_object_symbols(data, "ELF64", 62)
    require(symbols["defined"] == frozenset({"f0"}) and not symbols["undefined"], "wrong ELF symbol set")
    return {"schema": "hepta.hia.bootstrap.f0.et-rel.v1", "ok": True,
            "object_sha256": OBJECT, "object_bytes": len(data), "text_sha256": FLAT,
            "text_bytes": 628108, "exports": ["f0"], "undefined": [], "target": "x86_64-unknown-linux-gnu",
            "execution_authority": False, "release_qualified": False, "semantic_proof": False}


def _exclusive():
    from . import hia_native_helpers as helpers
    from .hia_complete_pipeline_producer import selected_complete_pipeline_producer
    from .hia_typed_workspace_producer import selected_typed_workspace_producer
    from .hia_scalar_call_execution_scope import selected_scalar_call_execution
    from .hia_producer_scope_state import COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER, MODULE_CORE_JSON_OWNER
    require(not any(k.startswith(("HEPTA_HIA_", "HIA_")) for k in os.environ)
            and all(v.get() is None for v in (COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER, MODULE_CORE_JSON_OWNER))
            and helpers._SCOPE_OWNER is None and not helpers.native_helpers_identity()
            and selected_typed_workspace_producer() is selected_complete_pipeline_producer() is None
            and selected_scalar_call_execution() is None,
            "bootstrap cannot inherit another producer or native selection")


def emit_public_f0(*, checkout, manifest, manifest_sha256, output=None) -> tuple[bytes, dict]:
    """Build the one pinned compiler, returning (object, observation).

    No output path means no publication. Supplying a new local .o path
    explicitly requests exclusive, verified publication of those bytes only.
    """
    from .hia_program_selfhost import _read, _OutputDirectory
    from .artifact_publication import publish_verified, verify_published, withdraw_own_link
    root, selection = Path(checkout), Path(manifest)
    _exclusive()
    require(type(manifest_sha256) is str and re.fullmatch("[0-9a-f]{64}", manifest_sha256)
            and selection.resolve(strict=True) == selection and selection.name == MANIFEST,
            "canonical installed private M3 JSON/Core manifest and SHA-256 required")
    before = _read(selection, 1 << 20)
    require(digest(before.raw) == manifest_sha256, "stale operator manifest pin")
    driver = Path(__file__).resolve().with_name("_hia_public_f0.py")
    scripts = (driver, Path(__file__).resolve())
    hashes = {p.name: digest(p.read_bytes()) for p in scripts}
    target = None if output is None else Path(output).absolute()
    if target is not None:
        require(target.suffix == ".o" and target.resolve() == target and target.parent.is_dir()
                and not target.exists() and not target.is_symlink() and not target.is_relative_to(root)
                and not target.is_relative_to(selection.parent), "fresh, external .o path required")

    revision = _bind_checkout(root, before.raw)

    def recheck():
        _exclusive()
        require(check_checkout(root) == revision, "bootstrap revision changed")
        require(before == _read(selection, 1 << 20) and hashes == {p.name: digest(p.read_bytes()) for p in scripts},
                "bootstrap selection changed")

    recheck()
    with tempfile.TemporaryDirectory(prefix=".hia-public-f0-") as scratch:
        result = subprocess.run([sys.executable, "-I", "-S", "-B", str(driver), str(root),
                                 str(selection), manifest_sha256], cwd=scratch, env=_ENV,
                                capture_output=True, stdin=subprocess.DEVNULL)
        require(result.returncode == 0 and not result.stderr and len(result.stdout) < 4096,
                "isolated M3 producer refused the installation or failed")
        observation = {"manifest_sha256": manifest_sha256, "compiler_sha256": CLI,
                "core_sha256": CORE, "artifact_sha256": OBJECT, "owner_reaped": True,
                "native_admission": True, "intake": {"core_admission_identity": 1,
                "json_canonical_identity": 1, "json_decode_identity": 3}}
        require(result.stdout == json.dumps(observation, sort_keys=True, separators=(",", ":")).encode() + b"\n",
                "wrong native observation")
        data = _read(Path(scratch) / "compiler.bin", 1 << 20).raw
    receipt = {"schema": "hepta.hia.bootstrap.f0.build.v1", "ok": True,
               "head": revision[0], "tree": revision[1], "source_sha256": SOURCE, "elf_source_sha256": ELF_SOURCE,
               "driver_sha256": hashes, "producer": observation, "object": recheck_public_f0(data),
               "publication": None, "execution_authority": False, "release_qualified": False}
    recheck()
    if target is not None:
        directory = _OutputDirectory(target.parent)
        try:
            with tempfile.TemporaryDirectory(dir=directory.anchor) as temporary:
                stage = Path(temporary) / "compiler.o"
                with stage.open("xb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                stage.chmod(0o400)
                directory.check()
                anchored = directory.anchor / target.name
                receipt["publication"] = publish_verified(stage, anchored, data)
                try:
                    recheck()
                    directory.check()
                    verify_published(stage, target, data)
                    require(stage.stat().st_nlink == 2, "unexpected publication identity")
                except BaseException:
                    withdraw_own_link(stage, anchored)
                    raise
        finally:
            directory.close()
    return data, receipt


def add_public_f0_commands(actions):
    parser = actions.add_parser("emit-public-f0", allow_abbrev=False,
                                help="Emit the pinned M3 bootstrap compiler object only")
    parser.add_argument("--checkout", type=Path, required=True, help="Clean bootstrap checkout at " + " or ".join(h for h, _ in REVIEWED))
    parser.add_argument("--manifest", type=Path, required=True, help="Installed M3 private JSON/Core manifest")
    parser.add_argument("--manifest-sha256", required=True, help="Explicit operator pin for that manifest")
    parser.add_argument("--output", "-o", type=Path, required=True, help="New local .o file")
    parser = actions.add_parser("recheck-public-f0", allow_abbrev=False,
                                help="Inspect immutable compiler bytes without loading them")
    parser.add_argument("input", type=Path)


def public_f0_command(args):
    if args.hia_action == "emit-public-f0":
        return emit_public_f0(checkout=args.checkout, manifest=args.manifest,
                              manifest_sha256=args.manifest_sha256, output=args.output)[1]
    require(args.hia_action == "recheck-public-f0", "unknown operation")
    from .hia_program_selfhost import _read
    return recheck_public_f0(_read(args.input, 1 << 20).raw)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="hia --bootstrap", description=__doc__, allow_abbrev=False)
    add_public_f0_commands(parser.add_subparsers(dest="hia_action", required=True))
    try:
        result = public_f0_command(parser.parse_args(argv))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(json.dumps({"ok": False, "code": "E_HIA_PUBLIC_F0", "message": str(exc)[:1024]}))
        return 2
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
