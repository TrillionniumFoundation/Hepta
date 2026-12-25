"""Private fixed original expression route (HIAEXI01 mode1); selected semantic kernel unchanged."""
import ast,json,struct
from collections import Counter
from pathlib import Path
from hashlib import sha256
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from .hia_original_author_source_native import SOURCE_SHA256,LEX_SHA256,HEADER_SHA256
from . import hia_original_author_expression_frame as ex,hia_original_author_expression_route_frame as wire
from .hia_author_residual_expression_native import typename
SOURCE=Path(__file__).with_name('hia_original_author_expression_route.hepta')
SCHEMA='hepta.hia.original-author-expression-pre-recursion-route.mode1'
SOURCE_PIN='8a8e3af40300e3dd2f3982a87ad5c861f67dc11d576fc13cc3f021b3259557b6'
CORE_PIN='44e7a73ac1aa162d1737a915403f873ee2567412ff4c8fc90a59914e1a1f9d4a'
IMAGE_PIN='de1a7c4a837223e2f7d1c6e5af9ba818b2033291e44c1f8867f06b016e388540'
COMPILER_PIN='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD_PIN='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
REPORT_PIN='8877cffbf521beac0b2e8a91c5f793144609959d26907e86b3ff6447d6d042a1'
IMAGE_NAME='native-original-author-expression-route.image.bin'
COUNTS={1:4827,2:4253,3:884,4:1105,5:262,6:2079}
def sha(b):return sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError('native original expression route: '+msg)
def _manifest():
    return {'schema':SCHEMA,'source_sha256':SOURCE_PIN,'core_sha256':CORE_PIN,'image_path':IMAGE_NAME,'image_sha256':IMAGE_PIN,'compiler_sha256':COMPILER_PIN,'historical_cold_sha256':COLD_PIN,'standalone_report_raw_sha256':REPORT_PIN,'matching_current_cold':False}
def _admit(manifest,digest):
    require(type(digest)is str and len(digest)==64 and all(c in '0123456789abcdef' for c in digest),'exact manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==digest,'manifest digest')
    actual=json.loads(raw.decode('utf8'),object_pairs_hook=_unique_manifest_pairs)
    require(actual==_manifest() and actual['matching_current_cold'] is False,'exact fixed manifest tuple')
    require(sha(regular_bytes(SOURCE,wire.CAP))==SOURCE_PIN,'fixed source')
    image=regular_bytes(p.parent/IMAGE_NAME,wire.CAP);require(len(image)==101964 and sha(image)==IMAGE_PIN,'fixed image')
    return raw,image
def state(b):
    return {'block':b.block['id'],'serial':b.serial,'block_count':len(b.blocks),'ordered_env':[[k,list(v)] for k,v in b.env.items()]}
def scalar(v):
    if v is None:return None
    require(type(v)is tuple and len(v)==2 and all(type(x)is str for x in v),'actual typed SSA relay')
    return list(v)
class _OriginalExpressionRoute:
    """One private live invocation-local mapping; no generic expression selector."""
    def __init__(self,manifest,digest):
        self.manifest,self.digest=manifest,digest;self.raw,self.image=_admit(manifest,digest)
        self.owner=None;self.used=False;self.complete=False;self.bound=False
        self.roots={};self.reverse={};self.records=[];self.active=[];self.seen=set()
        self.semantic_postorder=[];self.span=None;self.module=None;self.residual=None;self.source=None
    def __enter__(self):
        require(not self.used,'fixed owner already used');self.used=True
        self.owner=NativeHiaJsonImage(self.image,IMAGE_PIN)
        try:self.owner._bind_manifest_source(SOURCE_PIN);self.owner.admitted_manifest_sha256=sha(self.raw)
        except BaseException:self.owner._mapping.close();self.owner=None;raise
        return self
    def __exit__(self,kind,error,tb):
        if self.owner is not None:self.owner._mapping.close();self.owner=None
        if kind is None:
            require(self.bound and not self.active and len(self.records)==len(self.seen)==13410 and Counter(r['native_kind'] for r in self.records)==COUNTS and len(self.semantic_postorder)==4068,'complete actual ordered original visit inventory')
            require(all('after' in r and r['actual_direct_child_ordinals']==r['native_ordered_child_ordinals'] for r in self.records),'complete actual native child relay')
            require(_admit(self.manifest,self.digest)==(self.raw,self.image),'fixed owner changed')
            self.complete=True
    def bind(self,span,module,residual):
        require(self.owner is not None and not self.bound and span.owner is not None and module.owner is not None,'same invocation fresh native owners required')
        require(module.bound_span is span and module.origin is not None and len(module.passes)==2 and len(module.statements)==126,'same exact completed module tape binding before Builder')
        source,lex,header=module.origin
        require((sha(source),sha(lex),sha(header))==(SOURCE_SHA256,LEX_SHA256,HEADER_SHA256),'exact original native descriptor capture')
        require(len(span.tables)==len(span.records)==2782 and len(span.refs)==len(span.objects)==15575 and not span.events,'complete native original parser inventory before Builder')
        require(type(residual)is dict and residual['source'] is source and len(residual['refs'])==15575,'same fresh residual descriptor receiver')
        rec={tuple(r['coordinate']):r for r in span.records};require(len(rec)==2782 and set(rec)==set(span.tables),'exact original root coordinates')
        for coord,(decoded,result,rt,tape_sha) in span.tables.items():
            slot,stmt=coord;sr=module.statements[slot][1];n=struct.unpack_from('<Q',sr,8)[0];require(1<=stmt<=n,'actual original statement row')
            r=struct.unpack_from('<16Q',sr,64+128*(stmt-1));k,x,y=r[0],r[3],r[4]
            require(1<=k<=5 and 1<=x<=y and y-x<128,'actual expression bearing statement')
            request=ex.frame(lex[64+32*x:64+32*(y+1)],x,len(source));a=rec[coord]
            require(sha(request)==a['actual_original_parser_request_sha256'] and sha(result)==a['fresh_original_parser_result_sha256'] and rt==a['root_ordinal'] and tape_sha==a['actual_tape_sha256'],'same actual original parser inputs')
            self.roots[coord]=(request,result,a['label'])
        for oid,(coord,ordinal,digest) in span.refs.items():
            obj=span.objects[oid];require(id(obj)==oid and oid in residual['refs'],'same actual original descriptor object')
            f,stmt,ord2,n,desc,_=residual['refs'][oid];request,result,label=self.roots[coord]
            require(label=='original:'+f+':'+str(stmt) and coord[1]==stmt and ordinal==ord2 and n==struct.unpack_from('<Q',result,8)[0] and desc==result[64+256*(ordinal-1):64+256*ordinal] and sha(desc)==digest,'same exact object-to-native descriptor binding')
            key=(*coord,ordinal);require(key not in self.reverse,'unique original descriptor identity');self.reverse[key]=obj
        require(len(self.reverse)==15575,'complete strong object identity map')
        self.span,self.module,self.residual,self.source=span,module,residual,source;self.bound=True
    def begin(self,b,e):
        require(self.owner is not None and self.bound and len(self.records)<13410 and id(e) not in self.seen,'exact one original live expression visit')
        oid=id(e);require(oid in self.span.refs and self.span.objects.get(oid) is e,'actual parser materializer object only')
        coord,ordinal,digest=self.span.refs[oid];key=(*coord,ordinal);require(self.reverse.get(key) is e,'strong reverse identity binding')
        request,result,label=self.roots[coord];require(label=='original:'+b.node.name+':'+str(coord[1]) and sha(result[64+256*(ordinal-1):64+256*ordinal])==digest,'native original expression owner scope')
        # Recheck the current same-invocation residual receiver before each
        # actual native entry: a bind-time match alone is insufficient.
        source,lex,_=self.module.origin
        require(source is self.source and self.residual['source'] is source and self.residual['source_size']==len(source) and self.residual['token_count']==32495 and oid in self.residual['refs'],'current original receiver custody')
        actual_desc=result[64+256*(ordinal-1):64+256*ordinal]
        current=self.residual['refs'][oid]
        require(type(current)is tuple and len(current)==6,'current residual descriptor tuple exact geometry')
        f,stmt,ord2,n,desc,token=current
        require(type(f)is str and type(stmt)is int and type(ord2)is int and type(n)is int and type(desc)is bytes and type(token)is bytes,'current residual descriptor tuple exact types')
        leaf=struct.unpack_from('<Q',actual_desc,32)[0]
        expected_token=lex[64+32*leaf:64+32*(leaf+1)] if leaf else bytes(32)
        require(f==b.node.name and label=='original:'+f+':'+str(stmt) and stmt==coord[1] and ord2==ordinal and n==struct.unpack_from('<Q',result,8)[0] and desc==actual_desc and sha(desc)==digest and token==expected_token,'current live residual descriptor/coordinate/lex token differs')
        # Parent vector is actual previous native output. Reject a forged or
        # out-of-order recursive request before native entry; do not append
        # visit/child arrays until the new output has been accepted.
        parent=self.active[-1] if self.active else None
        if parent is not None:
            p=self.records[parent];j=len(p['actual_direct_child_visits'])
            require(len(p['actual_direct_child_results'])==j and tuple(p['coordinate'][:2])==coord and j<len(p['native_ordered_child_ordinals']) and ordinal==p['native_ordered_child_ordinals'][j],'actual next recursive child must equal native vector before entry')
        before=state(b);packet=wire.frame(*coord,ordinal,request,result,self.source)
        status,out,work=_invoke(self.owner,self.image,packet,209,16)
        if status==wire.FAIL:
            require(out==b'\xa5'*209 and work==b'\x6b'*16,'transactional native refusal')
            raise ValueError('native original expression route: fixed visit refused')
        require(status==192 and out[192:]==b'\xa5'*17 and work==b'\x6b'*16,'native route extent/guard/tail')
        raw=out[:192];f,s,i,k,callee,ordinals=wire.decode(raw)
        require((f,s,i)==key and state(b)==before,'native route input coordinate/state')
        # Actual selected ordered vector; strong object identity lookup only.
        children=tuple(self.reverse[(*coord,j)] for j in ordinals)
        target=self.reverse[(*coord,callee)] if callee else None
        # Old AST relation is checked only after native output and selected
        # vector relay. Neither type nor field equality chooses selected data.
        expected_type=(ast.Name,ast.Constant,ast.BinOp,ast.Compare,ast.BoolOp,ast.Call)[k-1]
        require(type(e)is expected_type,'independent AST route kind differs')
        if k in (1,2):witness=()
        elif k==3:witness=(e.left,e.right)
        elif k==4:
            require(len(e.ops)==len(e.comparators)==1,'independent compare arity witness');witness=(e.left,e.comparators[0])
        elif k==5:witness=tuple(e.values)
        else:
            require(type(e.func)is ast.Name and not e.keywords and target is e.func,'independent actual callee identity witness');witness=tuple(e.args)
        require(len(witness)==len(children) and all(x is y for x,y in zip(witness,children,strict=True)),'independent old AST child order differs')
        visit=len(self.records)
        require((self.active[-1] if self.active else None)==parent,'native route parent stack unchanged')
        if parent is not None:
            p['actual_direct_child_visits'].append(visit);p['actual_direct_child_ordinals'].append(ordinal)
        self.seen.add(oid);self.active.append(visit)
        self.records.append({'visit':visit,'parent':parent,'coordinate':list(key),'root_label':label,'native_kind':k,'native_callee_ordinal':callee,'native_ordered_child_ordinals':list(ordinals),'actual_direct_child_visits':[],'actual_direct_child_ordinals':[],'actual_direct_child_results':[],'before':before,'packet_sha256':sha(packet),'packet_bytes':len(packet),'actual_output_hex':raw.hex(),'actual_output_sha256':sha(raw),'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(work),'output_capacity':209,'workspace_capacity':16,'status':status,'independent_old_AST_relation_exact':True,'native_selected_vector_before_any_child_recursion':True})
        return visit,k,children,target
    def semantic(self,visit,owner,index):
        require(self.active[-1]==visit and self.records[visit]['native_kind'] in (3,4,6) and index==len(self.semantic_postorder) and len(owner._events)==index+1,'one unchanged selected semantic postorder')
        self.records[visit]['old_native_semantic_plan_index']=index;self.semantic_postorder.append(visit)
    def finish(self,b,visit,result):
        require(self.active and self.active[-1]==visit,'exact original recursive return')
        r=self.records[visit];require(r['actual_direct_child_ordinals']==r['native_ordered_child_ordinals'] and len(r['actual_direct_child_results'])==len(r['actual_direct_child_ordinals']),'exact native ordered child completion')
        value=scalar(result);r['result']=value;r['after']=state(b);self.active.pop()
        if r['parent'] is not None:
            parent=self.records[r['parent']];require(self.active[-1]==r['parent'] and parent['actual_direct_child_visits'][len(parent['actual_direct_child_results'])]==visit,'exact recursive typed-return order')
            parent['actual_direct_child_results'].append(value)
        return result
    def receipt(self):
        require(self.complete and self.owner is None,'completed original native route owner')
        return {'schema':SCHEMA,'manifest_sha256':sha(self.raw),'source_sha256':SOURCE_PIN,'core_sha256':CORE_PIN,'image_sha256':IMAGE_PIN,'compiler_sha256':COMPILER_PIN,'historical_cold_sha256':COLD_PIN,'standalone_report_raw_sha256':REPORT_PIN,'actual_live_visits':len(self.records),'actual_selected_semantic_postorder_count':len(self.semantic_postorder),'actual_live_route_kind_counts':dict(Counter(r['native_kind'] for r in self.records)),'actual_semantic_postorder':self.semantic_postorder,'actual_live_route_records':self.records,'native_pre_recursion_selected':True,'hosted_typed_HIAEXP01_frame_remains':True,'hosted_Builder_effect_materialization_remains':True,'independent_old_AST_witness_retained':True,'matching_current_cold':False,'runtime_execution':False,'default_changed':False}
def make_routed_expression_builder(base,expr,residual,polarity,router):
    """New explicit mode only; old native semantic frame and original lazy effects."""
    class RoutedExpressionBuilder(base):
        def expr(self,e):
            visit,kind,children,callee=router.begin(self,e)
            if kind in (3,4,6):
                args=[self.expr(x) for x in children]
                before=len(expr._events)
                op,t,post,casts=expr.plan(e,args,self.signatures,self.node.name)
                router.semantic(visit,expr,before)
                converted=[self.op('int.cast',[a],dest,mode='wrap') if dest is not None else a for a,dest in zip(args,casts)]
                # Original typed semantic input/callee spelling remains until
                # mode2; the selected callee object came from mode1.
                attrs={'function':self.names[callee.id]} if op=='call' else {}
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
            # Original short-circuit static CFG effect materialization; each
            # chosen child only entered at its original point.
            val=self.expr(children[0])
            for tail_index,tail in enumerate(children[1:],1):
                original=dict(self.env);key='shortcircuit'+str(self.serial);original[key]=val
                keys=list(original);calc,cen=self.fresh(original);done,denv=self.fresh(original)
                condition,yes,no=polarity.plan(self,context,actual_residual_output,val,calc,done,tail_index)
                self.block['term']=self.branch_term(condition,yes,no,original)
                self.block,self.env=calc,cen;self.env[key]=self.expr(tail);self.jump(done,self.env,keys)
                self.block,self.env=done,denv;val=self.env.pop(key)
            return router.finish(self,visit,val)
    return RoutedExpressionBuilder
