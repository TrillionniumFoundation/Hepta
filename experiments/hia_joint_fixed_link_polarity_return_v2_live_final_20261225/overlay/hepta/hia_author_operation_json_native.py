"""Explicit selected original-author ordered operation JSON fragment leaf."""
import json,struct
from pathlib import Path
from hashlib import sha256
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
SOURCE=Path(__file__).with_name('hia_author_operation_json.hepta')
SCHEMA='hepta.hia.author-operation-json.v1'
SOURCE_SHA256='7c7071501e71f854b8af51b91da5b0b8c061ba246f3d5cea4d41c28c234c799b'
IMAGE_SHA256='ecd2face64738bea422adaa6a0296ac7a6c249f0e8f964b8ea8f6a819d7edbf4'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
IMAGE_NAME='native-author-operation-json.image.bin'
MAGIC=int.from_bytes(b'HIAOPJ01','little');RECORD=int.from_bytes(b'HIAOPO01','little')
def sha(b):return sha256(b).hexdigest()
def require(ok,reason):
    if not ok:raise ValueError('native author operation JSON: '+reason)
def _admit(manifest,manifest_sha256):
    require(type(manifest_sha256) is str and len(manifest_sha256)==64 and all(c in '0123456789abcdef' for c in manifest_sha256),'exact manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==manifest_sha256,'manifest identity differs')
    value=json.loads(raw.decode('utf8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    require(type(value) is dict and value==expected and value['matching_current_cold'] is False,'exact manifest tuple differs')
    require(sha(regular_bytes(SOURCE,1<<20))==SOURCE_SHA256,'source identity differs')
    image=regular_bytes(p.parent/IMAGE_NAME,1<<20);require(sha(image)==IMAGE_SHA256,'image identity differs')
    return raw,image
class AuthorOperationJsonImage:
    """Live callback receives actual guarded HIAOPO01 bytes, never re-encoded JSON."""
    def __init__(self,*,manifest,manifest_sha256):
        self.manifest=manifest;self.manifest_sha256=manifest_sha256;self._owner=None;self._used=False;self._complete=False;self.records=[];self.fragments={};self._ordinals={}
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
    def _call_packet(self,packet):
        return _invoke(self._owner,self._image,packet,513,32)
    def observe(self,builder,event,ordinal,record_bytes):
        require(self._owner is not None and type(record_bytes) is bytes and 104<=len(record_bytes)<=360,'actual native record extent')
        magic,ver,emit,block,hist,opcode,result,typ,n,key,kind,sign,value=struct.unpack_from('<13Q',record_bytes)
        fn=builder.node.name;bid=builder.block['id']
        require(ordinal==self._ordinals.get(fn,0),'complete original per-function event order')
        require((magic,ver,emit,block,hist,result)==(RECORD,1,1-event['reuse'],int(bid[1:])+1,ordinal+1,event['result_id']) and len(record_bytes)==104+16*n,'actual original memo event/output context')
        opaque=target=0
        if emit and opcode==50:
            # Resolve the existing original native memo relay's static opaque
            # spelling to the actual already-materialized B1 function ordinal.
            # No host operation record or JSON serialization is input.
            keys={v:k for k,v in builder._native_relay.keys.items()};strings={v:k for k,v in builder._native_relay.strings.items()}
            require(key==3 and keys.get(key)=='function' and kind==3 and sign==0 and value in strings,'actual opaque call binding')
            spelling=strings[value]
            require(type(spelling) is str and spelling.startswith('f') and spelling[1:].isascii() and spelling[1:].isdigit() and spelling=='f'+str(int(spelling[1:])),'exact original target spelling')
            target=int(spelling[1:]);require(1<=target<=125 and spelling in builder.names.values(),'actual B1 original function mapping')
            opaque=value
        packet=struct.pack('<4Q',MAGIC,1,opaque,target)+record_bytes
        status,out,w=self._call_packet(packet)
        require(w==b'\x6b'*32,'workspace changed')
        if status in (0xffffffff,0xfffffffe):
            require(out==b'\xa5'*513,'native refusal changed output');raise ValueError('selected operation JSON native refusal '+str(status))
        require(0<=status<=513 and out[status:]==b'\xa5'*(513-status),'exact native byte extent')
        fragment=out[:status]
        if emit:
            require(status>0,'emitted operation fragment required')
            self.fragments.setdefault((fn,bid),[]).append(fragment)
        else:require(status==0,'reuse must emit no row')
        self.records.append({'coordinate':len(self.records),'function':fn,'block':bid,'memo_ordinal':ordinal,'packet_sha256':sha(packet),'native_return':status,'actual_output_sha256':sha(fragment),'output_bytes':status,'output_cap':513,'prior_actual_record_sha256':sha(record_bytes)})
        self._ordinals[fn]=ordinal+1
    def receipt(self):
        require(self._complete and self._owner is None,'completed selection required')
        return {'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'manifest_sha256':sha(self._raw),'records':self.records,'actual_events':len(self.records),'actual_emitted_fragments':sum(len(v) for v in self.fragments.values()),'actual_reuse_no_row':sum(r['output_bytes']==0 for r in self.records),'memo_decision_recomputed':False,'matching_current_cold':False,'default_changed':False}
