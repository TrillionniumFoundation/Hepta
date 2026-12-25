"""Explicit fixed original compiler first-pass totality data projection only."""
import ast,struct,json
from pathlib import Path
from hashlib import sha256
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from . import hia_author_totality_native as old
from . import hia_original_author_serializer_frame as sw

SOURCE=Path(__file__).with_name('hia_original_author_totality_projection.hepta')
SOURCE_PIN='24cc37c250969090a0767a16831a45782962536c4db2c13a79d47a65f69c2e32'
CORE_PIN='5c236df7201fc7e7993a04ab1099263e758753a2a7b66bb2ac2ae4557b36e31b'
IMAGE_PIN='67388dad741e74f8bde9c3e2a04f9b9dc12d729edb756be9d46b1ebbc94a8d42'
IMAGE_NAME='native-original-author-totality-projection.image.bin'
COMPILER='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
REPORT='e8cbb08fed597a3eed4a184401a897f045f188c0da08fd5b13b3275e3ae501ca'
FRAME_PIN='97aa6e5d79c87daa6a4ef37d3b57a7dc31b5051f70ed0c3003cb554fadf33309'
NAMES_PIN='2284779b104bec14683cc1ed623110998039a8396eb2a4ded74b58219ed7a155'
MAP_PIN='bd779bdace40e41a1cef6c7fae8ef25e06067e23b3aa91e7d28d62a3e52ca24a'
TOKENS_PIN='a5c0c142ed6cf9d7418b947e0a07ae40a2fb7352e7c41a851a14c619c022ae31'
OLD_MANIFEST='c4c186f3969f72df92f68d468b20b4f6d2fd3a399513bfa7a53901c9c571a2f1'
OLD_RESULT='258cb8029cf2f4a133522e16fd5f7a0f2415bb750576bec5a02942e018b7e4f8'
OLD_WORK='6712d3ceb3d250e437e445a6b879af9e2527b9b415cf301a6ad86f4b0f8cc234'
CAP=1048576;STATE=309544;OUT=686640;SCRATCH=786432;FAIL=4294967293
INPUT_MAGIC=int.from_bytes(b'HIATDP01','little');OUTPUT_MAGIC=int.from_bytes(b'HIATDO01','little')
STATE_MAGIC=3544424459677026632;GH=256
def sha(b):return sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError('native original totality projection: '+msg)
def _manifest():
    return {'schema':'hepta.hia.original-author-live-totality-projection.v1','source_sha256':SOURCE_PIN,'core_sha256':CORE_PIN,'image_path':IMAGE_NAME,'image_sha256':IMAGE_PIN,'compiler_sha256':COMPILER,'historical_cold_sha256':COLD,'standalone_report_raw_sha256':REPORT,'matching_current_cold':False}
def _admit(path,digest):
    require(type(digest)is str and len(digest)==64 and all(c in '0123456789abcdef'for c in digest),'exact manifest digest')
    p=Path(path);raw=regular_bytes(p,4096)
    require(sha(raw)==digest and json.loads(raw.decode('utf8'),object_pairs_hook=_unique_manifest_pairs)==_manifest(),'fixed manifest tuple differs')
    require(sha(regular_bytes(SOURCE,CAP))==SOURCE_PIN,'fixed source differs')
    image=regular_bytes(p.parent/IMAGE_NAME,CAP)
    require(len(image)==274360 and sha(image)==IMAGE_PIN,'fixed image differs')
    return raw,image
def outer(inner,state,seq):
    require(type(inner)is bytes and type(state)is bytes and type(seq)is int and 0<=seq<518 and (not state if seq==0 else len(state)==STATE),'exact prior opaque state')
    p=struct.pack('<16Q',INPUT_MAGIC,1,int(bool(state)),seq,len(state),len(inner),*([0]*10))+state+inner
    require(len(p)<=375208,'original fixed outer extent')
    return p
def split_response(raw):
    require(type(raw)is bytes and 128+STATE<=len(raw)<=OUT,'actual response extent')
    h=struct.unpack_from('<16Q',raw);magic,ver,seq,final,sb,rn,rb,fn,fb,mn,mb,nn,nb,hb,z,z2=h
    require((magic,ver,sb,z,z2)==(OUTPUT_MAGIC,1,STATE,0,0) and final in (0,1) and rn<=2048 and fn<=24575 and mn<=2048 and nn<=1025 and (rb,fb,mb,nb,hb)==(32*rn,8*fn,16*mn,80*nn,64*final),'actual delta header geometry')
    require(len(raw)==128+sb+rb+fb+mb+nb+hb,'actual response tail')
    p=128;parts=[]
    for n in (sb,rb,fb,mb,nb,hb):parts.append(raw[p:p+n]);p+=n
    return h,parts
def diff_runs(before,after):
    require(len(before)==len(after)==STATE,'actual state diff extent');out=[];i=0
    while i<len(after):
        if before[i]==after[i]:i+=1;continue
        j=i+1
        while j<len(after) and before[j]!=after[j]:j+=1
        out.append([i,after[i:j].hex()]);i=j
    return out
class _OriginalTotalityProjection:
    def __init__(self,manifest,digest,old_manifest,old_digest):
        self.manifest,self.digest,self.old_manifest,self.old_digest=manifest,digest,old_manifest,old_digest
        self.raw,self.image=_admit(manifest,digest)
        require(old_digest==OLD_MANIFEST,'exact unchanged totality member')
        self.oldraw,self.oldimage=old._admit(old_manifest,old_digest)
        self.owner=None;self.used=False;self.complete=False;self.phase='new'
        self.module_owner=None;self.span=None;self.module=None;self.origin=None;self.geometry={};self.strong={};self.token_expected=None
        self.state=b'';self.state_digest=sha(self.state);self.serializer=sw.State();self.batches=[];self.rows=[];self.refs=[];self.maps=[];self.names=[];self.final=b''
        self.tokens=0;self.token_bytes=0;self.token_hash=sha256();self.counts=(0,0,0,0)
        self.binding=None;self.binding_records=None;self.packet=None;self.name_table=None;self.map_table=None;self.native_names=None;self.old_calls=0;self.old_receipt=None;self.old_actual=None
    def __enter__(self):
        require(not self.used and self.phase=='new','one fixed owner')
        self.used=True;self.owner=NativeHiaJsonImage(self.image,IMAGE_PIN)
        try:self.owner._bind_manifest_source(SOURCE_PIN);self.owner.admitted_manifest_sha256=sha(self.raw)
        except BaseException:self.owner._mapping.close();self.owner=None;raise
        return self
    def __exit__(self,kind,error,tb):
        if self.owner is not None:self.owner._mapping.close();self.owner=None
        if kind is None:
            require(self.phase=='witnessed' and len(self.batches)==518 and self.old_calls==1 and len(self.binding)==15575,'complete fixed original selected projection')
            require(_admit(self.manifest,self.digest)==(self.raw,self.image) and old._admit(self.old_manifest,self.old_digest)==(self.oldraw,self.oldimage),'exact member changed')
            self.complete=True
    def _current(self):
        require(self.owner is not None and self.module_owner is not None and self.module_owner.bound_span is self.span and self.module_owner.bound_module is self.module and self.module_owner.origin is self.origin and self.span.owner is not None,'same live module/span receiver')
        require(self.span.pending is None and len(self.span.refs)==len(self.span.objects)==15575 and len(self.span.tables)==2782 and not self.span.events,'complete original descriptor receiver before Builder')
        require(set(self.span.refs)==set(self.strong)==set(self.span.objects),'complete current strong descriptor keys')
        for oid,(obj,ref)in self.strong.items():
            require(self.span.objects[oid] is obj and id(obj)==oid and self.span.refs[oid]==ref,'current exact strong descriptor identity')
    def prepare(self,module_owner,span,module,mrows,functions,roots):
        require(self.owner is not None and self.phase=='new' and module_owner.bound_span is span and module_owner.bound_module is module and not module_owner.passes and type(module_owner.origin)is tuple and len(module_owner.origin)==3 and all(type(x)is bytes for x in module_owner.origin),'fresh first module pass only')
        require(span.pending is None and not span.events and len(span.tables)==len(roots)==2782 and len(span.refs)==len(span.objects)==15575 and set(span.tables)==set(roots) and set(span.refs)==set(span.objects),'actual bounded descriptor inventory')
        starts={};geometry={};seen=set();count=0
        for tag,slot,_,_ in mrows:
            if tag!=7:count+=1;continue
            for kind,a,r,_ in functions[slot]:
                if kind!=6:count+=1;continue
                coord=(a,r);require(coord not in seen and coord in roots,'unique native root splice');seen.add(coord)
                tokens,lo,hi=roots[coord];decoded,result,rt,tape_sha=span.tables[coord]
                require(tokens is decoded[0] and (lo,hi)==decoded[1][rt-1]==(2,len(tokens)-1),'exact native root token range')
                for j,(u,v)in enumerate(decoded[1],1):
                    q=count+u-lo;c=(*coord,j)
                    require(lo<=u<v<=hi and q not in starts and c not in geometry,'unique native descriptor global token start')
                    desc=result[64+256*(j-1):64+256*j]
                    require(len(desc)==256,'actual parser row extent')
                    starts[q]=c;geometry[c]=(q,sha(desc),tape_sha)
                count+=hi-lo
        require(seen==set(roots) and count==1059457 and len(starts)==len(geometry)==15575,'complete actual native splice geometry')
        strong={};seen_coords=set()
        for oid,ref in span.refs.items():
            coord,j,d=ref;c=(*coord,j)
            require(type(oid)is int and id(span.objects[oid])==oid and c in geometry and c not in seen_coords and d==geometry[c][1],'actual parser strong object/descriptor identity')
            strong[oid]=(span.objects[oid],ref);seen_coords.add(c)
        require(seen_coords==set(geometry),'complete strong descriptor coverage')
        self.module_owner,self.span,self.module=module_owner,span,module;self.origin=module_owner.origin;self.strong=strong;self.geometry=geometry;self.token_expected=count;self.phase='prepared'
    def observe(self,inner,serializer_raw,receipt):
        require(self.phase=='prepared' and self.owner is not None and len(self.batches)<518,'fresh first-pass next chunk')
        seq=len(self.batches);require(type(inner)is bytes and 64<len(inner)<=65536 and type(serializer_raw)is bytes and type(receipt)is dict,'actual original serializer packet/receipt')
        magic,nt,d,t,r,final,k,z=struct.unpack_from('<8Q',inner)
        require((magic,d,t,r,k,z)==(sw.MAGIC,self.serializer.depth,self.serializer.top,self.serializer.root,seq,0) and 1<=nt<=2048 and final==int(seq==517),'actual serializer sequence/terminal')
        ns,payload=sw.decode(serializer_raw,self.serializer,nt,bool(final))
        expected={'prior_state':[d,t,r,seq],'packet_sha256':sha(inner),'actual_receipt_sha256':sha(serializer_raw),'actual_payload_sha256':sha(payload),'next_state':[ns.depth,ns.top,ns.root,ns.sequence]}
        require(receipt==expected and self.state_digest==sha(self.state) and self.serializer.sequence==seq,'current actual serializer receipt and opaque native state')
        p=outer(inner,self.state,seq);status,out,work=_invoke(self.owner,self.image,p,OUT,SCRATCH)
        if status==FAIL:
            require(out==b'\xa5'*OUT and work==b'\x6b'*SCRATCH,'normal refusal changed output or scratch')
            raise ValueError('native original totality projection: fixed native stream refusal')
        require(128+STATE<=status<=OUT and out[status:]==b'\xa5'*(OUT-status) and work==b'\x6b'*SCRATCH,'actual projection output tail/scratch')
        h,parts=split_response(out[:status]);state,rd,fd,md,nd,fh=parts
        require((h[2],h[3])==(seq,final) and not self.final,'actual sequence/final delta')
        newcounts=tuple(a+b for a,b in zip(self.counts,(h[5],h[7],h[9],h[11]),strict=True));rc,fc,mc,nc=newcounts;newtokens=self.tokens+nt
        sm,sv,nseq,nnt,nr,nf,nn,gd,sd,pending,root,funcs,mapcount,sfinal=struct.unpack_from('<14Q',state)
        require(gd<=512 and sd<=129 and pending<=24575 and (sm,sv,nseq,nnt,nr,nf,nn,mapcount,sfinal)==(STATE_MAGIC,1,seq+1,newtokens,rc,fc,nc-1,mc,final),'actual native state counters')
        top=struct.unpack_from('<Q',state,GH+64*(gd-1)+8)[0]&1 if gd else 0
        require([gd,top,root,nseq]==expected['next_state'] and newtokens<=1059457 and rc<=22413 and fc<=22412 and mc<=22413 and nc<=287,'actual serializer/state alignment')
        row={'sequence':seq,'inner_packet_sha256':sha(inner),'actual_original_serializer_receipt_sha256':sha(serializer_raw),'packet_sha256':sha(p),'packet_bytes':len(p),'prior_state_sha256':self.state_digest,'status':status,'actual_output_header_hex':out[:128].hex(),'actual_state_sha256':sha(state),'actual_state_diff_runs':diff_runs(self.state or bytes(STATE),state),'actual_rows_hex':rd.hex(),'actual_refs_hex':fd.hex(),'actual_map_hex':md.hex(),'actual_names_hex':nd.hex(),'actual_final_header_hex':fh.hex(),'actual_output_sha256':sha(out[:status]),'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(work),'capacity':OUT,'workspace':SCRATCH,'guards_input_workspace_tail_exact':True}
        self.state=state;self.state_digest=sha(state);self.serializer=ns;self.batches.append(row);self.counts=newcounts
        self.rows.append(rd);self.refs.append(fd);self.maps.append(md);self.names.append(nd);self.final=fh
        self.tokens=newtokens;self.token_bytes+=len(inner)-64;self.token_hash.update(inner[64:])
    def seal(self):
        require(self.phase=='prepared' and len(self.batches)==518 and self.serializer==sw.State(0,0,2,518) and self.tokens==self.token_expected==1059457 and self.token_bytes==27035319 and self.token_hash.hexdigest()==TOKENS_PIN and self.counts==(22413,22412,22413,287) and len(self.final)==64,'complete authentic native stream only')
        self._current()
        packet=self.final+b''.join(self.rows)+b''.join(self.refs);name_table=b''.join(self.names);mapping=b''.join(self.maps)
        require(len(packet)==896576 and sha(packet)==FRAME_PIN and sha(name_table)==NAMES_PIN and sha(mapping)==MAP_PIN and struct.unpack('<8Q',self.final)==(old.MAGIC,22413,22412,286,22413,0,0,0),'exact native final frame/name/map')
        native_names=[]
        for i,n,b in struct.iter_unpack('<2Q64s',name_table):
            require(i==len(native_names) and n<=64 and not any(b[n:])and (i==0)==(n==0),'native name table extent')
            native_names.append(b[:n].decode('ascii'))
        nm={}
        for start,idx in struct.iter_unpack('<2Q',mapping):
            require(start not in nm and start<self.tokens and 1<=idx<=22413,'native map geometry');nm[start]=idx
        require(len(nm)==len(set(nm.values()))==22413 and len(native_names)==len(set(native_names))==287,'complete unique native map/names')
        binding={};records=[]
        for oid,(obj,ref)in self.strong.items():
            coord,j,d=ref;c=(*coord,j);start,desc,tape=self.geometry[c];require(d==desc and start in nm,'exact native descriptor start mapping')
            idx=nm[start];binding[oid]=idx;records.append({'coordinate':list(c),'global_token_start':start,'native_postorder_id':idx,'actual_descriptor_sha256':desc,'actual_span_tape_sha256':tape})
        require(len(binding)==len(set(binding.values()))==len(records)==15575,'complete native descriptor binding')
        self.packet,self.name_table,self.map_table,self.native_names=packet,name_table,mapping,native_names
        self.binding=binding;self.binding_records=sorted(records,key=lambda r:r['global_token_start']);self.phase='sealed'
    def plan(self,module):
        require(self.phase=='sealed' and self.old_calls==0 and module is self.module,'complete native seal and same module before old kernel')
        self._current()
        require(len(self.module_owner.passes)==1 and _admit(self.manifest,self.digest)==(self.raw,self.image) and old._admit(self.old_manifest,self.old_digest)==(self.oldraw,self.oldimage),'first original canonical pass and fixed members')
        packet=self.packet;names=self.native_names;before=ast.dump(module,include_attributes=False).encode();n,e,m,root=struct.unpack_from('<4Q',packet,8);size=32+n+m+1;work=n+m+1
        owner=NativeHiaJsonImage(self.oldimage,old.IMAGE_SHA256)
        self.old_calls=1;self.phase='old-called'
        try:
            owner._bind_manifest_source(old.SOURCE_SHA256);owner.admitted_manifest_sha256=sha(self.oldraw)
            status,out,workspace=old._invoke(owner,self.oldimage,packet,size+17,work+24)
            if status==old.INVALID:
                require(out==b'\xa5'*(size+17) and workspace==b'\x6b'*(work+24),'old totality nontransactional refusal')
                raise ValueError('native original totality projection: selected old kernel refusal')
            require(status==size and out[size:]==b'\xa5'*17 and workspace[work:]==b'\x6b'*24,'selected old totality result geometry')
        finally:owner._mapping.close()
        actual=out[:size];magic,nn,mm,rounds=struct.unpack_from('<4Q',actual);flags=actual[32:32+n];members=actual[32+n:]
        require((magic,nn,mm)==(old.MAGIC,n,m) and 1<=rounds<=len(module.body)+1 and all(v in (0,1,2,4,8,16)for v in flags) and all(v in (0,1)for v in members) and members[0]==0 and workspace[:work]==flags+members,'old totality mask/round/workspace')
        require(sha(actual)==OLD_RESULT and sha(workspace)==OLD_WORK,'exact unchanged old kernel result')
        self.old_actual={'actual_status':status,'actual_output_hex':actual.hex(),'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(workspace),'actual_image_sha256':sha(self.oldimage),'actual_manifest_sha256':sha(self.oldraw)}
        total=frozenset(name for name,v in zip(names,members,strict=True)if v)
        require(total<={v.name for v in module.body if type(v)is ast.FunctionDef},'old membership outside top-level function domain')
        # Independent original hosted frame only after actual native old kernel.
        witness,witness_names,objects,ids,_,_=old.frame(module)
        require(witness==packet and witness_names==names and all(ids.get(oid)==idx and objects[idx-1]is self.strong[oid][0]for oid,idx in self.binding.items()),'independent original frame/names/descriptor bindings')
        witness_by_coordinate={(*ref[0],ref[1]):ids[oid]for oid,(_,ref)in self.strong.items()}
        for row in self.binding_records:row['independent_old_witness_id']=witness_by_coordinate[tuple(row['coordinate'])]
        require(ast.dump(module,include_attributes=False).encode()==before and old._admit(self.old_manifest,self.old_digest)==(self.oldraw,self.oldimage),'original module/admitted input changed')
        receipt={'schema':'hepta.hia.author-totality-plan.v1','status':'SCOPED_NATIVE_AUTHOR_TOTALITY','manifest_sha256':sha(self.oldraw),'source_sha256':old.SOURCE_SHA256,'core_sha256':old.CORE_SHA256,'image_sha256':old.IMAGE_SHA256,'compiler_sha256':old.COMPILER_SHA256,'historical_cold_sha256':old.HISTORICAL_COLD_SHA256,'module_ast_sha256':sha(before),'frame_sha256':sha(packet),'frame_bytes':len(packet),'node_count':n,'child_refs':e,'identifier_count':m,'result_sha256':sha(actual),'workspace_sha256':sha(workspace),'native_return':status,'actual_membership':sorted(total),'actual_flags_counts':{str(k):flags.count(k)for k in (0,1,2,4,8,16)},'fixed_point_rounds':rounds,'native_entry_observed':True,'hosted_totality_recomputed':False,'matching_current_cold':False,'default_changed':False,'runtime_authority':False}
        self.old_receipt=receipt;self.phase='witnessed'
        return total,flags,self.binding,receipt
    def receipt(self):
        require(self.complete and self.owner is None and len(self.module_owner.passes)==2,'complete original explicit totality projection')
        return {'schema':'hepta.hia.original-author-live-totality-projection.v1','manifest_sha256':sha(self.raw),'source_sha256':SOURCE_PIN,'core_sha256':CORE_PIN,'image_sha256':IMAGE_PIN,'standalone_report_raw_sha256':REPORT,'actual_batches':self.batches,'actual_native_frame_sha256':sha(self.packet),'actual_native_names_sha256':sha(self.name_table),'actual_native_map_sha256':sha(self.map_table),'actual_descriptor_bindings':self.binding_records,'actual_old_kernel':self.old_actual,'actual_old_totality_receipt':self.old_receipt,'actual_original_serializer_passes':2,'actual_projector_first_pass_only':True,'actual_old_kernel_invocations':self.old_calls,'original_full_AST_frame_independent_after_old_kernel':True,'hosted_totality_frame_selected':False,'other_hosted_AST_and_Builder_effect_materialization_remains':True,'matching_current_cold':False,'default_changed':False,'runtime_execution':False}
