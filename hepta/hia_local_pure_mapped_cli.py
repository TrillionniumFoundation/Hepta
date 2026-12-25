"""Distinct explicit local readonly source-map owners over unchanged paired v2 CLI.

The original paired and standalone SSA wrappers, existing native APIs and
shared helper registry are not modified. Source-map images are explicitly
bound as local objects before the prior helper scope; no ambient selectors.
"""
from copy import deepcopy
from hashlib import sha256
import os
from .hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1, LOCAL_PURE_PARSER_SSA_V2
from .hia_local_pure_parser_ssa_v2 import (
    LocalPureParserSsaBinding, run_local_pure_parser_ssa_cli, _foreign_scope_active,
    _ACTIONS, _PROFILES,
)
from . import hia_source_map_identity_native as identity_native
from . import hia_source_diagnostic_selection_native as diagnostic_native

_IDENTITY_IMAGE = "405d5a07e4f32337c33603c7f1e5e71faafde60b6f0938fee2e56a07cc1adb76"
_IDENTITY_SOURCE = "23e71febf00925d1fc0ecc1452c56194734a4abbded4b3573982a4c86757f203"
_DIAGNOSTIC_IMAGE = "5070378c0eff44d7ae9181bd29594f59cd8f2ad3079bf65216fb958dcd5a532f"
_DIAGNOSTIC_SOURCE = "26ef73df7e39102035367085bfb49e26880037824ced9f334c58e1a9c0c68d40"


class LocalPureMappedSourceBinding:
    """Two independently pinned source-map v1 images for one paired local call."""
    def __init__(self, identity_manifest, identity_sha256, diagnostic_manifest,
                 diagnostic_sha256, profile):
        from . import hia_native_helpers as h
        if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
                or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None
                or LOCAL_PURE_PARSER_SSA_V2.get() is not None
                or type(profile) is not str or profile not in _PROFILES):
            raise ValueError("local mapped source selection requires its closed unselected profile")
        self.profile=profile
        self.display_companion=None
        self.snapshots=[]
        self.identity=self._bind(identity_manifest,identity_sha256,
                                 identity_native.SOURCE,identity_native.SCHEMA,
                                 identity_native.NativeSourceMapIdentity,
                                 _IDENTITY_SOURCE,_IDENTITY_IMAGE)
        self.diagnostic=self._bind(diagnostic_manifest,diagnostic_sha256,
                                   diagnostic_native.SOURCE,diagnostic_native.SCHEMA,
                                   diagnostic_native.NativeDiagnosticSelection,
                                   _DIAGNOSTIC_SOURCE,_DIAGNOSTIC_IMAGE)
        self.check_files()

    def _bind(self, path, expected, source_path, schema, factory, source_sha, image_sha):
        from . import hia_native_helpers as h
        manifest=h._read(h._path(path),h.MAX_MANIFEST_BYTES)
        if not h._digest(expected) or sha256(manifest.raw).hexdigest()!=expected:
            raise ValueError("exact local mapped source manifest identity mismatch")
        record=h._decode(manifest.raw)
        if (type(record) is not dict or set(record)!={"schema","source_sha256","image_sha256",
                                                    "image_path","compiler_sha256"}
                or record["schema"]!=schema or record["source_sha256"]!=source_sha
                or record["image_sha256"]!=image_sha or not h._digest(record["compiler_sha256"])):
            raise ValueError("invalid local mapped source manifest")
        source=h._read(source_path,h.MAX_SOURCE_BYTES)
        image=h._read(h._path(record["image_path"],manifest.path.parent),h.MAX_IMAGE_BYTES)
        if sha256(source.raw).hexdigest()!=source_sha or sha256(image.raw).hexdigest()!=image_sha:
            raise ValueError("local mapped source exact source/image identity mismatch")
        selected=factory(image.raw,image_sha)
        selected.admitted_source_sha256=source_sha
        selected.admitted_manifest_sha256=expected
        self.snapshots.extend(((manifest,h.MAX_MANIFEST_BYTES),(source,h.MAX_SOURCE_BYTES),
                               (image,h.MAX_IMAGE_BYTES)))
        return selected

    def check_files(self):
        from . import hia_native_helpers as h
        for before,limit in self.snapshots:
            if h._read(before.path,limit)!=before:
                raise ValueError("local mapped source selected file changed")

    def check(self):
        pair=LOCAL_PURE_PARSER_SSA_V2.get()
        if (LOCAL_PURE_MAPPED_SOURCE_V1.get() is not self
                or type(pair) is not LocalPureParserSsaBinding or pair.profile!=self.profile
                or identity_native.SELECTOR in os.environ or diagnostic_native.SELECTOR in os.environ):
            raise ValueError("local mapped source owner is outside its original paired selection")
        pair.check()
        self.check_files()
        return pair

    def name(self,name):
        self.check()
        try:
            self.identity.metadata(name,b'')
            return name
        finally:self.check()

    def document(self,raw,name,core_sha256,locations):
        pair=self.check()
        try:
            length,schema,columns,offsets,grants=self.identity.metadata(name,raw)
            # The existing paired helper scope owns the SHA image; no host
            # payload digest or standalone selector injection is permitted.
            from .hia_sha256_native import installed_hasher
            manifest=pair.helper.selections[identity_native.HASH_SELECTOR]
            digest=installed_hasher(manifest).digest(raw).hex()
            return {'schema':schema,'source_name':name,'source_sha256':digest,
                    'source_bytes':length,'core_sha256':core_sha256,'columns':columns,
                    'byte_offsets':offsets,'nodes':deepcopy(locations),
                    'mapping_grants_admission':grants}
        finally:self.check()

    def locate(self,error,locations,source_name):
        self.check()
        try:
            # Reuse the original mechanical bounded row transport; native HIA
            # chooses every row, related record and primary index.
            wire,rows,context=diagnostic_native._encode(error,locations)
            status,primary,related=self.diagnostic.indices(wire,len(rows))
            if status==0:return {}
            if status==1:return {'core_location':deepcopy(context)}
            row=rows[primary-1]
            return {'source_name':self.name(source_name),'line':row['line'],
                    'column':row['column'],'span':deepcopy(row),
                    'related':[deepcopy(rows[i]) for i in related],
                    'core_location':deepcopy(context)}
        finally:self.check()


def run_local_pure_mapped_cli(argv, *, cli_manifest, cli_sha256, helper_bundle, helper_sha256,
                              core_manifest, core_sha256, parser_manifest, parser_sha256,
                              identity_manifest, identity_sha256,
                              diagnostic_manifest, diagnostic_sha256,
                              profile="assembly-only",_display_companion=None):
    """One exact readonly local CLI action with two additional explicit owners."""
    from . import hia_native_helpers as h
    if (type(argv) is not list or len(argv)!=2 or any(type(x) is not str for x in argv)
            or argv[0] not in _ACTIONS or not argv[1] or argv[1].startswith("-")
            or type(profile) is not str or profile not in _PROFILES):
        raise ValueError("local mapped CLI only admits one readonly action, path and fixed profile")
    if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
            or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None or LOCAL_PURE_PARSER_SSA_V2.get() is not None
            or identity_native.SELECTOR in os.environ or diagnostic_native.SELECTOR in os.environ):
        raise ValueError("local mapped CLI cannot enter another selected scope")
    # Validate exact original helper roster before mapping the extra objects.
    # The unchanged paired wrapper will independently repeat its own original
    # full checks and is solely responsible for its helper scope.
    bundle=h._read(h._path(helper_bundle),h.MAX_BUNDLE_BYTES)
    if not h._digest(helper_sha256) or sha256(bundle.raw).hexdigest()!=helper_sha256:
        raise ValueError("local mapped CLI helper bundle identity mismatch")
    record=h._decode(bundle.raw);roles=_PROFILES[profile]
    if (type(record) is not dict or set(record)!={"schema","target","abi","helpers"}
            or record["schema"]!=h.SCHEMA or record["target"]!=h.TARGET or record["abi"]!=h.ABI
            or type(record["helpers"]) is not list or len(record["helpers"])!=len(roles)
            or any(type(e) is not dict or set(e)!={"selector","manifest_path","manifest_sha256"}
                   or type(e["selector"]) is not str or e["selector"] not in roles
                   for e in record["helpers"])
            or {e["selector"] for e in record["helpers"]}!=roles):
        raise ValueError("local mapped CLI helper bundle differs from its fixed readonly profile")
    if _display_companion is not None:
        from .hia_local_pure_display_cli import LocalPureDisplayBinding
        if type(_display_companion) is not LocalPureDisplayBinding or _display_companion.profile!=profile:
            raise ValueError("local mapped display companion requires exact profile")
        _display_companion.check_files()
    binding=LocalPureMappedSourceBinding(identity_manifest,identity_sha256,
                                         diagnostic_manifest,diagnostic_sha256,profile)
    binding.display_companion=_display_companion
    token=LOCAL_PURE_MAPPED_SOURCE_V1.set(binding)
    try:
        return run_local_pure_parser_ssa_cli(list(argv),cli_manifest=cli_manifest,cli_sha256=cli_sha256,
                    helper_bundle=helper_bundle,helper_sha256=helper_sha256,
                    core_manifest=core_manifest,core_sha256=core_sha256,
                    parser_manifest=parser_manifest,parser_sha256=parser_sha256,profile=profile,
                    **({"_diagnostic_version":3} if _display_companion is not None and _display_companion.diagnostic_version==3 else {}))
    finally:
        try:binding.check_files()
        finally:LOCAL_PURE_MAPPED_SOURCE_V1.reset(token)
