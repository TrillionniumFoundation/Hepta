"""Explicit one-command readonly composition of two distinct developer v2 images.

The existing standalone SSA wrapper and shared helper registry remain intact.
Only closed, existing helper groups are composed. No default/environment role
for either new image is registered.
"""
from hashlib import sha256
from .hia_producer_scope_state import (
    LOCAL_PURE_PARSER_SSA_V2, MODULE_CORE_JSON_INTAKE, MODULE_CORE_JSON_OWNER,
    COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER,
)
from .hia_core_admission_native import _LOCAL_PURE_SSA_V2
from .hia_core_ssa_diagnostic_v2 import LocalPureSsaBinding
from .hia_assembly_eof_diagnostic_v2 import (
    NativeAssemblyEofDiagnosticV2, SOURCE, SCHEMA, SOURCE_SHA256, IMAGE_SHA256,
)

_ACTIONS = frozenset(("verify", "inspect", "check-assembly", "import-assembly", "render-assembly"))
_BASE = frozenset(("HEPTA_HIA_ASSEMBLY_RENDERER_MANIFEST", "HEPTA_HIA_SHA256_MANIFEST"))
_JSON = frozenset(("HEPTA_HIA_JSON_PREFLIGHT_MANIFEST", "HEPTA_HIA_JSON_DECODE_MANIFEST",
                   "HEPTA_HIA_JSON_CANONICAL_MANIFEST", "HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST"))
_PROFILES = {"assembly-only": _BASE, "assembly-and-json-positions": _BASE | _JSON}


def _foreign_scope_active():
    return any(item.get() is not None for item in (
        MODULE_CORE_JSON_INTAKE, MODULE_CORE_JSON_OWNER, COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER,
        _LOCAL_PURE_SSA_V2,
    ))


def _require_v3_display(profile):
    from .hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1
    from .hia_local_pure_mapped_cli import LocalPureMappedSourceBinding
    from .hia_local_pure_display_cli import LocalPureDisplayBinding
    from .hia_source_line_span_v2_explicit import ExplicitSourceLineSpanV2
    mapped=LOCAL_PURE_MAPPED_SOURCE_V1.get()
    if (type(mapped) is not LocalPureMappedSourceBinding or mapped.profile!=profile
            or type(mapped.display_companion) is not LocalPureDisplayBinding
            or mapped.display_companion.diagnostic_version!=3
            or type(mapped.display_companion.line) is not ExplicitSourceLineSpanV2):
        raise ValueError("explicit parser v3 must own the same selected HIALIN02 display call")
    mapped.display_companion.check_files()
    return mapped


class LocalPureParserSsaBinding:
    """Exact independent Core v2 and assembly v2 image/source/manifest snapshots."""
    def __init__(self, core_manifest, core_sha256, parser_manifest, parser_sha256, profile, *, _diagnostic_version=2):
        from . import hia_native_helpers as h
        if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
                or LOCAL_PURE_PARSER_SSA_V2.get() is not None
                or type(profile) is not str or profile not in _PROFILES):
            raise ValueError("local paired v2 selection requires its closed unselected profile")
        if type(_diagnostic_version) is not int or _diagnostic_version not in (2,3):
            raise ValueError("invalid explicit parser diagnostic version")
        self.diagnostic_version=_diagnostic_version
        self.mapped_owner=_require_v3_display(profile) if _diagnostic_version==3 else None
        self.display_companion=self.mapped_owner.display_companion if self.mapped_owner is not None else None
        self.profile = profile
        # Reuse original standalone SSA snapshot custody without selecting its
        # original three-helper context; this composition owns its own checks.
        self.core = LocalPureSsaBinding(core_manifest, core_sha256)
        if self.diagnostic_version==3:
            from .hia_assembly_preflight_diagnostic_v3 import bind_explicit_parser
            self.parser,self.snapshots=bind_explicit_parser(parser_manifest,parser_sha256)
        else:
            manifest = h._read(h._path(parser_manifest), h.MAX_MANIFEST_BYTES)
            if not h._digest(parser_sha256) or sha256(manifest.raw).hexdigest() != parser_sha256:
                raise ValueError("exact local parser v2 manifest identity mismatch")
            record = h._decode(manifest.raw)
            if (type(record) is not dict or set(record) != {"schema", "source_sha256", "image_sha256",
                                                          "image_path", "compiler_sha256"}
                    or record["schema"] != SCHEMA or record["source_sha256"] != SOURCE_SHA256
                    or record["image_sha256"] != IMAGE_SHA256
                    or not h._digest(record["compiler_sha256"])):
                raise ValueError("invalid local parser v2 manifest")
            source = h._read(SOURCE, h.MAX_SOURCE_BYTES)
            image = h._read(h._path(record["image_path"], manifest.path.parent), h.MAX_IMAGE_BYTES)
            if sha256(source.raw).hexdigest() != SOURCE_SHA256 or sha256(image.raw).hexdigest() != IMAGE_SHA256:
                raise ValueError("local parser v2 exact source/image identity mismatch")
            self.snapshots = ((manifest,h.MAX_MANIFEST_BYTES), (source,h.MAX_SOURCE_BYTES),
                              (image,h.MAX_IMAGE_BYTES))
            self.parser = NativeAssemblyEofDiagnosticV2(image.raw, IMAGE_SHA256)
            self.parser.admitted_source_sha256 = SOURCE_SHA256
            self.parser.admitted_manifest_sha256 = parser_sha256
        self.helper = None
        self.check_files()

    def check_files(self):
        from . import hia_native_helpers as h
        self.core.check_files()
        for before,limit in self.snapshots:
            if h._read(before.path,limit) != before:
                raise ValueError("local parser v2 selected file changed")

    def check(self):
        from . import hia_native_helpers as h
        if (LOCAL_PURE_PARSER_SSA_V2.get() is not self or _foreign_scope_active()
                or type(self.helper) is not h.NativeHelpersBinding or h._ACTIVE is not self.helper
                or set(self.helper.selections) != _PROFILES[self.profile]
                or h._CORE_ARM64_BINDING is not None or h._ARM64_OBJECT_BINDING is not None
                or h._TYPED_WORKSPACE_BINDING is not None):
            raise ValueError("local paired v2 owner is outside its original explicit scope")
        if self.diagnostic_version==3:
            from .hia_assembly_preflight_diagnostic_v3 import NativeAssemblyPreflightDiagnosticV3
            owner=_require_v3_display(self.profile)
            if (owner is not self.mapped_owner or owner.display_companion is not self.display_companion
                    or type(self.parser) is not NativeAssemblyPreflightDiagnosticV3):
                raise ValueError("selected parser v3 display owner changed")
        self.helper.check()
        self.check_files()

    def admit_core(self, raw):
        self.check()
        try:
            self.core.image.admit(raw)
        finally:
            self.check()

    def selected_parser(self):
        self.check()
        return self.parser


def run_local_pure_parser_ssa_cli(argv, *, cli_manifest, cli_sha256,
                                  helper_bundle, helper_sha256, core_manifest, core_sha256,
                                  parser_manifest, parser_sha256, profile="assembly-only",_diagnostic_version=2):
    """One closed readonly local CLI action using exact two-v2 and helper pins."""
    from . import hia_native_helpers as h, cli
    from .hia_cli_native import installed_cli
    if (type(argv) is not list or len(argv)!=2 or any(type(x) is not str for x in argv)
            or argv[0] not in _ACTIONS or not argv[1] or argv[1].startswith("-")
            or type(profile) is not str or profile not in _PROFILES):
        raise ValueError("local paired v2 CLI only admits one readonly action, path and fixed profile")
    if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
            or LOCAL_PURE_PARSER_SSA_V2.get() is not None):
        raise ValueError("local paired v2 CLI cannot enter another selected scope")
    # Preflight the entire fixed helper roster before either distinct v2 image
    # or the existing helper bundle can map executable bytes.
    bundle = h._read(h._path(helper_bundle), h.MAX_BUNDLE_BYTES)
    if not h._digest(helper_sha256) or sha256(bundle.raw).hexdigest()!=helper_sha256:
        raise ValueError("local paired v2 helper bundle identity mismatch")
    record = h._decode(bundle.raw)
    roles = _PROFILES[profile]
    if (type(record) is not dict or set(record)!={"schema","target","abi","helpers"}
            or record["schema"]!=h.SCHEMA or record["target"]!=h.TARGET or record["abi"]!=h.ABI
            or type(record["helpers"]) is not list or len(record["helpers"])!=len(roles)
            or any(type(e) is not dict or set(e)!={"selector","manifest_path","manifest_sha256"}
                   or type(e["selector"]) is not str or e["selector"] not in roles
                   for e in record["helpers"])
            or {e["selector"] for e in record["helpers"]}!=roles):
        raise ValueError("local paired v2 helper bundle differs from its fixed readonly profile")
    cli_file=h._read(h._path(cli_manifest),8192)
    if not h._digest(cli_sha256) or sha256(cli_file.raw).hexdigest()!=cli_sha256:
        raise ValueError("local paired v2 CLI manifest identity mismatch")
    if type(_diagnostic_version) is not int or _diagnostic_version not in (2,3):
        raise ValueError("invalid explicit parser diagnostic version")
    if _diagnostic_version==3:_require_v3_display(profile)
    binding=LocalPureParserSsaBinding(core_manifest,core_sha256,parser_manifest,parser_sha256,profile,
        **({"_diagnostic_version":3} if _diagnostic_version==3 else {}))
    owner=installed_cli(str(cli_file.path))
    with h.native_helpers_scope(str(bundle.path),helper_sha256) as helper:
        if type(helper) is not h.NativeHelpersBinding or set(helper.selections)!=roles:
            raise ValueError("local paired v2 original helper binding differs")
        binding.helper=helper
        token=LOCAL_PURE_PARSER_SSA_V2.set(binding)
        try:
            binding.check()
            return owner.run(list(argv),cli)
        finally:
            try:
                binding.check()
                if h._read(cli_file.path,8192)!=cli_file:
                    raise ValueError("local paired v2 CLI manifest changed")
            finally:
                LOCAL_PURE_PARSER_SSA_V2.reset(token)
