"""Actual pure HIA canonical ASCII skeleton parser, native factor/typed source/planner output.
Host feeds raw bytes and relays actual state; no source-factor, per-op or layout offsets supplied.
"""
from pathlib import Path
import ctypes,hashlib,json,random,sys,struct,importlib.util
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import build_program_machine
from hepta.hia_machine_elf import write_elf_object
from bind import bind,sha,req
H=Path(__file__).resolve().parent;wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();h=lambda p:sha(p.read_bytes());FIELDS=('record_count','outer_offset','outer_size','helper_offset','helper_size','text_size','first_pc','second_pc','second_kind');MASK=(1<<56)-1

def unpack(w):
 if not w:return b''
 n=w>>56;req(1<=n<=7 and (w&MASK)<1<<(8*n),'native packed machine word length/padding');return w.to_bytes(8,'little')[:n]

def parse(raw,start,step):
 state=start(7);req(state==1,'actual native initial state');trace=[]
 for i,b in enumerate(raw):
  nxt=step(7,state,b);trace.append((i,b,state,nxt))
  if nxt==0:return 0,trace
  state=nxt
 return state,trace

def query(order,strategy,ix):return ix|(order<<8)|(strategy<<9)
def emit(finish,state,order,strategy):
 meta={k:finish(7,state,query(order,strategy,32+i))-1 for i,k in enumerate(FIELDS)};req(all(v>=0 for v in meta.values()) and 1<=meta['record_count']<=16 and 1<=meta['text_size']<=128,'native finish typed/planner metadata');words=[finish(7,state,query(order,strategy,i)) for i in range(meta['record_count'])];req(all(words),'actual native finish planned instruction records');text=b''.join(unpack(w) for w in words);req(len(text)==meta['text_size'],'native text extent');obj=write_elf_object(text,[{'name':'outer','offset':meta['outer_offset'],'size':meta['outer_size'],'global':True},{'name':'helper','offset':meta['helper_offset'],'size':meta['helper_size'],'global':False}],[],text_alignment=16);bound,bi=bind(obj);req(bound==text,'independent exact source-derived machine ELF');return words,meta,text,obj,bi

def main():
 out=Path(sys.argv[1]).resolve();prior=Path(sys.argv[2]).resolve();out.mkdir();old=json.loads((prior/'generate.json').read_bytes());req(h(prior/'generate.json')=='2ae5fac9cd55ccfc912dd411e12f46884014b90ef1fc9e81c404e28d24ac2848' and h(prior/'source-parser.so')==old['source_parser_linked_sha256'],'exact prior #1650 source/active native parser custody')
 # Prior native packed parser plus prior source codec is comparison only; no host-generated source packet or factor supplied to actual textual path.
 spec=importlib.util.spec_from_file_location('prior_source_codec',prior.parent/'generate.py');codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec);oldfn=ctypes.CDLL(str(prior/'source-parser.so')).native_source_plan;oldfn.argtypes=[ctypes.c_uint64]*6;oldfn.restype=ctypes.c_uint64
 raw=(H/'text_skeleton.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='c826304b3e79db1351c02d703e563e4671dbc824f2dc858545c01ffb6714ed59','exact native ASCII text DFA Core');o=out/'text-parser.o';so=out/'text-parser.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual native HIA pure text parser object and DSO');lib=ctypes.CDLL(str(so));start=lib.text_start;step=lib.text_step;finish=lib.text_finish;start.argtypes=[ctypes.c_uint64];start.restype=ctypes.c_uint64;step.argtypes=[ctypes.c_uint64]*3;step.restype=ctypes.c_uint64;finish.argtypes=[ctypes.c_uint64]*3;finish.restype=ctypes.c_uint64
 counts={'start':0,'step':0,'finish':0};rows={};valid=[];negative=[];original=(H/'internal.hepta').read_bytes();at=original.index(b'17}');req(at==186 and len(original)==488,'exact raw source skeleton')
 sample_state,sample_trace=parse(original,start,step);counts['start']+=1;counts['step']+=len(sample_trace);req(sample_state and len(sample_trace)==len(original),'original actual full byte stream parse')
 # Independently mutate each fixed source character from the real reachable original prefix state. Every single bit changes it.
 # Decimal digit positions are semantic fields, not fixed skeleton bytes, tested separately.
 for i,b,st,nxt in sample_trace:
  if i in (at,at+1):continue
  for bit in range(8):
   bad=b^(1<<bit);z=step(7,st,bad);counts['step']+=1;req(z==0,('actual source fixed-byte mutation accepted',i,b,bit,bad,z));negative.append({'kind':'fixed_byte_single_bit','byte_offset':i,'original':b,'bit':bit,'mutated':bad,'reachable_input_state':st,'actual_next_state':z})
 # All invalid decimal characters at each real decimal state; '}' legal after >=1 digits only, ASCII decimal digits may denote a different valid source.
 for i,b,st,nxt in sample_trace[at:at+3]:
  for bad in (0,9,10,13,32,43,45,46,47,58,65,127,128,255):
   z=step(7,st,bad);counts['step']+=1;req(z==0,'actual invalid decimal char refusal');negative.append({'kind':'decimal_invalid_char','byte_offset':i,'mutated':bad,'reachable_input_state':st,'actual_next_state':z})
 for tag in (0,1,6,8,(1<<64)-1):
  z=start(tag);counts['start']+=1;req(z==0,'wrong native text start tag refused');negative.append({'kind':'wrong_start_tag','tag':tag,'actual_state':z})
 for args in ((0,1,104),(7,0,104),(7,1<<63,104),(7,(1<<16)|1,104),(7,198,104),(7,256,104),(7,sample_state,10),(7,65535,104)):
  z=step(*args);counts['step']+=1;req(z==0,'wrong text step state/tag refused');negative.append({'kind':'invalid_state_or_tag','args':args,'actual_next_state':z})
 for args in ((0,sample_state,32),(7,1,32),(7,sample_state-1,32),(7,sample_state,1024),(7,sample_state,255),(7,1<<63,32)):
  z=finish(*args);counts['finish']+=1;req(z==0,'invalid finish state/tag/query refused');negative.append({'kind':'invalid_finish_state_or_query','args':args,'actual_result':z})
 malformed=[]
 tests={
  'leading_space':b' '+original,'extra_inner_whitespace':original.replace(b'  factor:',b'   factor:'),'CRLF':original.replace(b'\n',b'\r\n'),'trailing_space':original+b' ','missing_final_newline':original[:-1],
  'renamed_SSA':original.replace(b'first:u64',b'first_alt:u64').replace(b'call(first,n)',b'call(first_alt,n)'),'renamed_module':original.replace(b'two_function_internal_call',b'two_function_alt_call'),'comment_insert':original.replace(b'exports(outer)\n',b'exports(outer)\n# comment\n'),
  'wrong_call_dataflow':original.replace(b'call(first,n)',b'call(n,first)'),'changed_width':original.replace(b'a:u64',b'a:u32'),'negative_factor':original.replace(b'17}',b'-17}'),'leading_zero_factor':original.replace(b'17}',b'017}'),'plus_factor':original.replace(b'17}',b'+17}'),'quoted_factor':original.replace(b'17}',b'"17"}'),'fractional_factor':original.replace(b'17}',b'17.0}'),'maximum_plus_one':original.replace(b'17}',b'2147483648}'),'too_many_digits':original.replace(b'17}',b'111111111111}'),'empty_factor':original.replace(b'17}',b'}'),'nonascii':original.replace(b'17}',b'1\xff}'),'factor_whitespace':original.replace(b'17}',b'17 }')}
 for label,raw in tests.items():
  try:c=assemble_program(raw);ordinary={'accepted':True,'core_sha256':c.sha256}
  except ValueError as e:ordinary={'accepted':False,'error':str(e).split('\n')[0]}
  st,t=parse(raw,start,step);counts['start']+=1;counts['step']+=len(t);z=finish(7,st,32);counts['finish']+=1;req(z==0,'actual unsupported complete text accepted '+label);malformed.append({'case':label,'ordinary_core_admission':ordinary,'raw_sha256':sha(raw),'raw_bytes':len(raw),'actual_steps':len(t),'first_refused_byte':t[-1][0] if st==0 else None,'terminal_state':st,'actual_finish':z,'no_target_output':True})
 # Ordinary source admission remains independent. Only well-formed checked source is ever used to generate real target objects.
 rng=random.Random(20261224);factors=[0,1,17,127,128,129,255,1000,2147483647]+[rng.randrange(2147483648) for _ in range(3)]
 for f in factors:
  src=original.replace(b'17}',(str(f)+'}').encode());c=assemble_program(src);desc=codec.source_words(c);req(desc[4]==f,'ordinary independently checked actual source factor for control only');st,trace=parse(src,start,step);counts['start']+=1;counts['step']+=len(trace);req(st and len(trace)==len(src),'actual complete exact ASCII source byte stream');req(st==f*65536+556,'independent expected final decimal+position state');
  for order in (0,1):
   for strategy in (0,1):
    ws,meta,text,obj,bi=emit(finish,st,order,strategy);counts['finish']+=9+len(ws)
    req(all(oldfn(*codec.query(desc,order,strategy,32+i))==meta[k]+1 for i,k in enumerate(FIELDS)) and all(oldfn(*codec.query(desc,order,strategy,i))==w for i,w in enumerate(ws)),'fresh native textual parser output equals prior actual packed parser for checked source; comparison only');valid.append({'source_sha256':sha(src),'core_sha256':c.sha256,'source_bytes':len(src),'actual_byte_trace_sha256':sha(wire(trace)),'native_final_state':st,'order':order,'strategy':strategy,'native_metadata':meta,'native_words':ws,'text_sha256':sha(text),'object_sha256':sha(obj),'target_execution_claim':False})
    if f not in (17,128):continue
    name=('tail-' if strategy else 'call-')+f'factor{f}-'+('backward' if order else 'forward');z=old['objects'][name];req(sha(src)==z['source_sha256'] and c.sha256==z['core_sha256'] and ws==z['native_words'] and meta==z['native_metadata'] and obj==(prior/(name+'.o')).read_bytes(),'actual original checked text native output exactly previous prior source/object identity')
    for ext,data in (('.hepta',src),('.core.json',c.canonical_bytes),('.text',text),('.o',obj),('.byte-trace.json',wire(trace))):(out/(name+ext)).write_bytes(data)
    rows[name]={'source_sha256':sha(src),'core_sha256':c.sha256,'source_bytes':len(src),'actual_byte_trace_sha256':sha(wire(trace)),'native_final_state':st,'factor':f,'layout_order':order,'strategy':strategy,'native_metadata':meta,'native_words':ws,'actual_native_text':text.hex(),'text_sha256':sha(text),'object_sha256':sha(obj),'exact_prior_native_object':True,'binding':bi}
 req(len(rows)==8,'exact original target roster');(out/'byte-controls.json').write_bytes(wire({'actual_sample_original_trace':sample_trace,'fixed_and_state_negative':negative,'complete_unsupported_text':malformed,'valid_complete_source_controls':valid}));(out/'generate.json').write_bytes(wire({'status':'ACTUAL_PURE_HIA_EXACT_ASCII_TEXT_SKELETON_TO_NATIVE_MACHINE_BYTES','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','text_parser_core_sha256':core.sha256,'text_parser_source_sha256':h(H/'text_skeleton.hepta'),'text_parser_object_sha256':h(o),'text_parser_linked_sha256':h(so),'prior_packed_parser_generate_sha256':h(prior/'generate.json'),'native_query_counts':counts,'actual_native_calls':sum(counts.values()),'native_fixed_and_state_refusals':len(negative),'complete_unsupported_text_refusals':len(malformed),'native_valid_complete_source_cases':len(factors),'valid_layout_controls':len(valid),'byte_controls_sha256':h(out/'byte-controls.json'),'source_objects':rows,'host_feeds_raw_text_bytes_and_relays_returned_scalar_state_only':True,'ordinary_core_admission_and_independent_external_proof_mandatory':True,'relay_state_not_authenticated_and_not_admission_authority':True,'general_text_parser':False,'old_profiles_changed':False,'native_B3':False,'production':False}));print('actual native calls',counts,'negative',len(negative),'complete malformed',len(malformed),'positive source+layout',len(valid),'exact objects',len(rows),h(out/'generate.json'))
if __name__=='__main__':main()
