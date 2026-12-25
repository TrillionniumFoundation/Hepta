"""Detached closed compiler-author leaf proof. No generic input API."""
if not __debug__:raise SystemExit('active checks required')
import collections,gzip,hashlib,json,struct,sys
from pathlib import Path
from contextlib import ExitStack
from generate import MAGIC,FAIL,PARSER
R,COMMON,PRIOR,SELECTION,BUILD,HEPTA,OUT=map(lambda p:Path(p).resolve(),sys.argv[1:8])
sys.path.insert(0,str(R))
from hepta.hia_original_author_source_native import _Native
from hepta.hia_author_cache_native import _invoke
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_original_author_ast_relay import materialize
from hepta import hia_original_author_expression_frame as ex,hia_original_author_serializer_frame as sw
from tools import generate_hia_selfhost as gen
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
CAP=1048576
def immutable_gzip(path,digest):
    b=gzip.decompress(path.read_bytes());assert sha(b)==digest;return json.loads(b)
def u(b,p):return struct.unpack_from('<Q',b,p)[0]
def put(b,p,v):
    x=bytearray(b);struct.pack_into('<Q',x,p,v);return bytes(x)
def make_packet(request,result,source):
    assert u(request,0)==u(result,0)==PARSER
    n=u(request,8);start=u(request,72)&0xffffffff;end=u(request,64+32*(n-1)+8)>>32
    return struct.pack('<8Q',MAGIC,1,len(request),len(result),start,end-start,0,0)+request+result+source[start:end]
def result_offset(packet):return 64+u(packet,16)
def node_offset(packet,i):return result_offset(packet)+64+256*(i-1)
def desc(packet):
    r=result_offset(packet);return [ex.decode(packet[node_offset(packet,i):node_offset(packet,i)+256]) for i in range(1,u(packet,r+8)+1)]
def lex_row(packet,i):return 128+32*(i-u(packet,80))
def read_tokens(raw,n,rt):
    m,v,count_nodes,root,count,length,z,z1=struct.unpack_from('<8Q',raw)
    assert (m,v,count_nodes,root,z,z1)==(MAGIC,1,n,rt,0,0) and length==len(raw)-64 and count>0
    out=[];p=64
    for _ in range(count):
        tag,a,b=struct.unpack_from('<3Q',raw,p)
        if tag in (1,2):assert a==b==0
        elif tag==3:assert a<=sw.MAX_STRING and b==0
        elif tag==4:assert a in (0,1) and (a==0 or b!=0)
        elif tag==5:assert a==0 and b in (0,1)
        else:raise AssertionError('unexpected actual neutral token')
        size=24+(a if tag==3 else 0);assert p+size<=len(raw);out.append(raw[p:p+size]);p+=size
    assert p==len(raw)
    return tuple(out)
def serialize(native,tokens):
    state=sw.State();pieces=[];receipts=[]
    for rows,final in sw.chunks(tokens):
        frame=sw.frame(state,rows,final);raw=native.call(frame,min(sw.MAX_OUTPUT,sw.HEADER+6*len(frame)+24));ns,payload=sw.decode(raw,state,len(rows),final)
        pieces.append(payload);receipts.append({'prior_state':[state.depth,state.top,state.root,state.sequence],'packet_sha256':sha(frame),'actual_receipt_sha256':sha(raw),'actual_payload_sha256':sha(payload),'next_state':[ns.depth,ns.top,ns.root,ns.sequence]});state=ns
    assert state.root==2 and state.depth==state.top==0
    return b''.join(pieces),receipts
def freeze_controls(corpus,source,lex):
    rootcases=[(i,x) for i,x in enumerate(corpus) if len(desc(x))>=2]
    first=corpus[0]
    # Cap control uses an independent old tape only for the intentionally short
    # control extent. It is never an input/cap selector for selected production.
    r=result_offset(first);ref=materialize(source,lex,desc(first),u(first,r+16));required=64+sum(map(len,sw.neutral_ast_tokens(ref)))
    def find(pred):
        for j,p in enumerate(corpus):
            for i,d in enumerate(desc(p),1):
                if pred(d):return j,p,i,d
        raise AssertionError('missing predeclared original control shape')
    nj,np,ni,nd=find(lambda d:d['kind']==1)
    bj,bp,bi,bd=find(lambda d:d['kind']==3)
    cj,cp,ci,cd,carg=next((j,p,i,d,q) for j,p in enumerate(corpus) for i,d in enumerate(desc(p),1) if d['kind']==6 and d['child_count']>=2 for q in d['children'][1:] if desc(p)[q-1]['kind']!=1)
    # Find a binary-root expression whose first child is a Name leaf, so the
    # disconnected cycle mutation leaves a well-shaped, indegree-zero root.
    dj,dp,di,dd=next((j,p,u(p,result_offset(p)+16),desc(p)[u(p,result_offset(p)+16)-1]) for j,p in rootcases if desc(p)[u(p,result_offset(p)+16)-1]['kind']==3 and desc(p)[desc(p)[u(p,result_offset(p)+16)-1]['children'][0]-1]['kind']==1)
    ro=result_offset(first);nr=node_offset(np,ni);lr=lex_row(np,nd['leaf_token']);br=node_offset(bp,bi);cr=node_offset(cp,ci)
    a=[]
    def add(label,p,idx=0,cap=CAP,w=16):a.append({'label':label,'corpus_ordinal':idx,'packet':p,'capacity':cap,'workspace':w})
    add('01-magic',put(first,0,0));add('02-version',put(first,8,2));add('03-reserved-header-1',put(first,48,1));add('04-reserved-header-2',put(first,56,1));add('05-truncated-header',first[:63]);add('06-trailing-byte',first+b'\0')
    add('07-request-length',put(first,16,u(first,16)+1));add('08-result-length',put(first,24,u(first,24)+1));add('09-source-length',put(first,40,u(first,40)+1));add('10-source-start',put(first,32,u(first,32)+1));add('11-source-end-early',put(first[:-1],40,u(first,40)-1))
    add('12-token-base-differ',put(first,ro+32,u(first,ro+32)+1));add('13-token-count-zero',put(first,72,0));add('14-token-count-129',put(first,72,129));add('15-node-count-zero',put(first,ro+8,0));add('16-node-count-129',put(first,ro+8,129));add('17-root-zero',put(first,ro+16,0));add('18-root-too-large',put(first,ro+16,u(first,ro+8)+1));add('19-row-stride',put(first,ro+48,255));add('20-parser-request-reserved',put(first,96,1));add('21-parser-result-reserved',put(first,ro+56,1))
    add('22-lex-kind',put(np,lr,4),nj);add('23-lex-subtype',put(np,lr,1+(5<<8)),nj);add('24-lex-span-reversed',put(np,lr+8,(u(np,lr+8)&0xffffffff)+1),nj);add('25-lex-position',put(np,lr+16,0),nj);add('26-nonnumeric-token-value',put(np,lr+24,1),nj)
    add('27-node-reserved',put(np,nr+248,1),nj);add('28-node-kind',put(np,nr,7),nj);add('29-operator-subtype',put(bp,br+8,0),bj);add('30-leaf-outside',put(np,nr+32,u(np,80)-1),nj);add('31-leaf-kind',put(np,lr,2+(1<<8)),nj)
    sp=result_offset(np)+u(np,24)+(u(np,lr+8)&0xffffffff)-u(np,32);mut=bytearray(np);mut[sp]=33;add('32-name-spelling',bytes(mut),nj)
    add('33-binary-arity',put(bp,br+40,1),bj);add('34-call-first-child-not-name',put(cp,cr+48,carg),cj);add('35-child-ordinal-too-large',put(bp,br+48,u(bp,result_offset(bp)+8)+1),bj);add('36-shared-child',put(bp,br+56,u(bp,br+48)),bj);add('37-self-cycle',put(bp,br+48,bi),bj)
    db=node_offset(dp,di);cyc=put(put(dp,result_offset(dp)+16,dd['children'][0]),db+48,di);add('38-disconnected-cycle',cyc,dj)
    add('39-short-cap',first,0,required-1);add('40-workspace-short',first,0,CAP,15)
    assert len(a)==40 and len({x['label'] for x in a})==40
    return a,required
def invoke_checked(owner,image,packet,cap,workspace,positive):
    status,out,work=_invoke(owner,image,packet,cap,workspace)
    if positive:assert 64<=status<=cap and out[status:]==b'\xa5'*(cap-status)
    else:assert status==FAIL and out==b'\xa5'*cap
    assert work==b'\x6b'*workspace
    return status,out[:status] if positive else b'',{'status':status,'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(work),'guards_input_workspace_tail_exact':True,'output_capacity':cap,'workspace_capacity':workspace}
assert sys.version_info[:2]==(3,12)
assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())=='bf453133a681b258c193c254f5c8786fe288c4ca1cf5e591866000dea9bcd120'
assert not OUT.exists();OUT.mkdir()
source=gen.source_program(byte_word_io=False).encode('ascii');assert sha(source)=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71'
current=immutable_gzip(COMMON,'47aa31c788b6ca5d0228b5b3bafea500a731e176752aff8770c233db9a89bc3e')['actual_parser_canonical_receipt']['parse']['expressions']
prior=immutable_gzip(PRIOR,'81d205148085f32219c09833eb13d42f7982ea4c240e7cc4f36b4e3d51e7f7d7')['actual_expression_records'][:2782]
assert current==prior and len(current)==2782 and sum(x['native_nodes'] for x in current)==15575 and len({x['label'] for x in current})==2782 and len({x['label'].split(':')[1] for x in current})==126
packets=[bytes.fromhex(x['packet_hex']) for x in current];results=[bytes.fromhex(x['actual_output_hex']) for x in current]
assert all(sha(p)==x['packet_sha256'] and sha(r)==x['actual_output_sha256'] for p,r,x in zip(packets,results,current,strict=True))
corpus=[make_packet(p,r,source) for p,r in zip(packets,results,strict=True)]
selections=json.loads(SELECTION.read_bytes());pins={'lexer':'c22eff8a058bf9ca06306e3cb69e6cee3c279b56f7a891f0bdcef177b45d094b','parser':'0c32efa45e2a5baa4d82de0d2ce16c1193e265ab8d089617ac1fbd9e07ed1d78','serializer':'83bf76d991d2c1c68e931980cc41aaf5f12969e17662946753495a402974b8ca'}
for k,v in pins.items():assert selections[k]['manifest_sha256']==v
built=json.loads((BUILD/'BUILD.json').read_bytes());image=(BUILD/'first.image.bin').read_bytes();assert image==(BUILD/'repeat.image.bin').read_bytes() and sha(image)==built['actual_image_sha256'] and sha(HEPTA.read_bytes())==built['source_sha256'] and built['historical_B3_sha256']=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' and built['matching_current_cold'] is False
def openprior(stack,k):return stack.enter_context(_Native(k,selections[k]['manifest'],pins[k]))
rows=[];negative=[];positive=[]
with ExitStack() as stack:
    lexer=openprior(stack,'lexer');parser=openprior(stack,'parser');serializer=openprior(stack,'serializer')
    lex=lexer.call(source,CAP);assert sha(lex)=='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e'
    # Controls frozen before first new-owner invocation. Their intentional cap
    # uses detached reference only, never the production CAP.
    controls,required=freeze_controls(corpus,source,lex)
    freeze={'actual_original_corpus_count':len(corpus),'corpus':[(x['label'],sha(p)) for x,p in zip(current,corpus,strict=True)],'controls':[dict((k,v) for k,v in x.items() if k!='packet')|{'packet_hex':x['packet'].hex(),'packet_sha256':sha(x['packet'])} for x in controls],'positive_first_exact_and_plus_one_cap':[required,required+1]}
    frozen=pack(freeze);(OUT/'FROZEN-CORPUS.json.gz').write_bytes(gzip.compress(frozen,mtime=0))
    owner=NativeHiaJsonImage(image,sha(image));stack.callback(owner._mapping.close)
    owner._bind_manifest_source(sha(HEPTA.read_bytes()))
    for i,(x,p,r,request) in enumerate(zip(current,corpus,results,packets,strict=True)):
        b=u(request,16);t=u(request,8);assert ex.frame(lex[64+32*b:64+32*(b+t)],b,len(source))==request
        actual_result=parser.call(request,65536);assert actual_result==r
        status,raw,receipt=invoke_checked(owner,image,p,CAP,16,True)
        tokens=read_tokens(raw,x['native_nodes'],x['native_root_node'])
        # Selected tape and actual native JSON output precede old AST reference.
        canonical,ser=serialize(serializer,tokens)
        node=materialize(source,lex,desc(p),x['native_root_node']);reference=tuple(sw.neutral_ast_tokens(node))
        assert tokens==reference and sha(canonical)==x['actual_canonical_ast_sha256'] and len(canonical)==x['actual_canonical_ast_bytes'] and ser==x['actual_canonical_serializer_chunks']
        rows.append({'ordinal':i,'label':x['label'],'actual_original_parser_request_sha256':sha(request),'fresh_original_parser_result_sha256':sha(actual_result),'actual_native_nodes':x['native_nodes'],'actual_tape_frame_sha256':sha(p),'actual_tape_hex':raw.hex(),'actual_tape_sha256':sha(raw),'actual_tape_bytes':len(raw),'actual_token_count':len(tokens),'actual_serializer_canonical_sha256':sha(canonical),'actual_serializer_canonical_bytes':len(canonical),'actual_serializer_chunks':ser,'independent_old_neutral_tape_exact':True,**receipt})
        if i==0:assert status==required
        if i%128==0:print('actual',i,x['label'],flush=True)
    for c in (required,required+1):
        n,raw,receipt=invoke_checked(owner,image,corpus[0],c,16,True);assert raw.hex()==rows[0]['actual_tape_hex'];positive.append(receipt)
    for x in controls:
        _,_,rec=invoke_checked(owner,image,x['packet'],x['capacity'],x['workspace'],False)
        negative.append({'label':x['label'],'packet_sha256':sha(x['packet']),**rec})
    assert parser.calls==2782 and lexer.calls==1
assert len(rows)==2782 and sum(x['actual_native_nodes'] for x in rows)==15575 and len(negative)==40 and len(positive)==2
report={'status':'PASS_ACTUAL_NATIVE_CLOSED_ORIGINAL_EXPRESSION_NEUTRAL_TAPE','source_sha256':sha(source),'source_support_sha256':sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'compiler_sha256':built['historical_B3_sha256'],'native_source_sha256':sha(HEPTA.read_bytes()),'native_image_sha256':sha(image),'actual_original_expression_count':len(rows),'actual_original_function_count':126,'actual_native_expression_node_count':15575,'current_W53_and_prior_2125_parser_actual_receipts_exact':True,'fresh_original_lexer_parser_replay_exact':True,'native_tape_and_unchanged_native_serializer_all_chunks_exact':True,'independent_AST_relay_retained':True,'full_module_AST_materialization_removed':False,'frozen_corpus_raw_sha256':sha(frozen),'actual_rows':rows,'actual_positive_capacity_controls':positive,'actual_refusal_controls':negative,'matching_current_cold':False,'default_changed':False,'runtime_execution':False}
raw=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'runtime':sys.version,'raw_sha256':sha(raw),'gzip_sha256':sha((OUT/'REPORT.json.gz').read_bytes())},sort_keys=True,indent=2)+'\n');print('PASS',len(rows),len(negative),sha(raw))
