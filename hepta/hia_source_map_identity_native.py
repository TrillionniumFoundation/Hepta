"""Explicit bounded source-map identity and fixed metadata, owned by HIA."""
from copy import deepcopy
import os
import struct
from .hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image, _source_resource_path
from .hia_sha256_native import installed_hasher, MAX_BYTES

SELECTOR = 'HEPTA_HIA_SOURCE_MAP_IDENTITY_MANIFEST'
HASH_SELECTOR = 'HEPTA_HIA_SHA256_MANIFEST'
SCHEMA = 'hepta.hia.source-map-identity-native.v1'
SOURCE = _source_resource_path('examples/hia_bootstrap/source_map_identity.hepta')
NAME_ERROR = 'source_name must be a nonempty bounded display name without controls'


class NativeSourceMapIdentity(NativeHiaJsonImage):
    def metadata(self, name, raw):
        from .hia_json_preflight_native import ctypes
        if type(name) is not str:
            raise ValueError(NAME_ERROR)
        if type(raw) is not bytes or len(raw)>MAX_BYTES:
            raise ValueError('outside native HIA source-map byte profile')
        # Mechanical code-point relay. UTF-32LE surrogatepass preserves the
        # original Python str domain, including lone surrogates, rather than
        # imposing a stricter UTF-8 scalar policy on display names.
        # A mechanical bounded prefix preserves every accepted name and one
        # extra code point lets the native owner perform length refusal.
        points=name[:4097].encode('utf-32-le','surrogatepass')
        wire=struct.pack('<Q',len(points))+points+raw
        inp=ctypes.create_string_buffer(wire)
        out=ctypes.create_string_buffer(256)
        work=ctypes.create_string_buffer(1)
        code=self._checked_default_entry(inp,len(wire),out,256,work,1)
        if code==0xffffffff:
            raise ValueError(NAME_ERROR)
        if not 48<=code<=256:
            raise RuntimeError('native HIA source-map identity refused its buffers')
        length,count,grants,a,b,c=struct.unpack_from('<6Q',out.raw)
        if count>4096 or grants!=0 or a+b+c+48!=code:
            raise RuntimeError('native HIA source-map identity result malformed')
        p=48
        schema=out.raw[p:p+a].decode('ascii');p+=a
        columns=out.raw[p:p+b].decode('ascii');p+=b
        offsets=out.raw[p:p+c].decode('ascii')
        return length,schema,columns,offsets,bool(grants)


def installed_identity(path):
    return _installed_json_image(path,SOURCE,SCHEMA,NativeSourceMapIdentity)


def validate_name(name, manifest):
    installed_identity(manifest).metadata(name,b'')
    return name


def source_map_selected(raw,name,core_sha256,locations,manifest):
    length,schema,columns,offsets,grants=installed_identity(manifest).metadata(name,raw)
    # An explicitly selected document requires an independently pinned HIA
    # SHA256 payload image. No fallback to foreign payload hashing is allowed.
    hash_manifest=os.environ.get(HASH_SELECTOR)
    if not hash_manifest:
        raise ValueError('native HIA source-map identity requires selected SHA256 manifest')
    digest=installed_hasher(hash_manifest).digest(raw).hex()
    return {'schema':schema,'source_name':name,'source_sha256':digest,'source_bytes':length,
            'core_sha256':core_sha256,'columns':columns,'byte_offsets':offsets,
            'nodes':deepcopy(locations),'mapping_grants_admission':grants}
