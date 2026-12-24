"""Explicit development HIA whole scalar module lowering and object container.

This selector is deliberately not a default, installed, MCP, environment or
matching-cold authority. Only the two exact prior source-derived development
images are recognized. The ordinary Core admission and independent object
binder remain hosted. A selected route never falls back to hosted codegen.
"""
from __future__ import annotations
import ctypes
from copy import deepcopy
from hashlib import sha256
import os
import struct
from pathlib import Path
from .hia_native_helpers import _path, _read, _decode, _digest, native_helpers_scope_active
from .hia_program_selfhost import _sealed_executable
from .native_mapping_identity import verify_loaded_symbols
from .hia_arm64_scalar import _package_source_snapshot
from .hia_arm64_scalar_module import _need, _admit, require_hosted_module_selection
from .hia_producer_scope_state import COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER, MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE

SCHEMA="hepta.hia.arm64-scalar-module-native-development.v1"
SOURCE_HEAD="b280f4bb11a5094195d31e117e18ffcf0873a651"
TYPES={"u8":8,"u32":32,"u64":64,"usize":65}
OPS={"const":1,"int.add.wrap":2,"int.sub.wrap":3,"int.mul.wrap":4,"int.cast":5}
TARGETS={"aarch64-linux-android":1,"arm64-apple-macos13":2}
PINS={
 "lowering":{"source_sha256":"e2f2c8fd7b39d713c23bd83b2a101e0ce925aad0574873c7e9ae38fa5100b1f7","core_sha256":"f8d87cc2beb84891b46961e97b8f0c3ff3937baf9219a0255915be9d23ef4cb4","object_sha256":"42ffb9f8fb9116cc0a52d9a8453d74ecf2361e713c7fbc815f2c5e288b0642f7","image_sha256":"1501567282f420c72e0dbf2b851bc38565658769e87f41518da5b8cd49f4812d"},
 "container":{"source_sha256":"a1430f25a2f88d686b74da21cf67349413ed551b387d8e86e273713352e61ec7","core_sha256":"7bdcf6f5162e6638e3d17717abc44221e3e4834e2a7aade54b20294b9d546992","object_sha256":"47129d3bededc3408f7da21244f061e5d490c88e317681872b9448cecc22a1f8","image_sha256":"8d3f4248187dbeb3c7be5f5fe201218c2f20cb8bd0d86cb324b39281da82ff31"}
}
def _sha(data):return sha256(data).hexdigest()
def _owner():
 require_hosted_module_selection()
 _need(not native_helpers_scope_active() and not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ) and all(x.get() is None for x in (COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER, MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE)), "native development route requires isolated explicit owner")
def _ordinary(path, limit):
 _need(path.parent.resolve()==path.parent,"native development file parent must be ordinary")
 return _read(path,limit)
def _slot(name):
 b=name.encode("ascii");_need(1<=len(b)<=128,"invalid exact Core name");return len(b),b.ljust(128,b"\0")
def _lowering_packet(checked,functions):
 # Only raw fields already verified by original Core admission; no slot or
 # register selection, target instruction, resolved use or frame/offset here.
 packet=bytearray(struct.pack("<8Q",int.from_bytes(b"HIAMODL1","little"),len(functions),0,0,0,0,0,0))
 def row(k,typ,value,d,a="",z=""):
  dn,ds=_slot(d);an,ass=(0,bytes(128)) if not a else _slot(a);zn,zs=(0,bytes(128)) if not z else _slot(z)
  return struct.pack("<6Q",k,TYPES[typ],value,dn,an,zn)+ds+ass+zs
 for f in functions:
  b=f["blocks"][0];nl,ns=_slot(f["name"]);rn,rs=_slot(b["term"]["values"][0])
  packet+=struct.pack("<8Q",len(b["params"]),len(b["ops"]),TYPES[f["returns"][0]],nl,rn,0,0,0)+ns+rs
  for p in b["params"]:packet+=row(0,p["type"],0,p["name"])
  for o in b["ops"]:
   k=OPS[o["op"]];out=o["out"][0];packet+=row(k,out["type"],o["attrs"]["value"] if k==1 else 0,out["name"],*o["args"])
 _need(len(packet)<=244544,"module lowering input exceeds exact profile")
 return bytes(packet)

class NativeArm64ScalarModuleSelection:
 """Explicit context-scoped development identity. No ambient or default owner."""
 def __init__(self,manifest_path,expected_sha256):
  _owner();_need(_digest(expected_sha256),"exact native module manifest digest required")
  manifest=_ordinary(_path(manifest_path),16384)
  _need(_sha(manifest.raw)==expected_sha256,"native module manifest SHA mismatch")
  value=_decode(manifest.raw)
  _need(type(value) is dict and set(value)=={"schema","source_head","package_snapshot_sha256","lowering","container"} and value["schema"]==SCHEMA and value["source_head"]==SOURCE_HEAD and value["package_snapshot_sha256"]==_package_source_snapshot(),"native module manifest identity differs")
  self._snapshots=[(manifest,16384)];self._identity={"manifest_sha256":expected_sha256,"source_head":SOURCE_HEAD,"package_snapshot_sha256":value["package_snapshot_sha256"],"development_only":True};self._images={};self._fds=[];self._closed=False;self._entered=False
  # Validate ALL file identities and fixed pins before any dlopen.
  files={}
  for name,pins in PINS.items():
   spec=value[name];_need(type(spec) is dict and set(spec)==set(pins)|{"source_path","object_path","image_path"} and all(spec[k]==v for k,v in pins.items()),"native module helper fixed identity differs")
   for kind,lim in (("source",1<<20),("object",1<<20),("image",1<<20)):
    snap=_ordinary(_path(spec[kind+"_path"],manifest.path.parent),lim);_need(_sha(snap.raw)==pins[kind+"_sha256"],"native module helper bytes differ")
    self._snapshots.append((snap,lim))
    if kind=="image":files[name]=snap.raw
   self._identity[name]=dict(pins)
  self._files=files
 def __enter__(self):
  _need(not self._entered and not self._closed,"native development selection cannot be reentered")
  self._entered=True
  try:
   self._check_files()
   for name,raw in self._files.items():
    fd,_=_sealed_executable(raw);self._fds.append(fd)
    dll=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);f=dll.f0
    f.argtypes=[ctypes.c_void_p,ctypes.c_uint64]*3;f.restype=ctypes.c_uint64
    mapped=verify_loaded_symbols(fd,{"f0":f});self._images[name]=(fd,dll,f,mapped)
   self.check()
   return self
  except BaseException:
   self.__exit__(None,None,None);raise
 def __exit__(self,*_):
  self._closed=True
  # Retain library references until native calls finish. Reuse after close is refused.
  for fd in self._fds:os.close(fd)
  self._fds.clear();self._images.clear()
 def _check_files(self):
  _owner();_need(not self._closed and _package_source_snapshot()==self._identity["package_snapshot_sha256"],"closed or changed native module package selection")
  for old,lim in self._snapshots:
   _need(_ordinary(old.path,lim)==old,"native module selected file identity changed")
 def check(self):
  self._check_files();_need(self._entered and set(self._images)==set(PINS),"native module selection must be entered")
  for name,(fd,dll,f,mapped) in self._images.items():
   raw=self._files[name];_need(os.pread(fd,len(raw)+1,0)==raw and verify_loaded_symbols(fd,{"f0":f})==mapped,"native module loaded identity differs")
 def _call(self,name,packet,capacity):
  self.check()
  # Live private source/output/workspace allocations; exact borrowed-byte ABI.
  s=ctypes.create_string_buffer(packet,len(packet));o=ctypes.create_string_buffer(b"\xa5"*capacity,capacity);w=ctypes.create_string_buffer(b"\x5a"*8,8)
  status=self._images[name][2](s,len(packet),o,capacity,w,8)
  _need(s.raw==packet,"native module modified input")
  self.check()
  if status==0xfffffffd:
   _need(o.raw==b"\xa5"*capacity and w.raw==b"\x5a"*8,"native module refusal wrote output")
   _need(False,"explicit native module helper refused")
  _need(status==0,"unexpected native module helper status")
  return o.raw,w.raw
 def emit(self,checked,functions,target):
  # Packet is raw Core fields. Native output returns TEXT and exact geometry.
  original, verified_functions = _admit(checked)
  _need(verified_functions == functions and original.canonical_bytes == checked.canonical_bytes and target in TARGETS, "native module Core admission differs")
  packet=_lowering_packet(checked,functions);raw,w=self._call("lowering",packet,65792)
  n,size=struct.unpack_from("<2Q",raw)
  _need(n==len(functions) and 0<size<=19712 and size%4==0 and w==struct.pack("<Q",256+size) and raw[16+24*n:256]==b"\xa5"*(240-24*n) and raw[256+size:]==b"\xa5"*(65536-size),"native module text output envelope differs")
  text=raw[256:256+size];symbols=[];frames={};names=bytearray();records=bytearray();cursor=0
  for i,fun in enumerate(functions):
   off,sz,frame=struct.unpack_from("<3Q",raw,16+24*i)
   _need(off==cursor and 0<sz<=2464 and sz%4==0 and 16<=frame<=560 and frame%16==0,"native module emitted geometry differs")
   name=fun["name"];symbols.append({"name":name,"offset":off,"size":sz,"global":True});frames[name]=frame;cursor+=sz
   nb=name.encode("ascii");names+=nb;records+=struct.pack("<3Q",len(nb),sz,off)
  _need(cursor==size,"native module text coverage differs")
  cpacket=struct.pack("<8Q",int.from_bytes(b"HIAMODO1","little"),TARGETS[target],n,16,size,len(names),0,0)+records+names+text
  obj,w=self._call("container",bytes(cpacket),65544);size2=struct.unpack_from("<Q",obj)[0]
  _need(0<size2<=65536 and w==struct.pack("<Q",8+size2) and obj[8+size2:]==b"\xa5"*(65536-size2),"native module object output envelope differs")
  self.check()
  return bytes(obj[8:8+size2]),text,symbols,frames,{"selection":deepcopy(self._identity),"lowering_packet_sha256":_sha(packet),"actual_lowering_output_sha256":_sha(raw[:256+size]),"container_packet_sha256":_sha(cpacket),"actual_object_sha256":_sha(obj[8:8+size2]),"hosted_lowering_used":False,"hosted_object_writer_used":False,"native_helper_calls":2,"matching_cold":False}
