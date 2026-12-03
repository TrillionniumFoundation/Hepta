"""Exact NDU Store publication names and package-resource installation.

The Store/depot uses its original alphanumeric-first member grammar.  These
eight public names map to the unchanged, private resources consumed beside the
installed hepta modules.  This installs a component; it does not grant cold,
whole-release, wheel, or behavioral qualification.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import tempfile

SELF = Path(__file__).resolve()
SELF_BYTES = SELF.read_bytes()
LEAF_CONTRACT = "docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json"
LEAF_CONTRACT_SHA256 = "9d04ec9fab8a0f0ce2d467a951793fc92a890baae8cae985ab9cbfe7476b89a2"
RANK_CONTRACT = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
RANK_CONTRACT_SHA256 = "8d43912c52c73e6e8d49c3f94a53b2419a264fddfc76169bd55f27d8d3e23da2"

# role, public Store member, unchanged installed resource, exact file mode.
MEMBERS = (
    ("evaluator", "hia-ndu-evaluator.elf", "_hia_ndu_evaluator.elf", 0o500),
    ("evaluator-contract", "hia-ndu-evaluator-native-build.json", "_hia_ndu_evaluator_build.json", 0o400),
    ("engine", "hia-ndu-rank-engine.bin", "_hia_ndu_rank_engine.bin", 0o400),
    ("context", "hia-ndu-rank-context.bin", "_hia_ndu_rank_context.bin", 0o400),
    ("normalizer", "hia-ndu-normalizer.elf", "_hia_ndu_normalizer.elf", 0o500),
    ("proof", "hia-ndu-public-proof.elf", "_hia_ndu_public_proof.elf", 0o500),
    ("threshold", "hia-ndu-threshold.hiadat", "_hia_ndu_threshold.hiadat", 0o400),
    ("rank-contract", "hia-ndu-rank-build.json", "_hia_ndu_rank_build.json", 0o400),
)


def public_name(resource):
    matches = [public for _, public, internal, _ in MEMBERS if internal == resource]
    if len(matches) != 1:
        raise ValueError("unknown NDU package resource")
    return matches[0]


def resource_name(public):
    matches = [internal for _, name, internal, _ in MEMBERS if name == public]
    if len(matches) != 1:
        raise ValueError("unknown NDU Store member")
    return matches[0]


def expected_members(leaf_raw, rank_raw):
    """Derive all eight identities from the historical leaf and the current construction contract."""
    if (type(leaf_raw) is not bytes or type(rank_raw) is not bytes
            or sha256(leaf_raw).hexdigest() != LEAF_CONTRACT_SHA256
            or sha256(rank_raw).hexdigest() != RANK_CONTRACT_SHA256):
        raise ValueError("NDU installation requires both exact native contracts")
    leaf, rank = json.loads(leaf_raw), json.loads(rank_raw)
    if set(rank["products"]) != {"engine", "context", "normalizer", "proof", "threshold"}:
        raise ValueError("NDU current product inventory differs")
    result = {}
    for role, public, resource, mode in MEMBERS:
        if role == "evaluator":
            size, digest = leaf["binary_bytes"], leaf["binary_sha256"]
        elif role == "evaluator-contract":
            size, digest = len(leaf_raw), LEAF_CONTRACT_SHA256
        elif role == "rank-contract":
            size, digest = len(rank_raw), RANK_CONTRACT_SHA256
        else:
            row = rank["products"][role]
            if row["resource"] != resource:
                raise ValueError("NDU internal resource contract differs: " + role)
            size, digest = row["bytes"], row["sha256"]
        result[public] = {"role": role, "resource": resource, "bytes": size,
                          "sha256": digest, "mode": mode}
    return result


def _stamp(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_uid,
            value.st_gid, value.st_nlink, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns)


def _read(path, limit):
    """Capture an ordinary held file and its unchanged named identity."""
    path = Path(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or not 0 <= before.st_size <= limit:
            raise ValueError("NDU installation input is not a bounded regular file: " + str(path))
        chunks, count = [], 0
        while True:
            chunk = os.read(descriptor, min(1 << 20, limit + 1 - count))
            if not chunk:
                break
            chunks.append(chunk)
            count += len(chunk)
            if count > limit:
                raise ValueError("NDU installation input exceeds its bound: " + str(path))
        raw = b"".join(chunks)
        after, named = os.fstat(descriptor), path.lstat()
        if (len(raw) != before.st_size or _stamp(before) != _stamp(after)
                or _stamp(after) != _stamp(named)):
            raise ValueError("NDU installation input changed: " + str(path))
        return raw, _stamp(after)
    finally:
        os.close(descriptor)


def install(release, package):
    """Install all eight exact public members beside an existing hepta package.

    The package must already own the complete sources required by both native
    contracts.  Every input is captured before any target is published; occupied
    targets are refused, and all source and target bytes are re-read at return.
    """
    release, package = Path(release).resolve(strict=True), Path(package).resolve(strict=True)
    if not release.is_dir() or not package.is_dir():
        raise ValueError("NDU release and package directories are required")
    own, own_stamp = _read(SELF, 1 << 20)
    if own != SELF_BYTES:
        raise ValueError("executed NDU resource installer changed")
    captured = {SELF: (own, own_stamp)}

    def take(path, limit=16 << 20):
        path = Path(path)
        value = _read(path, limit)
        if path in captured and captured[path] != value:
            raise ValueError("NDU installation input changed: " + str(path))
        captured[path] = value
        return value[0]

    leaf_raw = take(release / public_name("_hia_ndu_evaluator_build.json"), 1 << 20)
    rank_raw = take(release / public_name("_hia_ndu_rank_build.json"), 1 << 20)
    expected = expected_members(leaf_raw, rank_raw)
    payloads = {}
    for public, row in expected.items():
        path = release / public
        raw = take(path)
        if (len(raw) != row["bytes"] or sha256(raw).hexdigest() != row["sha256"]
                or stat.S_IMODE(path.lstat().st_mode) != row["mode"]):
            raise ValueError("NDU public product identity differs: " + public)
        payloads[public] = raw
        if os.path.lexists(package / row["resource"]):
            raise ValueError("NDU installation target is occupied: " + row["resource"])
    for name, raw in ((LEAF_CONTRACT, leaf_raw), (RANK_CONTRACT, rank_raw)):
        if take(package / "_data" / name, 1 << 20) != raw:
            raise ValueError("NDU package contract differs: " + name)
    source_pins = {}
    for contract in (json.loads(leaf_raw), json.loads(rank_raw)):
        for name, digest in contract["source_files"].items():
            if name in source_pins and source_pins[name] != digest:
                raise ValueError("NDU native source contracts disagree: " + name)
            source_pins[name] = digest
    for name, digest in source_pins.items():
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts or str(relative) != name:
            raise ValueError("NDU source contract path is not canonical")
        if sha256(take(package / "_data" / relative, 8 << 20)).hexdigest() != digest:
            raise ValueError("NDU package source differs: " + name)

    def verify_inputs():
        for path, original in captured.items():
            if _read(path, max(1 << 20, len(original[0]))) != original:
                raise ValueError("NDU source or product changed during installation: " + str(path))
        if _read(SELF, 1 << 20) != (SELF_BYTES, own_stamp):
            raise ValueError("executed NDU resource installer changed")

    verify_inputs()
    temporary = Path(tempfile.mkdtemp(prefix=".hia-ndu-install-", dir=package))
    temporary_fd = os.open(temporary, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    temporary_identity = os.fstat(temporary_fd)
    temporary_owner = (temporary_identity.st_dev, temporary_identity.st_ino)
    staged, installed = [], []
    try:
        for public, row in expected.items():
            target = temporary / row["resource"]
            with target.open("xb") as stream:
                stream.write(payloads[public])
                stream.flush()
                os.fchmod(stream.fileno(), row["mode"])
                os.fsync(stream.fileno())
                owned = os.fstat(stream.fileno())
                staged.append((row["resource"], owned.st_dev, owned.st_ino))
        verify_inputs()
        for (public, row), (name, device, inode) in zip(expected.items(), staged, strict=True):
            source, target = temporary / name, package / name
            held = os.stat(name, dir_fd=temporary_fd, follow_symlinks=False)
            if (held.st_dev, held.st_ino) != (device, inode):
                raise ValueError("staged NDU resource identity changed")
            os.link(name, target, src_dir_fd=temporary_fd, follow_symlinks=False)
            # Ownership comes from our held staging file before link, never
            # from whatever inode happens to occupy the target afterward.
            installed.append((target, device, inode))
            current = target.lstat()
            if (current.st_dev, current.st_ino) != (device, inode):
                raise ValueError("NDU installation target was replaced")
            os.unlink(name, dir_fd=temporary_fd)
        for public, row in expected.items():
            raw, identity = _read(package / row["resource"], 16 << 20)
            if raw != payloads[public] or stat.S_IMODE(identity[2]) != row["mode"] or identity[5] != 1:
                raise ValueError("installed NDU resource differs: " + public)
        verify_inputs()
        for public, row in expected.items():
            raw, identity = _read(package / row["resource"], 16 << 20)
            if raw != payloads[public] or stat.S_IMODE(identity[2]) != row["mode"] or identity[5] != 1:
                raise ValueError("installed NDU resource changed: " + public)
        return {"schema": "hepta.hia.ndu-resource-install.v1", "products": expected,
                "source_count": len(source_pins), "whole_native_delivery_qualified": False,
                "component_installation": True}
    except BaseException:
        for target, device, inode in reversed(installed):
            try:
                current = target.lstat()
                if (current.st_dev, current.st_ino) == (device, inode):
                    target.unlink()
            except FileNotFoundError:
                pass
        raise
    finally:
        try:
            # Clean only the files created by this call through the held
            # directory. Never recursively remove a replaced directory name.
            for name, device, inode in staged:
                try:
                    current = os.stat(name, dir_fd=temporary_fd, follow_symlinks=False)
                    if (current.st_dev, current.st_ino) == (device, inode):
                        os.unlink(name, dir_fd=temporary_fd)
                except FileNotFoundError:
                    pass
            try:
                named = temporary.lstat()
                if (named.st_dev, named.st_ino) == temporary_owner:
                    os.rmdir(temporary)
            except FileNotFoundError:
                pass
        finally:
            os.close(temporary_fd)
