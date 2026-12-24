"""Explicit package-scoped native assembly position projection; no default selection."""
if not __debug__:raise RuntimeError("experimental native projection requires active assertions")
from pathlib import Path
from array import array
from contextlib import contextmanager
import struct,json,hashlib,os,threading
LABELS_PIN="4843d903425e07d58caa880eb3d26b53944f4c698544a3dd1c7c115047f155b4"
MISSING=(1<<64)-1
ARG_COUNTS={"raw_start":0,"raw_step":3,"raw_query":1,"raw_finish":2,"record_preflight":2,"record_head":7,"record_span":5,"record_line":2,"name_mode":4,"ascii_byte":1,"value_mode":3,"quote_pair":5,"json_step":2,"json_finish":1}
PRE={1:"native assembly position source exceeds 1 MiB",2:"native assembly position records must be multiples of 128 bytes",3:"native assembly position count exceeds its source bound"}
HEAD={1:"unknown or incompatible kind/path code",2:"unknown or incompatible value flags",3:"fn context index disagrees with its path",4:"block context index disagrees with its path",5:"op context index disagrees with its path",6:"missing item index"}
def reject(index,reason):raise ValueError(f"native assembly position record {index}: {reason}")
class _Projection:
    def __init__(self,call,data):
        self.call=call
        if hashlib.sha256(data).hexdigest()!=LABELS_PIN:raise ValueError("exact materialization table required")
        self.labels=json.loads(data)
    def coordinates(self,raw):
        # Scalar native raw state owns UTF8 validity and every coordinate;
        # host only stores the observed packed words in a local indexed array.
        call=self.call;state=call("raw_start");pos=array("Q")
        for off,byte in enumerate(raw):
            pos.append(call("raw_query",state))
            state=call("raw_step",state,byte,off)
            if state==0:raise ValueError("native assembly positions require valid UTF-8 source")
        pos.append(call("raw_query",state))
        if call("raw_finish",state,len(raw))!=1:raise ValueError("native assembly positions require valid UTF-8 source")
        return pos
    def decode_positions(self,raw,records):
        if type(raw) is not bytes or type(records) is not bytes:
            raise ValueError("native assembly source and position records must be bytes")
        call=self.call;size=len(raw)
        pre=call("record_preflight",size,len(records))
        if pre:raise ValueError(PRE[pre])
        coords=self.coordinates(raw);ascii_cache={};json_cache={}
        def coord(i):
            # Safe mechanical offset transport; the native span stage owns
            # outside-range versus interior-UTF8 rejection ordering.
            return coords[i] if i<len(coords) else 0
        def byte(i):return raw[i] if 0<=i<size else 256
        def span(index,start,end,label):
            first,last=coord(start),coord(end);r=call("record_span",size,start,end,first,last)
            if r==1:reject(index,label+" is outside the original source")
            if r==2:reject(index,label+" is not on UTF-8 boundaries")
            if r!=0:raise RuntimeError("unknown native span status")
            return first,last
        def ascii_value(index,start,end,label):
            span(index,start,end,label)
            # Native stage decides every ASCII byte; host decode is
            # final materialization after the complete native scan.
            key=(start,end)
            if key not in ascii_cache:
                for b in raw[start:end]:
                    if call("ascii_byte",b)!=1:reject(index,label+" must identify ASCII bytes")
                ascii_cache[key]=raw[start:end].decode("ascii")
            return ascii_cache[key]
        nodes=[]
        for index,row in enumerate(struct.iter_unpack("<16Q",records)):
            kind,path,fn,block,op,item,start,end,vs,ve,declared,flags,fs,fe,bs,be=row
            head=call("record_head",kind,path,fn,block,op,item,flags)
            if head<256:reject(index,HEAD[head])
            mask=head&15
            first,last=span(index,start,end,"span")
            if call("record_line",first,declared)!=0:reject(index,"line disagrees with the original source")
            node={"path":self.labels["paths"][str(path)].format(fn=fn,block=block,op=op,item=item),"kind":self.labels["kinds"][str(kind)],
                  "line":first>>32,"column":first&0xffffffff,"end_line":last>>32,"end_column":last&0xffffffff,"byte_start":start,"byte_end":end}
            for bit,label,s,e in ((1,"function",fs,fe),(2,"block",bs,be)):
                nm=call("name_mode",mask,bit,s,e)
                if nm==1:reject(index,"missing "+label+" name span")
                if nm==2:reject(index,label+" name without its context")
                if nm==257:node[label]=ascii_value(index,s,e,label+" name")
                elif nm!=256:raise RuntimeError("unknown native name state")
            mode=call("value_mode",flags,vs,ve)
            if mode==1:reject(index,"absent value requires two missing offsets")
            if mode==257:node["value"]=ascii_value(index,vs,ve,"value")
            elif mode==258:
                span(index,vs,ve,"JSON string value")
                if call("quote_pair",size,vs,ve,byte(vs-1),byte(ve))!=1:
                    reject(index,"JSON string value must exclude its surrounding quotes")
                key=(vs,ve)
                if key not in json_cache:
                    state=1
                    for b in raw[vs:ve]:
                        state=call("json_step",state,b)
                        if state==0:reject(index,"invalid complete JSON string value")
                    if call("json_finish",state)!=1:reject(index,"invalid complete JSON string value")
                    # Exact complete JSON string grammar was already accepted by
                    # native code. Python only materializes its decoded string,
                    # preserving Python's lone escaped surrogate behavior.
                    json_cache[key]=json.loads(raw[vs-1:ve+1])
                node["value"]=json_cache[key]
            elif mode!=256:raise RuntimeError("unknown native value state")
            if head&16:node["origin_path"]=f"/functions/{fn}/params/{item}"
            nodes.append(node)
        return nodes

# This explicit developer profile accepts only the actual historical B3
# object's exact linked image. The manifest does not authorize other code.
SCHEMA="hepta.hia.assembly-position-projection-explicit.v1"
PROFILE="linux-x86_64-historical-B3-scalar-v1"
SOURCE_PIN="9a87b0043e4f016fe0dadcfa4674c5f27e319b8808e08a4edf7633fdc7b57068"
IMAGE_PIN="eec7f0f846246cc23075baafab03e3616b50ee1564aa8659f673d9ed04f39317"
TEXT_PIN="e0ae3c1a1f8d57a1869d079688bddde49a8f06f10b9e6d90214b3f6ad34b028f"
COMPILER_PIN="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
SOURCE_NAME="assembly_position_record.hepta"
LABELS_NAME="assembly_position_record_labels.json"
IMAGE_NAME="position-projection.so"
def _digest(raw):return hashlib.sha256(raw).hexdigest()
def _require(ok,msg):
    if not ok:raise ValueError("explicit native position projection: "+msg)
def _strict_pairs(pairs):
    out={}
    for k,v in pairs:
        _require(k not in out,"duplicate manifest field")
        out[k]=v
    return out

def _package_resource(name):
    # One canonical resource directory beside the installed/source module.
    # The original closed-resource wheel projection already copies hepta/.
    # Never search checkout, cwd or the Agent resource registry as fallback.
    _require(name in (SOURCE_NAME,LABELS_NAME),"unknown package position resource")
    return Path(__file__).resolve().parent/"_position_projection"/name

def _load_manifest(path,manifest_sha256):
    from .hia_native_admission_io import regular_bytes
    _require(type(manifest_sha256) is str and len(manifest_sha256)==64 and all(c in "0123456789abcdef" for c in manifest_sha256),"exact manifest SHA256 required")
    path=Path(path).absolute()
    manifest=regular_bytes(path,16384);_require(_digest(manifest)==manifest_sha256,"manifest SHA256 mismatch")
    obj=json.loads(manifest,object_pairs_hook=_strict_pairs)
    expected={"schema":SCHEMA,"profile":PROFILE,"source_sha256":SOURCE_PIN,
              "labels_sha256":LABELS_PIN,"image_sha256":IMAGE_PIN,
              "image_name":IMAGE_NAME,"compiler_sha256":COMPILER_PIN}
    _require(type(obj) is dict and obj==expected,"manifest does not name exact closed profile")
    source=regular_bytes(_package_resource(SOURCE_NAME),1<<20)
    labels=regular_bytes(_package_resource(LABELS_NAME),16384)
    _require(_digest(source)==SOURCE_PIN and _digest(labels)==LABELS_PIN,"package-owned source/labels identity mismatch")
    image=regular_bytes(path.parent/IMAGE_NAME,1<<20)
    _require(_digest(image)==IMAGE_PIN,"exact linked native image SHA256 mismatch")
    return image,labels

class _SelectedProjection:
    def __init__(self,image,labels):
        import ctypes,_ctypes,platform
        from .hia_program_selfhost import _sealed_executable
        from .hia_safe_core_elf import _ELF
        from .native_mapping_identity import verify_loaded_symbols
        _require(platform.system()=="Linux" and platform.machine()=="x86_64" and ctypes.sizeof(ctypes.c_void_p)==8,"qualified Linux x86-64 LP64 required")
        self._lock=threading.RLock();self._pid=os.getpid();self._active=False
        self._fd=None;self._dll=None;self._symbols={}
        self._ctypes=ctypes;self._dlclose=_ctypes.dlclose;self._verify=verify_loaded_symbols
        elf=_ELF(image,3);sec=elf.section(".text");text=sec["data"]
        _require(len(text)==26291 and _digest(text)==TEXT_PIN,"exact native text extent/hash")
        dyn=elf.symbols(".dynsym")
        _require({x["name"] for x in dyn if x["shndx"]!=0 and x["info"]&15==2 and x["info"]>>4==1}==set(ARG_COUNTS)
                 and not any(x["name"] for x in dyn if x["shndx"]==0),"exact closed native exports; no imports")
        _require(not any(x["type"] in (4,9) and x["size"] for x in elf.sections),"unexpected ELF relocations")
        dynamic=elf.section(".dynamic")["data"]
        _require(len(dynamic)%16==0 and all(tag not in (1,12,13,25,26,27,28) for tag,_ in struct.iter_unpack("<qQ",dynamic)),"unexpected dependency/init authority")
        self._image=image;self._text=text;self._text_offset=sec["offset"]
        try:
            self._fd,seals=_sealed_executable(image);_require(seals&15==15,"fully sealed exact image")
            self._dll=ctypes.CDLL("/proc/self/fd/"+str(self._fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
            self._symbols={n:getattr(self._dll,n) for n in ARG_COUNTS}
            for n,k in ARG_COUNTS.items():
                self._symbols[n].argtypes=[ctypes.c_uint64]*k;self._symbols[n].restype=ctypes.c_uint64
            anchor="raw_start";symbol,=[x for x in dyn if x["name"]==anchor]
            self._address=ctypes.cast(self._symbols[anchor],ctypes.c_void_p).value-symbol["value"]+sec["addr"]
            self._identity=self._verify(self._fd,self._symbols)
            self._check_identity()
            self._projection=_Projection(self._call,labels);self._active=True
        except BaseException:
            self.close(check=False);raise
    def _check_identity(self):
        _require(self._verify(self._fd,self._symbols)==self._identity,"actual native mapping changed")
        _require(os.pread(self._fd,len(self._image)+1,0)==self._image and os.pread(self._fd,len(self._text),self._text_offset)==self._text,"sealed file identity changed")
        _require(self._ctypes.string_at(self._address,len(self._text))==self._text,"actual complete live text changed")
    def _call(self,n,*args):
        return self._symbols[n](*args)
    def decode_positions(self,raw,records):
        _require(os.getpid()==self._pid,"selected projection scope is from another process")
        with self._lock:
            _require(self._active and os.getpid()==self._pid,"selected projection scope is expired or from another process")
            self._check_identity()
            try:return self._projection.decode_positions(raw,records)
            finally:self._check_identity()
    def close(self,check=True):
        _require(os.getpid()==self._pid,"selected projection close is from another process")
        with self._lock:
            if self._fd is None:return
            try:
                if check and self._active:self._check_identity()
            finally:
                self._active=False;self._symbols.clear();dll=self._dll;self._dll=None
                try:
                    if dll is not None:self._dlclose(dll._handle)
                finally:
                    fd=self._fd;self._fd=None;os.close(fd)

@contextmanager
def native_position_projection_scope(manifest_path,manifest_sha256):
    """Explicit exact local package projection; selected invalid pins never fall back.

    The original API is unselected by default. This local context may be
    nested; all selected native calls are bound to one sealed image.
    """
    from .hia_assembly_source_positions import _POSITION_PROJECTION
    image,labels=_load_manifest(manifest_path,manifest_sha256)
    owner=_SelectedProjection(image,labels)
    token=_POSITION_PROJECTION.set(owner)
    try:yield
    finally:
        try:_POSITION_PROJECTION.reset(token)
        finally:owner.close()
