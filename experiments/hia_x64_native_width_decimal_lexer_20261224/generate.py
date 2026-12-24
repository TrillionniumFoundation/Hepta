"""Actual HIA pure lexical canonical unsigned decimal with width-aware limits and byte offsets.
Ordinary source admission independent; only exact already-supported typed factor profile emitted.
"""
from pathlib import Path
import ctypes,hashlib,json,random,re,sys,struct
from hepta.hia_agent_assembly import assemble_program_with_map,assemble_program
from hepta.hia_program_native import build_program_machine
from hepta.hia_machine_elf import write_elf_object
from bind import bind,sha,req
H=Path(__file__).resolve().parent;wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();h=lambda p:sha(p.read_bytes());FIELDS=('record_count','outer_offset','outer_size','helper_offset','helper_size','text_size','first_pc','second_pc','second_kind');MASK=(1<<56)-1

def fixture(width,fmt,lex):
 # Independent ordinary-source lexical fixture; exact literal span from raw bytes before admission.
 prefix=(f'hia-asm.{fmt} hepta.hia.program.v8 numeric_probe\nexports(numeric)\nfn numeric() -> (u{width}) effects() entry(entry)\nblock entry()\n  v:u{width} = const'+('() {"value":' if fmt=='v1' else ' ')).encode();post=(b'}' if fmt=='v1' else b'')+b'\n  ret(v)\nend\n';return prefix+lex+post,len(prefix),len(prefix)+len(lex)
def ordinary(raw,start,end):
 try:
  c,m=assemble_program_with_map(raw);d=c.as_dict();v=d['functions'][0]['blocks'][0]['ops'][0]['attrs']['value'];attrs=[z for z in m['nodes'] if z['path']=='/functions/0/blocks/0/ops/0/attrs'];req(len(attrs)==1 and attrs[0]['byte_start']<=start<=end<=attrs[0]['byte_end'],'ordinary actual source-map attribute span covers exact literal');return {'accepted':True,'core_sha256':c.sha256,'ordinary_value':v,'ordinary_attribute_span':attrs[0],'source_sha256':m['source_sha256']}
 except ValueError as e:return {'accepted':False,'error':str(e).split('\n')[0],'code':getattr(e,'code',None)}

def parse(width,lex,start,step,finish,counts):
 m=start(9,width);counts['start']+=1;req(m==width*256+1,'actual native width initialization');v=0;trace=[]
 for off,b in enumerate(lex):
  req((m&255)==off+1,'actual native input byte offset matches count');nm=step(9,m,v,b,0);counts['step']+=1
  if not nm:trace.append({'offset':off,'byte':b,'prior_meta':m,'prior_value':v,'actual_metadata':0,'refused':True});return {'accepted':False,'refused_offset':off,'trace':trace,'meta':0,'acc':0}
  nv=step(9,m,v,b,1);counts['step']+=1;req(nm==m+1,'actual native consumed exactly one decimal byte');trace.append({'offset':off,'byte':b,'prior_meta':m,'prior_value':v,'actual_metadata':nm,'actual_value':nv});m,v=nm,nv
 fm=finish(9,m,v,0);counts['finish']+=1
 if not fm:return {'accepted':False,'refused_offset':len(lex),'trace':trace,'meta':0,'acc':0}
 fv=finish(9,m,v,1);counts['finish']+=1;req(fm==m and fv==v,'native accepted terminal metadata/value');return {'accepted':True,'refused_offset':None,'trace':trace,'meta':m,'acc':v}

def oracle(width,raw):
 # Exact canonical unsigned decimal independent integer model; no code production.
 if not re.fullmatch(rb'0|[1-9][0-9]*',raw):return None
 n=int(raw);return n if n<(1<<width) else None

def unpack(w):
 if not w:return b''
 n=w>>56;req(1<=n<=7 and (w&MASK)<1<<(8*n),'native word length/padding');return w.to_bytes(8,'little')[:n]
def query(order,strategy,ix):return ix|(order<<8)|(strategy<<9)
def emit(fn,meta,value,order,strategy):
 m={k:fn(9,meta,value,query(order,strategy,32+i))-1 for i,k in enumerate(FIELDS)};req(all(v>=0 for v in m.values()) and 1<=m['record_count']<=16 and 1<=m['text_size']<=128,'exact supported factor planner native metadata');ws=[fn(9,meta,value,query(order,strategy,i)) for i in range(m['record_count'])];req(all(ws),'actual native source-profile instruction words');t=b''.join(unpack(w) for w in ws);req(len(t)==m['text_size'],'actual native target extent');obj=write_elf_object(t,[{'name':'outer','offset':m['outer_offset'],'size':m['outer_size'],'global':True},{'name':'helper','offset':m['helper_offset'],'size':m['helper_size'],'global':False}],[],text_alignment=16);bound,bi=bind(obj);req(bound==t,'independent target binding');return ws,m,t,obj,bi

def main():
 out=Path(sys.argv[1]).resolve();prior=Path(sys.argv[2]).resolve();out.mkdir();old=json.loads((prior/'generate.json').read_bytes());req(h(prior/'generate.json')=='2ae5fac9cd55ccfc912dd411e12f46884014b90ef1fc9e81c404e28d24ac2848','exact previous packed native source/planner evidence');raw=(H/'numeric_lexer.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='55b298d15144ce768e9e3d07aac56969b73cf96b2905a45756e27030bc5598bc','exact pure width-aware lexer Core');o=out/'numeric-lexer.o';so=out/'numeric-lexer.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual HIA native lexical parser object DSO');lib=ctypes.CDLL(str(so));start=lib.literal_start;step=lib.literal_step;finish=lib.literal_finish;plan=lib.literal_plan;start.argtypes=[ctypes.c_uint64]*2;start.restype=ctypes.c_uint64;step.argtypes=[ctypes.c_uint64]*5;step.restype=ctypes.c_uint64;finish.argtypes=[ctypes.c_uint64]*4;finish.restype=ctypes.c_uint64;plan.argtypes=[ctypes.c_uint64]*4;plan.restype=ctypes.c_uint64
 counts={'start':0,'step':0,'finish':0,'plan':0};rng=random.Random(20261224);rows=[];controls=[];plan_refusals=[];targets={}
 # Ordinary independently checked v1/v2 source probe for every canonical decimal or rejected spelling.
 invalid=[b'',b'-0',b'-1',b'+1',b'00',b'01',b'0001',b'0x1',b'0XFF',b'0xFFFFFFFFFFFFFFFF',b'0b1',b'1_0',b'1e0',b'1.0',b'"1"',b'true',b'false',b'null',b' 1',b'1 ',b'1\t2',b'1\n2',b'\xff',b'\xef\xbc\x91',b'184467440737095516160']
 for width in (8,32,64):
  maxv=(1<<width)-1
  values=set(range(256)) if width==8 else {0,1,2,9,10,99,100,127,128,255,256,65535,65536,maxv,maxv-1,maxv-2,maxv//10,maxv//10-1,maxv//10+1,*[10**k for k in range(1,20) if 10**k<=maxv],*[10**k-1 for k in range(1,20) if 10**k-1<=maxv],*[rng.getrandbits(width) for _ in range(64)]}
  lexemes=[str(v).encode() for v in sorted(values)]+[str(maxv+1).encode(),str(maxv+2).encode(),str(maxv*10+9).encode()]+invalid
  for lex in lexemes:
   parsed=parse(width,lex,start,step,finish,counts);want=oracle(width,lex);req(parsed['accepted']==(want is not None) and (want is None or parsed['acc']==want),'native exact independent unsigned decimal model')
   formats=[]
   for fmt in ('v1','v2'):
    src,bs,be=fixture(width,fmt,lex);ad=ordinary(src,bs,be);req((not parsed['accepted']) or (ad['accepted'] and ad['ordinary_value']==want),'ordinary source independently accepts exact native canonical unsigned decimal')
    if b'0x' in lex or b'0X' in lex or b'0b' in lex:req(not ad['accepted'] and not parsed['accepted'],'ordinary and native nondecimal prefix refusal')
    formats.append({'form':fmt,'source_sha256':sha(src),'literal_byte_start':bs,'literal_byte_end':be,'native_absolute_refusal_offset':None if parsed['accepted'] else bs+parsed['refused_offset'],'ordinary':ad})
   rows.append({'width':width,'literal_hex_bytes':lex.hex(),'native':parsed,'independent_expected_unsigned':want,'ordinary_forms':formats,'generic_target_code_not_emitted':True})
  # Exhaustive actual nondigit byte controls in both reachable start and after '1' states.
  m=start(9,width);counts['start']+=1;m1=step(9,m,0,49,0);v1=step(9,m,0,49,1);counts['step']+=2;req(v1==1 and m1==m+1,'actual one-digit seed')
  for state,val,label in ((m,0,'start'),(m1,v1,'after_one')):
   for byte in (*range(0,48),*range(58,256)):
    for sel in (0,1):
     z=step(9,state,val,byte,sel);counts['step']+=1;req(z==0,'actual native nondigit refusal');controls.append({'case':'nondigit_byte','width':width,'state':label,'byte':byte,'selector':sel,'actual_result':z})
  # Native scoped planner rejects width8/32; width64 accepts only original factor cap.
  for val in (0,1,maxv):
   q=parse(width,str(val).encode(),start,step,finish,counts)
   if width!=64 or val>2147483647:
    w=plan(9,q['meta'],q['acc'],32);counts['plan']+=1;req(w==0,'outside exact original typed planner width/factor scope');plan_refusals.append({'width':width,'value':val,'actual_plan_metadata':w,'no_target_output':True})
 for tag,width in ((0,8),(8,64),(10,32),(9,0),(9,16),(9,128),(9,(1<<64)-1)):
  z=start(tag,width);counts['start']+=1;req(z==0,'wrong tag/width refused');controls.append({'case':'invalid_start','args':[tag,width],'actual_result':z})
 for tag,meta,acc,byte,sel in ((9,0,0,49,0),(9,2049,1,49,0),(9,2051,1,49,0),(9,2050,10,49,0),(9,2053,255,49,0),(9,8194,1,49,2),(9,16386,1,49,9),(8,16385,0,49,0),(9,1<<32,0,49,0),(9,16385,0,1<<63,0),(9,16386,0,49,0)):
  v=step(tag,meta,acc,byte,sel);counts['step']+=1;req(v==0,'invalid meta/acc/selector/leading-zero continuation refused');controls.append({'case':'invalid_state_or_selector','args':[tag,meta,acc,byte,sel],'actual_result':v})
 for tag,meta,acc,sel in ((9,2049,0,0),(9,2050,256,0),(9,8195,1,0),(9,16385,1,0),(8,16386,1,0),(9,16386,1,2),(9,0,0,0)):
  z=finish(tag,meta,acc,sel);counts['finish']+=1;req(z==0,'invalid finish state/tag/selector refused');controls.append({'case':'invalid_finish','args':[tag,meta,acc,sel],'actual_result':z})
 # Exact admitted original two-function source path only. Host extracts the actual literal source span; no host value or per-op/layout choices supplied to native parser/planner.
 original=(H/'internal.hepta').read_bytes();at=original.index(b'17}');
 for factor in (17,128):
  src=original.replace(b'17}',(str(factor)+'}').encode());c,sm=assemble_program_with_map(src);lit=src[at:src.index(b'}',at)];ad=next(z for z in sm['nodes'] if z['path']=='/functions/0/blocks/0/ops/0/attrs');req(ad['byte_start']<=at and at+len(lit)<=ad['byte_end'] and c.as_dict()['functions'][0]['blocks'][0]['ops'][0]['attrs']['value']==factor,'actual independent source-map literal span and source identity');p=parse(64,lit,start,step,finish,counts);req(p['accepted'] and p['acc']==factor,'native lexical parse from exact raw factor span');rawtrace=wire({'actual_literal_span':[at,at+len(lit)],'ordinary_attribute_span':ad,'native':p});(out/(f'factor{factor}.literal-trace.json')).write_bytes(rawtrace)
  for order in (0,1):
   for strategy in (0,1):
    ws,m,text,obj,bi=emit(plan,p['meta'],p['acc'],order,strategy);counts['plan']+=9+len(ws);name=('tail-' if strategy else 'call-')+f'factor{factor}-'+('backward' if order else 'forward');z=old['objects'][name];req(c.sha256==z['core_sha256'] and sha(src)==z['source_sha256'] and ws==z['native_words'] and m==z['native_metadata'] and obj==(prior/(name+'.o')).read_bytes(),'exact actual parsed original factor source/native typed planner machine bytes')
    for ext,data in (('.hepta',src),('.core.json',c.canonical_bytes),('.text',text),('.o',obj)):(out/(name+ext)).write_bytes(data)
    targets[name]={'source_sha256':sha(src),'core_sha256':c.sha256,'literal_span':[at,at+len(lit)],'literal_trace_sha256':sha(rawtrace),'factor':factor,'layout_order':order,'strategy':strategy,'native_metadata':m,'native_words':ws,'actual_native_text':text.hex(),'text_sha256':sha(text),'object_sha256':sha(obj),'exact_prior_native_object':True,'binding':bi}
 # Lexically valid U64 just outside existing factor capability must still refuse machine output.
 p=parse(64,b'2147483648',start,step,finish,counts);req(p['accepted'],'actual U64 valid beyond machine-plan signed immediate cap');z=plan(9,p['meta'],p['acc'],32);counts['plan']+=1;req(z==0,'original planner fixed signed-immediate operand bound preserved');plan_refusals.append({'width':64,'value':2147483648,'actual_plan_metadata':z,'no_target_output':True})
 req(len(targets)==8,'exact prior supported target roster');(out/'numeric-controls.json').write_bytes(wire({'ordinary_and_native_lexical_cases':rows,'native_other_negative_controls':controls,'existing_typed_planner_refusals':plan_refusals}));(out/'generate.json').write_bytes(wire({'status':'ACTUAL_NATIVE_WIDTH_AWARE_CANONICAL_UNSIGNED_DECIMAL_LEXER_TO_EXISTING_FACTOR_PLAN','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','numeric_lexer_source_sha256':h(H/'numeric_lexer.hepta'),'numeric_lexer_core_sha256':core.sha256,'numeric_lexer_object_sha256':h(o),'numeric_lexer_linked_sha256':h(so),'prior_packed_parser_generate_sha256':h(prior/'generate.json'),'native_query_counts':counts,'actual_native_calls':sum(counts.values()),'lexical_cases':len(rows),'ordinary_source_form_cases':2*len(rows),'native_lexical_refusals':sum(not z['native']['accepted'] for z in rows),'native_other_refusal_controls':len(controls),'existing_typed_planner_refusals':len(plan_refusals),'numeric_controls_sha256':h(out/'numeric-controls.json'),'source_objects':targets,'generic_numeric_target_codegen':False,'ordinary_source_admission_unchanged':True,'native_B3':False,'production':False}));print('actual native call counts',counts,'lexical cases',len(rows),'refusals',sum(not z['native']['accepted'] for z in rows),'other controls',len(controls),'old plan refusals',len(plan_refusals),'exact objects',len(targets))
if __name__=='__main__':main()
