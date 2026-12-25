"""Explicit developer static residual author expression action owner (HIAREX02)."""
from __future__ import annotations
import ctypes,json,struct
from hashlib import sha256
from pathlib import Path
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
SOURCE=Path(__file__).with_name('hia_author_residual_expression.hepta')
SCHEMA='hepta.hia.author-residual-expression-action.v2'
SOURCE_SHA256='42d5eb98e2660c2be26f414c2a871d14b4923255e504757f92aac0f83cf7d34e'
IMAGE_SHA256='579f7d6a3557da688e2bf5da6938cf64cb5f6aff7bbf900f3c3b3497e2d2e4d3'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
IMAGE_NAME='native-author-residual-expression.image.bin'
MAGIC=int.from_bytes(b'HIAREX02','little');OUT=int.from_bytes(b'HIAREO02','little')
GUARD=bytes(range(32));INVALID=0xffffffff;LIMIT=0xfffffffe
TYPE_NAMES=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit');TYPES={k:i+1 for i,k in enumerate(TYPE_NAMES)}
def sha(b):return sha256(b).hexdigest()
def require(ok,reason):
    if not ok:raise ValueError('native author residual expression: '+reason)
def _admit(manifest,manifest_sha256):
    require(type(manifest_sha256) is str and len(manifest_sha256)==64 and all(c in '0123456789abcdef' for c in manifest_sha256),'exact manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==manifest_sha256,'manifest digest differs')
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,
              'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    require(type(value) is dict and value==expected and value['matching_current_cold'] is False,'exact manifest tuple differs')
    require(sha(regular_bytes(SOURCE,1<<20))==SOURCE_SHA256,'source identity differs')
    image=regular_bytes(p.parent/IMAGE_NAME,1<<20);require(sha(image)==IMAGE_SHA256,'image identity differs')
    return raw,image
def slot(name):
    require(type(name) is str and name.startswith('v') and name[1:].isascii() and name[1:].isdigit() and name=='v'+str(int(name[1:])),'exact numeric SSA name')
    return int(name[1:])+1
def typename(code):
    require(1<=code<=16,'numeric type code');return TYPE_NAMES[code-1]
class AuthorResidualExpressionImage:
    def __init__(self,*,manifest,manifest_sha256,receiver,totality_bindings,totality_flags):
        require(type(receiver) is dict and set(receiver)=={'source','token_count','source_size','refs'} and len(receiver['refs'])==15575,'closed qualified native descriptor receiver')
        require(type(totality_flags) is bytes or type(totality_flags) is bytearray,'native flag bytes required')
        self.manifest=manifest;self.manifest_sha256=manifest_sha256
        self.receiver=receiver;self.totality_bindings=totality_bindings;self.totality_flags=bytes(totality_flags)
        self._used=False;self._complete=False;self._owner=None;self.records=[]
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
            require(_admit(self.manifest,self.manifest_sha256)==(self._raw,self._image),'pin changed during execution')
            self._complete=True
    def plan(self,builder,e):
        # Legacy trace and return contract: direct actual totality query here.
        prepared=self._prepare(builder,e);kind,total=prepared[6:8];flag=2
        if kind==5:
            # Preserve the direct calling-frame contract of this explicit API.
            decision=builder.total_scalar_expression(e)
            require(type(decision) is bool and int(decision)==self.totality_flags[total-1],'native totality binding differs')
            flag=int(decision)
        result,_,_=self._execute(builder,e,prepared,flag)
        return result
    def plan_with_output(self,builder,e):
        """Actual current invocation bytes and immutable original descriptor binding."""
        # This selected API must not enter legacy plan, even for BoolOp.
        prepared=self._prepare(builder,e);kind,total=prepared[6:8];flag=2
        if kind==5:
            # Preserve the direct calling-frame contract of this explicit API.
            decision=builder.total_scalar_expression(e)
            require(type(decision) is bool and int(decision)==self.totality_flags[total-1],'native totality binding differs')
            flag=int(decision)
        return self._execute(builder,e,prepared,flag)
    def _prepare(self,builder,e):
        """Neutral original descriptor/environment custody before owner query."""
        require(self._owner is not None and id(e) in self.receiver['refs'],'live actual native descriptor required')
        fn,stmt,node,nodes,desc,token=self.receiver['refs'][id(e)]
        require(fn==builder.node.name and len(desc)==256 and len(token)==32,'actual original descriptor scope differs')
        kind=struct.unpack_from('<Q',desc)[0];total=self.totality_bindings[id(e)]
        key=0;ids={};env=[]
        # Neutral complete ordered input, including aliases. This binding is
        # local to the frame and never mutates existing layout-owner identities.
        for name,(value,typ) in builder.env.items():
            require(name not in ids,'duplicate env key')
            ids[name]=len(ids)+1;env.append((ids[name],slot(value),TYPES[typ]))
        if kind==1:
            span=struct.unpack_from('<Q',token,8)[0]
            start,end=span&0xffffffff,span>>32
            name=self.receiver['source'][start:end].decode('ascii')
            require(name==e.id,'native lexical name/materialized identity mismatch')
            if name not in ids:ids[name]=len(ids)+1
            key=ids[name]
        return fn,stmt,node,nodes,desc,token,kind,total,key,env
    def _execute(self,builder,e,prepared,flag):
        """One native owner invocation and unchanged result validation/receipt."""
        fn,stmt,node,nodes,desc,token,kind,total,key,env=prepared
        packet=struct.pack('<11Q',MAGIC,2,node,total,flag,key,builder.serial+1,len(env),self.receiver['token_count'],self.receiver['source_size'],nodes)+desc+token+b''.join(struct.pack('<3Q',*r) for r in env)
        initial=(packet,b'\xa5'*81,b'\x6b'*32)
        bs=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in initial];addr=[ctypes.addressof(b)+32 for b in bs]
        require(ctypes.string_at(self._owner._image_address,len(self._image))==self._image,'loaded bytes differ before entry')
        status=int(self._owner._entry(addr[0],len(packet),addr[1],81,addr[2],32))
        require(ctypes.string_at(self._owner._image_address,len(self._image))==self._image,'loaded bytes differ after entry')
        actual=[bytes(b.raw[:-1]) for b in bs];require(all(x[:32]==GUARD and x[-32:]==GUARD for x in actual),'outer guards changed')
        s,out,w=(x[32:-32] for x in actual);require(s==packet and w==initial[2],'input/workspace changed')
        if status in (INVALID,LIMIT):
            require(out==initial[1],'native refusal changed output')
            raise ValueError('selected residual expression native refusal '+str(status))
        require(status==64 and out[64:]==initial[1][64:],'exact native output extent')
        magic,ver,action,nd,ti,value,typ,count=struct.unpack_from('<8Q',out)
        require((magic,ver,nd,ti)==(OUT,2,node,total),'native result binding differs')
        require(action in (1,2,3,4),'unknown residual action')
        if action==1:require(kind==1 and count==0 and 1<=value<builder.serial+1 and 1<=typ<=16,'lookup result geometry')
        elif action==2:require(kind==2 and count==0 and (typ==1 or typ==5 and value<=1),'static constant result geometry')
        else:require(kind==5 and value==0 and typ in (6,7) and count==len(e.values),'static BoolOp result geometry')
        self.records.append({'function':fn,'statement_row':stmt,'node':node,'totality_node':total,'kind':kind,'action':action,
          'query_flag':flag,'frame_sha256':sha(packet),'actual_output_sha256':sha(out[:64]),'workspace_sha256':sha(w),'native_return':status})
        return (action,value,typ,count),bytes(out[:64]),(fn,stmt,node,total)
    def receipt(self):
        require(self._complete and self._owner is None,'completed owner required')
        counts={k:sum(r['action']==k for r in self.records) for k in (1,2,3,4)}
        return {'schema':'hepta.hia.author-residual-expression-action-live.v2','manifest_sha256':sha(self._raw),'source_sha256':SOURCE_SHA256,
          'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,
          'events':self.records,'counts':counts,'native_visits':len(self.records),'native_totality_queries':counts[3]+counts[4],
          'runtime_condition_evaluated':False,'default_changed':False,'matching_current_cold':False}
def make_residual_expression_author_builder(base,owner):
    """Only former residual Name/Constant/BoolOp owner; existing selected expr outside."""
    class ResidualExpressionBuilder(base):
        def expr(self,e):
            action,value,typ,count=owner.plan(self,e)
            if action==1:return ('v'+str(value-1),typename(typ))
            if action==2:return self.c(bool(value) if typ==5 else value,typename(typ))
            if action==3:
                val=self.expr(e.values[0])
                for other in e.values[1:]:
                    val=self.op('bool.and' if typ==6 else 'bool.or',[val,self.expr(other)],'bool')
                return val
            if action!=4:raise ValueError('unknown residual author action')
            val=self.expr(e.values[0])
            for tail in e.values[1:]:
                original=dict(self.env);key='shortcircuit'+str(self.serial);original[key]=val
                keys=list(original)
                calc,cen=self.fresh(original);done,denv=self.fresh(original)
                self.block['term']=self.branch_term(val[0],calc if typ==6 else done,done if typ==6 else calc,original)
                self.block,self.env=calc,cen;self.env[key]=self.expr(tail);self.jump(done,self.env,keys)
                self.block,self.env=done,denv;val=self.env.pop(key)
            return val
    return ResidualExpressionBuilder
