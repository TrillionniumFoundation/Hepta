"""Explicit developer numeric operation record owner (HIAOPR01)."""
import json,struct
from pathlib import Path
from hashlib import sha256
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from .hia_author_cache_frame import OP_NAMES,TYPES,slot
SOURCE=Path(__file__).with_name('hia_author_operation_record.hepta')
SCHEMA='hepta.hia.author-operation-record.v1'
SOURCE_SHA256='6a6f6a87eaeb95e1eb3bd975034d6bdd69200a1b1816feb7988c442aa9a743df'
IMAGE_SHA256='e040750f646d7b5df19e9f73107b10a2335cd416be2c4d307d49e92cc7654ebd'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
IMAGE_NAME='native-author-operation-record.image.bin'
MAGIC=int.from_bytes(b'HIAOPR01','little');OUT=int.from_bytes(b'HIAOPO01','little')
TYPE_NAMES={v:k for k,v in TYPES.items()}
def sha(b):return sha256(b).hexdigest()
def require(ok,reason):
    if not ok:raise ValueError('native author operation record: '+reason)
def _admit(manifest,manifest_sha256):
    require(type(manifest_sha256) is str and len(manifest_sha256)==64 and all(c in '0123456789abcdef' for c in manifest_sha256),'exact manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==manifest_sha256,'manifest identity differs')
    value=json.loads(raw.decode('utf8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    require(type(value) is dict and value==expected and value['matching_current_cold'] is False,'exact manifest tuple differs')
    require(sha(regular_bytes(SOURCE,1<<20))==SOURCE_SHA256,'source identity differs')
    image=regular_bytes(p.parent/IMAGE_NAME,1<<20);require(sha(image)==IMAGE_SHA256,'image identity differs')
    return raw,image
class AuthorOperationRecordImage:
    def __init__(self,*,manifest,manifest_sha256,record_observer=None):
        require(record_observer is None or callable(record_observer),'explicit record observer callable required');self.record_observer=record_observer
        self.manifest=manifest;self.manifest_sha256=manifest_sha256;self._owner=None;self._used=False;self._complete=False;self.records=[]
    def __enter__(self):
        require(not self._used,'owner cannot be reused')
        self._raw,self._image=_admit(self.manifest,self.manifest_sha256)
        self._owner=NativeHiaJsonImage(self._image,IMAGE_SHA256);self._used=True
        try:self._owner._bind_manifest_source(SOURCE_SHA256);self._owner.admitted_manifest_sha256=sha(self._raw)
        except BaseException:self._owner._mapping.close();self._owner=None;raise
        return self
    def __exit__(self,kind,error,tb):
        if self._owner is not None:self._owner._mapping.close();self._owner=None
        if kind is None:
            require(_admit(self.manifest,self.manifest_sha256)==(self._raw,self._image),'pin changed during execution');self._complete=True
    def plan(self,builder,memo,event,ordinal):
        require(self._owner is not None and memo._events[builder.node.name][ordinal] is event,'actual selected memo event required')
        row=bytes.fromhex(event['row_hex']);receipt=bytes.fromhex(event['actual_output_hex'])
        require(len(row)==336 and len(receipt)==32 and sha(receipt)==event['actual_output_sha256'] and event['next_id']==builder.serial+1,'exact actual memo transport')
        packet=struct.pack('<4Q',MAGIC,1,builder.serial+1,ordinal+1)+row+receipt
        status,out,work=_invoke(self._owner,self._image,packet,377,32)
        require(work==b'\x6b'*32,'workspace changed')
        if status in (0xffffffff,0xfffffffe):
            require(out==b'\xa5'*377,'native refusal changed output');raise ValueError('selected operation record native refusal '+str(status))
        require(104<=status<=360 and out[status:]==b'\xa5'*(377-status),'exact output geometry')
        magic,ver,emit,block,hist,opcode,result,typ,n,key,kind,sign,value=struct.unpack_from('<13Q',out)
        require((magic,ver,block,hist,emit,result)==(OUT,1,int(builder.block['id'][1:])+1,ordinal+1,1-event['reuse'],event['result_id']),'output original memo coordinate/action differs')
        require(0<=n<=16 and status==104+16*n and 0<=typ<=16,'output record bounds')
        if not emit:
            require(opcode==n==key==kind==sign==value==0 and typ in TYPE_NAMES and 1<=result<builder.serial+1,'reuse result only')
            operation=None
        else:
            require(1<=opcode<=len(OP_NAMES) and ((typ==0 and result==0) or (typ in TYPE_NAMES and result==builder.serial+1)),'emitted record type/result geometry')
            args=[]
            for i in range(n):
                a,t=struct.unpack_from('<2Q',out,104+16*i)
                require(1<=a<builder.serial+1 and t in TYPE_NAMES,'ordered raw argument geometry');args.append('v'+str(a-1))
            attrs={}
            if key:
                require(sign==0,'scoped static attribute sign')
                keys={v:k for k,v in builder._native_relay.keys.items()};strings={v:k for k,v in builder._native_relay.strings.items()}
                require(key in keys,'bound attribute key')
                if kind==1:bound=value
                elif kind==2:require(value in (0,1),'bool static value');bound=bool(value)
                elif kind==3:require(value in strings,'bound attribute string');bound=strings[value]
                else:raise ValueError('unexpected native attribute kind')
                attrs[keys[key]]=bound
            else:require(kind==sign==value==0,'zero absent attribute')
            operation={'op':OP_NAMES[opcode-1],'args':args,'out':[],'attrs':attrs}
        if self.record_observer is not None:self.record_observer(builder,event,ordinal,out[:status])
        self.records.append({'coordinate':len(self.records),'function':builder.node.name,'block':builder.block['id'],'memo_ordinal':ordinal,'frame_sha256':sha(packet),'actual_output_sha256':sha(out[:status]),'native_return':status,'output_cap':377})
        return operation,('v'+str(result-1),TYPE_NAMES[typ]) if typ else None
    def receipt(self):
        require(self._complete and self._owner is None,'completed selection required')
        return {'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'manifest_sha256':sha(self._raw),'records':self.records,'actual_events':len(self.records),'default_changed':False,'matching_current_cold':False,'memo_decision_recomputed':False}
def make_operation_author_builder(base,memo,operation,predicate):
    class NativeOperationBuilder(base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self._native_relay=memo.scope(self.node.name)
        def total_scalar_expression(self,e):return predicate(self,e)
        def _memo_event(self,op,args,t,attrs,v=None,c=False):
            events=memo._events[self.node.name];ordinal=len(events)
            memo.decide(self.node.name,self._native_relay,self.block['id'],op,args,t,attrs,self.serial+1,constant=v,is_constant=c)
            require(len(events)==ordinal+1,'exactly one new memo event')
            record,value=operation.plan(self,memo,events[-1],ordinal)
            if record is None:return value
            if value is not None:
                actual=self.value(value[1]);require(actual==value,'selected layout allocated identity differs')
                record['out']=[self.param(actual)]
            self.block['ops'].append(record)
            return value
        def op(self,op,args,t=None,**attrs):return self._memo_event(op,args,t,attrs)
        def c(self,v,t='u64'):return self._memo_event('const',[],t,{},v,True)
    return NativeOperationBuilder
