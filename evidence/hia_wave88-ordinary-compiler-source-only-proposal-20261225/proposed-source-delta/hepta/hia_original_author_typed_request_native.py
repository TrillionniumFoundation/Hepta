"""Private explicit original author mode0/mode2; no general frontend or default."""
import ast,json,struct
from pathlib import Path
from hashlib import sha256
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from . import hia_original_author_signature_table_frame as sigwire,hia_original_author_typed_request_frame as wire
from . import hia_author_expression_plan_native as oldsemantic,hia_author_expression_plan_frame as oldframe
from .hia_original_author_span_tape_native import _OriginalExpressionV2Span
from .hia_original_author_source_native import _canonical_tokens
from . import hia_original_author_serializer_frame as sw
from .hia_original_author_expression_route_native import state
from .hia_author_residual_expression_native import typename

HERE=Path(__file__).parent
COMPILER='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
SPECS={
    0:('hepta.hia.original-author-expression-signature-table.mode0','hia_original_author_signature_table.hepta','95f2d6263d659a19151f483d69db23ade4a6116574e1f95e8e6c2110670288f1','ec0388bd498312ed4f7b1e74517aac8989717f1ffc66bd41f889e2a859e6255c','native-original-author-signature-table.image.bin','f89dce688b345727999dcdc03e2b8156a3a367795ffb7ed9d8f310d8c2027773',63280,'03a0d29808bd777e3dba28d696020a25739e091b1a626866297753feb4fe4aee'),
    2:('hepta.hia.original-author-expression-typed-request.mode2','hia_original_author_typed_request.hepta','74dd01aa73b9104adfc5d7ba6d78e1389ac2559b92391008c07b2c451c6ae4ff','354678af1496dd8dcff7869b3e21f1e20dc11722d28092c5ef5dae73a3e0a880','native-original-author-typed-request.image.bin','653ddca0a6bd4b711fa1e6a48139f2af1a9d3bd14a0f04039e96fd44079212be',157064,'7ce347ed6e1e2d146ba8bf6e717e676e1c61695050ff240781ca3d0e3e890a23'),
}
def sha(b):return sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError('native original typed request: '+msg)
def manifest_value(mode):
    schema,source,source_pin,core,image,image_pin,size,report=SPECS[mode]
    return {'schema':schema,'source_sha256':source_pin,'core_sha256':core,'image_path':image,'image_sha256':image_pin,'compiler_sha256':COMPILER,'historical_cold_sha256':COLD,'standalone_report_raw_sha256':report,'matching_current_cold':False}
def _admit(mode,manifest,digest):
    require(type(mode)is int and mode in SPECS,'fixed private mode')
    require(type(digest)is str and len(digest)==64 and all(c in '0123456789abcdef' for c in digest),'exact manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==digest,'manifest digest differs')
    actual=json.loads(raw.decode('utf8'),object_pairs_hook=_unique_manifest_pairs)
    require(actual==manifest_value(mode) and actual['matching_current_cold'] is False,'exact fixed manifest tuple differs')
    _,source,source_pin,_,image,image_pin,size,_=SPECS[mode]
    require(sha(regular_bytes(HERE/source,wire.MAX))==source_pin,'fixed mode source differs')
    image_raw=regular_bytes(p.parent/image,wire.MAX);require(len(image_raw)==size and sha(image_raw)==image_pin,'fixed mode image differs')
    return raw,image_raw
class _OriginalTypedRequest:
    """Fresh invocation-local native mode0 signature and mode2 projection owners."""
    def __init__(self,signature_manifest,signature_digest,typed_manifest,typed_digest):
        self.pairs={0:(signature_manifest,signature_digest),2:(typed_manifest,typed_digest)}
        self.admitted={m:_admit(m,*p) for m,p in self.pairs.items()}
        self.owners={};self.used=False;self.complete=False;self.origin=None;self.table=None;self.table_record=None
        self.table_witness=False;self.router=None;self.records=[];self.seen=set()
    def __enter__(self):
        require(not self.used,'one private owner invocation only');self.used=True
        try:
            for m,(raw,image) in self.admitted.items():
                owner=NativeHiaJsonImage(image,SPECS[m][5]);self.owners[m]=owner
                owner._bind_manifest_source(SPECS[m][2]);owner.admitted_manifest_sha256=sha(raw)
        except BaseException:
            for owner in self.owners.values():owner._mapping.close()
            self.owners.clear();raise
        return self
    def __exit__(self,kind,error,tb):
        for owner in self.owners.values():owner._mapping.close()
        self.owners.clear()
        if kind is None:
            require(self.table_witness and self.router is not None and len(self.records)==len(self.seen)==4068,'complete actual original projection inventory')
            require(sum(r['target_slot']>0 for r in self.records)==1772 and sum(r['actual_frame_kind']==3 and r['target_slot']==0 for r in self.records)==307,'complete actual formal/builtin target inventory')
            require([r['visit'] for r in self.records]==self.router.semantic_postorder,'exact actual semantic postorder')
            require(all(_admit(m,*p)==self.admitted[m] for m,p in self.pairs.items()),'fixed pair changed')
            self.complete=True
    def capture_table(self,source,lex,header):
        require(set(self.owners)=={0,2} and self.origin is None and self.table is None,'one actual captured native header table')
        require(all(type(x)is bytes for x in (source,lex,header)),'immutable native source and descriptor inputs')
        # Exact unchanged custody/framing from standalone actual mode0.
        packet=sigwire.frame(source,lex,header);require(len(packet)==200330,'actual complete original mode0 packet extent')
        image=self.admitted[0][1];status,out,work=_invoke(self.owners[0],image,packet,sigwire.OUTPUT+17,16)
        if status==sigwire.FAIL:
            require(out==b'\xa5'*(sigwire.OUTPUT+17) and work==b'\x6b'*16,'transactional mode0 refusal')
            raise ValueError('native original typed request: signature table refused')
        require(status==sigwire.OUTPUT and out[status:]==b'\xa5'*17 and work==b'\x6b'*16,'mode0 status/output/tail/workspace')
        table=out[:status];require(struct.unpack_from('<8Q',table)==(wire.MAGIC,1,0,126,224,0,0,0),'actual native signature table geometry')
        self.origin=(source,lex,header);self.table=table
        self.table_record={'packet_bytes':len(packet),'packet_sha256':sha(packet),'actual_output_hex':table.hex(),'actual_output_sha256':sha(table),'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(work),'status':status,'output_capacity':len(out),'workspace_capacity':len(work)}
    def witness_table(self,names,signatures,header_rows):
        require(self.origin is not None and self.table is not None and not self.table_witness,'mode0 output before independent old header table')
        require(sigwire.expected_after_native(names,signatures,header_rows)==self.table,'independent original signature table differs')
        self.table_witness=True
    def bind_router(self,router):
        require(self.table_witness and self.router is None and router.bound and router.module.origin is not None,'current native mode0 plus mode1 binding')
        require(all(a is b for a,b in zip(self.origin,router.module.origin,strict=True)) and router.source is self.origin[0],'fresh same invocation header/lex/source identity')
        self.router=router
    def project(self,b,router,visit,node,args):
        require(self.table_witness and set(self.owners)=={0,2} and router is self.router and router.bound and router.owner is not None,'actual active native mode0/mode1/mode2')
        require(type(visit)is int and router.active and router.active[-1]==visit and 0<=visit<len(router.records) and visit not in self.seen and len(self.records)<4068,'unique active selected semantic visit')
        r=router.records[visit];coord=tuple(r['coordinate'])
        require(r['visit']==visit and r['native_kind'] in (3,4,6) and router.reverse.get(coord) is node and router.span.objects.get(id(node)) is node,'actual selected strong descriptor')
        request,result,label=router.roots[coord[:2]]
        require(label==r['root_label']=='original:'+b.node.name+':'+str(coord[1]) and router.source is self.origin[0] and all(a is b0 for a,b0 in zip(self.origin,router.module.origin,strict=True)),'same current selected caller/source')
        require(type(self.table)is bytes and len(self.table)==sigwire.OUTPUT and sha(self.table)==self.table_record['actual_output_sha256'],'actual mode0 output unchanged')
        require(type(args)is list and type(b.serial)is int and 0<b.serial<=wire.SSA_BOUND,'actual child collection and Builder serial')
        order=r['native_ordered_child_ordinals'];visits=r['actual_direct_child_visits'];values=r['actual_direct_child_results']
        require(len(args)==len(order)==len(visits)==len(values) and r['actual_direct_child_ordinals']==order and len(set(order))==len(order) and len(set(visits))==len(visits),'complete ordered distinct native child visit vector')
        children=[]
        for ordinal,child_visit,arg,returned in zip(order,visits,args,values,strict=True):
            require(type(child_visit)is int and visit<child_visit<len(router.records),'actual nested child visit extent')
            child=router.records[child_visit]
            require(child['visit']==child_visit and child['parent']==visit and child['coordinate']==[*coord[:2],ordinal] and child['coordinate']!=r['coordinate'] and 'after' in child and child.get('result')==returned,'actual completed child identity/result')
            require(type(arg)is tuple and len(arg)==2 and all(type(x)is str for x in arg) and list(arg)==returned,'actual returned typed child operand')
            v,t=arg;require(v.startswith('v') and v[1:].isascii() and v[1:].isdigit() and v=='v'+str(int(v[1:])) and t in wire.TYPE_NAMES and type(child['after']['serial']) is int and 0<=int(v[1:])<child['after']['serial']<=b.serial,'actual returned SSA slot below original Builder serial')
            children.append((ordinal,v,t))
        mode1=bytes.fromhex(r['actual_output_hex']);require(len(mode1)==192 and sha(mode1)==r['actual_output_sha256'],'actual retained mode1 output bytes')
        before=state(b);packet=wire.frame(*coord,request,result,self.origin[0],mode1,self.table,children);image=self.admitted[2][1]
        status,out,work=_invoke(self.owners[2],image,packet,473,16)
        if status==wire.FAIL:
            require(out==b'\xa5'*473 and work==b'\x6b'*16,'transactional mode2 refusal')
            raise ValueError('native original typed request: selected mode2 projection refused')
        require(status==wire.OUT and out[status:]==b'\xa5'*17 and work==b'\x6b'*16 and state(b)==before,'actual mode2 status/tail/workspace/caller state')
        raw=out[:status];target,frame=wire.decode(raw,coord)
        rec={'visit':visit,'coordinate':list(coord),'semantic_postorder':len(self.records),'actual_mode1_sha256':sha(mode1),'actual_mode0_table_sha256':sha(self.table),'actual_returned_child_rows':[list(c) for c in children],'actual_builder_serial':b.serial,'packet_bytes':len(packet),'packet_sha256':sha(packet),'actual_native_output_hex':raw.hex(),'actual_native_output_sha256':sha(raw),'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(work),'actual_status':status,'target_slot':target,'actual_selected_frame_sha256':sha(frame),'actual_frame_kind':struct.unpack_from('<Q',frame,8)[0]}
        return target,frame,rec
    def finish(self,router,rec,semantic_raw,semantic_out,work):
        visit=rec['visit'];require(router is self.router and router.active[-1]==visit and visit not in self.seen and rec['semantic_postorder']==len(self.records),'selected mode2 single semantic completion')
        self.seen.add(visit);self.records.append({**rec,'actual_semantic_output_hex':semantic_raw.hex(),'actual_semantic_output_full_sha256':sha(semantic_out),'actual_semantic_workspace_sha256':sha(work),'actual_semantic_status':184,'independent_original_frame_exact_after_native':True,'native_projected_frame_direct_semantic_input':True})
    def receipt(self):
        require(self.complete and not self.owners,'completed original mode2 owner')
        return {'schema':'hepta.hia.original-author-expression-typed-request-live.v1','manifest_sha256':{str(m):sha(v[0]) for m,v in self.admitted.items()},'source_sha256':{str(m):SPECS[m][2] for m in SPECS},'image_sha256':{str(m):SPECS[m][5] for m in SPECS},'core_sha256':{str(m):SPECS[m][3] for m in SPECS},'actual_mode0_table':self.table_record,'actual_mode2_records':self.records,'actual_live_selected_semantic_count':len(self.records),'actual_formal_calls':sum(r['target_slot']>0 for r in self.records),'actual_builtin_calls':sum(r['actual_frame_kind']==3 and r['target_slot']==0 for r in self.records),'hosted_typed_HIAEXP01_selected_frame_remains':False,'hosted_independent_old_frame_witness_retained':True,'hosted_Builder_signature_environment_and_effect_materialization_remains':True,'unchanged_semantic_kernel_and_return_v2':True,'matching_current_cold':False,'runtime_execution':False,'default_changed':False}

class _OriginalExpressionV2SpanTyped(_OriginalExpressionV2Span):
    """Only new explicit mode uses actual native mode2 bytes as original semantic input."""
    def plan_projected(self,b,router,visit,node,args,callee,typed_owner):
        scope=b.node.name;tokens,event=self.span_tape.selected_event(node,scope,self.residual_bindings)
        raw,before=_canonical_tokens(self.native,tokens)
        # Existing independent original span token witness is not the typed request.
        require(tokens==tuple(sw.neutral_ast_tokens(node)),'independent original event-before AST witness differs')
        target,packet,rec=typed_owner.project(b,router,visit,node,args)
        # Exact unchanged original semantic kernel/owner/ABI, no call to hosted frame.
        require(self._owner is not None and type(scope)is str and bool(scope),'active original semantic scope')
        status,out,w=oldsemantic._invoke(self._owner,self._image,packet,192,16)
        if status==oldsemantic.INVALID:
            require(out==b'\xa5'*192 and w==b'\x6b'*16,'nontransactional old semantic refusal')
            raise ValueError('selected author expression plan native refusal')
        require(status==oldframe.OUTPUT and out[oldframe.OUTPUT:]==b'\xa5'*8 and w==b'\x6b'*16,'selected old native semantic extent')
        semantic_raw=out[:oldframe.OUTPUT];plan=oldframe.decode(semantic_raw);require(len(plan[3])==len(args),'selected old semantic output arity')
        # Independent old typed request strictly after both actual native outputs.
        require(oldsemantic.frame(node,args,b.signatures)==packet,'independent original typed frame differs')
        require((plan[0]=='call')==(target>0),'selected native formal target/old semantic call relation')
        if target:
            require(callee is not None and type(callee)is ast.Name and b.names[callee.id]=='f'+str(target-1),'independent original formal target differs')
        self._events.append({'scope':scope,'ast':ast.dump(node,include_attributes=True),'arg_ids_types':list(args),'frame_hex':packet.hex(),'receipt_hex':semantic_raw.hex(),'plan':plan})
        tokens_after,event_after=self.span_tape.selected_event(node,scope,self.residual_bindings)
        require(tokens_after==tokens and event_after==event,'actual immutable native descriptor selection changed')
        after,after_chunks=_canonical_tokens(self.native,tokens_after)
        require(tokens_after==tuple(sw.neutral_ast_tokens(node)),'independent original event-after AST witness differs')
        require(raw==after and before==after_chunks,'original author expression canonical changed')
        self.native_records.append({'scope':scope,'coordinate':len(self.native_records),'canonical_ast_sha256':sha(raw),'canonical_ast_bytes':len(raw),'native_serializer_chunks':before})
        self.span_tape.record_event(node,event,raw,after,before,after_chunks)
        typed_owner.finish(router,rec,semantic_raw,out,w)
        return plan,target

def make_typed_request_builder(base,expr,residual,polarity,router,typed_owner):
    """Only selected typed projection changes; original mode1 direct effect order remains."""
    class TypedRequestBuilder(base):
        def expr(self,e):
            visit,kind,children,callee=router.begin(self,e)
            if kind in (3,4,6):
                args=[self.expr(x) for x in children]
                before=len(expr._events)
                (op,t,post,casts),target=expr.plan_projected(self,router,visit,e,args,callee,typed_owner)
                router.semantic(visit,expr,before)
                converted=[self.op('int.cast',[a],dest,mode='wrap') if dest is not None else a for a,dest in zip(args,casts)]
                attrs={'function':'f'+str(target-1)} if op=='call' else {}
                value=self.op(op,converted,t,**attrs)
                value=self.op('int.cast',[value],post,mode='wrap') if post is not None else value
                return router.finish(self,visit,value)
            (action,value,typ,count),actual_residual_output,context=residual.plan_with_output(self,e)
            if action==1:
                require(kind==1 and not children,'native route/name action mismatch')
                return router.finish(self,visit,('v'+str(value-1),typename(typ)))
            if action==2:
                require(kind==2 and not children,'native route/constant action mismatch')
                return router.finish(self,visit,self.c(bool(value) if typ==5 else value,typename(typ)))
            require(kind==5 and count==len(children) and action in(3,4),'native route/BoolOp action mismatch')
            if action==3:
                val=self.expr(children[0])
                for other in children[1:]:val=self.op('bool.and' if typ==6 else 'bool.or',[val,self.expr(other)],'bool')
                return router.finish(self,visit,val)
            val=self.expr(children[0])
            for tail_index,tail in enumerate(children[1:],1):
                original=dict(self.env);key='shortcircuit'+str(self.serial);original[key]=val
                keys=list(original);calc,cen=self.fresh(original);done,denv=self.fresh(original)
                condition,yes,no=polarity.plan(self,context,actual_residual_output,val,calc,done,tail_index)
                self.block['term']=self.branch_term(condition,yes,no,original)
                self.block,self.env=calc,cen;self.env[key]=self.expr(tail);self.jump(done,self.env,keys)
                self.block,self.env=done,denv;val=self.env.pop(key)
            return router.finish(self,visit,val)
    return TypedRequestBuilder


def _make_w83_typed_request_builder(base,expr,residual,polarity,router,typed_owner,obs):
    """Only selected typed projection changes; original mode1 direct effect order remains."""
    class TypedRequestBuilder(base):
        def expr(self,e):
            visit,kind,children,callee=router.begin(self,e)
            if kind in (3,4,6):
                args=[self.expr(x) for x in children]
                before=len(expr._events)
                (op,t,post,casts),target=expr.plan_projected(self,router,visit,e,args,callee,typed_owner)
                router.semantic(visit,expr,before)
                converted=[self.op('int.cast',[a],dest,mode='wrap') if dest is not None else a for a,dest in zip(args,casts)]
                attrs={'function':'f'+str(target-1)} if op=='call' else {}
                value=self.op(op,converted,t,**attrs)
                value=self.op('int.cast',[value],post,mode='wrap') if post is not None else value
                return router.finish(self,visit,value)
            (action,value,typ,count),actual_residual_output,context=residual.plan_with_output(self,e)
            if action==1:
                require(kind==1 and not children,'native route/name action mismatch')
                return router.finish(self,visit,('v'+str(value-1),typename(typ)))
            if action==2:
                require(kind==2 and not children,'native route/constant action mismatch')
                return router.finish(self,visit,self.c(bool(value) if typ==5 else value,typename(typ)))
            require(kind==5 and count==len(children) and action in(3,4),'native route/BoolOp action mismatch')
            if action==3:
                val=self.expr(children[0])
                for other in children[1:]:val=self.op('bool.and' if typ==6 else 'bool.or',[val,self.expr(other)],'bool')
                return router.finish(self,visit,val)
            val=self.expr(children[0])
            for tail_index,tail in enumerate(children[1:],1):
                original=dict(self.env);key='shortcircuit'+str(self.serial)
                with obs.shadow_event(self,original,key,val,visit,tail_index):
                    original[key]=val
                keys=list(original);calc,cen=self.fresh(original);done,denv=self.fresh(original)
                condition,yes,no=polarity.plan(self,context,actual_residual_output,val,calc,done,tail_index)
                self.block['term']=self.branch_term(condition,yes,no,original)
                with obs.switch_event(9,self,calc,cen,visit=visit,tail=tail_index):
                    self.block,self.env=calc,cen
                _rhs=self.expr(tail);_env=self.env
                with obs.store_event(10,self,_env,key,_rhs,visit=visit,tail=tail_index):
                    _env[key]=_rhs
                self.jump(done,self.env,keys)
                with obs.switch_event(11,self,done,denv,visit=visit,tail=tail_index):
                    self.block,self.env=done,denv
                _env=self.env;_pop=_env.pop
                with obs.pop_event(self,_env,key,visit,tail_index,lambda:val):
                    val=_pop(key)
            return router.finish(self,visit,val)
    return TypedRequestBuilder


def _make_w85_typed_request_builder(base,expr,residual,polarity,router,typed_owner,obs,mutation):
    """Only selected typed projection changes; original mode1 direct effect order remains."""
    class TypedRequestBuilder(base):
        def expr(self,e):
            visit,kind,children,callee=router.begin(self,e)
            if kind in (3,4,6):
                args=[self.expr(x) for x in children]
                before=len(expr._events)
                (op,t,post,casts),target=expr.plan_projected(self,router,visit,e,args,callee,typed_owner)
                router.semantic(visit,expr,before)
                converted=[self.op('int.cast',[a],dest,mode='wrap') if dest is not None else a for a,dest in zip(args,casts)]
                attrs={'function':'f'+str(target-1)} if op=='call' else {}
                value=self.op(op,converted,t,**attrs)
                value=self.op('int.cast',[value],post,mode='wrap') if post is not None else value
                return router.finish(self,visit,value)
            (action,value,typ,count),actual_residual_output,context=residual.plan_with_output(self,e)
            if action==1:
                require(kind==1 and not children,'native route/name action mismatch')
                return router.finish(self,visit,('v'+str(value-1),typename(typ)))
            if action==2:
                require(kind==2 and not children,'native route/constant action mismatch')
                return router.finish(self,visit,self.c(bool(value) if typ==5 else value,typename(typ)))
            require(kind==5 and count==len(children) and action in(3,4),'native route/BoolOp action mismatch')
            if action==3:
                val=self.expr(children[0])
                for other in children[1:]:val=self.op('bool.and' if typ==6 else 'bool.or',[val,self.expr(other)],'bool')
                return router.finish(self,visit,val)
            val=self.expr(children[0])
            for tail_index,tail in enumerate(children[1:],1):
                original=dict(self.env);key='shortcircuit'+str(self.serial)
                with obs.shadow_event(self,original,key,val,visit,tail_index):
                    mutation.mutate(8,self,original,key,val,visit=visit,tail=tail_index)
                keys=list(original);calc,cen=self.fresh(original);done,denv=self.fresh(original)
                condition,yes,no=polarity.plan(self,context,actual_residual_output,val,calc,done,tail_index)
                self.block['term']=self.branch_term(condition,yes,no,original)
                with obs.switch_event(9,self,calc,cen,visit=visit,tail=tail_index):
                    self.block,self.env=calc,cen
                _rhs=self.expr(tail);_env=self.env
                with obs.store_event(10,self,_env,key,_rhs,visit=visit,tail=tail_index):
                    mutation.mutate(10,self,_env,key,_rhs,visit=visit,tail=tail_index)
                self.jump(done,self.env,keys)
                with obs.switch_event(11,self,done,denv,visit=visit,tail=tail_index):
                    self.block,self.env=done,denv
                _env=self.env;_pop=_env.pop
                with obs.pop_event(self,_env,key,visit,tail_index,lambda:val):
                    val=mutation.mutate(12,self,_env,key,None,visit=visit,tail=tail_index,pop=_pop)
            return router.finish(self,visit,val)
    return TypedRequestBuilder
