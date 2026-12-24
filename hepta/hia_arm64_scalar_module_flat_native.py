"""Explicit historical-B3 development flat byte-ABI module selector.

Distinct from the DSO selector and from ordinary matching-current admission.
Only exact fixed source/compiler/flat images from the scoped development
qualification are recognized. The prior cold did not include these sources.
"""
from __future__ import annotations
from copy import deepcopy
import ctypes
import struct
from .hia_arm64_scalar import _package_source_snapshot
from .hia_arm64_scalar_module import _need
from .hia_arm64_scalar_module_native import (
    NativeArm64ScalarModuleSelection, _owner, _ordinary, _sha,
)
from .hia_native_helpers import _path, _decode, _digest
from .hia_json_preflight_native import NativeHiaJsonImage, MAX_IMAGE_BYTES

SCHEMA="hepta.hia.arm64-scalar-module-flat-development.v1"
HISTORICAL_HEAD="85436eefdde44fa54220a1235ea49734c423e8c4"
HISTORICAL_COLD_SHA256="87f573ad4108ca7c56090000127ce237b409dca1b69b53688b141626b6ff6643"
HISTORICAL_B3_SHA256="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
PINS={
 "lowering":{"source_sha256":"e2f2c8fd7b39d713c23bd83b2a101e0ce925aad0574873c7e9ae38fa5100b1f7","core_sha256":"f8d87cc2beb84891b46961e97b8f0c3ff3937baf9219a0255915be9d23ef4cb4","image_sha256":"58f192f6d974de02bc6641c82c0df7c6eb15c755a8389ceb66a90956ba83c7a2"},
 "container":{"source_sha256":"c95dc910568844e3759c37f9c7cc078f2fb9417ced56dd5e8c09cb6e6699d7b7","core_sha256":"a17b6f135db8bf1e24656ffa7e8a60456f197e92cc21081cb70a711f3865a0ad","image_sha256":"81581d6f470d112463bba57510ad81f4b40bb4ab2958e6a65ca39ecbd47c34b1"}
}

def _rx_range(img):
 # Observe only this process's existing loader mapping, not arbitrary process
 # access. Original loader may supply a shared or private RX anonymous mapping.
 with open("/proc/self/maps","rb") as f:
  raw=f.read((16<<20)+1)
 _need(len(raw)<=16<<20,"flat module mapping inventory exceeds bound")
 start=img._image_address;stop=start+img._image_size;matches=[]
 for line in raw.splitlines():
  fields=line.split(None,5)
  if len(fields)<2:continue
  lo,hi=(int(v,16) for v in fields[0].split(b"-"))
  if lo<=start and stop<=hi:matches.append(fields[1])
 _need(len(matches)==1 and matches[0] in (b"r-xp",b"r-xs"),"flat native module mapping not observed as nonwritable RX")

class NativeArm64ScalarModuleFlatSelection(NativeArm64ScalarModuleSelection):
 """Exact explicit development flat selection; inherits only raw module relay."""
 def __init__(self,manifest_path,expected_sha256):
  _owner();_need(_digest(expected_sha256),"exact flat native module manifest digest required")
  manifest=_ordinary(_path(manifest_path),16384);_need(_sha(manifest.raw)==expected_sha256,"flat native module manifest SHA mismatch")
  value=_decode(manifest.raw)
  _need(type(value) is dict and set(value)=={"schema","historical_source_head","historical_cold_report_sha256","compiler_sha256","package_snapshot_sha256","lowering","container"} and value["schema"]==SCHEMA and value["historical_source_head"]==HISTORICAL_HEAD and value["historical_cold_report_sha256"]==HISTORICAL_COLD_SHA256 and value["compiler_sha256"]==HISTORICAL_B3_SHA256 and value["package_snapshot_sha256"]==_package_source_snapshot(),"flat native module historical/manifest identity differs")
  self._snapshots=[(manifest,16384)]
  self._identity={"manifest_sha256":expected_sha256,"historical_source_head":HISTORICAL_HEAD,"historical_cold_report_sha256":HISTORICAL_COLD_SHA256,"compiler_sha256":HISTORICAL_B3_SHA256,"package_snapshot_sha256":value["package_snapshot_sha256"],"development_only":True,"flat_byte_abi":True,"matching_current_cold":False}
  self._closed=False;self._entered=False;self._images={};self._files={}
  # Validate ALL exact recognized helper source and image files before mapping.
  for name,pins in PINS.items():
   spec=value[name];_need(type(spec) is dict and set(spec)==set(pins)|{"source_path","image_path"} and all(spec[k]==v and _digest(v) for k,v in pins.items()),"flat native module helper fixed identity differs")
   for kind,lim in (("source",1<<20),("image",MAX_IMAGE_BYTES)):
    snap=_ordinary(_path(spec[kind+"_path"],manifest.path.parent),lim);_need(_sha(snap.raw)==pins[kind+"_sha256"],"flat native module helper bytes differ")
    self._snapshots.append((snap,lim))
    if kind=="image":self._files[name]=snap.raw
   self._identity[name]=dict(pins)
 def __enter__(self):
  _need(not self._entered and not self._closed,"flat native development selection cannot be reentered");self._entered=True
  try:
   self._check_files()
   for name,raw in self._files.items():
    # Existing repository-native immutable RW-to-RX byte-ABI loader; no ELF/DSO.
    image=NativeHiaJsonImage(raw,PINS[name]["image_sha256"])
    image.admitted_source_sha256=PINS[name]["source_sha256"]
    self._images[name]=image
   self.check();return self
  except BaseException:
   self.__exit__(None,None,None);raise
 def __exit__(self,*_):
  self._closed=True
  for image in self._images.values():image._mapping.close()
  self._images.clear()
 def check(self):
  self._check_files();_need(self._entered and set(self._images)==set(PINS),"flat native module selection must be entered")
  for name,img in self._images.items():
   # Existing loader controls mapping transition; independently read actual RX
   # mapping bytes and exact entry address before/after each call.
   _need(img.image_sha256==PINS[name]["image_sha256"] and img.admitted_source_sha256==PINS[name]["source_sha256"] and img._mapping[:]==self._files[name] and ctypes.cast(img._entry,ctypes.c_void_p).value==img._image_address,"flat native module actual mapping or entry identity differs")
   _rx_range(img)
 def _call(self,name,packet,capacity):
  self.check();s=ctypes.create_string_buffer(packet,len(packet));o=ctypes.create_string_buffer(b"\xa5"*capacity,capacity);w=ctypes.create_string_buffer(b"\x5a"*8,8)
  status=self._images[name]._entry(s,len(packet),o,capacity,w,8)
  _need(s.raw==packet,"flat native module modified input");self.check()
  if status==0xfffffffd:
   _need(o.raw==b"\xa5"*capacity and w.raw==b"\x5a"*8,"flat native module refusal wrote output")
   _need(False,"explicit flat native module helper refused")
  _need(status==0,"unexpected flat native module helper status")
  return o.raw,w.raw
 def emit(self,checked,functions,target):
  obj,text,symbols,frames,receipt=super().emit(checked,functions,target)
  receipt={**receipt,"flat_byte_abi":True,"elf_dso_loader_used":False,"historical_B3_development":True}
  return obj,text,symbols,frames,receipt
