"""Actual native body control topology and expression-boundary plan vs independent original AST."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,gzip,hashlib,json,struct,sys
from pathlib import Path
from schema import MAGIC,HEADER,ROW,frame,decode
R,LEXDIR,MODDIR,IMAGE,SOURCE,OUT=map(lambda p:Path(p).resolve(),sys.argv[1:7]);sys.path.insert(0,str(R));from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_author_cache_native import _invoke
from tools.generate_hia_selfhost import source_program
sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii');assert not OUT.exists();OUT.mkdir();v='312' if sys.version_info[:2]==(3,12) else '314';source=(LEXDIR/f'author-{v}.source').read_bytes();assert sha(source)=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71' and source_program(byte_word_io=False).encode('ascii')==source;lexraw=gzip.decompress((LEXDIR/f'actual{v}/actual-original-token-ledger.bin.gz').read_bytes());assert sha(lexraw)=='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e';modraw=gzip.decompress((MODDIR/f'actual{v}/actual-module-plan.bin.gz').read_bytes());assert sha(modraw)=='58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b';image=IMAGE.read_bytes();native_source=SOURCE.read_bytes();owner=NativeHiaJsonImage(image,sha(image));owner._bind_manifest_source(sha(native_source));li=(LEXDIR/'built-v2/first.image.bin').read_bytes();lexer=NativeHiaJsonImage(li,sha(li));lexer._bind_manifest_source(sha((LEXDIR/'lexer-v2.hepta').read_bytes()));mi=(MODDIR/'built/first.image.bin').read_bytes();module_owner=NativeHiaJsonImage(mi,sha(mi));module_owner._bind_manifest_source(sha((MODDIR/'module-structure.hepta').read_bytes()));assert sha(li)=='f5857e74efdb6fe58486c8e24d7a44f47b28bde875f603ca77234cef69d02f03' and sha(mi)=='7655547a1f424ae9a802d8793f6d8c8cdb18defd7160b676e3bc7a477fd58cba';positives=[];negatives=[]
def token(ledger,i):
 a,b,c,v=struct.unpack_from('<4Q',ledger,64+32*i);return {'kind':a&255,'sub':a>>8,'start':b&0xffffffff,'end':b>>32,'line':c&65535,'col':(c>>16)&65535,'end_line':(c>>32)&65535,'end_col':c>>48,'numeric':v}
def native_modules(raw):
 n=struct.unpack_from('<Q',raw,8)[0];assert len(raw)==64+384*n;return [struct.unpack_from('<48Q',raw,64+384*i) for i in range(n)]
def body_packet(data,ledger,mod):
 first,last=mod[4],mod[5];return frame(ledger[64+32*first:64+32*(last+1)],first,len(data))
def expected_topology(fn):
 """Independent original AST preorder control ownership; no feeds into native parser."""
 rows=[]
 def walk(stmts,parent=0,branch=0,depth=0):
  for s in stmts:
   k={ast.Assign:1,ast.Return:2,ast.Expr:3,ast.If:4,ast.While:5}[type(s)];idx=len(rows)+1;rows.append((k,s,parent,branch,depth,0))
   if k==4:
    walk(s.body,idx,1,depth+1)
    if s.orelse:rows.append((6,s,parent,branch,depth,idx));walk(s.orelse,idx,2,depth+1)
   elif k==5:
    assert not s.orelse;walk(s.body,idx,3,depth+1)
 walk(fn.body);return rows

def compare(data,ledger,mod,fn,records):
 expected=expected_topology(fn);assert len(records)==len(expected),(fn.name,len(records),len(expected));code=set();covered=set();refs=[]
 def spelling(i):t=token(ledger,i);return data[t['start']:t['end']].decode('ascii')
 for i in range(mod[4]+1,mod[5]):
  if token(ledger,i)['kind'] in (1,2,3):code.add(i)
 for row,(k,s,parent,branch,depth,attach) in zip(records,expected,strict=True):
  assert [row['kind'],row['parent_owner'],row['parent_branch'],row['depth'],row['else_if_owner']]==[k,parent,branch,depth,attach],(fn.name,row,k,parent,branch,depth,attach)
  a,b=row['start_token'],row['end_token'];ta,tb=token(ledger,a),token(ledger,b);assert row['source_start']==ta['start'] and row['source_end']==tb['end'] and row['start_position']==ta['line']|(ta['col']<<16) and row['end_position']==tb['end_line']|(tb['end_col']<<16) and token(ledger,row['newline_token'])['kind']==4;assert mod[4]<a<=b<row['newline_token']<mod[5]
  for j in range(a,b+1):
   if token(ledger,j)['kind'] in (1,2,3):assert j not in covered;covered.add(j)
  if k==6:
   assert spelling(a)=='else' and spelling(b)==':' and row['expression_start']==row['expression_end']==row['target_token']==0;assert (ta['line'],ta['col'])>(s.body[-1].end_lineno,s.body[-1].end_col_offset) and (tb['end_line'],tb['end_col'])<(s.orelse[0].lineno,s.orelse[0].col_offset);refs.append({'kind':k,'attached_if':attach});continue
  assert (ta['line'],ta['col'])==(s.lineno,s.col_offset), (fn.name,row,ast.dump(s))
  if k<=3:assert (tb['end_line'],tb['end_col'])==(s.end_lineno,s.end_col_offset)
  else:assert spelling(b)==':' and (tb['end_line'],tb['end_col'])<(s.body[0].lineno,s.body[0].col_offset)
  if k==1:assert len(s.targets)==1 and type(s.targets[0]) is ast.Name and spelling(row['target_token'])==s.targets[0].id;exp=s.value
  elif k in (2,3):assert row['target_token']==0;exp=s.value
  else:assert row['target_token']==0;exp=s.test
  if k==3:assert type(exp) is ast.Call
  x,y=row['expression_start'],row['expression_end'];assert a<=x<=y<=b;tx,ty=token(ledger,x),token(ledger,y);raw=data[tx['start']:ty['end']].decode('ascii');parsed=ast.parse(raw,mode='eval').body;assert ast.dump(parsed,include_attributes=False)==ast.dump(exp,include_attributes=False),(fn.name,raw,ast.dump(exp));refs.append({'kind':k,'parent':parent,'branch':branch,'expression_source_sha256':sha(raw.encode('ascii')),'expression_source_bytes':len(raw),'expression_token_start':x,'expression_token_end':y})
 assert covered==code,(fn.name,len(covered),len(code),sorted(code-covered)[:12]);return refs

def positive(label,data,ledger,mod,fn,cap=1048576):
 packet=body_packet(data,ledger,mod);status,out,w=_invoke(owner,image,packet,cap,16);assert HEADER<=status<=cap,(label,status,len(packet));assert out[status:]==b'\xa5'*(cap-status) and w==b'\x6b'*16;actual=out[:status];magic,n,tn,base,row,*z=struct.unpack_from('<8Q',actual);assert magic==MAGIC and tn==mod[5]-mod[4]+1 and base==mod[4] and row==ROW and not any(z) and len(actual)==64+128*n and n<=512;records=[decode(actual[p:p+ROW]) for p in range(64,len(actual),ROW)];refs=compare(data,ledger,mod,fn,records);positives.append({'label':label,'function':fn.name,'packet_sha256':sha(packet),'packet_hex':packet.hex(),'actual_output_sha256':sha(actual),'actual_output_hex':actual.hex(),'actual_stmt_records':n,'independent_statement_records':refs,'capacity':cap,'workspace_sha256':sha(w),'input_and_guards_unchanged':True});return actual

def native_lex_module(data):
 st,out,w=_invoke(lexer,li,data,1048576,16);assert 64<=st<=1048576 and out[st:]==b'\xa5'*(1048576-st) and w==b'\x6b'*16;ledger=out[:st];st,out,w=_invoke(module_owner,mi,ledger,65536,16);assert 64<=st<=65536 and out[st:]==b'\xa5'*(65536-st) and w==b'\x6b'*16;return ledger,native_modules(out[:st])
def refuse(label,packet,cap=4096,work=16):
 status,out,w=_invoke(owner,image,packet,cap,work);assert status==0xfffffffd and out==b'\xa5'*cap and w==b'\x6b'*work,(label,status);negatives.append({'label':label,'input_packet_hex':packet.hex(),'input_sha256':sha(packet),'capacity':cap,'workspace':work,'status':status,'output_sha256':sha(out),'workspace_sha256':sha(w),'input_and_guards_unchanged':True})
try:
 mods=native_modules(modraw);functions=ast.parse(source.decode('ascii')).body;assert len(mods)==len(functions)==126
 for i,(m,f) in enumerate(zip(mods,functions,strict=True)):positive('original-'+str(i),source,lexraw,m,f)
 original_count=len(positives);assert original_count==126
 cases={'nested-if-else':b'def f(x:u64) -> u64:\n    if x:\n        if x==1:\n            return 2\n        else:\n            return x\n    else:\n        return 0\n','while-if-else':b'def f(x:u64) -> u64:\n    while x>0:\n        if x==1:\n            call(x)\n        else:\n            x=x-1\n    return x\n','multiline-call-expression':b'def f(x:u64) -> u64:\n    x=(\n      x + 1\n    )\n    call(\n       x,2\n    )\n    return x\n','comments':b'def f(x:u64) -> u64:\n    if x:\n        # body comment\n        return 1\n    # comment before else\n    else:\n        return 0\n','dedent-two-levels':b'def f(x:u64) -> u64:\n    if x:\n        while x:\n            x=x-1\n    else:\n        return 0\n    return x\n'}
 for name,data in cases.items():
  ledger,ms=native_lex_module(data);positive(name,data,ledger,ms[0],ast.parse(data.decode()).body[0],65536)
 valid=b'def f(x:u64) -> u64:\n    return x\n';vl,vm=native_lex_module(valid);packet=body_packet(valid,vl,vm[0]);
 def mutate(b,word,value):p=bytearray(b);struct.pack_into('<Q',p,8*word,value);return bytes(p)
 for name,word,value in [('magic',0,0),('count-low',1,1),('count-high',1,2049),('base-zero',2,0),('base-over',2,32767),('source-zero',3,0),('source-high',3,1048577),('reserved',4,1),('first-indent-missing',8,1),('first-token-subtype',8,5+256),('token-start-end-invalid',9,1<<63),('token-pos-invalid',10,0)]:refuse(name,mutate(packet,word,value))
 for name,data in [('missing-return-expression',b'def f() -> u64:\n    return\n'),('missing-if-expression',b'def f() -> u64:\n    if :\n        return 1\n'),('if-no-colon',b'def f() -> u64:\n    if True\n        return 1\n'),('while-no-colon',b'def f() -> u64:\n    while True\n        return 1\n'),('missing-if-indent',b'def f() -> u64:\n    if True:\n    return 0\n'),('orphan-else',b'def f() -> u64:\n    else:\n        return 0\n'),('while-else',b'def f() -> u64:\n    while True:\n        return 1\n    else:\n        return 0\n'),('else-extra',b'def f() -> u64:\n    if True:\n        return 1\n    else x:\n        return 0\n'),('unsupported-expression-start',b'def f() -> u64:\n    1\n'),('bare-name-expression',b'def f() -> u64:\n    x\n'),('multi-target',b'def f() -> u64:\n    x,y=1\n'),('missing-assignment-expression',b'def f() -> u64:\n    x=\n')]:
  ledger,ms=native_lex_module(data);refuse(name,body_packet(data,ledger,ms[0]))
 refuse('truncated',packet[:-1]);refuse('trailing',packet+b'\0');refuse('input-cap',packet+b'\0'*1048576)
 for c in (0,63,64,191,1048577):refuse('capacity-'+str(c),packet,c)
 for w in (0,15,65):refuse('workspace-'+str(w),packet,4096,w)
 maxorig=max(positives[:126],key=lambda x:x['actual_stmt_records']);refuse('actual-largest-function-capacity-short',bytes.fromhex(maxorig['packet_hex']),64+128*maxorig['actual_stmt_records']-1)
finally:owner._mapping.close();lexer._mapping.close();module_owner._mapping.close()
report={'status':'SCOPED_NATIVE_AUTHOR_STATEMENT_CONTROL_STRUCTURE_ACTUAL_PASS','original_source_sha256':sha(source),'original_lex_ledger_sha256':sha(lexraw),'original_module_plan_sha256':sha(modraw),'native_source_sha256':sha(native_source),'native_image_sha256':sha(image),'actual_original_functions':126,'actual_original_statement_records':sum(x['actual_stmt_records'] for x in positives[:126]),'actual_original_expression_ranges':sum(1 for x in positives[:126] for r in x['independent_statement_records'] if r['kind']!=6),'actual_positive_cases':len(positives),'actual_negative_cases':len(negatives),'actual_positive_records':positives,'actual_raw_refusals':negatives,'complete_body_token_coverage_and_original_control_topology_exact':True,'expression_ast_node_parse_performed':False,'generic_python_admission':False,'current_cold_admission_inherited':False,'default_changed':False};raw=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'runtime':sys.version,'actual_raw_sha256':sha(raw),'actual_original_stage_a_and_b1_exact':True},sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('actual_positive_records','actual_raw_refusals')},sort_keys=True));print('raw_sha256',sha(raw),'gzip_sha256',sha((OUT/'REPORT.json.gz').read_bytes()))
