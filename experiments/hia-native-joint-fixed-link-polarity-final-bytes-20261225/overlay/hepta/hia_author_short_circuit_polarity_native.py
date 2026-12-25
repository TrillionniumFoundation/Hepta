"""Distinct explicit original static short-circuit role selection, not runtime evaluation."""
from __future__ import annotations
import ctypes,json,struct
from hashlib import sha256
from pathlib import Path
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_layout_frame import numeric,TYPES
from .hia_author_residual_expression_native import typename
SOURCE=Path(__file__).with_name('hia_author_short_circuit_polarity.hepta')
SOURCE_SHA256='e9f03b28b60d3d30652086237efa6aec3b244065ea9359c29e0beebd2b0009c0'
IMAGE_SHA256='658a8c93a016093fe633639c50e696af0edadddad9901d113e6d9f8e0536998c'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
SCHEMA='hepta.hia.author-short-circuit-polarity.v1'
IMAGE_NAME='native-author-short-circuit-polarity.image.bin'
MAGIC=int.from_bytes(b'HIABRP01','little');OUT=int.from_bytes(b'HIABRO01','little')
GUARD=bytes(range(32));INVALID=0xffffffff;LIMIT=0xfffffffe
def sha(b):return sha256(b).hexdigest()
def require(ok,reason):
    if not ok:raise ValueError('native original static short-circuit polarity: '+reason)
def _admit(manifest,manifest_sha256):
    require(type(manifest_sha256) is str and len(manifest_sha256)==64 and all(c in '0123456789abcdef' for c in manifest_sha256),'exact manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==manifest_sha256,'manifest digest differs')
    val=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,
              'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    require(type(val) is dict and val==expected and val['matching_current_cold'] is False,'exact manifest tuple differs')
    require(sha(regular_bytes(SOURCE,1<<20))==SOURCE_SHA256,'exact source bytes differ')
    image=regular_bytes(p.parent/IMAGE_NAME,1<<20);require(sha(image)==IMAGE_SHA256,'exact image bytes differ')
    return raw,image
class AuthorShortCircuitPolarityImage:
    """Per-call actual residual output; no old decision cache or runtime truth value."""
    def __init__(self,*,manifest,manifest_sha256):
        self.manifest=manifest;self.manifest_sha256=manifest_sha256
        self._used=False;self._complete=False;self._owner=None;self.records=[];self._coordinates=set()
    def __enter__(self):
        require(not self._used,'single explicit owner scope')
        self._raw,self._image=_admit(self.manifest,self.manifest_sha256)
        self._owner=NativeHiaJsonImage(self._image,IMAGE_SHA256);self._used=True
        try:self._owner._bind_manifest_source(SOURCE_SHA256);self._owner.admitted_manifest_sha256=sha(self._raw)
        except BaseException:self._owner._mapping.close();self._owner=None;raise
        return self
    def __exit__(self,kind,error,tb):
        if self._owner is not None:self._owner._mapping.close();self._owner=None
        if kind is None:
            require(_admit(self.manifest,self.manifest_sha256)==(self._raw,self._image),'pins changed during actual owner scope')
            self._complete=True
    def plan(self,builder,context,actual_residual_output,condition,calc,done,tail):
        require(self._owner is not None and type(actual_residual_output) is bytes and len(actual_residual_output)==64,'current actual residual bytes required')
        require(type(context) is tuple and len(context)==4,'explicit original descriptor binding')
        fn,statement,node,total=context
        require(fn==builder.node.name and all(type(v) is int and v>0 for v in (statement,node,total,tail)),'exact original descriptor coordinate')
        coordinate=(fn,statement,node,total,tail);require(coordinate not in self._coordinates,'duplicate live branch coordinate')
        condition_slot=numeric(condition[0],'v');ctype=TYPES[condition[1]]
        calc_id=numeric(calc['id'],'b');done_id=numeric(done['id'],'b')
        # Role IDs in actual fresh creation order, deliberately not polarity order.
        source=numeric(builder.block['id'],'b');nxt=builder.serial+1;blocks=len(builder.blocks)
        packet=struct.pack('<12Q',MAGIC,1,source,condition_slot,ctype,nxt,blocks,calc_id,done_id,tail,node,total)+actual_residual_output
        initial=(packet,b'\xa5'*81,b'\x6b'*32)
        bs=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in initial];addr=[ctypes.addressof(b)+32 for b in bs]
        require(ctypes.string_at(self._owner._image_address,len(self._image))==self._image,'loaded image differs before entry')
        status=int(self._owner._entry(addr[0],len(packet),addr[1],81,addr[2],32))
        require(ctypes.string_at(self._owner._image_address,len(self._image))==self._image,'loaded image differs after entry')
        actual=[bytes(b.raw[:-1]) for b in bs];require(all(x[:32]==GUARD and x[-32:]==GUARD for x in actual),'outer memory guards changed')
        s,out,w=(x[32:-32] for x in actual);require(s==packet and w==initial[2],'input/workspace changed')
        if status in (INVALID,LIMIT):
            require(out==initial[1],'native refusal wrote output')
            raise ValueError('selected short-circuit polarity native refusal '+str(status))
        require(status==64 and out[64:]==initial[1][64:],'exact native result extent')
        magic,ver,nd,ti,tail_after,cond,yes,no=struct.unpack_from('<8Q',out)
        require((magic,ver,nd,ti,tail_after,cond)==(OUT,1,node,total,tail,condition_slot),'native result context/condition changed')
        require(yes!=no and {yes,no}=={calc_id,done_id},'native result roles differ from actual live roles')
        # Mechanical output-ID lookup: no Python operator-dependent ordering.
        roles={calc_id:calc,done_id:done}
        self._coordinates.add(coordinate);self.records.append({'function':fn,'statement_row':statement,'node':node,'totality_node':total,'tail_index':tail,'source_block':builder.block['id'],'condition':condition[0],'calc_role':calc['id'],'done_role':done['id'],'actual_residual_output_hex':actual_residual_output.hex(),'actual_residual_output_sha256':sha(actual_residual_output),'frame_hex':packet.hex(),'frame_sha256':sha(packet),'actual_output_hex':out[:64].hex(),'actual_output_sha256':sha(out[:64]),'workspace_sha256':sha(w),'native_return':status,'selected_then':roles[yes]['id'],'selected_else':roles[no]['id']})
        return 'v'+str(cond-1),roles[yes],roles[no]
    def receipt(self):
        require(self._complete and self._owner is None,'completed owner required')
        return {'schema':'hepta.hia.author-short-circuit-polarity-live.v1','manifest_sha256':sha(self._raw),'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'events':self.records,'native_calls':len(self.records),'static_polarity_decided_by_native':True,'condition_identity_relayed':True,'actual_residual_output_bytes_relayed':True,'runtime_condition_evaluated':False,'default_changed':False,'matching_current_cold':False}
def make_residual_expression_polarity_author_builder(base,owner,polarity):
    """Same original selected residual actions; 111 role choices now native."""
    class SelectedPolarityBuilder(base):
        def expr(self,e):
            (action,value,typ,count),actual_residual_output,context=owner.plan_with_output(self,e)
            if action==1:return ('v'+str(value-1),typename(typ))
            if action==2:return self.c(bool(value) if typ==5 else value,typename(typ))
            if action==3:
                val=self.expr(e.values[0])
                for other in e.values[1:]:
                    val=self.op('bool.and' if typ==6 else 'bool.or',[val,self.expr(other)],'bool')
                return val
            if action!=4:raise ValueError('unknown selected residual author action')
            # The immutable actual output/context belongs to this stack frame,
            # even while recursive calls obtain their own independent outputs.
            val=self.expr(e.values[0])
            for tail_index,tail in enumerate(e.values[1:],1):
                original=dict(self.env);key='shortcircuit'+str(self.serial);original[key]=val
                keys=list(original)
                calc,cen=self.fresh(original);done,denv=self.fresh(original)
                condition,yes,no=polarity.plan(self,context,actual_residual_output,val,calc,done,tail_index)
                self.block['term']=self.branch_term(condition,yes,no,original)
                self.block,self.env=calc,cen;self.env[key]=self.expr(tail);self.jump(done,self.env,keys)
                self.block,self.env=done,denv;val=self.env.pop(key)
            return val
    return SelectedPolarityBuilder
