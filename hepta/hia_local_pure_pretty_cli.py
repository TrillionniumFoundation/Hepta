"""Explicit local readonly native pretty byte owner over prior mapped CLI.

Host ordinary graph encoding and enriched error materialization remain
explicit dependencies. Only canonical key/escape normalization and pretty
layout are native here. No ordinary/worker/default selector is registered.
"""
from hashlib import sha256
import json
import os
from .hia_producer_scope_state import (
    LOCAL_PURE_PRETTY_JSON_V1, LOCAL_PURE_MAPPED_SOURCE_V1, LOCAL_PURE_PARSER_SSA_V2,
)
from .hia_local_pure_mapped_cli import LocalPureMappedSourceBinding,run_local_pure_mapped_cli
from .hia_local_pure_parser_ssa_v2 import _foreign_scope_active,_ACTIONS,_PROFILES
from .hia_source_map_identity_native import SELECTOR as MAP_SELECTOR
from .hia_source_diagnostic_selection_native import SELECTOR as DIAGNOSTIC_SELECTOR
from .hia_json_pretty_native import (
    NativePrettyTransport,SOURCE,SCHEMA,SOURCE_SHA256,IMAGE_SHA256,MAX_BYTES,MAX_NODES,MAX_DEPTH,
)
from .hia_json_canonical_native import (
    NativeJsonCanonicalizer,SOURCE as CANONICAL_SOURCE,SCHEMA as CANONICAL_SCHEMA,
)

_CANONICAL_SOURCE_SHA="a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092"
_CANONICAL_IMAGE_SHA="0a2c866118d04b41448ecc4558f1f8636c19c0557d9bc9449bc3ece9ef721a7e"


def _compact_graph_wire(document):
    """Retained bounded host object-to-byte transport, not pretty/sort authority."""
    stack=[(document,0)]
    nodes=0
    while stack:
        value,depth=stack.pop()
        nodes+=1
        if nodes>MAX_NODES or depth>MAX_DEPTH:
            raise OverflowError("local pretty host graph exceeds explicit node/depth profile")
        kind=type(value)
        if kind is dict:
            if len(value)>MAX_NODES-nodes-len(stack):
                raise OverflowError("local pretty host graph exceeds explicit node profile")
            for key,item in value.items():
                if type(key) is not str or len(key)>MAX_BYTES:
                    raise ValueError("local pretty host graph requires bounded ordinary string keys")
                stack.append((item,depth+1))
        elif kind is list or kind is tuple:
            if len(value)>MAX_NODES-nodes-len(stack):
                raise OverflowError("local pretty host graph exceeds explicit node profile")
            stack.extend((item,depth+1) for item in value)
        elif kind is str:
            if len(value)>MAX_BYTES:
                raise OverflowError("local pretty host string exceeds explicit byte profile")
        elif kind not in (int,bool,type(None)):
            raise ValueError("local pretty host graph outside integer JSON profile")
    # Plain stdlib graph serialization only. No sorting or indentation here;
    # original native canonicalizer independently validates and sorts bytes.
    encoder=json.JSONEncoder(ensure_ascii=False,sort_keys=False,separators=(",",":"),allow_nan=False)
    raw=bytearray()
    for piece in encoder.iterencode(document):
        wire=piece.encode("utf-8","strict")
        if len(wire)>MAX_BYTES-len(raw):
            raise OverflowError("local pretty compact graph byte budget exceeded")
        raw.extend(wire)
    return bytes(raw)


class LocalPurePrettyBinding:
    """Two independently pinned native byte owners for one mapped local call."""
    def __init__(self,pretty_manifest,pretty_sha256,canonical_manifest,canonical_sha256,profile):
        from . import hia_native_helpers as h
        if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
                or LOCAL_PURE_PRETTY_JSON_V1.get() is not None
                or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None
                or LOCAL_PURE_PARSER_SSA_V2.get() is not None
                or type(profile) is not str or profile not in _PROFILES):
            raise ValueError("local pretty selection requires its closed unselected profile")
        self.profile=profile
        self.snapshots=[]
        self.pretty=self._bind(pretty_manifest,pretty_sha256,SOURCE,SCHEMA,
                               NativePrettyTransport,SOURCE_SHA256,IMAGE_SHA256)
        self.canonical=self._bind(canonical_manifest,canonical_sha256,CANONICAL_SOURCE,CANONICAL_SCHEMA,
                                  NativeJsonCanonicalizer,_CANONICAL_SOURCE_SHA,_CANONICAL_IMAGE_SHA)
        self.check_files()

    def _bind(self,path,expected,source_path,schema,factory,source_sha,image_sha):
        from . import hia_native_helpers as h
        manifest=h._read(h._path(path),h.MAX_MANIFEST_BYTES)
        if not h._digest(expected) or sha256(manifest.raw).hexdigest()!=expected:
            raise ValueError("exact local pretty manifest identity mismatch")
        record=h._decode(manifest.raw)
        if (type(record) is not dict or set(record)!={"schema","source_sha256","image_sha256",
                                                   "image_path","compiler_sha256"}
                or record["schema"]!=schema or record["source_sha256"]!=source_sha
                or record["image_sha256"]!=image_sha or not h._digest(record["compiler_sha256"])):
            raise ValueError("invalid local pretty manifest")
        source=h._read(source_path,h.MAX_SOURCE_BYTES)
        image=h._read(h._path(record["image_path"],manifest.path.parent),h.MAX_IMAGE_BYTES)
        if sha256(source.raw).hexdigest()!=source_sha or sha256(image.raw).hexdigest()!=image_sha:
            raise ValueError("local pretty exact source/image identity mismatch")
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
                raise ValueError("local pretty selected file changed")

    def check(self):
        mapped=LOCAL_PURE_MAPPED_SOURCE_V1.get()
        if (LOCAL_PURE_PRETTY_JSON_V1.get() is not self
                or type(mapped) is not LocalPureMappedSourceBinding or mapped.profile!=self.profile):
            raise ValueError("local pretty owner is outside its original mapped selection")
        mapped.check()
        self.check_files()

    def pretty_document(self,document):
        self.check()
        try:
            from .hia_local_pure_graph_cli import selected_graph_wire
            raw=selected_graph_wire(self,document)
            if raw is None:raw=_compact_graph_wire(document)
            canonical=self.canonical.canonicalize(raw,max_nodes=MAX_NODES,max_depth=MAX_DEPTH)
            return self.pretty._format_admitted(canonical).decode("utf-8","strict")
        finally:self.check()


def run_local_pure_pretty_cli(argv, *, cli_manifest,cli_sha256,helper_bundle,helper_sha256,
                              core_manifest,core_sha256,parser_manifest,parser_sha256,
                              identity_manifest,identity_sha256,diagnostic_manifest,diagnostic_sha256,
                              pretty_manifest,pretty_sha256,canonical_manifest,canonical_sha256,
                              profile="assembly-only",_display_companion=None):
    """One fixed local readonly mapped CLI action with explicit pretty owner."""
    from . import hia_native_helpers as h
    if (type(argv) is not list or len(argv)!=2 or any(type(x) is not str for x in argv)
            or argv[0] not in _ACTIONS or not argv[1] or argv[1].startswith("-")
            or type(profile) is not str or profile not in _PROFILES):
        raise ValueError("local pretty CLI only admits one readonly action, path and fixed profile")
    if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
            or LOCAL_PURE_PRETTY_JSON_V1.get() is not None or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None
            or LOCAL_PURE_PARSER_SSA_V2.get() is not None or MAP_SELECTOR in os.environ
            or DIAGNOSTIC_SELECTOR in os.environ):
        raise ValueError("local pretty CLI cannot enter another selected scope")
    # Validate exact existing helper roster first. The unchanged mapped and
    # paired wrappers independently repeat all original checks and own scope.
    bundle=h._read(h._path(helper_bundle),h.MAX_BUNDLE_BYTES)
    if not h._digest(helper_sha256) or sha256(bundle.raw).hexdigest()!=helper_sha256:
        raise ValueError("local pretty CLI helper bundle identity mismatch")
    record=h._decode(bundle.raw);roles=_PROFILES[profile]
    if (type(record) is not dict or set(record)!={"schema","target","abi","helpers"}
            or record["schema"]!=h.SCHEMA or record["target"]!=h.TARGET or record["abi"]!=h.ABI
            or type(record["helpers"]) is not list or len(record["helpers"])!=len(roles)
            or any(type(e) is not dict or set(e)!={"selector","manifest_path","manifest_sha256"}
                   or type(e["selector"]) is not str or e["selector"] not in roles
                   for e in record["helpers"])
            or {e["selector"] for e in record["helpers"]}!=roles):
        raise ValueError("local pretty CLI helper bundle differs from its fixed readonly profile")
    if _display_companion is not None:
        from .hia_local_pure_display_cli import LocalPureDisplayBinding
        if type(_display_companion) is not LocalPureDisplayBinding or _display_companion.profile!=profile:
            raise ValueError("local pretty display companion requires exact profile")
        _display_companion.check_files()
    binding=LocalPurePrettyBinding(pretty_manifest,pretty_sha256,canonical_manifest,canonical_sha256,profile)
    token=LOCAL_PURE_PRETTY_JSON_V1.set(binding)
    try:
        return run_local_pure_mapped_cli(list(argv),cli_manifest=cli_manifest,cli_sha256=cli_sha256,
                    helper_bundle=helper_bundle,helper_sha256=helper_sha256,
                    core_manifest=core_manifest,core_sha256=core_sha256,
                    parser_manifest=parser_manifest,parser_sha256=parser_sha256,
                    identity_manifest=identity_manifest,identity_sha256=identity_sha256,
                    diagnostic_manifest=diagnostic_manifest,diagnostic_sha256=diagnostic_sha256,
                    profile=profile,**({"_display_companion":_display_companion} if _display_companion is not None else {}))
    finally:
        try:binding.check_files()
        finally:LOCAL_PURE_PRETTY_JSON_V1.reset(token)
