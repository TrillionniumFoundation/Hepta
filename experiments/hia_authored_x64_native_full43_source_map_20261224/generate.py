"""Actual HIA token-level ASCII finite grammar -> unchanged packed parser/planner -> machine bytes."""
from pathlib import Path
import ctypes,hashlib,json,re,sys,struct,importlib.util,random
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map,canonicalize_assembly
from hepta.hia_program_native import build_program_machine
from hepta.hia_machine_elf import write_elf_object
from bind import bind,sha,req
H=Path(__file__).resolve().parent;wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();h=lambda p:sha(p.read_bytes());FIELDS=('record_count','outer_offset','outer_size','helper_offset','helper_size','text_size','first_pc','second_pc','second_kind');MASK=(1<<56)-1;COUNTMASK=(1<<11)-1

def unpack(w):
 if not w:return b''
 n=w>>56;req(1<=n<=7 and (w&MASK)<1<<(8*n),'native word length/padding');return w.to_bytes(11,'little')[:n]
def progress(s):return s&65535
def bytecount(s):return (s>>47)&COUNTMASK
def query(order,strategy,ix):return ix|(order<<8)|(strategy<<9)
def parse(raw,start,step,table):
 state=start(11);req(state==1,'native initial state');trace=[];starts=[];lineends=[];digits=[]
 for i,b in enumerate(raw):
  req(bytecount(state)==i,'actual native physical byte-count matches raw offset');pos=progress(state);row=table.get(pos);nxt=step(11,state,b);trace.append((i,b,state,nxt))
  if nxt==0:return 0,trace,starts,lineends,digits
  req(bytecount(nxt)==i+1,'actual native consumed exactly one byte')
  if row is not None and row['mode']==3 and b not in (32,9):
   req(progress(nxt)==row['next'],'actual token boundary transition');starts.append({'token':row['token'],'raw_offset':i,'old_progress':pos,'new_progress':progress(nxt)})
  if row is not None and row['mode'] in (4,5) and b==10:lineends.append({'raw_offset':i,'CRLF':row['mode']==5,'old_progress':pos,'new_progress':progress(nxt)})
  if pos==60000 and 48<=b<=57:starts.append({'token':table[pos]['token'],'raw_offset':i,'old_progress':pos,'new_progress':progress(nxt)})
  if 60000<=pos<=60010 and b==10:lineends.append({'raw_offset':i,'CRLF':False,'old_progress':pos,'new_progress':progress(nxt)})
  if 60000<=pos<=60010:digits.append({'raw_offset':i,'actual_byte':b,'old_progress':pos,'new_progress':progress(nxt)})
  state=nxt
 return state,trace,starts,lineends,digits

def emit(finish,state,order,strategy):
 meta={k:finish(11,state,query(order,strategy,32+i))-1 for i,k in enumerate(FIELDS)};req(all(v>=0 for v in meta.values()) and 1<=meta['record_count']<=16 and 1<=meta['text_size']<=128,'actual native token parse metadata');ws=[finish(11,state,query(order,strategy,i)) for i in range(meta['record_count'])];req(all(ws),'actual native code words');text=b''.join(unpack(w) for w in ws);req(len(text)==meta['text_size'],'native text extent');obj=write_elf_object(text,[{'name':'outer','offset':meta['outer_offset'],'size':meta['outer_size'],'global':True},{'name':'helper','offset':meta['helper_offset'],'size':meta['helper_size'],'global':False}],[],text_alignment=16);t,bi=bind(obj);req(t==text,'independent actual native ELF binding');return ws,meta,text,obj,bi

MASK64=(1<<64)-1
def event_words(event,trace):
 words=[]
 for i,b,st,nxt in trace:
  w=event(13,st,b);req((w==MASK64)==(nxt==0),'native event refusal exact actual previous byte transition')
  if w not in (0,MASK64):
   id=w&255;kind=(w>>8)&3;start=(w>>10)&2047;end=(w>>21)&2047
   req(w<1<<32 and 1<=id<=5 and 1<=kind<=3,'native event bounded wire')
   req(start==i if kind&1 else start==0,'native event actual start byte')
   req(end==(i if id==3 else i+1) if kind&2 else end==0,'native event actual exclusive end byte')
  words.append(w)
 return words
def native_provenance(event,span,trace,state,src,rendered,rec):
 words=event_words(event,trace);req(all(w!=MASK64 for w in words),'valid complete native source event replay')
 found={}
 for w in words:
  if not w:continue
  id=w&255;kind=(w>>8)&3;start=(w>>10)&2047;end=(w>>21)&2047
  r=found.setdefault(id,{})
  if kind&1:req('start' not in r,'exact one native source event start');r['start']=start
  if kind&2:req('end' not in r,'exact one native source event end');r['end']=end
 req(set(found)=={1,2,3,4,5} and all(set(x)=={'start','end'} for x in found.values()),'native source event complete five spans')
 raw_expected=[m.span(1) for m in re.finditer(rb'block[ \t]+entry\((\*)\)',src)]+[re.search(rb'const[ \t]+([0-9]+)',src).span(1)]+[m.span(1) for m in re.finditer(rb'call[ \t]+(helper)\(',src)]
 got=[(found[i]['start'],found[i]['end']) for i in range(1,6)];req(got==raw_expected,'native event offsets exact independent raw lexical spans')
 migration=rec['migration']['normalization_provenance'];native_spans=[]
 paths=['/functions/0/blocks/0/params/0','/functions/0/blocks/0/params/1','/functions/1/blocks/0/params/0','/functions/1/blocks/0/params/1','/functions/1/blocks/0/params/2','/functions/0/blocks/0/ops/0/attrs','/functions/1/blocks/0/ops/0/attrs','/functions/1/blocks/0/ops/1/attrs']
 ids=[1,1,2,2,2,3,4,5,3,4,5]
 for i,id in enumerate(ids):
  w=span(14,state,i);pair=(w&65535,(w>>16)&65535);req(w>>32==0 and 0<=pair[0]<pair[1]<=len(rendered),'actual native canonical span bounded')
  if i<8:
   n=next(z for z in migration['nodes'] if z['path']==paths[i]);a=n['source'];b=n['canonical'];req((a['byte_start'],a['byte_end'])==got[id-1] and pair==(b['byte_start'],b['byte_end']),'native raw/canonical span exact unchanged complete ordinary migration path')
  else:
   orig=src[got[id-1][0]:got[id-1][1]];req(rendered[pair[0]:pair[1]]==orig,'actual native lexical canonical digit/helper bytes')
  native_spans.append({'selector':i,'source_event_id':id,'raw_start':got[id-1][0],'raw_end':got[id-1][1],'canonical_start':pair[0],'canonical_end':pair[1],'path':paths[i] if i<8 else ['canonical_literal_digits','canonical_first_callee_symbol','canonical_second_callee_symbol'][i-8],'actual_native_word':w})
 invalid=[11,12,1024,MASK64];neg=[span(14,state,i) for i in invalid];req(neg==[0]*4,'native canonical span unsupported selectors refuse')
 return {'actual_event_words':words,'raw_events':found,'canonical_spans':native_spans,'invalid_span_selectors':invalid,'invalid_span_results':neg},len(words),len(ids)+len(invalid)
def full_event_words(event,trace):
 rows=[];mask43=(1<<43)-1
 for i,b,st,nxt in trace:
  words=[event(15,st,b,q) for q in (0,1)]
  req(all((w==MASK64)==(nxt==0) for w in words),'native full map event exactly follows old actual transition refusal')
  for q,w in enumerate(words):
   if w in (0,MASK64):continue
   mask=w&mask43;off=w>>43;req(0<mask<=mask43 and 0<=off<=1024 and w>>54==0,'actual native map event packed extent')
   req(off==(i if q==0 or mask==1280 else i+1),'actual native full map byte offset')
  rows.append(words)
 return rows
def full_native_map(event,span,trace,state,src,rendered,rec,roster):
 words=full_event_words(event,trace);req(all(MASK64 not in w for w in words),'actual complete raw source full map no rejected event')
 found={0:{},1:{}};mask43=(1<<43)-1
 for i,row in enumerate(words):
  for q,w in enumerate(row):
   if not w:continue
   mask=w&mask43;off=w>>43
   for id in range(43):
    if mask&(1<<id):req(id not in found[q],'each exact path native start/end emitted once');found[q][id]=off
 req(set(found[0])==set(found[1])==set(range(43)),'actual native full path begin/end complete')
 full=rec['migration']['normalization_provenance'];nodes=full['nodes'];req(full['complete'] and full['node_count']==len(nodes)==43 and len({n['path'] for n in nodes})==43 and not full['mapping_grants_admission'],'unchanged ordinary complete path roster')
 actual=[]
 for id,r in enumerate(roster):
  n=nodes[id];req(r['id']==id and r['path']==n['path'] and r['kind']==n['kind'],'immutable exact full structural path/kind roster')
  a=(found[0][id],found[1][id]);w=span(16,state,id);b=(w&65535,(w>>16)&65535)
  req(w>>32==0 and 0<=a[0]<a[1]<=len(src) and 0<=b[0]<b[1]<=len(rendered),'actual full native source and canonical extent')
  req(a==(n['source']['byte_start'],n['source']['byte_end']) and b==(n['canonical']['byte_start'],n['canonical']['byte_end']),'every exact actual full native source/canonical path equals independent ordinary complete map '+r['path'])
  actual.append({'id':id,'path':r['path'],'kind':r['kind'],'raw_start':a[0],'raw_end':a[1],'canonical_start':b[0],'canonical_end':b[1],'actual_native_span_word':w})
 invalid=[43,44,1024,MASK64];negative=[span(16,state,i) for i in invalid];req(negative==[0]*4,'actual full map unsupported canonical selector refuses')
 return {'actual_raw_event_words':words,'actual_full_path_spans':actual,'invalid_span_selectors':invalid,'invalid_span_results':negative,'path_count':43,'ordinary_full_map_complete':True,'grants_admission':False},len(words)*2,43+len(invalid)
def native_projection(renderer,state,src):
 migration=canonicalize_assembly(src,include_provenance=True);expected=migration['source'].encode();native_count=renderer(12,state,0);req(native_count==len(expected) and 487<=native_count<=496,'actual native canonical length')
 actual=[renderer(12,state,i+1) for i in range(native_count)];req(all(1<=b<=127 for b in actual),'actual native canonical ASCII byte');rendered=bytes(actual);req(rendered==expected,'actual complete native canonical exact ordinary projection')
 outside=[native_count+1,1024,1025,(1<<64)-1];neg=[renderer(12,state,x) for x in outside];req(neg==[0]*len(outside),'actual out-of-bounds native renderer refuses')
 checked,srcmap=assemble_program_with_map(src);v1,canonicalmap=assemble_program_with_map(rendered);req(checked.canonical_bytes==v1.canonical_bytes and migration['canonical_core_bytes_equal'] and migration['canonical_source_sha256']==sha(rendered) and not migration['implicit_core_version_upgrade'],'independent ordinary exact v2 and rendered native v1 canonical Core identity')
 return rendered,{'native_length':native_count,'native_bytes_sha256':sha(rendered),'native_byte_queries':native_count,'invalid_selectors':outside,'invalid_results':neg,'canonical_source_map':canonicalmap,'raw_source_map_sha256':sha(wire(srcmap)),'migration':migration},native_count+1+len(outside)
def variants(raw):
 return {'canonical':raw,'expanded_spaces':re.sub(rb' +',b'   ',raw),'tabs':re.sub(rb' +',b'\t',raw),'CRLF':raw.replace(b'\n',b'\r\n'),'mixed':b''.join(b'\t'+line.replace(b' ',b'  ')+b' \t'+(b'\r\n' if i%2 else b'\n') for i,line in enumerate(raw.splitlines())),'no_indent':b''.join(line.lstrip(b' ')+b'\n' for line in raw.splitlines()),'exact_1024_byte_cap':b' '*(1024-len(raw))+raw}

def main():
 out=Path(sys.argv[1]).resolve();prior=Path(sys.argv[2]).resolve();packed=Path(sys.argv[3]).resolve();out.mkdir();old=json.loads((prior/'generate.json').read_bytes());pack=json.loads((packed/'generate.json').read_bytes());req(h(prior/'generate.json')=='bfd3ecc98a1c91f47c693eab3b80779292effc8a4ad5bacc6bc0b0733127222a','exact prior #1654 original native source/machine subject');req(h(packed/'generate.json')=='2ae5fac9cd55ccfc912dd411e12f46884014b90ef1fc9e81c404e28d24ac2848' and h(packed/'source-parser.so')==pack['source_parser_linked_sha256'],'exact prior #1650 native packed parser oracle')
 spec=importlib.util.spec_from_file_location('prior_source_codec',packed.parent/'generate.py');codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec);oldfn=ctypes.CDLL(str(packed/'source-parser.so')).native_source_plan;oldfn.argtypes=[ctypes.c_uint64]*6;oldfn.restype=ctypes.c_uint64
 grammar=json.loads((H/'grammar.json').read_bytes());table={r['id']:r for r in grammar['state_rows']};raw=(H/'token_text.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='aa33c1aa72887c969887ff4c96722be1700d6b41b0c361d73b13c450ed30248e','exact pure native token grammar Core');o=out/'token-parser.o';so=out/'token-parser.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual native token DFA built');lib=ctypes.CDLL(str(so));start=lib.token_start;step=lib.token_step;finish=lib.token_finish;start.argtypes=[ctypes.c_uint64];start.restype=ctypes.c_uint64;step.argtypes=[ctypes.c_uint64]*3;step.restype=ctypes.c_uint64;finish.argtypes=[ctypes.c_uint64]*3;finish.restype=ctypes.c_uint64;renderer=lib.canonical_byte;renderer.argtypes=[ctypes.c_uint64]*3;renderer.restype=ctypes.c_uint64;event=lib.source_event;event.argtypes=[ctypes.c_uint64]*3;event.restype=ctypes.c_uint64;span=lib.canonical_span;span.argtypes=[ctypes.c_uint64]*3;span.restype=ctypes.c_uint64;full_event=lib.full_map_event;full_event.argtypes=[ctypes.c_uint64]*4;full_event.restype=ctypes.c_uint64;full_span=lib.full_map_span;full_span.argtypes=[ctypes.c_uint64]*3;full_span.restype=ctypes.c_uint64;full_roster=json.loads((H/'fullmap-table.json').read_bytes())['paths']
 original=(H/'internal-v2.hepta').read_bytes();at=original.index(b'17\n');counts={'start':0,'step':0,'finish':0,'render':0,'event':0,'span':0,'full_event':0,'full_span':0};negative=[];malformed=[];positive=[];objects={}
 sample,trace,ts,ls,dig=parse(original,start,step,table);counts['start']+=1;counts['step']+=len(trace);req(progress(sample)==61000 and bytecount(sample)==len(original),'actual original complete ASCII token parse')
 # Actual independent mutation of each fixed token byte; whitespace variants are explicitly legal only at grammar gaps.
 # If a changed first token char is space/tab, the DFA can consume it as gap, then replay original suffix to ensure full mutant refuses.
 for i,b,st,nxt in trace:
  if b in (9,10,13,32) or i in (at,at+1):continue
  for bit in range(8):
   bad=b^(1<<bit);z=step(11,st,bad);counts['step']+=1;follow=0
   if z:
    for x in original[i+1:]:
     z=step(11,z,x);counts['step']+=1;follow+=1
     if not z:break
   terminal=0
   if z:terminal=finish(11,z,32);counts['finish']+=1
   req(terminal==0,'actual fixed token byte mutant unexpectedly accepted');negative.append({'kind':'fixed_token_byte_bit_mutation','byte_offset':i,'original':b,'bit':bit,'mutated':bad,'reachable_state':st,'suffix_steps_after_mutation':follow,'actual_final':terminal,'actual_terminal_state':z})
 for tag in (0,7,8,9,(1<<64)-1):
  v=start(tag);counts['start']+=1;req(v==0,'old/wrong start tag refusal');negative.append({'kind':'wrong_start_tag','tag':tag,'actual_state':v})
 for args in ((7,1,104),(11,0,104),(11,1<<63,104),(11,61000,104),(11,(1024<<47)|1,32),(11,1,128),(11,65535,104)):
  v=step(*args);counts['step']+=1;req(v==0,'invalid native token state/tag/byte refusal');negative.append({'kind':'invalid_step','args':args,'actual_result':v})
 for args in ((7,sample,32),(11,1,32),(11,sample-1,32),(11,sample,1024),(11,sample,255),(11,61000,32),(11,(1025<<47)|61000,32)):
  v=finish(*args);counts['finish']+=1;req(v==0,'invalid terminal count/tag/query refused');negative.append({'kind':'invalid_finish','args':args,'actual_result':v})
 full_event_negative=[]
 for args in ((13,1,104,0),(15,0,104,0),(15,1<<63,104,0),(15,61000,104,0),(15,(1024<<47)|1,32,0),(15,1,128,0),(15,65535,104,0),(15,1,104,2),(15,1,104,MASK64)):
  v=full_event(*args);counts['full_event']+=1;req(v==MASK64,'actual full map event wrong tag/state/byte/query refusal');full_event_negative.append({'args':args,'actual_result':v})
 full_span_negative=[]
 for args in ((14,sample,0),(0,sample,1),(16,0,0),(16,1,0),(16,sample-1,0),(16,61000,0),(16,(1025<<47)|61000,0),(16,sample|(1<<63),1)):
  v=full_span(*args);counts['full_span']+=1;req(v==0,'actual full map canonical span wrong tag/state refusal');full_span_negative.append({'args':args,'actual_result':v})
 event_negative=[]
 for args in ((12,1,104),(13,0,104),(13,1<<63,104),(13,61000,104),(13,(1024<<47)|1,32),(13,1,128),(13,65535,104)):
  v=event(*args);counts['event']+=1;req(v==MASK64,'native provenance event wrong tag/state/byte refusal');event_negative.append({'args':args,'actual_result':v})
 span_negative=[]
 for args in ((13,sample,0),(0,sample,1),(14,0,0),(14,1,0),(14,sample-1,0),(14,61000,0),(14,(1025<<47)|61000,0),(14,sample|(1<<63),1)):
  v=span(*args);counts['span']+=1;req(v==0,'native canonical span wrong tag/state refusal');span_negative.append({'args':args,'actual_result':v})
 renderer_negative=[]
 for args in ((11,sample,0),(0,sample,1),(12,0,0),(12,1,0),(12,sample-1,0),(12,61000,0),(12,(1025<<47)|61000,0),(12,sample|(1<<63),1)):
  v=renderer(*args);counts['render']+=1;req(v==0,'actual native canonical rendering wrong tag/state refusal');renderer_negative.append({'args':args,'actual_result':v})
 tests={
  'bare_CR':original.replace(b'\n',b'\r',1),'CR_space_LF':original.replace(b'\n',b'\r \n',1),'CR_tab_LF':original.replace(b'\n',b'\r\t\n',1),'CRCRLF':original.replace(b'\n',b'\r\r\n',1),'internal_CRLF':original.replace(b'hia-asm.v2',b'hia-\r\nasm.v2',1),'extra_blank_line':original.replace(b'\n',b'\n\n',1),'missing_required_hspace':original.replace(b'hia-asm.v2 ',b'hia-asm.v2',1),'split_type_token':original.replace(b'factor:u64',b'factor :u64',1),'spot_newline_in_token':original.replace(b'factor:u64',b'factor:\nu64',1),'factor_inside_token_whitespace':original.replace(b'const 17',b'const17',1),'decimal_split':original.replace(b'17\n',b'1 7\n',1),'form_feed':original.replace(b'exports',b'\x0cexports',1),'vertical_tab':original.replace(b'exports',b'\x0bexports',1),'nonascii_whitespace':original.replace(b'exports',b'\xc2\xa0exports',1),'beyond_1024_byte_cap':b' '*(1025-len(original))+original,'trailing_after_final':original+b' ','missing_final_newline':original[:-1],'bare_CR_at_EOF':original[:-1]+b'\r','renamed_SSA':original.replace(b'first:u64',b'first_alt:u64').replace(b'call helper(first,n)',b'call helper(first_alt,n)'),'renamed_module':original.replace(b'two_function_internal_call',b'two_function_alt_call'),'wrong_call_dataflow':original.replace(b'call helper(first,n)',b'call helper(n,first)'),'comment_insert':original.replace(b'exports(outer)\n',b'exports(outer)\n# comment\n'),'leading_zero':original.replace(b'17\n',b'017\n'),'negative_factor':original.replace(b'17\n',b'-17\n'),'plus_factor':original.replace(b'17\n',b'+17\n'),'factor_overflow':original.replace(b'17\n',b'2147483648\n'),'factor_empty':original.replace(b'17\n',b'\n')}
 tests.update({'ordinary_v1_skeleton':(H/'internal.hepta').read_bytes(),'ordinary_v2_explicit_entry':original.replace(b'block entry(*)',b'block entry(a:u64,b:u64)',1),'ordinary_v2_explicit_const':original.replace(b'const 17',b'const() {"value":17}'),'ordinary_v2_explicit_call':original.replace(b'call helper(a,b)',b'call(a,b) {"function":"helper"}'),'ordinary_v2_raw_hex':original.replace(b'const 17',b'const 0x11'),'comment_inline':original.replace(b'const 17',b'const 17 # comment'),'star_inner_whitespace':original.replace(b'entry(*)',b'entry( * )')})
 for name,src in tests.items():
  try:c=assemble_program(src);ordinary={'accepted':True,'core_sha256':c.sha256}
  except ValueError as e:ordinary={'accepted':False,'error':str(e).split('\n')[0]}
  st,t,starts,lineends,digits=parse(src,start,step,table);counts['start']+=1;counts['step']+=len(t);z=finish(11,st,32);counts['finish']+=1;req(z==0,'actual unsupported token source admitted '+name);rz=renderer(12,st,0);counts['render']+=1;req(rz==0,'actual unsupported source canonical renderer refuses '+name);words=event_words(event,t);counts['event']+=len(words);sv=span(14,st,0);counts['span']+=1;req(sv==0,'unsupported complete source canonical map refusal');fw=full_event_words(full_event,t);counts['full_event']+=2*len(fw);fs=full_span(16,st,0);counts['full_span']+=1;req(fs==0,'unsupported complete source full canonical map refusal');malformed.append({'case':name,'ordinary_core_admission':ordinary,'source_sha256':sha(src),'source_bytes':len(src),'native_steps':len(t),'first_refused_byte':t[-1][0] if st==0 else None,'terminal_state':st,'actual_finish':z,'actual_render_length':rz,'actual_event_words':words,'actual_canonical_span':sv,'actual_full_map_words':fw,'actual_full_canonical_span':fs,'partial_events_discarded':True,'no_target_output':True})
 # Two exact source factor families and seven ordinary accepted text variants each; parser input is raw bytes.
 for f in (17,128):
  base=original.replace(b'17\n',(str(f)+'\n').encode());c0=assemble_program(base)
  for variant,src in variants(base).items():
   c=assemble_program(src);req(c.sha256==c0.sha256,'ordinary independent whitespace source exact canonical Core');desc=codec.source_words(c);st,t,starts,lineends,digits=parse(src,start,step,table);counts['start']+=1;counts['step']+=len(t);req(st==61000+f*65536+(len(src)<<47),'independent canonical factor/native physical byte count');
   checked,mp=assemble_program_with_map(src);migration=canonicalize_assembly(src,include_provenance=True);v1=migration['source'].encode();req(checked.sha256==c.sha256 and assemble_program(v1).canonical_bytes==c.canonical_bytes and migration['canonical_core_bytes_equal'] and not migration['implicit_core_version_upgrade'],'ordinary independent v2->v1 exact canonical Core projection')
   exp=[n for n in mp['nodes'] if n['kind'] in ('expanded_attributes','expanded_value_definition')];req(len(exp)==8,'exact five entry parameters + three short attribute provenance')
   actual_const_start=next(d['raw_offset'] for d in digits if d['old_progress']==60000 and 48<=d['actual_byte']<=57);const_end=actual_const_start+len(str(f));star_spans=[m.span(1) for m in re.finditer(rb'block[ \t]+entry\((\*)\)',src)];callee_spans=[m.span(1) for m in re.finditer(rb'call[ \t]+(helper)\(',src)]
   attrs=[n for n in exp if n['kind']=='expanded_attributes'];star=[n for n in exp if n['kind']=='expanded_value_definition'];req([(n['byte_start'],n['byte_end']) for n in attrs]==[(actual_const_start,const_end),*callee_spans] and [(n['byte_start'],n['byte_end']) for n in star]==[star_spans[0]]*2+[star_spans[1]]*3,'ordinary map exact byte spans bound to native decoded source')
   native_v1,native_receipt,native_calls=native_projection(renderer,st,src);counts['render']+=native_calls;req(native_v1==v1,'actual native v1 bytes exact ordinary migration');prov,ec,sc=native_provenance(event,span,t,st,src,native_v1,native_receipt);counts['event']+=ec;counts['span']+=sc;fm,fec,fsc=full_native_map(full_event,full_span,t,st,src,native_v1,native_receipt,full_roster);counts['full_event']+=fec;counts['full_span']+=fsc
   projection=f'factor{f}-{variant}.projection.json';(out/projection).write_bytes(wire({'raw_source_sha256':sha(src),'canonical_sha256':sha(v1),'source_map':mp,'migration':migration,'native_factor_byte_start':actual_const_start,'native_factor_byte_end':const_end,'expanded_spans':exp,'native_renderer':native_receipt,'native_provenance':prov,'native_full_map':fm}));(out/(f'factor{f}-{variant}.v1.hepta')).write_bytes(native_v1)
   independent_tokens=[m.start() for m in re.finditer(rb'[^ \t\r\n]+',src)];independent_lines=[m.end()-1 for m in re.finditer(rb'\r\n|\n',src)];req([v['raw_offset'] for v in starts]==independent_tokens and [v['raw_offset'] for v in lineends]==independent_lines and len(starts)==grammar['token_count'],'actual HIA token-boundary and line-end receipts match raw independent tokenization');tracename=f'factor{f}-{variant}.trace.json';(out/tracename).write_bytes(wire({'trace':t,'token_starts':starts,'line_ends':lineends,'decimal_transitions':digits}));positive.append({'factor':f,'variant':variant,'source_sha256':sha(src),'core_sha256':c.sha256,'source_bytes':len(src),'native_final_state':st,'actual_trace_sha256':h(out/tracename),'token_count':len(starts),'line_end_count':len(lineends),'CRLF_count':sum(z['CRLF'] for z in lineends),'actual_layout_controls':4,'ordinary_projection_file':projection,'ordinary_projection_sha256':h(out/projection)})
   for order in (0,1):
    for strategy in (0,1):
     ws,meta,text,obj,bi=emit(finish,st,order,strategy);counts['finish']+=9+len(ws);req(all(oldfn(*codec.query(desc,order,strategy,32+i))==meta[k]+1 for i,k in enumerate(FIELDS)) and all(oldfn(*codec.query(desc,order,strategy,i))==w for i,w in enumerate(ws)),'actual token source native output equals prior packed parser oracle, no output substitution');base_name=('tail-' if strategy else 'call-')+f'factor{f}-'+('backward' if order else 'forward');name=variant+'-'+base_name;z=old['source_objects'][base_name];req(c.sha256==z['core_sha256'] and ws==z['native_words'] and meta==z['native_metadata'] and obj==(prior/(base_name+'.o')).read_bytes(),'actual parsed whitespace variant exact same canonical Core and machine bytes as original')
     for ext,data in (('.hepta',src),('.core.json',c.canonical_bytes),('.text',text),('.o',obj)):(out/(name+ext)).write_bytes(data)
     objects[name]={'variant':variant,'prior_subject':base_name,'factor':f,'source_sha256':sha(src),'core_sha256':c.sha256,'source_bytes':len(src),'actual_trace_file':tracename,'actual_trace_sha256':h(out/tracename),'native_final_state':st,'layout_order':order,'strategy':strategy,'native_metadata':meta,'native_words':ws,'actual_native_text':text.hex(),'text_sha256':sha(text),'object_sha256':sha(obj),'exact_prior_native_object':True,'binding':bi}
 # Extra decimal boundary sources only as actual token parser controls (no target execution or full plan claims).
 decimal=[]
 for f in (0,1,127,2147483647):
  src=original.replace(b'17\n',(str(f)+'\n').encode());c=assemble_program(src);st,t,*_=parse(src,start,step,table);counts['start']+=1;counts['step']+=len(t);req(st==61000+f*65536+(len(src)<<47),'actual bounded decimal factor parse');z=finish(11,st,32);counts['finish']+=1;req(z>0,'actual valid bounded decimal native metadata');decimal.append({'factor':f,'source_sha256':sha(src),'core_sha256':c.sha256,'actual_native_state':st,'metadata_count_plus_one':z,'target_not_executed':True})
 # Independent larger factor corpus exercises all decimal lengths and transitions without target claims.
 renderer_boundary=[];boundary=sorted(set([0,1,2,9,10,11,17,99,100,101,127,128,255,256,65535,65536,2147483646,2147483647]+[x for k in range(1,10) for x in (10**k-1,10**k,10**k+1)]+[random.Random(20261224+i).randrange(2**31) for i in range(24)]))
 for f in boundary:
  raw=original.replace(b'17\n',(str(f)+'\n').encode());st,t,*_=parse(raw,start,step,table);counts['start']+=1;counts['step']+=len(t);req(st==61000+f*65536+(len(raw)<<47),'actual independent boundary factor source parser')
  rendered,rec,native_calls=native_projection(renderer,st,raw);counts['render']+=native_calls;prov,ec,sc=native_provenance(event,span,t,st,raw,rendered,rec);counts['event']+=ec;counts['span']+=sc;fm,fec,fsc=full_native_map(full_event,full_span,t,st,raw,rendered,rec,full_roster);counts['full_event']+=fec;counts['full_span']+=fsc
  renderer_boundary.append({'factor':f,'raw_source_sha256':sha(raw),'raw_source_bytes':len(raw),'actual_state':st,'actual_rendered_v1_hex':rendered.hex(),'native_receipt':rec,'native_provenance':prov,'native_full_map':fm,'target_not_executed':True})
 req(len(objects)==56 and len(positive)==14,'exact actual accepted whitespace variant roster');(out/'token-controls.json').write_bytes(wire({'actual_sample_trace':trace,'actual_sample_token_starts':ts,'actual_sample_line_ends':ls,'actual_sample_decimal':dig,'fixed_and_state_negative':negative,'complete_unsupported_sources':malformed,'actual_positive_sources':positive,'bounded_decimal_controls':decimal,'renderer_negative':renderer_negative,'renderer_boundary':renderer_boundary,'event_negative':event_negative,'span_negative':span_negative,'full_event_negative':full_event_negative,'full_span_negative':full_span_negative}));(out/'generate.json').write_bytes(wire({'status':'ACTUAL_PURE_HIA_BOUNDED_TOKEN_ASCII_GRAMMAR_TO_NATIVE_MACHINE_BYTES','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','token_parser_source_sha256':h(H/'token_text.hepta'),'token_parser_core_sha256':core.sha256,'token_parser_object_sha256':h(o),'token_parser_linked_sha256':h(so),'grammar_sha256':h(H/'grammar.json'),'prior_narrow_parser_generate_sha256':h(prior/'generate.json'),'prior_packed_parser_generate_sha256':h(packed/'generate.json'),'native_query_counts':counts,'actual_native_calls':sum(counts.values()),'native_fixed_and_state_refusals':len(negative),'complete_unsupported_source_refusals':len(malformed),'ordinary_accepted_text_variants':len(positive),'actual_source_layout_objects':len(objects),'token_controls_sha256':h(out/'token-controls.json'),'rendered_native_source_variants':len(positive),'renderer_boundary_cases':len(renderer_boundary),'renderer_explicit_state_refusals':len(renderer_negative),'actual_native_renderer_queries':counts['render'],'actual_native_event_queries':counts['event'],'actual_native_span_queries':counts['span'],'actual_full_map_event_queries':counts['full_event'],'actual_full_map_span_queries':counts['full_span'],'full_map_explicit_event_refusals':len(full_event_negative),'full_map_explicit_span_refusals':len(full_span_negative),'fullmap_table_sha256':h(H/'fullmap-table.json'),'provenance_explicit_event_refusals':len(event_negative),'provenance_explicit_span_refusals':len(span_negative),'source_objects':objects,'host_raw_source_byte_relay_only':True,'ordinary_source_validation_mandatory':True,'state_not_admission_authority':True,'general_source_parser':False,'native_B3':False,'production':False}));print('actual native calls',counts,'negative',len(negative),'unsupported',len(malformed),'positive',len(positive),'objects',len(objects),h(out/'generate.json'))
if __name__=='__main__':main()
