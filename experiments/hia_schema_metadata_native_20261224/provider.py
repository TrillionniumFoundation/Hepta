"""Explicit read-only Python API adapter over the exact pinned experimental HIA image.

Never selected automatically, never an admission/verification authority. Python
retains bounded text packing, exception semantics, type handling and decoding.
"""
if not __debug__:
    raise RuntimeError("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import ctypes,_ctypes,os,struct,sys,importlib.util

HERE=Path(__file__).resolve().parent
SCHEMA_SHA="5fcd97ac08de8ab618f047a47388e15c543c0ec7ac109cb9666eedae670e067d"
HIA_SHA="5754fee378f2d40451730f885e2fde331b824892f10728e6c0984eb9f9d919ed"
PINS_SHA="c6e9666e097a4e9060a6b366cdbe99a0bf4d16c0bf4b712dc55a54b796f89f73"
EVIDENCE_SHA="bd1430de8715511a9a73d35e63b3f68fee45adca15a7c4cbd3e22efbda1f2086"
OBJECT_SHA="f5bed443fb5553f80e9de6c51c894ae46baee8c72c778fc286af10fc186bf4e8"
LINKED_SHA="6969c35b17c999e803398520ade07e438e531d57e6a1472c3f94d3e16d344aa7"
TEXT_SHA="ca123a48f796b9a4bb6c2282a20e842894f5275c497e55c0f4f92ddb9bc491cf"
HELPERS={
 "hia_safe_core_elf":"f3388eb091a0d8bc15caac3eed450d4aa57dc787c04dae6d0119662124b5f257",
 "hia_safe_core_loaded":"1e91d6358d3f2d8874fb72d3a310fa55bc4d4f8c6e82d475d19f38eacb0ec6a1",
 "native_mapping_identity":"e85114ea20081dc97ccca299e80a954c3c2165de63d22b776948a1c4001ff010",
 "hia_program_selfhost":"35969f13533711e821832cec40f0d4d41c3555b05e07b783cbd9956bd30a064d"}
EXPORTS=("schema_code","feature_code","schema_kind","composite_core_code","feature_supported",
         "schema_supports_feature","profile_byte_length","profile_word_count","profile_word")
ARITIES=(4,4,1,1,2,8,1,1,2)
ZERO_WIRE=(0,0,0,0)
class SchemaMetadataRejected(ValueError):pass
def need(v,msg):
    if not v:raise SchemaMetadataRejected(msg)
def sha(raw):return sha256(raw).hexdigest()
def pinned(path,expected):
    raw=Path(path).read_bytes();need(sha(raw)==expected,"exact pinned byte identity differs: "+Path(path).name);return raw

# Explicit compatibility domain: ordinary exact built-in text and common
# malformed built-in values. No arbitrary user object hash/equality/encode
# callbacks, and no claim of equivalence for custom mapping-dispatch objects.
_ATOMIC=(str,bytes,int,float,complex,bool,type(None),range,bytearray,list,dict,set)
def safe_builtin(value,depth=0):
    typ=type(value)
    if any(typ is allowed for allowed in _ATOMIC):return
    if (typ is tuple or typ is frozenset) and depth<32:
        for x in value:safe_builtin(x,depth+1)
        return
    raise TypeError("experimental schema metadata accepts exact built-in values only")
def wire(value,feature=False):
    safe_builtin(value)
    # Python frozenset membership specially accepts mutable set probes,
    # whereas primitive/composite mapping lookup hashes its key normally.
    if not (feature and type(value) is set):hash(value)
    if type(value) is not str or len(value)>24:return ZERO_WIRE
    try:raw=value.encode("ascii")
    except UnicodeEncodeError:return ZERO_WIRE
    if not raw:return ZERO_WIRE
    padded=raw.ljust(24,b"\0")
    return (len(raw),*(int.from_bytes(padded[i:i+8],"little") for i in range(0,24,8)))

class NativeSchemaMetadata:
    """Explicitly opened exact image, closed on exit; original defaults untouched."""
    def __init__(self,source_root,object_path,linked_path):
        root=Path(source_root).resolve(strict=True)
        self._fd=None;self._lib=None
        pinned(root/"hepta/hia_schema.py",SCHEMA_SHA)
        pinned(HERE/"metadata.hepta",HIA_SHA);pinned(HERE/"pins.json",PINS_SHA)
        pinned(HERE/"evidence/observed-schema-metadata.json",EVIDENCE_SHA)
        # The operator has explicitly selected the same original source owner
        # for read-only loader/ELF helpers. Do not select any ambient helper.
        spec=importlib.util.find_spec("hepta")
        need(spec is not None and spec.origin is not None
             and Path(spec.origin).resolve()==root/"hepta/__init__.py","explicit original source package unavailable")
        for name,identity in HELPERS.items():pinned(root/"hepta"/(name+".py"),identity)
        from hepta import hia_safe_core_elf as elf_module,hia_safe_core_loaded as loaded_module
        from hepta import native_mapping_identity as mapping_module,hia_program_selfhost as selfhost_module
        for mod in (elf_module,loaded_module,mapping_module,selfhost_module):
            path=Path(mod.__file__).resolve();need(path.parent==root/"hepta","exact explicit loader module source owner required")
            pinned(path,HELPERS[mod.__name__.rsplit(".",1)[-1]])
        self._verify_symbols=mapping_module.verify_loaded_symbols
        self._exec_ranges=loaded_module._executable_ranges
        obj_raw=pinned(object_path,OBJECT_SHA);self._raw=pinned(linked_path,LINKED_SHA)
        obj=elf_module._ELF(obj_raw,1);elf=elf_module._ELF(self._raw,3)
        self._text=obj.section(".text")["data"]
        need(sha(self._text)==TEXT_SHA and self._text==elf.section(".text")["data"],"original/linked text identity differs")
        need(not any(s["type"] in (4,9) and s["size"] for s in obj.sections+elf.sections),"unexpected relocation authority")
        for symtab in (obj.symbols(".symtab"),elf.symbols(".dynsym")):
            need({s["name"] for s in symtab if s["shndx"]!=0 and s["info"]&15==2}==set(EXPORTS)
                 and not any(s["name"] for s in symtab if s["shndx"]==0),"unexpected export/import inventory")
        dynamic=elf.section(".dynamic")["data"]
        need(len(dynamic)%16==0 and all(tag not in (1,12,13,25,26,27,28) for tag,_ in struct.iter_unpack("<qQ",dynamic)),
             "unexpected dependency or initializer authority")
        segments=[s for s in elf.segments if s["type"]==1 and s["flags"]&1]
        need(len(segments)==1 and segments[0]["flags"]==5 and segments[0]["filesz"]==len(self._text)
             and elf.section(".text")["offset"]==segments[0]["offset"],"exact RX segment differs")
        self._segment=segments[0]
        try:
            self._fd,seals=selfhost_module._sealed_executable(self._raw)
            need(seals&15==15,"full executable seals required")
            self._lib=ctypes.CDLL("/proc/self/fd/"+str(self._fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
            self._funcs={n:getattr(self._lib,n) for n in EXPORTS}
            for n,k in zip(EXPORTS,ARITIES):
                self._funcs[n].restype=ctypes.c_uint64;self._funcs[n].argtypes=[ctypes.c_uint64]*k
            sym,=[s for s in elf.symbols(".dynsym") if s["name"]=="schema_code"]
            self._bias=ctypes.cast(self._funcs["schema_code"],ctypes.c_void_p).value-sym["value"]
            self._identity=self._observed_identity()
        except BaseException:
            self.close()
            raise
    def _observed_identity(self):
        need(self._fd is not None and self._lib is not None,"provider closed")
        mapping=self._verify_symbols(self._fd,self._funcs)
        need(os.pread(self._fd,len(self._raw)+1,0)==self._raw,"sealed byte identity differs")
        start=self._bias+self._segment["addr"]
        regions=self._exec_ranges(start,self._segment["filesz"],self._segment["offset"],mapping)
        mem=os.open("/proc/self/mem",os.O_RDONLY|os.O_CLOEXEC)
        try:actual=os.pread(mem,len(self._text),start)
        finally:os.close(mem)
        need(actual==self._text,"actual sealed RX text differs")
        return mapping,regions
    def _check(self):
        need(self._fd is not None and self._lib is not None,"provider closed")
        need(self._observed_identity()==self._identity,"loaded identity changed")
    def __enter__(self):self._check();return self
    def __exit__(self,*exc):
        try:self._check()
        finally:self.close()
    def close(self):
        lib,fd=self._lib,self._fd;self._lib=self._fd=None
        try:
            if lib is not None:_ctypes.dlclose(lib._handle)
        finally:
            if fd is not None:os.close(fd)
    def profile_for_schema(self,schema):
        self._check()
        try:
            code=self._funcs["schema_code"](*wire(schema))
            if code==0:raise KeyError(schema)
            need(1<=code<=13,"unknown native schema code")
            n=self._funcs["profile_byte_length"](code);count=self._funcs["profile_word_count"](code)
            need(0<n<=71 and count==(n+7)//8,"native profile extent differs")
            result=b"".join(self._funcs["profile_word"](code,i).to_bytes(8,"little") for i in range(count))
            need(not any(result[n:]),"native profile padding differs")
            return result[:n].decode("ascii")
        finally:self._check()
    def composite_core_schema(self,schema):
        self._check()
        try:
            code=self._funcs["schema_code"](*wire(schema))
            if code==0:raise KeyError(schema)
            need(1<=code<=13,"unknown native schema code")
            core=self._funcs["composite_core_code"](code)
            if core==0:raise KeyError(schema)
            need(1<=core<=9,"unknown primitive core code")
            # Fixed canonical textual spelling; the native result owns mapping.
            return f"hepta.hia.program.v{core}"
        finally:self._check()
    def supports_feature(self,schema,feature):
        self._check()
        try:
            s=wire(schema);code=self._funcs["schema_code"](*s)
            need(0<=code<=13,"unknown native schema code")
            kind=self._funcs["schema_kind"](code)
            need(kind in (0,1,2),"unknown schema kind")
            # Original uses an empty tuple for unknown/composite schemas and
            # hence never hashes feature in those cases.
            f=wire(feature,feature=True) if kind==1 else ZERO_WIRE
            result=self._funcs["schema_supports_feature"](*s,*f)
            need(result in (0,1),"non-boolean native result")
            return bool(result)
        finally:self._check()
