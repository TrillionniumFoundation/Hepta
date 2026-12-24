"""Pure HIA native bounded packed typed source-description parse -> actual native plan/layout/bytes.
Host serializes ordinary checked Core positional source fields, never target machine recipe or offsets.
"""
from pathlib import Path
import ctypes,hashlib,json,random,struct,sys
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import build_program_machine
from hepta.hia_machine_elf import write_elf_object
from bind import bind,sha,req
H=Path(__file__).resolve().parent;wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();h=lambda p:sha(p.read_bytes());MAGIC=int.from_bytes(b'HSPW0001','little');FIELDS=('record_count','outer_offset','outer_size','helper_offset','helper_size','text_size','first_pc','second_pc','second_kind');MASK=(1<<56)-1

def code_type(p):
 t=p.get('type') if isinstance(p,dict) else p
 return {'u8':0,'u32':1,'u64':2}.get(t,3)
def count(n,bits):return min(n,(1<<bits)-1)
def pack_nibble(vals):
 req(len(vals)<=4,'bounded source record field count');return sum((v&15)<<(4*i) for i,v in enumerate(vals))
def source_words(c):
 """Serialize genuine checked Core semantics, including negative valid source shapes.
 No expected machine opcodes or target record/offsets encoded. Host rejects only unrepresentable
 shape beyond fixed wire capacity; every represented field is checked by native HIA parser.
 """
 d=c.as_dict();fs={f['name']:f for f in d['functions']};req(set(fs).issuperset(('helper','outer')),'source wire can only represent two named role records');he=fs['helper'];ou=fs['outer'];hb=he['blocks'][0];ob=ou['blocks'][0];exports=0
 for name in d.get('exports',[]):exports|=1 if name=='helper' else 2 if name=='outer' else 3
 fields=[(4,int(d['schema'].rsplit('.v',1)[1])),(2,len(d['functions'])),(2,len(he['params'])),(2,len(ou['params'])),(2,len(he['returns'])),(2,len(ou['returns'])),(3,len(he['effects'])),(3,len(ou['effects'])),(2,exports),(2,len(he['blocks'])),(2,len(ou['blocks'])),(3,len(hb['ops'])),(3,len(ob['ops']))]
 for values,expected in ((he['params'],2),(ou['params'],3),(he['returns'],1),(ou['returns'],1),([o['out'][0] if len(o['out'])==1 else {} for o in hb['ops']],3),([o['out'][0] if len(o['out'])==1 else {} for o in ob['ops']],2)):
  fields.extend((2,code_type(values[i]) if i<len(values) else 3) for i in range(expected))
 pos=0;header=0;overflow=False
 for bits,v in fields:
  overflow |= not (0<=v<(1<<bits));header|=count(v,bits)<<pos;pos+=bits
 req(pos==56,'source header schema width');
 if overflow:header|=1<<56
 # Mark fields outside this bounded positional Core description explicitly, not silently omit.
 if c.structured_bytes is not None or len(d['functions'])!=2 or len(he['blocks'])!=1 or len(ou['blocks'])!=1 or he['entry']!=hb['id'] or ou['entry']!=ob['id'] or len(hb['params'])!=len(he['params']) or len(ob['params'])!=len(ou['params']):header|=1<<56
 constants=[]
 def function(fr,b):
  slots={p['name']:i for i,p in enumerate(b['params'])};nextslot=len(slots);records=[]
  req(len(b['ops'])<=3,'source wire cannot represent more than three operation records per body')
  for op in b['ops']:
   k=op['op'];args=op['args'];ats=op['attrs'];dest=nextslot if len(op['out'])==1 and nextslot<15 else 15;opcode={'const':1,'int.mul.wrap':2,'int.add.wrap':3}.get(k,0)
   if k=='call':opcode=5 if ats.get('function')=='helper' else 6
   if k=='const':
    v=ats.get('value');constants.append(v if type(v) is int and 0<=v<1<<64 else (1<<64)-1)
   if (k=='const' and (args or set(ats)!= {'value'})) or (k in ('int.mul.wrap','int.add.wrap') and (len(args)!=2 or ats)) or (k=='call' and (len(args)!=2 or set(ats)!= {'function'})):opcode=0
   ids=[slots.get(v,15) for v in args];r=pack_nibble((opcode,dest,ids[0] if len(ids)>0 else 15,ids[1] if len(ids)>1 else 15));records.append(r)
   if len(op['out'])==1:slots[op['out'][0]['name']]=nextslot;nextslot+=1
  t=b['term'];vs=t.get('values',[]);records.append(pack_nibble((4 if t['op']=='ret' and len(vs)==1 else 0,15,slots.get(vs[0],15) if vs else 15,15)))
  req(len(records)<=4,'source wire body capacity');return sum(v<<(16*i) for i,v in enumerate(records))
 hword=function(he,hb);oword=function(ou,ob);factor=constants[0] if len(constants)==1 else (1<<64)-1
 return MAGIC,header,hword,oword,factor

def unpack(w):
 if not w:return b''
 n=w>>56;req(1<=n<=7 and (w&MASK)<1<<(8*n),'native word length/padding');return w.to_bytes(8,'little')[:n]
def query(desc,order,strategy,sel):return (*desc,sel|(order<<8)|(strategy<<9))
def actual(fn,desc,order,strategy):
 meta={k:fn(*query(desc,order,strategy,32+i))-1 for i,k in enumerate(FIELDS)};req(all(v>=0 for v in meta.values()) and 1<=meta['record_count']<=16 and 1<=meta['text_size']<=128,'native parsed source metadata');words=[fn(*query(desc,order,strategy,i)) for i in range(meta['record_count'])];req(all(words),'actual parsed source native planned records');text=b''.join(unpack(w) for w in words);req(len(text)==meta['text_size'],'native complete machine text extent');obj=write_elf_object(text,[{'name':'outer','offset':meta['outer_offset'],'size':meta['outer_size'],'global':True},{'name':'helper','offset':meta['helper_offset'],'size':meta['helper_size'],'global':False}],[],text_alignment=16);bound,bi=bind(obj);req(bound==text,'independent exact ELF binding');return words,meta,text,obj,bi

def main():
 out=Path(sys.argv[1]).resolve();prior=Path(sys.argv[2]).resolve();out.mkdir();old=json.loads((prior/'generate.json').read_bytes());req(h(prior/'generate.json')=='0a0d6657eb2c2770c440e15991056d5a832feb1743f314cf9c52310579e84b6b','exact prior actual #1647 planner');req(h(prior/'planner.so')==old['planner_linked_sha256'],'actual old pure HIA planner artifact');oldfn=ctypes.CDLL(str(prior/'planner.so')).native_plan;oldfn.argtypes=[ctypes.c_uint64]*5;oldfn.restype=ctypes.c_uint64
 raw=(H/'source_desc.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='e731842b2e5c99f84a3e4c54ea7fae71da9298a9c49a9c6766bceb4201d22274','exact native source parser Core');o=out/'source-parser.o';so=out/'source-parser.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual pure HIA parser native object');native=ctypes.CDLL(str(so)).native_source_plan;native.argtypes=[ctypes.c_uint64]*6;native.restype=ctypes.c_uint64
 original=(H/'internal.hepta').read_bytes();c=assemble_program(original);desc=source_words(c);print('actual serialized source',*[hex(x) for x in desc]);req(desc[0]==MAGIC,'source magic')
 # Every bit of magic/header/typed positional body words is independently refused when changed.
 invalid=[]
 for field in range(4):
  for bit in range(64):
   bad=list(desc);bad[field]^=1<<bit
   for sel in (0,32):
    v=native(*query(bad,0,1,sel));req(v==0,('native malformed field accepted',field,bit,sel));invalid.append({'case':'single_bit_source_field_mutation','word_index':field,'bit':bit,'query':sel|(1<<9),'actual_result':v})
 for f in (2147483648,(1<<64)-1):
  for sel in (0,32,40):
   bad=(*desc[:4],f);z=native(*query(bad,0,1,sel));req(z==0,'out of range const refused natively');invalid.append({'case':'factor_out_of_range','factor':f,'selector':sel,'actual_result':z})
 for queryword in (11,31,41,255,1024,2048,(1<<64)-1):
  z=native(*desc,queryword);req(z==0,'invalid selector/query high bits refused');invalid.append({'case':'invalid_query','query':queryword,'actual_result':z})
 source_ref=[]
 for name,raw in [('wrong_call_order',original.replace(b'call(first,n)',b'call(n,first)')),('wrong_helper_operation',original.replace(b'int.add.wrap',b'int.sub.wrap')),('return_first_not_second',original.replace(b'ret(second)',b'ret(first)')),('public_helper',original.replace(b'exports(outer)',b'exports(helper,outer)')),('outer_extra_unused_parameter',original.replace(b'a:u64,b:u64,n:u64)',b'a:u64,b:u64,n:u64,extra:u64)')),('helper_extra_unused_parameter',original.replace(b'a:u64,b:u64)',b'a:u64,b:u64,extra:u64)').replace(b'call(a,b)',b'call(a,b,n)').replace(b'call(first,n)',b'call(first,n,b)')),('factor_out_of_range',original.replace(b'"value":17}',b'"value":2147483648}'))]:
  p=assemble_program(raw);d=source_words(p);v=native(*query(d,0,1,32));req(v==0,'actual parsed valid Core incompatible shape native refused');source_ref.append({'case':name,'core_sha256':p.sha256,'source_words':d,'actual_result':v,'no_target_output':True})
 # Actual equivalent renamed SSA source is parsed into the same positional description. No source identity substitution.
 renamed=original.replace(b'first:u64',b'first_alt:u64').replace(b'call(first,n)',b'call(first_alt,n)').replace(b'second:u64',b'second_alt:u64').replace(b'ret(second)',b'ret(second_alt)');rc=assemble_program(renamed);rdesc=source_words(rc);req(rdesc==desc and rc.sha256!=c.sha256,'actual independent canonical renamed source, same positional typed graph');rmeta=native(*query(rdesc,0,1,32));req(rmeta>0,'native parser accepts same positional shape');rename={'source_sha256':sha(renamed),'core_sha256':rc.sha256,'positional_source_words':rdesc,'original_core_sha256':c.sha256,'actual_native_count_plus_one':rmeta,'not_claimed_as_original_source_or_executed':True}
 rng=random.Random(20261224);factors=[0,1,17,126,127,128,129,255,1000,2147483647]+[rng.randrange(2147483648) for _ in range(6)];obs=[];valid=0;objects={}
 for factor in factors:
  src=original.replace(b'"value":17}',('"value":'+str(factor)+'}').encode());c=assemble_program(src);d=source_words(c);req(d[4]==factor,'source literal exact serialized value')
  for order in (0,1):
   for strategy in (0,1):
    ws,meta,text,obj,bi=actual(native,d,order,strategy);valid+=9+len(ws)
    # Prior actual native HIA planner is differential oracle only, never used to construct target candidate.
    req(all(oldfn(5,factor,order,strategy,32+i)==meta[k]+1 for i,k in enumerate(FIELDS)) and all(oldfn(5,factor,order,strategy,i)==w for i,w in enumerate(ws)),'exact actual native parsed source output equals former actual native descriptor planner')
    obs.append({'source_sha256':sha(src),'core_sha256':c.sha256,'source_words':d,'order':order,'strategy':strategy,'native_metadata':meta,'actual_native_words':ws,'text_sha256':sha(text),'object_sha256':sha(obj),'target_executed':False})
    if factor not in (17,128):continue
    name=('tail-' if strategy else 'call-')+f'factor{factor}-'+('backward' if order else 'forward');z=old['objects'][name];req(c.sha256==z['core_sha256'] and sha(src)==z['source_sha256'] and ws==z['native_words'] and meta==z['native_metadata'] and sha(obj)==z['object_sha256'] and obj==(prior/(name+'.o')).read_bytes(),'actual native parsed original typed source exact prior object')
    for ext,data in (('.hepta',src),('.core.json',c.canonical_bytes),('.source-packet',struct.pack('<5Q',*d)),('.text',text),('.o',obj)):(out/(name+ext)).write_bytes(data)
    objects[name]={'source_sha256':sha(src),'core_sha256':c.sha256,'source_packet_sha256':h(out/(name+'.source-packet')),'source_words':d,'layout_order':order,'strategy':strategy,'native_metadata':meta,'native_words':ws,'actual_native_text':text.hex(),'text_sha256':sha(text),'object_sha256':sha(obj),'exact_prior_native_object':True,'binding':bi}
 req(len(objects)==8,'exact original target roster');(out/'source-parse-controls.json').write_bytes(wire({'valid_source_description_controls':obs,'native_invalid':invalid,'valid_core_incompatible_source_native_refusals':source_ref,'rename_control':rename}));(out/'generate.json').write_bytes(wire({'status':'ACTUAL_NATIVE_PACKED_TYPED_SOURCE_DESCRIPTION_PARSE_TO_HIA_NATIVE_LAYOUT_BYTES','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','source_parser_core_sha256':core.sha256,'source_parser_source_sha256':h(H/'source_desc.hepta'),'source_parser_object_sha256':h(o),'source_parser_linked_sha256':h(so),'prior_native_planner_generate_sha256':h(prior/'generate.json'),'native_valid_source_description_controls':len(obs),'native_invalid_queries':len(invalid),'actual_valid_Core_incompatible_native_refusals':len(source_ref),'actual_native_scalar_queries':valid+len(invalid)+len(source_ref)+1,'source_parse_controls_sha256':h(out/'source-parse-controls.json'),'objects':objects,'host_serializes_source_graph_only':True,'native_parser_validates_all_packed_source_fields':True,'general_source_text_parser':False,'old_profiles_changed':False,'native_B3':False,'production':False}));print('valid',len(obs),'invalid',len(invalid),'source refusals',len(source_ref),'actual scalar queries',valid+len(invalid)+len(source_ref)+1,'objects',len(objects))
if __name__=='__main__':main()
