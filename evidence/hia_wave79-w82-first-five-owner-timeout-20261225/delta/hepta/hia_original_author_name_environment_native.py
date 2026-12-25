"""Explicit closed original developer author Name binding; no mutable env ownership."""
from __future__ import annotations
import json,struct
from hashlib import sha256
from pathlib import Path
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from .hia_author_residual_expression_native import AuthorResidualExpressionImage,TYPES,slot
HERE=Path(__file__).resolve().parent
SOURCE=HERE/'hia_original_author_name_environment.hepta'
SOURCE_SHA256='64c5292560eb83a1beb6d9aff51ca646d4c3de33336a3b4fdf820e821ee5ada4'
CORE_SHA256='c68f4f79a4065bf1495a4ce00e819f7b9d3f1aba61a10a3094d864dac270ace6'
IMAGE_SHA256='a4e0c44ff84a7a625c82f37eb33c4a0caf6f2cc74cd9c4329eb2383d5c56c318'
IMAGE_BYTES=28877
IMAGE_NAME='native-original-author-name-environment.image.bin'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
REPORT_SHA256='549dcbf0e634f1ec03dad33df4e36f9f868a1cad04743bae5fb0fdcf87b67d06'
INDEPENDENT_SHA256='2b80df2da3cec972eda88bb4bfdde674bebd24125f1d4240a8b29f043097403c'
ORIGINAL_SOURCE_SHA256='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71'
ORIGINAL_LEX_SHA256='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e'
ORIGINAL_HEADER_SHA256='58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b'
SCHEMA='hepta.hia.original-author-name-environment-native.v1'
MAGIC=int.from_bytes(b'HIANEV01','little');OUT=int.from_bytes(b'HIANEO01','little')
LEGACY_MAGIC=int.from_bytes(b'HIAREX02','little');LEGACY_OUT=int.from_bytes(b'HIAREO02','little')
INVALID=0xffffffff;LIMIT=0xfffffffe;MAX=1048576
def sha(b):return sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError('native original author name environment: '+msg)
def _manifest_value():
    return {'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'core_sha256':CORE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'image_bytes':IMAGE_BYTES,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':COLD_SHA256,'standalone_report_sha256':REPORT_SHA256,'standalone_independent_sha256':INDEPENDENT_SHA256,'matching_current_cold':False}
def _admit(manifest,digest):
    require(type(digest)is str and len(digest)==64 and all(c in '0123456789abcdef' for c in digest),'exact manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==digest,'manifest digest differs')
    actual=json.loads(raw.decode('utf8'),object_pairs_hook=_unique_manifest_pairs)
    require(actual==_manifest_value() and actual['matching_current_cold'] is False,'exact fixed manifest tuple differs')
    require(sha(regular_bytes(SOURCE,MAX))==SOURCE_SHA256,'fixed native source differs')
    image=regular_bytes(p.parent/IMAGE_NAME,MAX);require(len(image)==IMAGE_BYTES and sha(image)==IMAGE_SHA256,'fixed native image differs')
    return raw,image
def _pack(*v):return struct.pack('<'+'Q'*len(v),*v)
def _state(b):
    return {'block':b.block['id'],'serial':b.serial,'block_count':len(b.blocks),'ordered_env':[[k,list(v)]for k,v in b.env.items()]}
class _OriginalNameEnvironment:
    def __init__(self,manifest,digest):
        self.pair=(manifest,digest);self.admitted=_admit(*self.pair)
        self.owner=None;self.used=False;self.complete=False;self.router=None;self.origin=None;self.residual=None
        self.records=[];self.seen=set();self.pending=None
    def __enter__(self):
        require(not self.used,'one invocation only');self.used=True
        raw,image=self.admitted
        self.owner=NativeHiaJsonImage(image,IMAGE_SHA256)
        try:
            self.owner._bind_manifest_source(SOURCE_SHA256);self.owner.admitted_manifest_sha256=sha(raw)
        except BaseException:
            self.owner._mapping.close();self.owner=None;raise
        return self
    def __exit__(self,kind,error,tb):
        if self.owner is not None:self.owner._mapping.close();self.owner=None
        if kind is None:
            require(self.pending is None and self.router is not None and self.residual is not None and self.residual._owner is None and not self.router.active and len(self.router.records)==13410,'complete original live visit inventory')
            visits=[r['visit']for r in self.router.records if r['native_kind']==1]
            require(len(self.records)==len(self.seen)==len(visits)==4827 and [r['visit']for r in self.records]==visits,'complete original Name-only inventory')
            require(_admit(*self.pair)==self.admitted,'fixed tuple changed')
            self.complete=True
    def bind_router(self,router):
        require(self.owner is not None and self.router is None and router.bound and router.owner is not None and router.module.origin is not None,'current exact native route')
        source,lex,header=router.module.origin
        require(all(type(v)is bytes for v in (source,lex,header)) and (sha(source),sha(lex),sha(header))==(ORIGINAL_SOURCE_SHA256,ORIGINAL_LEX_SHA256,ORIGINAL_HEADER_SHA256),'actual fixed source lexer header identity')
        require(router.source is source and router.residual['source'] is source and router.residual['source_size']==109674 and router.residual['token_count']==32495,'same original receiver source')
        self.router=router;self.origin=(source,lex,header)
    def bind_residual(self,residual):
        require(self.owner is not None and self.router is not None and self.residual is None and type(residual)is _OriginalNameResidual and residual.name_owner is self and residual.receiver is self.router.residual and residual._owner is None,'one exact original residual instance')
        self.residual=residual
    def project(self,residual,b,e):
        router=self.router
        require(self.owner is not None and router is not None and router.bound and router.owner is not None and self.pending is None,'one active name projection')
        require(residual is self.residual and residual.receiver is router.residual and all(x is y for x,y in zip(self.origin,router.module.origin,strict=True)) and router.source is self.origin[0] and router.residual['source'] is self.origin[0],'current source/owner identity')
        require(router.active and len(self.records)<4827,'current original Name visit')
        visit=router.active[-1];require(type(visit)is int and 0<=visit<len(router.records) and visit not in self.seen,'unique active original Name')
        r=router.records[visit];coord=tuple(r['coordinate'])
        require(r['visit']==visit and r['native_kind']==1 and not r['native_ordered_child_ordinals'] and r['native_callee_ordinal']==0 and router.reverse.get(coord) is e and router.span.objects.get(id(e)) is e,'strong current Name descriptor identity')
        require(r['root_label']=='original:'+b.node.name+':'+str(coord[1]) and router.span.refs.get(id(e)) is not None,'current original function/statement scope')
        ref=router.residual['refs'].get(id(e));require(type(ref)is tuple and len(ref)==6,'current residual descriptor tuple')
        fn,stmt,node,nodes,desc,token=ref
        request,result,label=router.roots[coord[:2]]
        require(type(fn)is str and all(type(x)is int for x in (stmt,node,nodes)) and type(desc)is bytes and type(token)is bytes and label==r['root_label'] and fn==b.node.name and (stmt,node)==coord[1:] and 1<=node<=nodes<=128 and nodes==struct.unpack_from('<Q',result,8)[0],'current exact residual coordinate')
        require(len(desc)==256 and desc==result[64+256*(node-1):64+256*node] and struct.unpack_from('<Q',desc)[0]==1 and router.span.refs[id(e)]==(coord[:2],node,sha(desc)),'actual raw Name descriptor')
        leaf=struct.unpack_from('<Q',desc,32)[0];source,lex,_=self.origin
        require(1<=leaf<32495 and len(token)==32 and token==lex[64+32*leaf:96+32*leaf] and struct.unpack_from('<Q',token)[0]==1,'actual raw lexical token')
        require(type(b.env)is dict and type(b.serial)is int and 1<=b.serial+1<=2049 and len(b.env)<=256 and r['before']==_state(b),'current ordered environment snapshot')
        require(residual._owner is not None and id(e) in residual.totality_bindings,'current original residual owner and totality binding')
        total=residual.totality_bindings[id(e)];require(type(total)is int and 1<=total<=24576,'current original totality identity')
        env=[];data=[]
        # Only neutral row order/spelling/value serialization. No source spelling
        # decode or comparison against keys and no selected old lookup here.
        for i,(name,v) in enumerate(b.env.items(),1):
            require(type(name)is str and name.isascii() and 1<=len(name)<=64 and type(v)is tuple and len(v)==2 and v[1] in TYPES,'exact neutral environment row')
            raw=name.encode('ascii');value,typ=slot(v[0]),TYPES[v[1]]
            require(1<=value<=b.serial,'live SSA row bound')
            env.append((i,value,typ));data.append(_pack(i,value,typ,len(raw))+raw+bytes(64-len(raw)))
        span=struct.unpack_from('<Q',token,8)[0];packet=_pack(MAGIC,1,*coord,nodes,b.serial+1,len(source),len(desc),len(token),len(env),96,total,32495,span,2)+desc+token+source+b''.join(data)
        require(len(packet)==110090+96*len(env),'neutral original Name packet geometry')
        status,out,w=_invoke(self.owner,self.admitted[1],packet,81,32)
        if status in (INVALID,LIMIT):
            require(out==b'\xa5'*81 and w==b'\x6b'*32,'nontransactional new selector refusal')
            raise ValueError('native original author name environment selector refusal '+str(status))
        require(status==64 and out[64:]==b'\xa5'*17 and w==b'\x6b'*32,'native selector extent/tail/workspace')
        raw=out[:64];magic,version,fs,sr,nd,key,ssa,typ=struct.unpack('<8Q',raw)
        require((magic,version,fs,sr,nd)==(OUT,1,*coord) and 1<=key<=len(env)+1,'native selected row geometry')
        if key<=len(env):
            require(env[key-1]==(key,ssa,typ),'native selected typed row witness')
        else:require((ssa,typ)==(0,0),'native absent row witness')
        prepared=(fn,stmt,node,nodes,desc,token,1,total,key,env)
        record={'visit':visit,'coordinate':list(coord),'packet_bytes':len(packet),'packet_sha256':sha(packet),'actual_native_output_hex':raw.hex(),'actual_native_output_sha256':sha(raw),'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(w),'actual_native_return':status,'current_serial_plus_one':b.serial+1,'actual_environment_count':len(env),'actual_nodes':nodes,'actual_totality_node':total,'actual_token_count':32495,'actual_source_span':span,'selected_key':key,'selected_SSA':ssa,'selected_type':typ}
        self.pending=(residual,b,e,prepared,record);return prepared
    def finish(self,residual,b,e,prepared,result,witness):
        require(self.pending is not None,'actual selector before original old native result')
        rr,bb,ee,pp,record=self.pending
        require(rr is residual and bb is b and ee is e and pp is prepared and witness==prepared,'independent old prepared frame differs')
        fn,stmt,node,nodes,desc,token,kind,total,key,env=prepared
        packet=_pack(LEGACY_MAGIC,2,node,total,2,key,b.serial+1,len(env),32495,109674,nodes)+desc+token+b''.join(_pack(*r)for r in env)
        require(residual.records and residual.records[-1]['function']==fn and residual.records[-1]['statement_row']==stmt and residual.records[-1]['node']==node and residual.records[-1]['totality_node']==total and residual.records[-1]['action']==1 and residual.records[-1]['query_flag']==2 and residual.records[-1]['frame_sha256']==sha(packet) and residual.records[-1]['actual_output_sha256']==sha(result[1]),'unchanged original residual physical receipt binding')
        require(result[0]==(1,record['selected_SSA'],record['selected_type'],0) and result[2]==(fn,stmt,node,total) and result[1]==_pack(LEGACY_OUT,2,1,node,total,record['selected_SSA'],record['selected_type'],0),'native selector versus original unchanged native result')
        visit=record['visit'];require(self.router.active[-1]==visit and self.router.records[visit]['before']==_state(b),'Name did not mutate current environment')
        record.update({'actual_old_frame_sha256':sha(packet),'actual_old_native_output_hex':result[1].hex(),'actual_old_native_output_sha256':sha(result[1]),'actual_old_receipt':residual.records[-1].copy(),'old_host_prepare_witness_after_original_native_result':True})
        self.records.append(record);self.seen.add(visit);self.pending=None
    def receipt(self):
        require(self.complete and self.owner is None,'completed invocation required')
        return {'schema':SCHEMA,'manifest_sha256':sha(self.admitted[0]),'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'core_sha256':CORE_SHA256,'standalone_report_sha256':REPORT_SHA256,'standalone_independent_sha256':INDEPENDENT_SHA256,'actual_live_name_calls':len(self.records),'actual_Names_present':sum(r['selected_key']<=r['actual_environment_count'] and r['selected_SSA']>0 for r in self.records),'actual_records':self.records,'hosted_lexical_name_lookup_selected':False,'old_independent_host_prepare_retained_after_actual_native_result':True,'old_native_residual_kernel_unchanged':True,'hosted_mutable_environment_state_remains':True,'matching_current_cold':False,'runtime_execution':False,'default_changed':False}
class _OriginalNameResidual(AuthorResidualExpressionImage):
    """Only explicit Name path changes. Non-Name and prior owner APIs unchanged."""
    def __init__(self,*,name_owner,**kw):
        super().__init__(**kw);self.name_owner=name_owner
    def plan_with_output(self,b,e):
        router=self.name_owner.router
        require(router is not None and router.active and router.owner is not None,'current explicit live expression')
        visit=router.active[-1];require(type(visit)is int and 0<=visit<len(router.records),'current explicit route visit')
        r=router.records[visit]
        if r['native_kind']!=1:return super().plan_with_output(b,e)
        prepared=self.name_owner.project(self,b,e)
        result=self._execute(b,e,prepared,2)
        # Preserve independent original lookup, only after both real native
        # calls. Old absence/refusal propagates above; no hosted fallback.
        witness=super()._prepare(b,e)
        self.name_owner.finish(self,b,e,prepared,result,witness)
        return result
