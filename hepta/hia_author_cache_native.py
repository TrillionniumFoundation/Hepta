"""Explicit pure developer author block-local memo decision owner."""
from __future__ import annotations
import json,struct
from hashlib import sha256
from pathlib import Path
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_frame import Relay,MAGIC,slot,OP_NAMES
SOURCE=Path(__file__).with_name('hia_author_cache.hepta')
SCHEMA='hepta.hia.author-cache-native.v1'
SOURCE_SHA256='5976818b1d3d91ac49c60b07a3998f8a4d3d0e132677e589363c4bbcb821fbe2'
CORE_SHA256='fe951c86b0c3786fcb91d3e0adff7be26dd1d05c17d4461d7e0cecfdcfbb39f4'
IMAGE_SHA256='1e762b39153538dd0c9090085c557650ae7b519c87624cb882b6f461aa14c669'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
IMAGE_NAME='native-author-cache.image.bin'
GUARD=bytes(range(32));INVALID=0xfffffffd

def _sha(raw):return sha256(raw).hexdigest()

def _admit(manifest,manifest_sha256):
    if type(manifest_sha256) is not str or len(manifest_sha256)!=64 or any(c not in '0123456789abcdef' for c in manifest_sha256):raise ValueError('exact author cache manifest SHA256 required')
    path=Path(manifest);raw=regular_bytes(path,4096)
    if _sha(raw)!=manifest_sha256:raise ValueError('author cache manifest SHA256 differs')
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'core_sha256':CORE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    if type(value) is not dict or value!=expected or value['matching_current_cold'] is not False:raise ValueError('author cache manifest qualified tuple differs')
    if _sha(regular_bytes(SOURCE,1<<20))!=SOURCE_SHA256:raise ValueError('author cache package source differs')
    image=regular_bytes(path.parent/IMAGE_NAME,1<<20)
    if _sha(image)!=IMAGE_SHA256:raise ValueError('author cache executable differs')
    return raw,image

def _invoke(owner,image,packet,cap,workspace):
    import ctypes
    initial=(packet,b'\xa5'*cap,b'\x6b'*workspace);buffers=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in initial];addr=[ctypes.addressof(b)+32 for b in buffers]
    if ctypes.string_at(owner._image_address,len(image))!=image:raise ValueError('author cache loaded bytes differ before entry')
    status=int(owner._entry(addr[0],len(packet),addr[1],cap,addr[2],workspace))
    if ctypes.string_at(owner._image_address,len(image))!=image:raise ValueError('author cache loaded bytes differ after entry')
    actual=[bytes(b.raw[:-1]) for b in buffers]
    if any(x[:32]!=GUARD or x[-32:]!=GUARD for x in actual):raise ValueError('author cache buffer guard changed')
    source,out,work=(x[32:-32] for x in actual)
    if source!=packet:raise ValueError('author cache immutable input changed')
    return status,out,work

class AuthorMemoImage:
    """One explicit native owner for distinct author function event histories.

    Host keeps only raw prior request/result records. Native chooses cache
    eligibility, exact key, first identity and whether new SSA is required.
    The author caller retains complete Core verification; no runtime admission.
    """
    def __init__(self,*,manifest,manifest_sha256):
        self.manifest=manifest;self.manifest_sha256=manifest_sha256;self._owner=None;self._used=False;self._completed=False;self._relays={};self._events={}
    def __enter__(self):
        if self._used:raise ValueError('author cache owner cannot be reused')
        from .hia_opcodes import OPCODES
        if tuple(OPCODES)!=OP_NAMES:raise ValueError('author cache raw opcode domain differs')
        self._raw,self._image=_admit(self.manifest,self.manifest_sha256);self._owner=NativeHiaJsonImage(self._image,IMAGE_SHA256);self._used=True
        try:
            self._owner._bind_manifest_source(SOURCE_SHA256);self._owner.admitted_manifest_sha256=_sha(self._raw)
        except BaseException:
            self._owner._mapping.close();self._owner=None;raise
        return self
    def __exit__(self,kind,error,traceback):
        if self._owner is not None:self._owner._mapping.close();self._owner=None
        if kind is None:
            if _admit(self.manifest,self.manifest_sha256)!=(self._raw,self._image):raise ValueError('author cache admission changed during execution')
            self._completed=True
    def scope(self,name):
        if self._owner is None or type(name) is not str or not name or name in self._relays:raise ValueError('author cache function scope differs')
        relay=Relay();self._relays[name]=relay;self._events[name]=[];return relay
    def decide(self,name,relay,block,opcode,args,t,attrs,next_id,*,constant=None,is_constant=False):
        if self._owner is None or self._relays.get(name) is not relay or type(relay) is not Relay:raise ValueError('author cache native scope required')
        row=relay.event(block,opcode,args,t,attrs,constant,is_constant);packet=relay.packet(row,next_id)
        status,out,w=_invoke(self._owner,self._image,packet,49,40)
        if status==INVALID:
            if out!=b'\xa5'*49 or w!=b'\x6b'*40:raise ValueError('author cache nontransactional refusal')
            raise ValueError('selected author cache native refusal')
        if status!=32 or out[32:]!=b'\xa5'*17 or w!=b'\x6b'*40:raise ValueError('selected author cache result geometry differs')
        actual=out[:32];magic,action,result,count=struct.unpack('<4Q',actual)
        if magic!=MAGIC or action not in (0,1) or count!=len(relay.history)+1 or (action and (t is None or not 0<result<next_id)) or (not action and result!=(next_id if t is not None else 0)):
            raise ValueError('author cache native result identity differs')
        relay.record(row,result)
        self._events[name].append({'row_hex':row.hex(),'next_id':next_id,'frame_sha256':_sha(packet),'actual_output_hex':actual.hex(),'actual_output_sha256':_sha(actual),'actual_workspace_sha256':_sha(w),'reuse':action,'result_id':result})
        return bool(action),result
    def receipt(self):
        if not self._completed or self._owner is not None:raise ValueError('author cache receipt requires completed native owner')
        return {'schema':'hepta.hia.author-cache-plan.v1','status':'SCOPED_NATIVE_AUTHOR_CACHE','manifest_sha256':_sha(self._raw),'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'core_sha256':CORE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'actual_function_scopes':len(self._events),'actual_events':sum(len(x) for x in self._events.values()),'actual_reuses':sum(r['reuse'] for rows in self._events.values() for r in rows),'events':self._events,'native_entry_observed':True,'hosted_memo_recomputed':False,'matching_current_cold':False,'default_changed':False,'runtime_authority':False}

def make_memo_author_builder(base,owner,expression_predicate=None):
    """Local developer Builder subclass, mechanical decision materialization only.

    No global monkeypatch or source-time cache lookup; expression_predicate
    is explicit native totality relay for actual authoring. A None predicate
    is only for isolated key-only developer test calls.
    """
    class NativeMemoBuilder(base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self._native_relay=owner.scope(self.node.name)
        def total_scalar_expression(self,e):
            if expression_predicate is None:raise ValueError('explicit author totality predicate required for expression authoring')
            return expression_predicate(self,e)
        def _memo_event(self,op,args,t,attrs,v=None,c=False):
            reuse,result=owner.decide(self.node.name,self._native_relay,self.block['id'],op,args,t,attrs,self.serial+1,constant=v,is_constant=c)
            if reuse:return ('v'+str(result-1),t)
            value=self.value(t) if t is not None else None
            if value is not None and slot(value[0])!=result:raise ValueError('author cache new identity relay differs')
            actual_attrs={'value':v} if c else attrs
            self.block['ops'].append({'op':op,'args':[a[0] for a in args],'out':[self.param(value)] if value is not None else [],'attrs':actual_attrs})
            return value
        def op(self,op,args,t=None,**attrs):return self._memo_event(op,args,t,attrs)
        def c(self,v,t='u64'):return self._memo_event('const',[],t,{},v,True)
    return NativeMemoBuilder
