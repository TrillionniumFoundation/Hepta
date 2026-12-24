"""Explicit bounded native graph serialization over the existing local pretty CLI.
Host mechanical graph access, UTF8 and binary magnitude transfer remain.
No default or shared registry selector is registered.
"""
from contextvars import ContextVar
from hashlib import sha256
import os
from .hia_json_graph_native import NativeGraphSerializer,SOURCE,SCHEMA,SOURCE_SHA256,IMAGE_SHA256
from .hia_local_pure_pretty_cli import LocalPurePrettyBinding,run_local_pure_pretty_cli
from .hia_producer_scope_state import LOCAL_PURE_PRETTY_JSON_V1,LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2
from .hia_local_pure_parser_ssa_v2 import _foreign_scope_active,_ACTIONS,_PROFILES
from .hia_source_map_identity_native import SELECTOR as MAP_SELECTOR
from .hia_source_diagnostic_selection_native import SELECTOR as DIAGNOSTIC_SELECTOR

_LOCAL_PURE_GRAPH_V1=ContextVar("hia_explicit_local_pure_graph_v1",default=None)
_GRAPH_SELECTOR="HEPTA_HIA_JSON_GRAPH_MANIFEST"


class LocalPureGraphBinding:
    def __init__(self,path,expected,profile):
        from . import hia_native_helpers as h
        if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
                or _LOCAL_PURE_GRAPH_V1.get() is not None or LOCAL_PURE_PRETTY_JSON_V1.get() is not None
                or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None or LOCAL_PURE_PARSER_SSA_V2.get() is not None
                or type(profile) is not str or profile not in _PROFILES):
            raise ValueError("native graph selection requires its closed unselected profile")
        self.profile=profile
        manifest=h._read(h._path(path),h.MAX_MANIFEST_BYTES)
        if not h._digest(expected) or sha256(manifest.raw).hexdigest()!=expected:
            raise ValueError("exact local native graph manifest identity mismatch")
        record=h._decode(manifest.raw)
        if (type(record) is not dict or set(record)!={"schema","source_sha256","image_sha256","image_path","compiler_sha256"}
                or record["schema"]!=SCHEMA or record["source_sha256"]!=SOURCE_SHA256
                or record["image_sha256"]!=IMAGE_SHA256 or not h._digest(record["compiler_sha256"])):
            raise ValueError("invalid local native graph manifest")
        source=h._read(SOURCE,h.MAX_SOURCE_BYTES)
        image=h._read(h._path(record["image_path"],manifest.path.parent),h.MAX_IMAGE_BYTES)
        if sha256(source.raw).hexdigest()!=SOURCE_SHA256 or sha256(image.raw).hexdigest()!=IMAGE_SHA256:
            raise ValueError("local native graph exact source/image identity mismatch")
        self.native=NativeGraphSerializer(image.raw,IMAGE_SHA256)
        self.native.admitted_source_sha256=SOURCE_SHA256
        self.native.admitted_manifest_sha256=expected
        self.snapshots=((manifest,h.MAX_MANIFEST_BYTES),(source,h.MAX_SOURCE_BYTES),(image,h.MAX_IMAGE_BYTES))
        self.pretty=None
        self.display_companion=None
        self.check_files()

    def check_files(self):
        from . import hia_native_helpers as h
        for before,limit in self.snapshots:
            if h._read(before.path,limit)!=before:
                raise ValueError("local native graph selected file changed")

    def check(self,pretty):
        if (_LOCAL_PURE_GRAPH_V1.get() is not self or type(pretty) is not LocalPurePrettyBinding
                or LOCAL_PURE_PRETTY_JSON_V1.get() is not pretty or pretty.profile!=self.profile
                or (self.pretty is not None and self.pretty is not pretty)):
            raise ValueError("local native graph outside its exact selected pretty scope")
        pretty.check()
        if self.display_companion is not None:
            from .hia_local_pure_mapped_cli import LocalPureMappedSourceBinding
            mapped=LOCAL_PURE_MAPPED_SOURCE_V1.get()
            if (type(mapped) is not LocalPureMappedSourceBinding
                    or mapped.display_companion is not self.display_companion):
                raise ValueError("local graph and display require the exact same mapped invocation")
            self.display_companion.check(mapped)
        self.check_files()

    def wire(self,pretty,document):
        self.check(pretty)
        self.pretty=pretty
        try:return self.native.serialize(document)
        finally:self.check(pretty)


def selected_graph_wire(pretty,document):
    """None only for genuinely unselected prior pretty invocation; never fallback."""
    graph=_LOCAL_PURE_GRAPH_V1.get()
    if graph is None:return None
    if type(graph) is not LocalPureGraphBinding:raise ValueError("invalid local graph binding")
    return graph.wire(pretty,document)


def _validate_graph_invocation(argv,profile,helper_bundle,helper_sha256):
    """Original exact local graph action, ambient-scope and bundle checks."""
    from . import hia_native_helpers as h
    if (type(argv) is not list or len(argv)!=2 or any(type(x) is not str for x in argv)
            or argv[0] not in _ACTIONS or not argv[1] or argv[1].startswith("-")
            or type(profile) is not str or profile not in _PROFILES):
        raise ValueError("local graph CLI only admits one readonly action, path and fixed profile")
    if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
            or _LOCAL_PURE_GRAPH_V1.get() is not None or LOCAL_PURE_PRETTY_JSON_V1.get() is not None
            or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None or LOCAL_PURE_PARSER_SSA_V2.get() is not None
            or any(k in os.environ for k in (MAP_SELECTOR,DIAGNOSTIC_SELECTOR,_GRAPH_SELECTOR))):
        raise ValueError("local graph CLI cannot enter another selected scope")
    # Existing pretty/mapped/paired owners repeat original exact helper checks.
    bundle=h._read(h._path(helper_bundle),h.MAX_BUNDLE_BYTES)
    if not h._digest(helper_sha256) or sha256(bundle.raw).hexdigest()!=helper_sha256:
        raise ValueError("local graph CLI helper bundle identity mismatch")
    record=h._decode(bundle.raw);roles=_PROFILES[profile]
    if (type(record) is not dict or set(record)!={"schema","target","abi","helpers"}
            or record["schema"]!=h.SCHEMA or record["target"]!=h.TARGET or record["abi"]!=h.ABI
            or type(record["helpers"]) is not list or len(record["helpers"])!=len(roles)
            or any(type(e) is not dict or set(e)!={"selector","manifest_path","manifest_sha256"}
                   or type(e["selector"]) is not str or e["selector"] not in roles for e in record["helpers"])
            or {e["selector"] for e in record["helpers"]}!=roles):
        raise ValueError("local graph CLI helper bundle differs from its fixed readonly profile")

def run_local_pure_graph_cli(argv, *, cli_manifest,cli_sha256,helper_bundle,helper_sha256,
                              core_manifest,core_sha256,parser_manifest,parser_sha256,
                              identity_manifest,identity_sha256,diagnostic_manifest,diagnostic_sha256,
                              pretty_manifest,pretty_sha256,canonical_manifest,canonical_sha256,
                              graph_manifest,graph_sha256,profile="assembly-only",_display_companion=None):
    _validate_graph_invocation(argv,profile,helper_bundle,helper_sha256)
    if _display_companion is not None:
        from .hia_local_pure_display_cli import LocalPureDisplayBinding
        if type(_display_companion) is not LocalPureDisplayBinding or _display_companion.profile!=profile:
            raise ValueError("local graph display companion requires exact profile")
        _display_companion.check_files()
    binding=LocalPureGraphBinding(graph_manifest,graph_sha256,profile)
    binding.display_companion=_display_companion
    token=_LOCAL_PURE_GRAPH_V1.set(binding)
    try:
        return run_local_pure_pretty_cli(list(argv),cli_manifest=cli_manifest,cli_sha256=cli_sha256,
                    helper_bundle=helper_bundle,helper_sha256=helper_sha256,core_manifest=core_manifest,core_sha256=core_sha256,
                    parser_manifest=parser_manifest,parser_sha256=parser_sha256,identity_manifest=identity_manifest,
                    identity_sha256=identity_sha256,diagnostic_manifest=diagnostic_manifest,diagnostic_sha256=diagnostic_sha256,
                    pretty_manifest=pretty_manifest,pretty_sha256=pretty_sha256,canonical_manifest=canonical_manifest,
                    canonical_sha256=canonical_sha256,profile=profile,
                    **({"_display_companion":_display_companion} if _display_companion is not None else {}))
    finally:
        try:binding.check_files()
        finally:_LOCAL_PURE_GRAPH_V1.reset(token)
