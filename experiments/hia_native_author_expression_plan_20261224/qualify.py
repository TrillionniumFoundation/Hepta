"""Actual narrow pure author plan qualification; source prep until CPU released."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,ctypes,gzip,hashlib,json,struct,sys
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from frame import frame,decode,INPUT,OUTPUT,MAGIC,TYPES,TYPE_NAMES,OP_NAMES
R,D,S,IMAGE=map(lambda a:Path(a).resolve(),sys.argv[1:5]);sys.path.insert(0,str(R));sha=lambda b:hashlib.sha256(b).hexdigest()
from tools import generate_hia_selfhost as gen
from hepta import hia_author_cache_native as memo
from hepta.hia_author_cache_native import _invoke
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from hepta import hia_author_totality_native as totality
from hepta.hia_author_forwarding_native import compact_authoring_cfg_native_forwarding
from hepta.hia_author_constant_fold_native import fold_authoring_constants_native
TM=Path('/tmp/hia-author-total-package-reg-prep/selection/manifest.json');MM=Path('/tmp/hia-author-cache-package-reg-prep/selection/manifest.json');LM=Path('/tmp/hia-author-liveness-api-1953-1224/selection/manifest.json');FM=Path('/tmp/hia-author-forward-package-reg-prep/selection/manifest.json');CM=Path('/tmp/hia-author-fold-api-prep/selection/manifest.json')
manifest_args={k+'_manifest':p for k,p in zip(('totality','memo','liveness','forward','fold'),(TM,MM,LM,FM,CM))};manifest_args.update({k+'_manifest_sha256':sha(p.read_bytes()) for k,p in zip(('totality','memo','liveness','forward','fold'),(TM,MM,LM,FM,CM))})
rawdoc,names=gen.document(compact=False);reference=gen.document()[0];raw_sha=verify_program(rawdoc).sha256
prior=gzip.decompress(Path('/tmp/hia-author-cache-package-reg-prep/wave16-source-api.json.gz').read_bytes());assert sha(prior)=='ef38037d16e4e855ac12891e02a41446d8f27a244702adf85126ffd60b13ada8';prior=json.loads(prior)
image=IMAGE.read_bytes();source=S.read_bytes();owner=NativeHiaJsonImage(image,sha(image));owner._bind_manifest_source(sha(source));events=[];negatives=[];observations=[]
def oracle(node,args,sigs):
    """Independent original Builder.expr opcode/target data, not execution relay."""
    types=[t for _,t in args];casts=[None]*len(types);post=None
    if isinstance(node,ast.BinOp):op={ast.Add:'int.add.wrap',ast.Sub:'int.sub.wrap',ast.Mult:'int.mul.wrap',ast.BitAnd:'bit.and',ast.BitOr:'bit.or',ast.BitXor:'bit.xor',ast.LShift:'int.shl.checked',ast.RShift:'int.shr.checked'}[type(node.op)];body=types[0]
    elif isinstance(node,ast.Compare):op='compare.'+{ast.Eq:'eq',ast.NotEq:'ne',ast.Lt:'lt',ast.LtE:'le',ast.Gt:'gt',ast.GtE:'ge'}[type(node.ops[0])];body='bool'
    elif isinstance(node,ast.Call):
        name=node.func.id
        spec={'length':('buffer.len','usize','u64',(None,)),'byte':('buffer.load','u8','u64',(None,'usize')),'store':('buffer.store',None,None,(None,'usize','u8')),'load_word':('buffer.load.u64.le','u64',None,(None,'usize')),'store_word':('buffer.store.u64.le',None,None,(None,'usize','u64')),'fill_range':('buffer.fill_range',None,None,(None,'usize','usize','u8')),'choose':('select',types[1] if len(types)>1 else None,None,(None,None,None))}
        if name in spec:op,body,post,casts=spec[name]
        else:op='call';casts,body=sigs[name]
    else:raise ValueError('out of scope')
    return op,body,post,tuple(None if t is None or t==a else t for a,t in zip(types,casts))
def native(packet):
    status,out,w=_invoke(owner,image,packet,192,16);assert status==OUTPUT and out[OUTPUT:]==b'\xa5'*8 and w==b'\x6b'*16
    return out[:OUTPUT]
def planned(node,args,sigs,scope):
    packet=frame(node,args,sigs);raw=native(packet);result=decode(raw)
    observations.append((scope,node,tuple(args),sigs,result))
    events.append({'scope':scope,'ast':ast.dump(node,include_attributes=True),'arg_ids_types':args,'frame_hex':packet.hex(),'receipt_hex':raw.hex(),'plan':result})
    return result
orig_make=memo.make_memo_author_builder;original_expr=gen.Builder.expr
# Compose unchanged previous memo/live/fwd/fold with a native expression subclass.
# Original control/short-circuit traversal remains hosted, but selected AST operation mappings do not call original expr.
def make(base,engine,expression_predicate=None):
    B=orig_make(base,engine,expression_predicate)
    class Planned(B):
        def expr(self,e):
            if isinstance(e,ast.BinOp):args=[self.expr(e.left),self.expr(e.right)]
            elif isinstance(e,ast.Compare):args=[self.expr(e.left),self.expr(e.comparators[0])]
            elif isinstance(e,ast.Call):args=[self.expr(x) for x in e.args]
            else:return original_expr(self,e)
            op,t,post,casts=planned(e,args,self.signatures,self.node.name)
            converted=[self.op('int.cast',[a],dest,mode='wrap') if dest is not None else a for a,dest in zip(args,casts)]
            attrs={'function':self.names[e.func.id]} if op=='call' else {}
            value=self.op(op,converted,t,**attrs)
            return self.op('int.cast',[value],post,mode='wrap') if post is not None else value
    return Planned
try:
    with patch.object(memo,'make_memo_author_builder',make):
        actual,actual_names,tr,mr,lr,fr,cr=gen.document_native_totality_memo_liveness_forwarding_fold(**manifest_args)
    assert actual==reference and actual_names==names and tr['raw_author_core_sha256']==raw_sha
    assert tr==prior['totality_receipt'] and mr==prior['memo_receipt'] and fr==prior['forward_receipt'] and cr==prior['native_fold_receipt'] and len(lr)==126
    final=render_assembly(actual).encode();assert final==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes() and sha(final)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
    actual_count=len(events)
    def sample(s,types,sig=None):return planned(ast.parse(s,mode='eval').body,[(f'v{i}',t) for i,t in enumerate(types)],{} if sig is None else sig,'synthetic')
    for token in ('+','-','*','&','|','^','<<','>>','==','!=','<','<=','>','>='):
        for t in ('u8','u16','u32','u64','usize','i8','i16','i32','i64','isize'):sample('a'+token+'b',[t,t])
    for s,ts in [('length(a)',['readbuf']),('byte(a,b)',['readbuf','u32']),('store(a,b,c)',['mutbuf','u32','u64']),('load_word(a,b)',['readbuf','usize']),('store_word(a,b,c)',['mutbuf','u64','u32']),('fill_range(a,b,c,d)',['mutbuf','u64','u64','u64']),('choose(a,b,c)',['bool','u64','u64'])]:sample(s,ts)
    sample('callee(a,b,c)',['u32','readbuf','u64'],{'callee':(['u64','readbuf','u8'],'u32')});sample('a()',[],{'a':([],'u64')});sample('f('+','.join(['a']*16)+')',['u64']*16,{'f':(['u64']*16,'u64')})
    # Separate independent comparison after every accepted native decision and complete previous pipeline.
    for scope,node,args,sigs,result in observations:
        expected=oracle(node,args,sigs);assert result==expected,(scope,ast.dump(node),args,result,expected)
    base=frame(ast.parse('a+b',mode='eval').body,[('v0','u64'),('v1','u64')],{})
    def refuse(name,p,cap=192,work=16):
        status,out,w=_invoke(owner,image,p,cap,work);assert status==0xfffffffd and out==b'\xa5'*cap and w==b'\x6b'*work,(name,status)
        negatives.append({'name':name,'frame_hex':p.hex(),'status':status,'capacity':cap,'workspace':work,'output_sha256':sha(out),'workspace_sha256':sha(w)})
    def mutate(data,i,v):
        b=bytearray(data);struct.pack_into('<Q',b,8*i,v);return bytes(b)
    for n,i,v in [('magic',0,0),('kind-zero',1,0),('kind-high',1,4),('selector-zero',2,0),('selector-high',2,9),('arity-zero',3,0),('arity-high',3,17),('sig-present-high',4,2),('sig-absent-argc',5,1),('sig-absent-return',6,1),('name-high',7,65),('name-unexpected',7,1),('bin-flags',8,1),('name-padding',9,1),('first-type-zero',17,0),('first-type-high',17,17),('first-resource',17,6),('unequal-binary-types',18,3),('arg-padding',19,1),('sig-padding',33,1)]:refuse(n,mutate(base,i,v))
    for n in (0,1,391,393):refuse('size-'+str(n),base[:n] if n<=392 else base+b'\0')
    for n in (0,183,257):refuse('capacity-'+str(n),base,n)
    for n in (0,15,65):refuse('workspace-'+str(n),base,192,n)
    for s,ts,sigs in [('a<b<c',['u64','u64'],{}),('a/b',['u64','u64'],{}),('length()' ,[],{}),('byte(a,b)',['u64','u64'],{}),('store(a,b,c)',['readbuf','u64','u64'],{}),('choose(a,b,c)',['u64','u64','u64'],{}),('choose(a,b,c)',['bool','u32','u64'],{}),('missing(a)',['u64'],{}),('f(a)',['u64'],{'f':(['readbuf'],'u64')}),('f(a)',['u64'],{'f':([],'u64')}),('f(a=1)',[],{'f':([],'u64')})]:
        refuse('malformed:'+s,frame(ast.parse(s,mode='eval').body,[(f'v{i}',t) for i,t in enumerate(ts)],sigs))
finally:owner._mapping.close()
report={'status':'SCOPED_NATIVE_TYPED_AST_EXPRESSION_PLAN_PASS','source_sha256':sha(source),'image_sha256':sha(image),'current_support_sha256':sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'matching_current_cold':False,'actual_author_functions':126,'actual_author_queries':actual_count,'actual_synthetic_queries':len(events)-actual_count,'actual_op_counts':dict(Counter(e['plan'][0] for e in events[:actual_count])),'all_original_raw_core_sha256':raw_sha,'author_sha256':sha(final),'prior_native_five_stage_receipts_exact':True,'raw_transactional_refusals':negatives,'actual_events':events,'default_changed':False,'runtime_effect_execution':False}
out=D/'REPORT.json.gz';assert not out.exists();out.write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ('actual_events','raw_transactional_refusals')},sort_keys=True));print('raw_refusals',len(negatives),'report',sha(out.read_bytes()))
