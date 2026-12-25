"""Explicit closed original author source native relay, never ordinary admission."""
from __future__ import annotations
import ast,json,struct
from pathlib import Path
from hashlib import sha256
from contextlib import ExitStack
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke,AuthorMemoImage,make_memo_author_builder
from .hia_author_expression_plan_native import AuthorExpressionImage,make_expression_author_builder
from .hia_author_totality_native import plan_author_scalar_totality
from .hia_author_forwarding_native import compact_authoring_cfg_native_forwarding
from .hia_author_constant_fold_native import fold_authoring_constants_native
from .hia_original_author_pins import PINS
from .hia_original_author_ast_relay import raw_name,locate,spelling,materialize
from . import hia_original_author_expression_frame as ex
from . import hia_original_author_statement_frame as st
from . import hia_original_author_serializer_frame as sw
from .hia_program import verify_program

SOURCE_SHA256='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71'
LEX_SHA256='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e'
HEADER_SHA256='58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
LIMIT=1048576
def sha(raw):return sha256(raw).hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)
def _admit(key,manifest,manifest_sha256):
    sp,ss,cs,ip,ims=PINS[key]
    require(type(manifest_sha256) is str and len(manifest_sha256)==64 and all(c in '0123456789abcdef' for c in manifest_sha256),'exact original author manifest SHA256 required')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==manifest_sha256,'original author manifest SHA256 differs')
    expected={'schema':'hepta.hia.original-author-native.'+key+'.v1','source_sha256':ss,'core_sha256':cs,'image_path':ip,'image_sha256':ims,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    actual=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    require(type(actual) is dict and actual==expected and actual['matching_current_cold'] is False,'original author exact manifest tuple differs')
    require(sha(regular_bytes(Path(__file__).with_name(sp),LIMIT))==ss,'original author package source differs')
    image=regular_bytes(p.parent/ip,LIMIT);require(sha(image)==ims,'original author executable differs')
    return raw,image

class _Native:
    def __init__(self,key,manifest,digest):
        self.key,self.manifest,self.digest=key,manifest,digest
        self.raw,self.image=_admit(key,manifest,digest)
        self.calls=0
    def __enter__(self):
        self.owner=NativeHiaJsonImage(self.image,PINS[self.key][4])
        try:
            self.owner._bind_manifest_source(PINS[self.key][1]);self.owner.admitted_manifest_sha256=sha(self.raw)
        except BaseException:
            self.owner._mapping.close();raise
        return self
    def __exit__(self,kind,error,tb):
        self.owner._mapping.close()
        if kind is None:require(_admit(self.key,self.manifest,self.digest)==(self.raw,self.image),'original author admission changed during execution')
    def call(self,packet,cap):
        require(type(packet) is bytes and len(packet)<=LIMIT and type(cap) is int and 64<=cap<=LIMIT,'original native frame bounds')
        status,out,w=_invoke(self.owner,self.image,packet,cap,16);self.calls+=1
        require(64<=status<=cap and out[status:]==b'\xa5'*(cap-status) and w==b'\x6b'*16,'original author native refusal or extent differs')
        return out[:status]

def _rows(raw,stride,fmt,n):
    require(len(raw)==64+stride*n,'original native row extent')
    return [struct.unpack_from(fmt,raw,64+stride*i) for i in range(n)]

def _canonical(native,node):
    return _canonical_tokens(native,sw.neutral_ast_tokens(node))

def _canonical_tokens(native,tokens,*,chunk_observer=None):
    state=sw.State();body=[];receipts=[]
    for rows,final in sw.chunks(tokens):
        p=sw.frame(state,rows,final);raw=native.call(p,min(sw.MAX_OUTPUT,sw.HEADER+6*len(p)+24));ns,payload=sw.decode(raw,state,len(rows),final);body.append(payload)
        receipt={'prior_state':[state.depth,state.top,state.root,state.sequence],'packet_sha256':sha(p),'actual_receipt_sha256':sha(raw),'actual_payload_sha256':sha(payload),'next_state':[ns.depth,ns.top,ns.root,ns.sequence]}
        receipts.append(receipt)
        if chunk_observer is not None:chunk_observer(p,raw,receipt)
        state=ns
    require(state.root==2 and state.depth==state.top==0,'original author canonical terminal state');return b''.join(body),receipts

class _Expression(AuthorExpressionImage):
    def __init__(self,native,**kw):
        super().__init__(**kw);self.native=native;self.native_records=[]
    def plan(self,node,args,signatures,scope):
        raw,before=_canonical(self.native,node)
        result=super().plan(node,args,signatures,scope)
        after,after_receipts=_canonical(self.native,node)
        require(raw==after and before==after_receipts,'original author expression canonical changed')
        self.native_records.append({'scope':scope,'coordinate':len(self.native_records),'canonical_ast_sha256':sha(raw),'canonical_ast_bytes':len(raw),'native_serializer_chunks':before})
        return result

def _parse_source(source,native,*,header_tables=None,residual_bindings=None,root_tape=None,span_tape=None,module_tape=None,formal_entry=None,statement_route=None):
    require(span_tape is None or (root_tape is None and residual_bindings is not None),'exclusive selected span tape requires original descriptor binding')
    require(module_tape is None or span_tape is not None,'explicit module tape requires actual selected span tape')
    lex=native['lexer'].call(source,LIMIT)
    require(sha(lex)==LEX_SHA256 and len(lex)==1039904,'original native lexical identity differs')
    header=native['header'].call(lex,65536)
    require(sha(header)==HEADER_SHA256,'original native header identity differs')
    magic,n,size,tn,row,*z=struct.unpack_from('<8Q',header)
    require(magic==int.from_bytes(b'HIAMOD01','little') and n==126 and size==len(source) and tn==32495 and row==384 and not any(z),'original native module header differs')
    if formal_entry is not None:
        require(module_tape is not None,'explicit formal entry requires native module owner')
        formal_entry.capture(source,lex,header)
    if statement_route is not None:
        require(module_tape is not None and span_tape is not None,'explicit statement route requires actual module/span owners')
        statement_route.capture_source(source,lex,header)
    if module_tape is not None:module_tape.capture_source(source,lex,header)
    if header_tables is not None:
        require(type(header_tables) is list and not header_tables,'original header receiver must be empty')
        from .hia_original_author_header_table import project
        header_tables.append(project(source,lex,header))
    if residual_bindings is not None:
        require(type(residual_bindings) is dict and not residual_bindings,'original residual receiver must be empty')
        residual_bindings.update({'source':source,'token_count':32495,'source_size':len(source),'refs':{}})
    mods=_rows(header,384,'<48Q',n);records=[];stmts=[];fs=[]
    for m in mods:
        first,last=m[4:6];p=st.frame(lex[64+32*first:64+32*(last+1)],first,len(source))
        actual=native['statement'].call(p,LIMIT);magic,n,tn,base,row,*z=struct.unpack_from('<8Q',actual);require(magic==st.MAGIC and tn==last-first+1 and base==first and row==128 and not any(z) and 1<=n<=512,'original native statement header differs')
        if module_tape is not None:module_tape.observe_statement(len(fs)+1,p,actual)
        if statement_route is not None:statement_route.capture_statement_rows(len(fs)+1,actual)
        stmts.append({'packet_sha256':sha(p),'actual_output_hex':actual.hex(),'actual_output_sha256':sha(actual)})
        rows=_rows(actual,128,'<16Q',n);params=[]
        for i in range(m[8]):
            a,t=m[16+2*i:18+2*i];params.append(locate(ast.arg(arg=spelling(source,lex,a),annotation=raw_name(source,lex,t,ast.Load),type_comment=None),lex,a,t))
        fn=locate(ast.FunctionDef(name=spelling(source,lex,m[1]),args=ast.arguments(posonlyargs=[],args=params,vararg=None,kwonlyargs=[],kw_defaults=[],kwarg=None,defaults=[]),body=[],decorator_list=[],returns=raw_name(source,lex,m[2],ast.Load),type_comment=None,type_params=[]),lex,m[0],m[7]);map_nodes={}
        for i,r in enumerate(rows):
            k,start,end,x,y,target,nl,parent,branch,depth,attach,*rest=r;ident=i+1
            if k==6:
                require(attach in map_nodes and type(map_nodes[attach]) is ast.If and x==y==target==0,'original Else attachment differs');continue
            require(1<=x<=y and y-x+1<=128,'original expression range differs')
            p=ex.frame(lex[64+32*x:64+32*(y+1)],x,len(source));actual=native['parser'].call(p,65536)
            magic,nn,rt,tn,base,size,row,z=struct.unpack_from('<8Q',actual);require(magic==ex.MAGIC and 1<=rt<=nn<=128 and tn==y-x+1 and base==x and size==len(source) and row==ex.ROW and z==0 and len(actual)==64+row*nn,'original native expression header differs')
            ds=[ex.decode(actual[j:j+row]) for j in range(64,len(actual),row)]
            require(all(x<=a['start_token']<=a['end_token']<=y for a in ds),'original expression AST span differs')
            if span_tape is not None:
                selected_tokens=span_tape.from_parser(source,p,actual,len(fs)+1,ident,'original:'+fn.name+':'+str(ident))
                canon,ser=_canonical_tokens(native['serializer'],selected_tokens)
            elif root_tape is not None:
                selected_tokens=root_tape.from_parser(source,p,actual,'original:'+fn.name+':'+str(ident))
                canon,ser=_canonical_tokens(native['serializer'],selected_tokens)
            if residual_bindings is None:
                node=materialize(source,lex,ds,rt)
            else:
                local={}
                node=materialize(source,lex,ds,rt,bindings=local)
                require(len(local)==nn,'original native residual descriptor binding count')
                for object_id,ordinal in local.items():
                    require(object_id not in residual_bindings['refs'] and 1<=ordinal<=nn,'original native residual descriptor uniqueness')
                    desc=actual[64+row*(ordinal-1):64+row*ordinal];leaf=ds[ordinal-1]['leaf_token']
                    token=lex[64+32*leaf:64+32*(leaf+1)] if leaf else bytes(32)
                    residual_bindings['refs'][object_id]=(fn.name,ident,ordinal,nn,desc,token)
            if span_tape is not None:
                span_tape.witness(selected_tokens,node,canon,ser,local)
            elif root_tape is None:
                canon,ser=_canonical(native['serializer'],node)
            else:
                root_tape.witness(selected_tokens,node,canon,ser)
            records.append({'label':'original:'+fn.name+':'+str(ident),'packet_hex':p.hex(),'packet_sha256':sha(p),'actual_output_hex':actual.hex(),'actual_output_sha256':sha(actual),'native_nodes':nn,'native_root_node':rt,'actual_canonical_ast_sha256':sha(canon),'actual_canonical_ast_bytes':len(canon),'actual_canonical_serializer_chunks':ser,'input_and_guards_unchanged':True,'workspace_sha256':sha(b'\x6b'*16)})
            if k==1:s=ast.Assign(targets=[raw_name(source,lex,target,ast.Store)],value=node,type_comment=None)
            elif k==2:s=ast.Return(value=node)
            elif k==3:
                require(type(node) is ast.Call,'original expression statement differs');s=ast.Expr(value=node)
            elif k==4:s=ast.If(test=node,body=[],orelse=[])
            elif k==5:s=ast.While(test=node,body=[],orelse=[])
            else:raise ValueError('unknown original native statement kind')
            locate(s,lex,start,end);map_nodes[ident]=s
            if statement_route is not None:statement_route.capture_graph(len(fs)+1,ident,actual,s,node,local,span_tape)
            if parent==0:
                require(branch==0,'original top statement branch differs');fn.body.append(s)
            else:
                owner=map_nodes[parent]
                if branch==1 or branch==3:owner.body.append(s)
                elif branch==2 and type(owner) is ast.If:owner.orelse.append(s)
                else:raise ValueError('unknown original native control branch')
        for ident,node in reversed(list(map_nodes.items())):
            if type(node) in (ast.If,ast.While):
                children=node.orelse or node.body;require(bool(children),'empty original control children');node.end_lineno=children[-1].end_lineno;node.end_col_offset=children[-1].end_col_offset
        require(bool(fn.body) and (fn.end_lineno,fn.end_col_offset)==(fn.body[-1].end_lineno,fn.body[-1].end_col_offset),'original function final span differs')
        if statement_route is not None:statement_route.finish_function(len(fs)+1,fn)
        fs.append(fn)
        if formal_entry is not None:
            formal_entry.bind_function(len(fs),fn,header[64+384*(len(fs)-1):64+384*len(fs)])
    require(len(fs)==126 and len(records)==2782 and sum(r['native_nodes'] for r in records)==15575,'original expression inventory differs')
    if residual_bindings is not None:
        require(len(residual_bindings['refs'])==15575,'closed native residual descriptor inventory')
    return ast.Module(body=fs,type_ignores=[]),{'lex_sha256':sha(lex),'header_sha256':sha(header),'statements':stmts,'expressions':records}

def document_original_source(gen,*,source,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256):
    """Exact original generated author source only. No hosted parse or fallback."""
    require(__debug__,'original author native route requires active assertions')
    require(type(source) is bytes and sha(source)==SOURCE_SHA256,'original closed author source SHA256 differs')
    from .hia_author_totality_native import _admit as admit_totality
    from .hia_author_cache_native import _admit as admit_memo
    from .hia_author_expression_plan_native import _admit as admit_expression
    from .hia_author_liveness_native import _admit as admit_liveness
    from .hia_author_forwarding_native import _admit as admit_forward
    from .hia_author_constant_fold_native import _admit as admit_fold
    admit_totality(totality_manifest,totality_manifest_sha256);admit_memo(memo_manifest,memo_manifest_sha256);admit_expression(expression_manifest,expression_manifest_sha256);admit_liveness(liveness_manifest,liveness_manifest_sha256);admit_forward(forward_manifest,forward_manifest_sha256);admit_fold(fold_manifest,fold_manifest_sha256)
    pairs={'lexer':(lexer_manifest,lexer_manifest_sha256),'header':(header_manifest,header_manifest_sha256),'statement':(statement_manifest,statement_manifest_sha256),'parser':(parser_manifest,parser_manifest_sha256),'serializer':(serializer_manifest,serializer_manifest_sha256)}
    # All fixed tuples admitted before any mapping/native call.
    objects={k:_Native(k,*p) for k,p in pairs.items()}
    with ExitStack() as stack:
        native={k:stack.enter_context(v) for k,v in objects.items()}
        module,parse=_parse_source(source,native)
        raw,chunks=_canonical(native['serializer'],module)
        require(sha(raw)=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6','original native canonical module identity differs')
        members,flags,bindings,tr=plan_author_scalar_totality(module,manifest=totality_manifest,manifest_sha256=totality_manifest_sha256)
        again,again_chunks=_canonical(native['serializer'],module);require(raw==again and chunks==again_chunks,'original author totality module changed')
        queries=[]
        def predicate(builder,e):
            require(builder.total_calls==members and id(e) in bindings,'native author totality expression binding differs');idx=bindings[id(e)];decision=flags[idx-1]==1;queries.append({'node':idx,'expression_total':decision});return decision
        names=gen._source_function_names(module.body);sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in module.body};fs=[]
        memo=AuthorMemoImage(manifest=memo_manifest,manifest_sha256=memo_manifest_sha256);expr=_Expression(native['serializer'],manifest=expression_manifest,manifest_sha256=expression_manifest_sha256)
        with memo,expr:
            Builder=make_expression_author_builder(make_memo_author_builder(gen.Builder,memo,predicate),expr)
            for n in module.body:
                b=Builder(n,names,sig,members);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(x) for x in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
        rawdoc={'schema':gen.AUTHORING_SCHEMA,'module':'selfhost','functions':fs};checked=verify_program(rawdoc)
        compact,lr,fr=compact_authoring_cfg_native_forwarding(rawdoc,liveness_manifest=liveness_manifest,liveness_manifest_sha256=liveness_manifest_sha256,forward_manifest=forward_manifest,forward_manifest_sha256=forward_manifest_sha256);folded,cr=fold_authoring_constants_native(compact,manifest=fold_manifest,manifest_sha256=fold_manifest_sha256)
        receipt={'schema':'hepta.hia.original-author-source-native.v1','source_sha256':sha(source),'parse':parse,'canonical_module_sha256':sha(raw),'canonical_module_bytes':len(raw),'canonical_module_chunks':chunks,'canonical_expression_events':expr.native_records,'native_images':{k:{'manifest_sha256':sha(v.raw),'image_sha256':sha(v.image),'native_calls':v.calls} for k,v in native.items()},'historical_compiler_sha256':COMPILER_SHA256,'matching_current_cold':False,'default_changed':False,'hosted_parse_fallback':False}
    return folded,names,{**tr,'selected_builder_expression_queries':queries,'raw_author_core_sha256':checked.sha256},memo.receipt(),expr.receipt(),lr,fr,cr,receipt
