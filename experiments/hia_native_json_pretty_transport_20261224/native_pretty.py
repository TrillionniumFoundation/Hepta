"""Distinct bounded native canonical JSON pretty transport. Not object serialization."""
from pathlib import Path
from hashlib import sha256
import ctypes
from hepta.hia_json_preflight_native import NativeHiaJsonImage,_installed_json_image,MAX_BYTES,MAX_NODES,MAX_DEPTH
from hepta.hia_json_canonical_native import installed_canonicalizer

SCHEMA='hepta.hia.json-pretty-transport-development.v1'
SOURCE_SHA256='b38bf88b37095acdfcd542f7465355296cdd5892f71f028131277fd9a73df0ff'
IMAGE_SHA256='4caf9534f891d48bed2f8d417e94b7d91e9ee008641ae9cfd1de755922f1dbd5'
MAX_OUTPUT_BYTES=8<<20
WORKSPACE_BYTES=129

class NativePrettyTransport(NativeHiaJsonImage):
    def _format_admitted(self,wire,capacity=None):
        if type(wire) is not bytes or not 0<len(wire)<=MAX_BYTES:
            raise ValueError('outside native pretty canonical byte profile')
        # Each input byte can cause at most one newline and 258 spaces plus
        # itself; this mechanical bound is not a host format/parse pass.
        if capacity is None:capacity=min(MAX_OUTPUT_BYTES,len(wire)*260)
        if type(capacity) is not int or not 0<=capacity<=MAX_OUTPUT_BYTES:
            raise ValueError('outside native pretty output profile')
        source=ctypes.create_string_buffer(wire)
        output=ctypes.create_string_buffer(max(1,capacity))
        work=ctypes.create_string_buffer(WORKSPACE_BYTES)
        result=self._entry(source,len(wire),output,capacity,work,WORKSPACE_BYTES)
        if result==0xfffffffe:
            raise OverflowError('native pretty output/structural budget refused')
        if result==0xffffffff:
            raise ValueError('native pretty canonical transport malformed')
        if result==0xfffffffd:
            raise RuntimeError('native pretty scratch/profile refusal')
        if not 0<result<=capacity:
            raise RuntimeError('invalid native pretty output extent')
        return output.raw[:result]

class ExplicitPrettyJson:
    """Two immutable native byte owners, independent strict canonical admission."""
    def __init__(self,manifest,source,expected_manifest_sha,canonical_manifest,canonical_manifest_sha):
        from hepta import hia_native_helpers as h
        from hepta.hia_json_canonical_native import SOURCE as CANON_SOURCE,SCHEMA as CANON_SCHEMA
        if h.native_helpers_scope_active() or h._selectors():
            raise ValueError('standalone native pretty requires no other selected helper scope')
        self.snapshots=[]
        for p,exp,src,sc in ((manifest,expected_manifest_sha,Path(source),SCHEMA),
                             (canonical_manifest,canonical_manifest_sha,CANON_SOURCE,CANON_SCHEMA)):
            snap=h._read(h._path(str(p)),h.MAX_MANIFEST_BYTES)
            if not h._digest(exp) or sha256(snap.raw).hexdigest()!=exp:raise ValueError('exact pretty owner manifest pin mismatch')
            doc=h._decode(snap.raw)
            if type(doc) is not dict or set(doc)!={'schema','source_sha256','image_path','image_sha256','compiler_sha256'} or doc['schema']!=sc:raise ValueError('exact pretty owner manifest contract mismatch')
            srcsnap=h._read(src,h.MAX_SOURCE_BYTES)
            imgsnap=h._read(h._path(doc['image_path'],snap.path.parent),h.MAX_IMAGE_BYTES)
            if sha256(srcsnap.raw).hexdigest()!=doc['source_sha256'] or sha256(imgsnap.raw).hexdigest()!=doc['image_sha256']:raise ValueError('exact pretty owner source/image mismatch')
            self.snapshots.extend(((snap,h.MAX_MANIFEST_BYTES),(srcsnap,h.MAX_SOURCE_BYTES),(imgsnap,h.MAX_IMAGE_BYTES)))
        self.native=_installed_json_image(str(manifest),Path(source),SCHEMA,NativePrettyTransport)
        if self.native.image_sha256!=IMAGE_SHA256 or self.native.admitted_source_sha256!=SOURCE_SHA256:
            raise ValueError('exact pretty native development image mismatch')
        self.canonical=installed_canonicalizer(str(canonical_manifest))
        self.check()
    def check(self):
        from hepta import hia_native_helpers as h
        for before,limit in self.snapshots:
            if h._read(before.path,limit)!=before:raise ValueError('native pretty selected file changed')
    def canonical_pretty(self,wire,*,capacity=None,max_nodes=MAX_NODES,max_depth=MAX_DEPTH):
        self.check()
        try:
            canonical=self.canonical.canonicalize(wire,max_nodes=max_nodes,max_depth=max_depth)
            return self.native._format_admitted(canonical,capacity)
        finally:self.check()
    def pretty_canonical(self,wire,*,capacity=None,max_nodes=MAX_NODES,max_depth=MAX_DEPTH):
        self.check()
        try:
            observed=self.canonical.canonicalize(wire,max_nodes=max_nodes,max_depth=max_depth)
            if observed!=wire:raise ValueError('exact canonical compact JSON bytes required')
            return self.native._format_admitted(wire,capacity)
        finally:self.check()
