"""Actual pure HIA native finite recipe/layout planner: host supplies descriptor+selector only.
The comparison oracle does not supply output bytes or symbols to the actual target.
"""
from pathlib import Path
import ctypes,hashlib,json,random,struct,sys
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import build_program_machine
from hepta.hia_machine_elf import write_elf_object
from bind import bind,bind_linked,sha,req
H=Path(__file__).resolve().parent;wire=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')).encode();h=lambda p:sha(p.read_bytes());M=(1<<56)-1
FIELDS=('record_count','outer_offset','outer_size','helper_offset','helper_size','text_size','first_pc','second_pc','second_kind')
def word_bytes(w):
 if not w:return b''
 n=w>>56;req(1<=n<=7 and (w&M)<1<<(8*n),'native length/padding');return w.to_bytes(8,'little')[:n]
def reference(f,order,strategy):
 # Independent literal finite reference only. Native planner receives no recipe/offset fields.
 if not 0<=f<=2147483647 or order not in (0,1) or strategy not in (0,1):return None
 h0=bytes.fromhex('486bc7' if f<=127 else '4869c7')+f.to_bytes(1 if f<=127 else 4,'little');helper=[h0,bytes.fromhex('4801f0'),b'\xc3'];hs=sum(map(len,helper));os=21 if strategy else 22;oo=hs if order else 0;ho=0 if order else os;pc1=oo+4;pc2=oo+(16 if strategy else 15);first=b'\xe8'+struct.pack('<i',ho-(pc1+5));second=bytes([0xe9 if strategy else 0xe8])+struct.pack('<i',ho-(pc2+5));outer=[b'\x53',bytes.fromhex('4889d3'),first,bytes.fromhex('4889c7'),bytes.fromhex('4889de')]+([b'\x5b',second] if strategy else [second,b'\x5b',b'\xc3']);all_rows=(helper+outer) if order else (outer+helper);meta=dict(zip(FIELDS,[len(all_rows),oo,os,ho,hs,hs+os,pc1,pc2,8 if strategy else 7]));return all_rows,meta

def actual(native,f,order,strategy):
 # Only native scalar descriptor queries. No instruction recipe or offsets passed to HIA.
 meta={k:native(5,f,order,strategy,32+i)-1 for i,k in enumerate(FIELDS)};req(all(v>=0 for v in meta.values()) and 1<=meta['record_count']<=16 and 1<=meta['text_size']<=128,'native descriptor/layout response');words=[native(5,f,order,strategy,i) for i in range(meta['record_count'])];req(all(words),'actual native recipe words');parts=[word_bytes(w) for w in words];text=b''.join(parts);req(len(text)==meta['text_size'],'actual native lengths agree');syms=[{'name':'outer','global':True,'offset':meta['outer_offset'],'size':meta['outer_size']},{'name':'helper','global':False,'offset':meta['helper_offset'],'size':meta['helper_size']}];obj=write_elf_object(text,syms,[],text_alignment=16);bound,bi=bind(obj);req(bound==text,'independent native supplied layout ELF exact');return words,meta,parts,text,obj,bi

def main():
 out=Path(sys.argv[1]).resolve();prior_call=Path(sys.argv[2]).resolve();prior_tail=Path(sys.argv[3]).resolve();out.mkdir();oldc=json.loads((prior_call/'generate.json').read_bytes());oldt=json.loads((prior_tail/'generate.json').read_bytes());req(h(prior_call/'generate.json')=='a29c1f02cc678cdb580678240c73a590dcae1c8d9fd83f767a7c9e141eb8191b' and h(prior_tail/'generate.json')=='cba8dd5fe4ac944316d447c916b2446bb91d38926823dc82470ff52ccf32542c','exact prior #1641/#1644 actual native source/packet receipts')
 raw=(H/'planner.hepta').read_bytes();c=assemble_program(raw);req(c.sha256=='509136f14f95440d9caebed4ab79beae04780f2a64275bfa261f5da03204a5e1','fixed exact native planner Core');o=out/'planner.o';so=out/'planner.so';a=build_program_machine(c,o,kind='object');b=build_program_machine(c,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual HIA pure native planner built');lib=ctypes.CDLL(str(so));native=lib.native_plan;native.argtypes=[ctypes.c_uint64]*5;native.restype=ctypes.c_uint64
 # Explicit independent native recipe differential, including bounded immediate widths and varied factor. No targets execute from these controls.
 rng=random.Random(20261224);factors=[0,1,2,17,126,127,128,129,255,256,1000,2147483646,2147483647]+[rng.randrange(2147483648) for _ in range(29)];obs=[];valid_calls=0;invalid=[]
 for f in factors:
  for order in (0,1):
   for strategy in (0,1):
    ref,rm=reference(f,order,strategy);words,meta,parts,text,obj,bi=actual(native,f,order,strategy);valid_calls+=9+len(words);req(parts==ref and meta==rm,'actual whole native recipe/layout versus independent finite comparison');obs.append({'descriptor':[5,f,order,strategy],'native_words':words,'native_metadata':meta,'native_text_sha256':sha(text),'actual_object_sha256':sha(obj),'target_not_executed_in_control':True})
    # Adjacent and distant invalid selector controls, no partial metadata/code.
    for ix in (meta['record_count'],31,41,255,(1<<64)-1):
     z=native(5,f,order,strategy,ix);req(z==0,'native unsupported selector refused');invalid.append({'descriptor':[5,f,order,strategy,ix],'actual_result':z})
 for desc in ((0,17,0,0),(4,17,0,1),(6,17,1,0),(5,2147483648,0,0),(5,(1<<64)-1,0,0),(5,17,2,0),(5,17,0,2),(5,17,(1<<64)-1,1),(5,17,1,(1<<64)-1)):
  for ix in (0,7,32,40,255):
   z=native(*desc,ix);req(z==0,'native invalid descriptor refused');invalid.append({'descriptor':[*desc,ix],'actual_result':z})
 rows={};source_ref=[];original=(H/'internal.hepta').read_bytes()
 for f in (17,128):
  raw=original if f==17 else original.replace(b'"value":17}',b'"value":128}');core=assemble_program(raw)
  for order in (0,1):
   for strategy in (0,1):
    direction='backward' if order else 'forward';family='tail' if strategy else 'call';label=f'factor{f}-{direction}';name=family+'-'+label;pd=prior_tail if strategy else prior_call;old=(oldt if strategy else oldc)['target_rows'][label];req(core.sha256==old['core_sha256'] and sha(raw)==old['source_sha256'],'exact prior source descriptor binding');words,meta,parts,text,obj,bi=actual(native,f,order,strategy);valid_calls+=9+len(words)
    req(sha(text)==old['text_sha256'] and sha(obj)==old['object_sha256'] and (pd/(label+'.o')).read_bytes()==obj,'actual native layout/recipe exact prior independently qualified object bytes');req([z['native_word'] for z in old['native_records']]==words,'exact prior native instruction words from HIA-owned layout, no host op records');req(meta['outer_offset']==old['binding']['spans']['outer']['offset'] and meta['helper_offset']==old['binding']['spans']['helper']['offset'],'exact native symbol layout')
    for ext,data in [('.hepta',raw),('.core.json',core.canonical_bytes),('.text',text),('.o',obj),('.descriptor.json',wire({'tag':5,'factor':f,'order':order,'strategy':strategy}))]:(out/(name+ext)).write_bytes(data)
    rows[name]={'descriptor':[5,f,order,strategy],'descriptor_sha256':h(out/(name+'.descriptor.json')),'core_sha256':core.sha256,'source_sha256':sha(raw),'native_metadata':meta,'native_words':words,'actual_native_text':text.hex(),'text_sha256':sha(text),'object_sha256':sha(obj),'exact_previous_object_bytes':True,'binding':bi,'prior_native_object_sha256':old['object_sha256']}
 (out/'planner-controls.json').write_bytes(wire({'valid':obs,'refused':invalid}));(out/'generate.json').write_bytes(wire({'status':'ACTUAL_HIA_NATIVE_DESCRIPTOR_RECIPE_LAYOUT_AND_BYTES','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','planner_source_sha256':sha((H/'planner.hepta').read_bytes()),'planner_core_sha256':c.sha256,'planner_object_sha256':h(o),'planner_linked_sha256':h(so),'prior_call_generate_sha256':h(prior_call/'generate.json'),'prior_tail_generate_sha256':h(prior_tail/'generate.json'),'native_valid_descriptor_controls':len(obs),'native_invalid_descriptor_selector_calls':len(invalid),'actual_native_scalar_queries':valid_calls+len(invalid),'control_sha256':h(out/'planner-controls.json'),'objects':rows,'host_supplies_descriptor_selector_only':True,'host_supplies_no_op_or_offset_or_code_bytes':True,'old_profiles_changed':False,'native_B3':False,'production':False}));print('actual',len(obs),'invalid',len(invalid),'native scalar queries',valid_calls+len(invalid),'exact old objects',len(rows),h(out/'generate.json'))
if __name__=='__main__':main()
