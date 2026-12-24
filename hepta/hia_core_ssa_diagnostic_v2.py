"""Explicit development image only. No ordinary or installed selector change."""
import ctypes
import struct
from hashlib import sha256
from pathlib import Path
from .hia_core_admission_native import (
    NativeCoreAdmission, ERROR_CODES, CORE_ERROR_MESSAGES, scratch_sizes, MAX_BYTES,
)
from .hia_core_diagnostic_protocol import decode_diagnostic, TRAILER_BYTES

SCHEMA = "hepta.hia.core-admission-ssa-development.v2"
SOURCE_SHA256 = "c08d5d5321eb8054b394912d6474bd9d391ca0aa33b13b8ae1cd195f7c0d1441"
IMAGE_SHA256 = "acf0cd91a549f33baba7b3544644b4f07ad957592235b30b9f5de730c46868e7"


def decode_v2(state, arena, source_bytes, status):
    """Validate the distinct v2 marker, preserve original v1 bounds decoder."""
    base = len(state) - TRAILER_BYTES
    if base < 0:
        raise RuntimeError("invalid native v2 diagnostic trailer")
    version = struct.unpack_from("<Q", state, base + 8)[0]
    reason = struct.unpack_from("<Q", state, base + 152)[0]
    if version != 2 or reason not in (0, 1):
        raise RuntimeError("invalid native v2 diagnostic version/reason")
    # The original decoder still owns every other structural and bounds field.
    # Restore native witness bytes even if decoding refuses.
    struct.pack_into("<Q", state, base + 8, 1)
    struct.pack_into("<Q", state, base + 152, 0)
    try:
        location, related = decode_diagnostic(state, arena, source_bytes, status)
    finally:
        struct.pack_into("<Q", state, base + 8, version)
        struct.pack_into("<Q", state, base + 152, reason)
    if reason:
        keys = {"kind", "path", "function", "block", "operation",
                "function_index", "block_index", "value"}
        if (status != 0xfffffff5 or type(location) is not dict
                or set(location) != keys or location["kind"] != "instruction"
                or location["value"] not in related or not related):
            raise RuntimeError("invalid native v2 undefined-value reason context")
        path = "/functions/{function_index}/blocks/{block_index}/ops/{operation}".format(**location)
        if location["path"] != path:
            raise RuntimeError("invalid native v2 undefined-value path")
    return location, related, reason


class NativeCoreAdmissionSSA2(NativeCoreAdmission):
    def _result_v2(self, wire):
        if type(wire) is not bytes:
            raise TypeError("exact JSON bytes required")
        if len(wire) > MAX_BYTES:
            return 0xfffffffe, None, (), 0
        state_size, arena_size = scratch_sizes(len(wire))
        source = ctypes.create_string_buffer(wire, max(1, len(wire)))
        state = ctypes.create_string_buffer(state_size)
        arena = ctypes.create_string_buffer(arena_size)
        result = self._entry(source, len(wire), state, state_size, arena, arena_size)
        if result not in {0, 0xfffffffd, *ERROR_CODES}:
            raise RuntimeError("invalid native v2 whole Core admission result")
        if result == 0xfffffffd:
            return result, None, (), 0
        location, related, reason = decode_v2(state, arena, len(wire), result)
        return result, location, related, reason

    def _result(self, wire):
        return self._result_v2(wire)[:3]

    def admit(self, wire):
        from .hia_program import HIAProgramRejected
        result, location, related, reason = self._result_v2(wire)
        if result == 0xfffffffd:
            raise RuntimeError("native v2 whole Core scratch/ABI refusal")
        if not result:
            return
        if reason == 1:
            fn, block, missing = (location[k] for k in ("function", "block", "value"))
            rendered = HIAProgramRejected(
                f"{fn}/{block}: undefined/nonlocal value {missing}", ERROR_CODES[result],
                location={"function":fn, "block":block, "operation":location["operation"],
                          "kind":"instruction"}, related_values=related)
            rendered.native_location = dict(location)
            rendered.native_related_values = related
            rendered.native_diagnostic_reason = reason
            raise rendered
        raise HIAProgramRejected(CORE_ERROR_MESSAGES.get(result, "native primitive Core admission rejected"),
                                 ERROR_CODES[result], location=location, related_values=related)



SOURCE = Path(__file__).with_name("_core_ssa_v2") / "core-admission-ssa-v2.hepta"
_ACTIONS = frozenset(("verify", "inspect", "check-assembly", "import-assembly", "render-assembly"))
_HELPERS = frozenset(("HEPTA_HIA_ASSEMBLY_RENDERER_MANIFEST",
                      "HEPTA_HIA_ASSEMBLY_CORE_MANIFEST", "HEPTA_HIA_SHA256_MANIFEST"))


class LocalPureSsaBinding:
    """Private exact image and original three-helper custody for one local CLI call."""
    def __init__(self, manifest_path, expected_sha256):
        from . import hia_native_helpers as h
        if h.native_helpers_scope_active() or h._selectors():
            raise ValueError("local pure SSA selection requires no active helper/manifest route")
        manifest = h._read(h._path(manifest_path), h.MAX_MANIFEST_BYTES)
        if not h._digest(expected_sha256) or sha256(manifest.raw).hexdigest() != expected_sha256:
            raise ValueError("exact local pure SSA manifest identity mismatch")
        record = h._decode(manifest.raw)
        if (type(record) is not dict or set(record) != {"schema", "source_sha256", "image_sha256",
                                                        "image_path", "compiler_sha256"}
                or record["schema"] != SCHEMA or record["source_sha256"] != SOURCE_SHA256
                or record["image_sha256"] != IMAGE_SHA256
                or not h._digest(record["compiler_sha256"])):
            raise ValueError("invalid local pure SSA v2 manifest")
        source = h._read(SOURCE, h.MAX_SOURCE_BYTES)
        image = h._read(h._path(record["image_path"],manifest.path.parent), h.MAX_IMAGE_BYTES)
        if sha256(source.raw).hexdigest()!=SOURCE_SHA256 or sha256(image.raw).hexdigest()!=IMAGE_SHA256:
            raise ValueError("local pure SSA exact source/image identity mismatch")
        self.snapshots=((manifest,h.MAX_MANIFEST_BYTES),(source,h.MAX_SOURCE_BYTES),(image,h.MAX_IMAGE_BYTES))
        self.image=NativeCoreAdmissionSSA2(image.raw,IMAGE_SHA256)
        self.image.admitted_source_sha256=SOURCE_SHA256
        self.image.admitted_manifest_sha256=expected_sha256
        self.helper=None
        self.check_files()

    def check_files(self):
        from . import hia_native_helpers as h
        for before,limit in self.snapshots:
            if h._read(before.path,limit)!=before:
                raise ValueError("local pure SSA selected file changed")

    def check(self):
        from . import hia_native_helpers as h
        from .hia_core_admission_native import _LOCAL_PURE_SSA_V2
        if (_LOCAL_PURE_SSA_V2.get() is not self or type(self.helper) is not h.NativeHelpersBinding
                or h._ACTIVE is not self.helper or set(self.helper.selections)!=_HELPERS
                or h._CORE_ARM64_BINDING is not None or h._ARM64_OBJECT_BINDING is not None
                or h._TYPED_WORKSPACE_BINDING is not None):
            raise ValueError("local pure SSA owner is outside its original explicit scope")
        self.helper.check()
        self.check_files()

    def admit(self, raw):
        self.check()
        try:
            self.image.admit(raw)
        finally:
            self.check()


def run_local_pure_cli(argv, *, cli_manifest, cli_sha256, helper_bundle, helper_sha256,
                       core_manifest, core_sha256):
    """One explicit developer-local readonly command; no default selector or worker API."""
    from . import hia_native_helpers as h, cli
    from .hia_cli_native import installed_cli
    from .hia_core_admission_native import _LOCAL_PURE_SSA_V2
    from .hia_producer_scope_state import MODULE_CORE_JSON_INTAKE
    if (type(argv) is not list or len(argv)!=2 or any(type(x) is not str for x in argv)
            or argv[0] not in _ACTIONS or not argv[1] or argv[1].startswith("-")):
        raise ValueError("local pure SSA CLI only admits one readonly action and input path")
    if (h.native_helpers_scope_active() or h._selectors() or _LOCAL_PURE_SSA_V2.get() is not None
            or MODULE_CORE_JSON_INTAKE.get() is not None):
        raise ValueError("local pure SSA CLI cannot enter another selected scope")
    # Preflight the closed original helper list before any executable mapping.
    bundle=h._read(h._path(helper_bundle),h.MAX_BUNDLE_BYTES)
    if not h._digest(helper_sha256) or sha256(bundle.raw).hexdigest()!=helper_sha256:
        raise ValueError("local pure CLI helper bundle identity mismatch")
    record=h._decode(bundle.raw)
    if (type(record) is not dict or set(record)!={"schema","target","abi","helpers"}
            or record["schema"]!=h.SCHEMA or record["target"]!=h.TARGET or record["abi"]!=h.ABI
            or type(record["helpers"]) is not list or len(record["helpers"])!=len(_HELPERS)
            or any(type(e) is not dict or set(e)!={"selector","manifest_path","manifest_sha256"}
                   or type(e["selector"]) is not str or e["selector"] not in _HELPERS
                   for e in record["helpers"])
            or {e["selector"] for e in record["helpers"]}!=_HELPERS):
        raise ValueError("local pure CLI helper bundle must contain exactly its three existing roles")
    cli_file=h._read(h._path(cli_manifest),8192)
    if not h._digest(cli_sha256) or sha256(cli_file.raw).hexdigest()!=cli_sha256:
        raise ValueError("local pure CLI owner manifest identity mismatch")
    binding=LocalPureSsaBinding(core_manifest,core_sha256)
    # Existing original CLI and helper loaders retain all their checks.
    owner=installed_cli(str(cli_file.path))
    with h.native_helpers_scope(str(bundle.path),helper_sha256) as helper:
        if type(helper) is not h.NativeHelpersBinding or set(helper.selections)!=_HELPERS:
            raise ValueError("local pure CLI helper binding differs")
        binding.helper=helper
        token=_LOCAL_PURE_SSA_V2.set(binding)
        try:
            binding.check()
            return owner.run(list(argv),cli)
        finally:
            try:
                binding.check()
                if h._read(cli_file.path,8192)!=cli_file:
                    raise ValueError("local pure CLI owner manifest changed")
            finally:
                _LOCAL_PURE_SSA_V2.reset(token)
