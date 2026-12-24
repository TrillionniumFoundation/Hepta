"""Actual explicit experimental hex author projection, no ordinary syntax or default target codegen."""
from pathlib import Path
import ctypes,hashlib,json,random,re,sys,importlib.util
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from hepta.hia_program_native import build_program_machine
from hepta.hia_machine_elf import write_elf_object
from bind import bind,sha,req
from project import native_exports,project,lex_native,decimal_native
H=Path(__file__).resolve().parent;wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();h=lambda p:sha(p.read_bytes())
def oracle(width,raw):
 if not re.fullmatch(rb'0x(?:0|[1-9a-fA-F][0-9a-fA-F]*)',raw):return None
 n=int(raw,16);return n if n<(1<<width) else None

def main():
 out=Path(sys.argv[1]).resolve();prior=Path(sys.argv[2]).resolve();out.mkdir();old=json.loads((prior/'generate.json').read_bytes());req(h(prior/'generate.json')=='eac7523e9dfd6e9b041dfe7e71d6f8397af5f970baf9c8f076573232663475bf' and h(prior/'numeric-lexer.so')==old['numeric_lexer_linked_sha256'],'actual previous #1665 canonical decimal lexer and typed planner artifact');raw=(H/'hex_projection.hepta').read_bytes();c=assemble_program(raw);req(c.sha256=='af1db8d56885227881ef8bdfd1e72841f37f373f7b0e093a9f64cccb0650e968','exact native hex projection Core')
 o=out/'hex-projection.o';so=out/'hex-projection.so';a=build_program_machine(c,o,kind='object');b=build_program_machine(c,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual pure HIA author projection native artifact');lib=native_exports(so);_,start,step,finish,render=lib;counts={k:0 for k in ('hex_start','hex_step','hex_finish','decimal_render')};dec_counts={k:0 for k in ('start','step','finish','plan')};rows=[];controls=[];targets={};rng=random.Random(20261224)
 invalid=[b'',b'0',b'0x',b'0X1',b'0XFF',b'1',b'ff',b'xFF',b'00x1',b'0x00',b'0x01',b'0x0001',b'+0x1',b'-0x1',b'0x+1',b'0x-1',b'0xg',b'0xG',b'0x1_0',b'0x1.0',b' 0x1',b'0x1 ',b'0x\t1',b'0x\xff',b'0x\xef\xbc\x91',b'0xFFFFFFFFFFFFFFFFF']
 for width in (8,32,64):
  maxv=(1<<width)-1;values=set(range(256)) if width==8 else {0,1,2,15,16,17,127,128,255,256,65535,65536,maxv,maxv-1,maxv-2,maxv//16,maxv//16+1,*[16**i for i in range(1,16) if 16**i<=maxv],*[16**i-1 for i in range(1,17) if 16**i-1<=maxv],*[rng.getrandbits(width) for _ in range(40)]}
  lexemes=[]
  for v in sorted(values):
   low=('0x'+format(v,'x')).encode();up=('0x'+format(v,'X')).encode();mixed=('0x'+''.join(ch.upper() if i%2 else ch for i,ch in enumerate(format(v,'x')))).encode();lexemes.extend(dict.fromkeys((low,up,mixed)))
  lexemes +=[('0x'+format(maxv+1,'x')).encode(),('0x'+format(maxv+2,'X')).encode()]+invalid
  for lex in lexemes:
   z=project(width,lex,lib,counts);want=oracle(width,lex);req(z['native_hex']['accepted']==(want is not None),'actual native canonical hex independent expectation')
   if want is not None:
    req(z['native_hex']['value']==want and z['actual_native_decimal_bytes']==str(want),'native decimal digit renderer actual exact full-width value');req(all(not v['ordinary_raw_hex']['accepted'] for v in z['ordinary_unprojected_raw_forms']),'valid experimental hex lexeme remains refused as ordinary raw HIA source');req(all(v['ordinary_projected']['accepted'] and v['ordinary_projected']['actual_value']==want for v in z['projected_sources']),'ordinary projected native decimal source exact value')
   else:req(not z['projected_sources'],'no projected source on native refusal')
   z['independent_expected_unsigned']=want;rows.append(z)
  meta=start(10,width);counts['hex_start']+=1;m0=step(10,meta,0,48,0);v0=step(10,meta,0,48,1);counts['hex_step']+=2;m1=step(10,m0,v0,120,0);v1=step(10,m0,v0,120,1);counts['hex_step']+=2;m2=step(10,m1,v1,49,0);v2=step(10,m1,v1,49,1);counts['hex_step']+=2;req(v0==v1==0 and v2==1,'actual prefix/one-digit native state')
  for st,val,label in ((meta,0,'prefix0'),(m0,0,'prefixx'),(m1,0,'first_hex_digit'),(m2,1,'after_hex_digit')):
   for byte in range(256):
    valid=({48} if label=='prefix0' else {120} if label=='prefixx' else set(range(48,58))|set(range(65,71))|set(range(97,103)))
    if byte in valid:continue
    for sel in (0,1):
     x=step(10,st,val,byte,sel);counts['hex_step']+=1;req(x==0,'actual native invalid prefix/nondigit byte refused');controls.append({'case':'invalid_prefix_or_nondigit','width':width,'state':label,'byte':byte,'selector':sel,'actual_result':x})
  for selector in (20,31,33,255,(1<<64)-1):
   x=render(10,width,maxv,selector);counts['decimal_render']+=1;req(x==0,'actual decimal projection invalid selector refused');controls.append({'case':'invalid_render_selector','width':width,'selector':selector,'actual_result':x})
 for tag,width in ((0,8),(9,64),(11,32),(10,0),(10,16),(10,128)):
  x=start(tag,width);counts['hex_start']+=1;req(x==0,'wrong author tag/width refusal');controls.append({'case':'invalid_hex_start','args':[tag,width],'actual_result':x})
 for args in ((10,0,0,48,0),(10,2049,1,48,0),(10,2050,1,120,0),(10,2053,1,50,0),(10,2052,16,50,0),(10,8196,1,49,2),(9,16385,0,48,0),(10,1<<32,0,48,0),(10,16387,0,1<<63,0),(10,16388,0,49,0)):
  x=step(*args);counts['hex_step']+=1;req(x==0,'actual invalid hex state/tag/selector/leading zero refused');controls.append({'case':'invalid_hex_step','args':args,'actual_result':x})
 for args in ((10,2049,0,0),(10,2050,0,0),(10,2051,0,0),(10,2052,256,0),(9,16388,1,0),(10,16388,1,2),(10,0,0,0)):
  x=finish(*args);counts['hex_finish']+=1;req(x==0,'actual invalid hex finish refused');controls.append({'case':'invalid_hex_finish','args':args,'actual_result':x})
 for args in ((9,8,5,32),(10,16,5,32),(10,8,256,32),(10,32,1<<32,32),(10,64,0,1)):
  x=render(*args);counts['decimal_render']+=1;req(x==0,'actual invalid decimal renderer scope refused');controls.append({'case':'invalid_decimal_render','args':args,'actual_result':x})
 # Actual separate author projection of exact original factor sources, followed ONLY by unchanged prior canonical decimal lexer and typed planner.
 dec_lib=ctypes.CDLL(str(prior/'numeric-lexer.so'));ds=dec_lib.literal_start;dt=dec_lib.literal_step;df=dec_lib.literal_finish;dp=dec_lib.literal_plan;ds.argtypes=[ctypes.c_uint64]*2;ds.restype=ctypes.c_uint64;dt.argtypes=[ctypes.c_uint64]*5;dt.restype=ctypes.c_uint64;df.argtypes=[ctypes.c_uint64]*4;df.restype=ctypes.c_uint64;dp.argtypes=[ctypes.c_uint64]*4;dp.restype=ctypes.c_uint64
 spec=importlib.util.spec_from_file_location('prior_decimal',prior.parent/'generate.py');decimal=importlib.util.module_from_spec(spec);spec.loader.exec_module(decimal);original=(H/'internal.hepta').read_bytes();at=original.index(b'17}');
 for factor,lex in ((17,b'0x11'),(128,b'0x80')):
  projected=project(64,lex,lib,counts);req(projected['native_hex']['accepted'] and projected['native_hex']['value']==factor,'actual experimental author literal original factor value');dec=projected['actual_native_decimal_bytes'].encode();src=original.replace(b'17}',dec+b'}');core,sm=assemble_program_with_map(src);span=next(v for v in sm['nodes'] if v['path']=='/functions/0/blocks/0/ops/0/attrs');req(span['byte_start']<=at and at+len(dec)<=span['byte_end'] and src[at:at+len(dec)]==dec,'actual ordinary projected decimal exact original Core/source map');lexed=decimal.parse(64,dec,ds,dt,df,dec_counts);req(lexed['accepted'] and lexed['acc']==factor,'unchanged actual prior decimal lexer independently consumes projected decimal bytes');trace={'explicit_author_projection':projected,'actual_projected_factor_literal_span':[at,at+len(dec)],'ordinary_factor_attribute_span':span,'projected_ordinary_source_sha256':sha(src),'projected_ordinary_core_sha256':core.sha256,'unchanged_native_decimal_lexer':lexed};(out/(f'factor{factor}.projection-trace.json')).write_bytes(wire(trace))
  for order in (0,1):
   for strategy in (0,1):
    ws,m,text,obj,bi=decimal.emit(dp,lexed['meta'],lexed['acc'],order,strategy);dec_counts['plan']+=9+len(ws);name=('tail-' if strategy else 'call-')+f'factor{factor}-'+('backward' if order else 'forward');z=old['source_objects'][name];req(core.sha256==z['core_sha256'] and sha(src)==z['source_sha256'] and ws==z['native_words'] and m==z['native_metadata'] and obj==(prior/(name+'.o')).read_bytes(),'actual projected ordinary source through unchanged decimal lexer/typed plan reproduces exact native object');
    for ext,data in (('.hepta',src),('.core.json',core.canonical_bytes),('.text',text),('.o',obj)):(out/(name+ext)).write_bytes(data)
    targets[name]={'source_sha256':sha(src),'core_sha256':core.sha256,'factor':factor,'explicit_author_lexeme':lex.decode(),'actual_projection_trace_sha256':h(out/(f'factor{factor}.projection-trace.json')),'layout_order':order,'strategy':strategy,'native_metadata':m,'native_words':ws,'actual_native_text':text.hex(),'text_sha256':sha(text),'object_sha256':sha(obj),'exact_prior_native_object':True,'binding':bi}
 # Explicit valid experimental author projection of lexically legal U64 value beyond existing factor plan; native decimal lexer accepts then unchanged planner refuses.
 z=project(64,b'0x80000000',lib,counts);lexed=decimal.parse(64,z['actual_native_decimal_bytes'].encode(),ds,dt,df,dec_counts);req(lexed['accepted'] and lexed['acc']==2147483648,'valid projected decimal value beyond existing original machine factor');v=dp(9,lexed['meta'],lexed['acc'],32);dec_counts['plan']+=1;req(v==0,'unchanged prior machine factor cap refuses projected out-of-scope value');controls.append({'case':'projected_value_existing_factor_scope_refusal','author_lexeme':'0x80000000','projected_decimal':z['actual_native_decimal_bytes'],'actual_existing_plan_metadata':v,'no_target_output':True})
 req(len(targets)==8,'exact original supported target roster');(out/'hex-controls.json').write_bytes(wire({'author_projection_cases':rows,'native_other_negative_controls':controls}));(out/'generate.json').write_bytes(wire({'status':'ACTUAL_EXPERIMENTAL_HIA_NATIVE_HEX_AUTHOR_TO_ORDINARY_DECIMAL_SOURCE_ONLY','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','hex_projection_source_sha256':h(H/'hex_projection.hepta'),'hex_projection_core_sha256':c.sha256,'hex_projection_object_sha256':h(o),'hex_projection_linked_sha256':h(so),'prior_decimal_lexer_generate_sha256':h(prior/'generate.json'),'actual_native_author_query_counts':counts,'actual_native_author_calls':sum(counts.values()),'actual_unchanged_decimal_native_query_counts':dec_counts,'actual_unchanged_decimal_native_calls':sum(dec_counts.values()),'author_projection_lexical_cases':len(rows),'native_hex_refusals':sum(not z['native_hex']['accepted'] for z in rows),'actual_ordinary_unprojected_hex_refusals_on_valid_author_lexemes':2*sum(z['native_hex']['accepted'] for z in rows),'actual_ordinary_projected_decimal_source_admissions':2*sum(z['native_hex']['accepted'] for z in rows),'other_negative_controls':len(controls),'hex_controls_sha256':h(out/'hex-controls.json'),'source_objects':targets,'experimental_author_projection_only':True,'ordinary_hex_syntax_unchanged_refused':True,'generic_numeric_target_codegen':False,'native_B3':False,'production':False}));print('actual author calls',counts,'prior decimal calls',dec_counts,'cases',len(rows),'refusals',sum(not z['native_hex']['accepted'] for z in rows),'controls',len(controls),'exact original targets',len(targets))
if __name__=='__main__':main()
