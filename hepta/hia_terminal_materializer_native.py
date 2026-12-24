"""Explicit pure Core compiler pass; hosted framing and independent readback."""
from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage, _unique_manifest_pairs
from .hia_terminal_materializer_readback import build, oracle, serialize_native
from .hia_terminal_materializer_frame import U, need, INVALID, NO_SPACE

SCHEMA = "hepta.hia.core-terminal-materializer-native.v1"
SOURCE = Path(__file__).with_name("hia_terminal_merge_materializer.hepta")
SOURCE_SHA256 = "c469cbb95a8d929ae50663a119ad30f2ba8b95904681a5293349c1bf664b16fc"
IMAGE_SHA256 = "853e019c3df31bd093e504e326f48d879daa58899cf6b93e6ed676b7c0354b83"
COMPILER_SHA256 = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
IMAGE_NAME = "native-terminal-merge-materializer.image.bin"
LIMIT = 1 << 20
WORKSPACE = 512
GUARD = bytes(range(32))

def _sha(raw):
    return sha256(raw).hexdigest()

def _admit(manifest, manifest_sha256):
    # Fresh immutable reads, including unchanged-selector calls: no cache can
    # conceal source/image drift. Fixed qualified image, not an arbitrary host
    # executable supplied under a self-consistent manifest.
    if type(manifest_sha256) is not str or len(manifest_sha256) != 64 or any(
            c not in "0123456789abcdef" for c in manifest_sha256):
        raise ValueError("exact terminal materializer manifest SHA256 required")
    path = Path(manifest)
    raw = regular_bytes(path, 4096)
    if _sha(raw) != manifest_sha256:
        raise ValueError("terminal materializer manifest SHA256 differs")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_manifest_pairs)
    expected = {
        "schema": SCHEMA, "source_sha256": SOURCE_SHA256,
        "image_path": IMAGE_NAME, "image_sha256": IMAGE_SHA256,
        "compiler_sha256": COMPILER_SHA256,
    }
    if type(value) is not dict or value != expected:
        raise ValueError("terminal materializer manifest qualified tuple differs")
    source = regular_bytes(SOURCE, LIMIT)
    if _sha(source) != SOURCE_SHA256:
        raise ValueError("terminal materializer package source differs")
    image = regular_bytes(path.parent / IMAGE_NAME, LIMIT)
    if _sha(image) != IMAGE_SHA256:
        raise ValueError("terminal materializer executable differs")
    return raw, image

def _invoke(image, frame, manifest_sha256):
    # Same existing immutable RX image owner as independently qualified native
    # pass. It is trusted fixed code, not a sandbox for arbitrary executable
    # bytes. Disjoint private buffers and guards remain host ownership.
    import ctypes
    initial = (frame, b"\xa5" * len(frame), b"\x6b" * WORKSPACE)
    buffers = [ctypes.create_string_buffer(GUARD + x + GUARD) for x in initial]
    addresses = [ctypes.addressof(b) + len(GUARD) for b in buffers]
    owner = NativeHiaJsonImage(image, IMAGE_SHA256)
    try:
        owner._bind_manifest_source(SOURCE_SHA256)
        owner.admitted_manifest_sha256 = manifest_sha256
        if ctypes.string_at(owner._image_address, len(image)) != image:
            raise ValueError("terminal materializer loaded image differs before entry")
        status = int(owner._entry(addresses[0], len(initial[0]),
                                  addresses[1], len(initial[1]),
                                  addresses[2], len(initial[2])))
        if ctypes.string_at(owner._image_address, len(image)) != image:
            raise ValueError("terminal materializer loaded image differs after entry")
    finally:
        owner._mapping.close()
    actual = [bytes(b.raw[:-1]) for b in buffers]
    if any(x[:32] != GUARD or x[-32:] != GUARD for x in actual):
        raise ValueError("terminal materializer buffer guard changed")
    source, output, workspace = (x[32:-32] for x in actual)
    if source != frame:
        raise ValueError("terminal materializer immutable input changed")
    return status, output, workspace

def materialize(program, *, functions, manifest, manifest_sha256):
    from .hia_program import verify_program, SCHEMA_V9
    from .hia_opcodes import OPCODES
    raw_manifest, image = _admit(manifest, manifest_sha256)
    checked = verify_program(program)  # VerifiedProgram is not a receipt bypass.
    doc = checked.as_dict()
    if checked.structured_bytes is not None or doc["schema"] != SCHEMA_V9:
        raise ValueError("terminal materializer requires primitive Core v9")
    if type(functions) is not tuple or not 1 <= len(functions) <= 64 or any(
            type(f) is not str or f not in {f"f{i}" for i in range(128)}
            for f in functions) or len(set(functions)) != len(functions):
        raise ValueError("terminal materializer requires explicit distinct bounded numeric function names")
    by_name = {f["name"]: f for f in doc["functions"]}
    if any(name not in by_name for name in functions):
        raise ValueError("terminal materializer selected missing function")
    if sum(len(by_name[n]["blocks"]) for n in functions) > 64:
        raise ValueError("terminal materializer exceeds selected graph block cap")
    opcodes = {name: i + 1 for i, name in enumerate(sorted(OPCODES))}
    frame, _, _, _ = build(doc, functions, opcodes)
    if len(frame) > LIMIT:
        raise ValueError("terminal materializer source frame exceeds original cap")
    status, output, workspace = _invoke(image, frame, manifest_sha256)
    if status in (INVALID, NO_SPACE):
        raise ValueError("selected terminal materializer native refusal: " + str(status))
    # Independent reference is a verifier, never a fallback or transformation
    # source. Only bytes actually returned by native entry are serialized.
    expected_status, expected, mapping = oracle(frame, len(frame), WORKSPACE, len(opcodes), opcodes["const"])
    if (expected is None or status != expected_status or status != len(expected)
            or output[:status] != expected or output[status:] != b"\xa5" * (len(frame) - status)
            or workspace != mapping + b"\x6b" * (WORKSPACE - len(mapping))):
        raise ValueError("selected terminal materializer native/reference readback differs")
    result_frame = output[:status]
    result = verify_program(serialize_native(doc, functions, frame, result_frame, opcodes))
    # Re-admit disk identities after successful work, including no-merge cases.
    if _admit(manifest, manifest_sha256) != (raw_manifest, image):
        raise ValueError("terminal materializer admission changed during execution")
    receipt = {
        "schema": "hepta.hia.core-terminal-materialization.v1",
        "status": "SCOPED_NATIVE_TERMINAL_MATERIALIZED",
        "program_sha256": checked.sha256, "result_sha256": result.sha256,
        "manifest_sha256": _sha(raw_manifest), "source_sha256": SOURCE_SHA256,
        "image_sha256": IMAGE_SHA256, "compiler_sha256": COMPILER_SHA256,
        "input_frame_sha256": _sha(frame), "result_frame_sha256": _sha(result_frame),
        "functions": list(functions), "input_blocks": U(frame, 16),
        "result_blocks": U(result_frame, 16), "edges": U(result_frame, 24),
        "input_bytes": len(frame), "result_bytes": status,
        "native_entry_observed": True, "independent_reference_readback": True,
        "host_core_verified_before_and_after": True,
        "default_changed": False, "runtime_authority": False,
    }
    return result, receipt
