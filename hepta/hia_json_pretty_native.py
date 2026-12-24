"""Distinct bounded native canonical JSON pretty transport. Not object serialization."""
from pathlib import Path
from hashlib import sha256
import ctypes
from .hia_json_preflight_native import NativeHiaJsonImage,MAX_BYTES,MAX_NODES,MAX_DEPTH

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

SOURCE = Path(__file__).with_name("_json_pretty") / "json-pretty.hepta"
