"""Build and admit NDU wheel resources with the current native constructors.

The generated HIA policy owns the complete 99-input admission and the eight
public-to-package mappings.  This module supplies captured bytes, invokes that
policy, and transports its exact member records to the existing wheel writer.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import json
from pathlib import Path
import stat
import struct

ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).resolve()
EXECUTED_SOURCE = SELF.read_bytes()
POLICY = "examples/hia_bootstrap/ndu_package_members.hepta"
WORK_BYTES = 16384
INPUT_LIMIT = 64 << 20
OUTPUT_LIMIT = 32 << 20
CONTRACTS = (
    ("docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json",
     "9d04ec9fab8a0f0ce2d467a951793fc92a890baae8cae985ab9cbfe7476b89a2"),
    ("docs/HIA_NATIVE_NDU_RANK_BUILD.json",
     "c206e9491906a4d79142a9fdb468c6184047f08c9ee0ec7b131c42d65e27c161"),
)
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


def _physical(path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("native NDU package input must be a physical file: " + str(path))
    raw = path.read_bytes()
    after = path.lstat()
    identity = lambda item: (item.st_dev, item.st_ino, item.st_mode, item.st_nlink, item.st_size)
    if identity(before) != identity(after) or len(raw) != before.st_size:
        raise ValueError("native NDU package input changed while captured: " + str(path))
    return raw, identity(before)


class CapturedInputs:
    def __init__(self, root, admitted, *, package_custody=None):
        self.root = Path(root).resolve(strict=True)
        self.admitted = dict(admitted)
        self.files = {}
        self.identities = {}
        if SELF != self.root / "tools/hia_ndu_package.py":
            raise ValueError("native NDU package builder is outside the selected source root")
        self._package_custody = package_custody
        if package_custody is None:
            self.source("tools/hia_ndu_package.py")
        else:
            from tools.hia_native_package_custody import NativePackageSourceCustody
            if type(package_custody) is not NativePackageSourceCustody or package_custody.root != self.root:
                raise ValueError("NDU host custody differs from the exact package source domain")
            raw = self.capture(SELF)
            if raw != package_custody.expected_authoring_source("tools/hia_ndu_package.py"):
                raise ValueError("NDU host builder differs from separately captured package source")
        if self.files[SELF] != EXECUTED_SOURCE:
            raise ValueError("executed NDU package builder differs from its physical source")

    def capture(self, path):
        path = Path(path)
        raw, identity = _physical(path)
        if path in self.files:
            if self.files[path] != raw or self.identities[path] != identity:
                raise ValueError("native NDU package input changed: " + str(path))
        else:
            self.files[path], self.identities[path] = raw, identity
        return raw

    def source(self, relative):
        path = Path(relative)
        if (type(relative) is not str or path.is_absolute() or ".." in path.parts
                or str(path) != relative):
            raise ValueError("native NDU package source must be a canonical relative path")
        raw = self.capture(self.root / relative)
        if sha256(raw).hexdigest() != self.admitted.get(relative):
            raise ValueError("native NDU package source differs from admission: " + relative)
        return raw

    def verify_unchanged(self):
        for path, raw in self.files.items():
            current, identity = _physical(path)
            if current != raw or identity != self.identities[path]:
                raise ValueError("native NDU package input changed before publication: " + str(path))
        if self._package_custody is not None:
            self._package_custody.verify_unchanged()
        if _physical(SELF)[0] != EXECUTED_SOURCE:
            raise ValueError("executed NDU package builder changed")


def source_members(captured, existing):
    """Stage the complete fixed NDU source domain before native member admission.

    These are package resources, distinct from the eight native products.
    Both fixed original contracts and all 89 source bytes enter the unchanged
    native 99-record policy before the existing wheel writer creates RECORD.
    No existing member may be replaced with different bytes.
    """
    if type(captured) is not dict or type(existing) is not dict:
        raise ValueError("NDU source staging requires captured immutable byte maps")
    pins = {}
    for name, expected in CONTRACTS:
        raw = captured.get(name)
        if type(raw) is not bytes or sha256(raw).hexdigest() != expected:
            raise ValueError("captured NDU contract differs: " + name)
        for source, pin in json.loads(raw)["source_files"].items():
            if source in pins and pins[source] != pin:
                raise ValueError("fixed NDU contracts disagree on a source")
            pins[source] = pin
    if len(pins) != 89:
        raise ValueError("the complete fixed NDU source domain changed")
    pins.update(CONTRACTS)
    if len(pins) != 91:
        raise ValueError("NDU contracts overlap their implementation source domain")
    result = {}
    for name, expected in sorted(pins.items()):
        raw = captured.get(name)
        if type(raw) is not bytes or sha256(raw).hexdigest() != expected:
            raise ValueError("captured NDU package source differs: " + name)
        key = "hepta/_data/" + name
        if key in existing:
            if type(existing[key]) is not bytes or existing[key] != raw:
                raise ValueError("existing NDU package source differs: " + name)
        else:
            result[key] = raw
    return result


def host_source_members(captured, existing):
    """Bind the installed policy's self-source to its actual packaged module.

    This is a host source resource.  Its bytes come from the same captured Git
    input as the ordinary module, outside the fixed 99 native input records.
    The original runtime self-source check and both native contracts stay exact.
    """
    if type(captured) is not dict or type(existing) is not dict:
        raise ValueError("NDU host source staging requires immutable byte maps")
    name = "hepta/hia_ndu_native_policy.py"
    raw = captured.get(name)
    if type(raw) is not bytes:
        raise ValueError("captured NDU policy source is missing or mutable")
    if type(existing.get(name)) is not bytes or existing[name] != raw:
        raise ValueError("packaged NDU policy module differs from captured source")
    key = "hepta/_data/" + name
    if key in existing:
        if type(existing[key]) is not bytes or existing[key] != raw:
            raise ValueError("packaged NDU policy self-source differs")
        return {}
    return {key: raw}


def package_input(products, files):
    """Frame all physical products and all already-packaged contract sources."""
    if set(products) != {row[1] for row in MEMBERS}:
        raise ValueError("native NDU construction must supply all eight exact products")
    contracts = []
    for name, expected in CONTRACTS:
        key = "hepta/_data/" + name
        raw = files.get(key)
        if type(raw) is not bytes or sha256(raw).hexdigest() != expected:
            raise ValueError("wheel omits or changes an original NDU contract: " + name)
        contracts.append(json.loads(raw))
    pins = {}
    for contract in contracts:
        for name, pin in contract["source_files"].items():
            if name in pins and pins[name] != pin:
                raise ValueError("original NDU contracts disagree on a package source")
            pins[name] = pin
    if len(pins) != 89:
        raise ValueError("the complete original NDU source domain changed")
    entries = [(row[1], products[row[1]]) for row in MEMBERS]
    entries += [("hepta/_data/" + name, files["hepta/_data/" + name]) for name, _ in CONTRACTS]
    for name, pin in sorted(pins.items()):
        key = "hepta/_data/" + name
        raw = files.get(key)
        if type(raw) is not bytes or sha256(raw).hexdigest() != pin:
            raise ValueError("wheel omits or changes a required NDU source: " + name)
        entries.append((key, raw))
    if len(entries) != 99:
        raise ValueError("the native NDU input inventory is incomplete")
    body = bytearray()
    for ordinal, (name, raw) in enumerate(entries):
        if type(raw) is not bytes:
            raise ValueError("NDU construction did not return immutable product bytes")
        encoded = name.encode("utf-8")
        body += struct.pack("<3Q", ordinal, len(encoded), len(raw)) + encoded + raw
    size = 32 + len(body)
    if size >= INPUT_LIMIT:
        raise ValueError("native NDU package input exceeds its fixed domain")
    return struct.pack("<8s3Q", b"HIANDUI1", 1, 99, size) + body


class NativePackageMembers:
    def __init__(self, image, products, files, captured, *, source, receipt):
        self._image = image
        self._captured = captured
        self._products = dict(products)
        self._rows = tuple(MEMBERS)
        self.source = dict(source)
        self.receipt = dict(receipt)
        wire = package_input(self._products, files)
        expected = 24 + sum(56 + len(("hepta/" + row[2]).encode()) + len(products[row[1]])
                            for row in self._rows)
        if expected > OUTPUT_LIMIT:
            raise ValueError("native NDU package output exceeds its fixed domain")
        captured.verify_unchanged()
        raw = self._invoke(wire, expected)
        if len(raw) != expected or struct.unpack_from("<8s2Q", raw) != (b"HIANDUP1", 8, len(raw)):
            raise ValueError("HIA refused the complete native NDU package admission")
        members = {}
        at = 24
        for _, public, resource, mode in self._rows:
            if at + 56 > len(raw):
                raise ValueError("truncated native NDU member record")
            name_size, emitted_mode, size = struct.unpack_from("<3Q", raw, at)
            digest = raw[at + 24:at + 56]
            end_name = at + 56 + name_size
            end = end_name + size
            name = ("hepta/" + resource).encode()
            value = products[public]
            if (name_size != len(name) or end > len(raw) or emitted_mode != mode
                    or raw[at + 56:end_name] != name or size != len(value)
                    or raw[end_name:end] != value or digest != sha256(value).digest()):
                raise ValueError("native NDU member record differs from the captured construction")
            members[name.decode()] = raw[end_name:end]
            at = end
        if at != len(raw) or len(members) != 8:
            raise ValueError("native NDU package output has extra or missing members")
        self.members = members
        self.modes = {"hepta/" + row[2]: row[3] for row in self._rows}
        self.report = {
            "schema": "hepta.hia.ndu-native-wheel-members.v1",
            "policy_source": self.source,
            "compile_receipt": self.receipt,
            "input_bytes": len(wire), "input_sha256": sha256(wire).hexdigest(),
            "input_records": 99, "output_bytes": len(raw), "output_sha256": sha256(raw).hexdigest(),
            "members": {name: {"bytes": len(value), "sha256": sha256(value).hexdigest(),
                              "zip_mode": self.modes[name]} for name, value in members.items()},
            "whole_native_delivery_qualified": False,
        }
        captured.verify_unchanged()

    def _invoke(self, wire, capacity):
        source = ctypes.create_string_buffer(wire, len(wire))
        output = ctypes.create_string_buffer(capacity)
        work = ctypes.create_string_buffer(WORK_BYTES)
        used = self._image._entry(source, len(wire), output, capacity, work, WORK_BYTES)
        if used != capacity:
            raise ValueError("native NDU package policy refused the exact frame: " + str(used))
        return output.raw[:used]

    def patch_central(self, name, central):
        if name not in self.members:
            return central
        index = next(i for i, row in enumerate(self._rows) if name == "hepta/" + row[2])
        wire = struct.pack("<8s3Q", b"HIANDUZ1", index, len(central), 0) + central
        raw = self._invoke(wire, len(central))
        expected = (stat.S_IFREG | self.modes[name]) << 16
        if (len(raw) != len(central) or raw[:38] != central[:38] or raw[42:] != central[42:]
                or struct.unpack_from("<I", raw, 38)[0] != expected):
            raise ValueError("native NDU ZIP member transform changed another directory field")
        return raw

    def capture_wheel(self, path):
        """Bind the exact final ZIP before checking its directory and RECORD."""
        return self._captured.capture(Path(path))

    def verify_unchanged(self):
        self._captured.verify_unchanged()


def stage_native_members(directory, compiler, cold_bytes, admitted, native_tools,
                         normalizer, files, *, cold_report=None, package_custody=None):
    """Use the production source-kit constructors, then the native package owner."""
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from tools.build_hia_native_store_release import NativeReleaseSources
    from tools.build_hia_source_build import _check_compile_receipt, _compiled_sources, _named_source_request
    from tools.hia_ndu_evaluator_release import stage_ndu_evaluator
    from tools.hia_ndu_rank_release import stage_ndu_rank
    from tools.qualify_hia_selfhost import compile_stage
    from tools.replay_hia_selfhost_cold import cold_compiler_observer

    if package_custody is not None:
        from tools.hia_native_package_custody import NativePackageSourceCustody
        if type(package_custody) is not NativePackageSourceCustody:
            raise ValueError("NDU native package requires its exact typed source custody")
        package_custody.verify_context(ROOT, Path(compiler).read_bytes(), cold_bytes, admitted)
    directory = Path(directory)
    directory.mkdir(mode=0o700)
    captured = CapturedInputs(ROOT, admitted, package_custody=package_custody)
    compiler_raw = captured.capture(Path(compiler))
    normalizer_raw = captured.capture(Path(normalizer))
    if cold_bytes is not None:
        if cold_report is None or captured.capture(Path(cold_report)) != cold_bytes:
            raise ValueError("native NDU package cold report differs from the actual captured file")
    elif cold_report is not None:
        raise ValueError("development NDU packaging cannot claim a cold report")
    policy_raw = captured.source(POLICY)
    seed, _, call = native_tools
    if type(seed) is not bytes:
        raise ValueError("native NDU packaging needs the captured same-build source seed")

    def capture_sources(named):
        result = {}
        prefixes = ("examples/", "docs/", "hepta/", "tools/")
        for alias, relative in named.items():
            path = relative if relative.startswith(prefixes) else "examples/hia_bootstrap/" + relative
            result[alias] = captured.source(path)
        return result

    def compile_sources(named):
        pinned = capture_sources(named)
        frame = call(seed, "sources", _named_source_request(pinned))
        return frame, _compiled_sources(frame, pinned), pinned

    builds = NativeReleaseSources(seed, compile_sources, capture_sources, call)
    stage = directory / "products"
    stage.mkdir(mode=0o700)
    products = {}
    allowed = {row[1] for row in MEMBERS}

    def publish(path, *, expected):
        path = Path(path)
        if path.parent != stage or path.name not in allowed or path.name in products:
            raise ValueError("unexpected native NDU product publication")
        raw = captured.capture(path)
        if sha256(raw).hexdigest() != expected:
            raise ValueError("native NDU product changed before package capture")
        products[path.name] = raw

    stage_ndu_evaluator(stage, seed, builds, call, compiler_raw, publish)
    stage_ndu_rank(stage, seed, builds, call, compiler_raw, normalizer_raw, publish)
    compile_directory = directory / "package-policy"
    compile_directory.mkdir(mode=0o700)
    observer = None if cold_bytes is None else cold_compiler_observer(cold_bytes)
    image_path, receipt = compile_stage(compile_directory, "ndu-package-members", compiler,
                                        policy_raw, flat_observer=observer)
    image_raw = captured.capture(image_path)
    _check_compile_receipt(receipt, compiler=compiler_raw, source=policy_raw, produced=image_raw)
    image = NativeHiaJsonImage(image_raw, receipt["produced_sha256"])
    result = NativePackageMembers(
        image, products, files, captured,
        source={"path": POLICY, "bytes": len(policy_raw), "sha256": sha256(policy_raw).hexdigest()},
        receipt=receipt)
    captured.verify_unchanged()
    return result, dict(captured.files)
