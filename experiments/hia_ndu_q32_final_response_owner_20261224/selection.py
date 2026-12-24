"""Explicit immutable external artifact selection for this research response ABI.

A raw input cannot select code or provide its provider identity through this
adapter. Exact expected manifest identity and actual source, Core, object and
linked bytes are supplied by the trusted build/selection owner, not a request.
"""
from dataclasses import dataclass
import hashlib,json,ctypes
from contextlib import contextmanager
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,TARGET,PROFILE as DIRECT_PROFILE
from hepta.hia_agent_buffers import PROFILE as FOREIGN_PROFILE
from hepta.hia_agent_runner import _sealed_native_functions

NAMES=("final_response_owner_128k","final_response_owner_1m")
MANIFEST=tuple((n,1<<20) for n in NAMES)
TYPES=["readbuf","mutbuf","readbuf","u64","u64"]
DOMAIN=b"hepta.hia.experimental.ndu-one-owner-provider-binding.v1\0"
SCHEMA="hepta.hia.experimental.ndu-final-owner-selection.v1"
def sha(x):return hashlib.sha256(x).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def signatures():return {n:{"params":TYPES,"returns":["u32"],"abi":FOREIGN_PROFILE,"max_buffer_bytes":1<<20} for n in NAMES}
def manifest(source,program,image,linked):
    return canonical({"schema":SCHEMA,"authority":"DENY_ALL","target":TARGET,"profile":DIRECT_PROFILE,
        "source_sha256":sha(source),"core_sha256":program.sha256,"object_sha256":sha(image.object_bytes),
        "linked_sha256":sha(linked),"foreign_exports":[[n,cap] for n,cap in MANIFEST]})
def invoke_raw(fn,wire,initial,binding,decode,budget):
    # Existing public foreign byte ABI with explicit independent argument canaries.
    guard=b"\xaf"*32
    a=ctypes.create_string_buffer(guard+wire+guard,len(wire)+64)
    b=ctypes.create_string_buffer(guard+initial+guard,len(initial)+64)
    c=ctypes.create_string_buffer(guard+binding+guard,len(binding)+64)
    z=int(fn(ctypes.addressof(a)+32,len(wire),ctypes.addressof(b)+32,len(initial),ctypes.addressof(c)+32,len(binding),decode,budget))
    if a.raw!=guard+wire+guard or c.raw!=guard+binding+guard or b.raw[:32]!=guard or b.raw[-32:]!=guard:
        raise RuntimeError("native selected identity/input/output guard changed")
    return z>>32,z&0xffffffff,b.raw[32:-32]
@dataclass(frozen=True)
class SelectedArtifact:
    manifest_sha256:str
    source:bytes
    core_sha256:str
    object:bytes
    linked:bytes
    binding:bytes
    def __init__(self,raw,expected,source,object_bytes,linked):
        if any(type(x) is not bytes for x in (raw,source,object_bytes,linked)) or type(expected) is not str or sha(raw)!=expected:
            raise ValueError("exact immutable manifest and byte selection required")
        doc=json.loads(raw)
        if canonical(doc)!=raw or type(doc) is not dict:
            raise ValueError("manifest must be exact canonical unique JSON")
        p=assemble_program(source)
        img=emit_program_machine(p,foreign_buffer_exports=MANIFEST)
        if img.object_bytes!=object_bytes or manifest(source,p,img,linked)!=raw:
            raise ValueError("manifest/source/core/object/linked-byte or exact foreign-profile mismatch")
        if img.foreign_buffer_exports!=MANIFEST:
            raise ValueError("foreign profile mismatch")
        binding=bytes.fromhex(p.sha256)+bytes.fromhex(sha(object_bytes))+bytes.fromhex(sha(linked))
        for k,v in (("manifest_sha256",expected),("source",source),("core_sha256",p.sha256),("object",object_bytes),("linked",linked),("binding",binding)):
            object.__setattr__(self,k,v)
    @contextmanager
    def native(self):
        # Immutable selected exact linked bytes; no raw payload provider selection.
        with _sealed_native_functions(self.linked,signatures()) as functions:
            def invoke(name,wire,initial,decode,budget):
                if name not in NAMES or type(wire) is not bytes or type(initial) is not bytes:
                    raise ValueError("explicit selected native response signature only")
                return invoke_raw(functions[name],wire,initial,self.binding,decode,budget)
            yield invoke
