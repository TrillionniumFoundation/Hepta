"""Pure data analysis of the one original failed archive. No product import or execution."""
import ast,base64,collections,hashlib,json,pathlib,struct,time,zipfile
ROOT=pathlib.Path(__file__).resolve().parent
ARCHIVE=pathlib.Path('/workspace/scratch/38b49c2e4241/native-continuation-001/fullcold-original-001/original.zip')
U64=(1<<64)-1
def pin(b):
 return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def save(name,obj):
 raw=(json.dumps(obj,indent=2,sort_keys=True)+'\n').encode();(ROOT/name).write_bytes(raw);return pin(raw)
def q(b,at=0):return struct.unpack_from('<Q',b,at)[0]
def plan(raw):
 assert raw[:8]==b'HIAQPL01' and len(raw)>=32
 magic,count,a,b=struct.unpack_from('<4Q',raw);assert a==b==0
 nodes=[];at=32
 for i in range(count):
  assert len(raw)-at>=32
  op,target,argc,size=struct.unpack_from('<4Q',raw,at);end=at+32+argc*8+size
  assert 1<=op<=17 and argc<=128 and size<=1048576 and end<=len(raw)
  args=list(struct.unpack_from('<'+'Q'*argc,raw,at+32))
  body=raw[at+32:end]
  nodes.append({'index':i,'offset':at,'op':op,'target':target,'argc':argc,'payload_bytes':size,'args':args,'payload':body[argc*8:],'input':body})
  at=end
 assert at==len(raw)
 return nodes
def public_node(n):
 return {k:v for k,v in n.items() if k not in ('payload','input')}|{'payload_pin':pin(n['payload']),'payload_base64':base64.b64encode(n['payload']).decode() if len(n['payload'])<=4096 else None}
common=(ROOT/'common.py').read_bytes()
assert pin(common)['git_blob']=='a5ebb4e05b9f32cbfc50b879a3bfb2afa37f25a2'
tree=ast.parse(common);assign=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='DECODER' for t in n.targets)]
assert len(assign)==1
decoder=ast.literal_eval(assign[0].value);dt=ast.parse(decoder)
assert [n.name for n in dt.body]==['unpack_chunk_rle','unpack_chunk','copy_forward'] and all(isinstance(n,ast.FunctionDef) for n in dt.body)
allowed={'encoded','size','payload','mode','pos','end','out','token','amount','value','byte_value','i','magic','distance','to','source','first','written','w'}
assert not any(isinstance(n,(ast.Import,ast.ImportFrom,ast.Attribute,ast.Global,ast.Nonlocal)) for n in ast.walk(dt))
def bounds(w,a,n):assert type(a) is int and type(n) is int and 0<=a<=len(w) and 0<=n<=len(w)-a
def get(w,a):bounds(w,a,8);return q(w,a)
def put(w,a,v):bounds(w,a,8);struct.pack_into('<Q',w,a,v&U64)
def byte(w,a):bounds(w,a,1);return w[a]
def store(w,a,v):bounds(w,a,1);w[a]=v&255
def copyw(w,to,source,size):bounds(w,to,size);bounds(w,source,size);w[to:to+size]=w[source:source+size]
def fill(w,a,n,v):bounds(w,a,n);w[a:a+n]=bytes([v])*n
env={'__builtins__':{},'mutbuf':bytearray,'u64':int,'get':get,'word_load':get,'put':put,'byte':byte,'store':store,'copyw':copyw,'fill_range':fill,'length':len,'choose':lambda c,a,b:a if c else b}
exec(compile(dt,'exact-common-DECODER-literal','exec'),env)
work=bytearray(1100000)
def decode(b):
 assert 33<=len(b)<=65536
 work[800000:800000+len(b)]=b
 n=env['unpack_chunk'](work,len(b));assert n>0
 return bytes(work[940000:940000+n])
def fingerprint(b):
 value=14695981039346656037;at=0
 while len(b)-at>=8:value=((value^q(b,at))*1099511628211)&U64;at+=8
 while at<len(b):value=((value^b[at])*1099511628211)&U64;at+=1
 return value

class Replay:
 def __init__(self,nodes):
  self.nodes=nodes;self.header=bytearray();self.current=None;self.headers=0;self.complete=0;self.logical=0;self.tail=collections.deque(maxlen=12);self.ops=collections.Counter();self.result_bytes=collections.Counter();self.nonzero=[]
 def finish(self):
  c=self.current;assert c['seen']==c['body_bytes']
  row={k:c[k] for k in ('index','logical_offset','op','target','argc','payload_bytes','result_bytes','status')}
  row.update(result_prefix_base64=base64.b64encode(c['prefix']).decode(),result_sha256=c['hash'].hexdigest(),result_git_blob=c['git'].hexdigest(),actual_plan=public_node(self.nodes[c['index']]))
  self.tail.append(row);self.complete+=1;self.ops[c['op']]+=1;self.result_bytes[c['op']]+=c['result_bytes'];self.current=None
 def feed(self,data):
  at=0
  while at<len(data):
   if self.current is None:
    n=min(64-len(self.header),len(data)-at);self.header.extend(data[at:at+n]);at+=n;self.logical+=n
    if len(self.header)<64:continue
    h=struct.unpack('<8Q',self.header)
    assert self.header[:8]==b'HIAQJL01' and h[1]==self.headers and 1<=h[2]<=17 and h[3]<=4096 and h[4]<=128 and h[5]<=1048576 and h[6]<=9223372036853726207  ,('journal_header',self.headers,h)
    assert self.headers<len(self.nodes)
    node=self.nodes[self.headers];assert (h[2],h[3],h[4],h[5])==(node['op'],node['target'],node['argc'],node['payload_bytes']),('plan_header',self.headers,h)
    c={'index':h[1],'logical_offset':self.logical-64,'op':h[2],'target':h[3],'argc':h[4],'payload_bytes':h[5],'result_bytes':h[6],'status':h[7],'input_bytes':h[4]*8+h[5],'body_bytes':h[4]*8+h[5]+h[6],'seen':0,'prefix':bytearray(),'hash':hashlib.sha256(),'git':hashlib.sha1(b'blob '+str(h[6]).encode()+b'\0')}
    self.current=c;self.headers+=1;self.header.clear()
    if h[7]!=0:self.nonzero.append({'index':h[1],'status':h[7],'op':h[2],'target':h[3]})
    if c['body_bytes']==0:self.finish()
   else:
    c=self.current;n=min(c['body_bytes']-c['seen'],len(data)-at);part=data[at:at+n];begin=c['seen'];end=begin+n
    if begin<c['input_bytes']:
     z=min(n,c['input_bytes']-begin);assert part[:z]==self.nodes[c['index']]['input'][begin:begin+z],('plan_body',c['index'],begin)
    if end>c['input_bytes']:
     result=part[max(0,c['input_bytes']-begin):];c['hash'].update(result);c['git'].update(result);c['prefix'].extend(result[:max(0,4096-len(c['prefix']))])
    c['seen']=end;at+=n;self.logical+=n
    if c['seen']==c['body_bytes']:self.finish()
 def summary(self):
  partial=None
  if self.current is not None:
   c=self.current;partial={k:c[k] for k in ('index','logical_offset','op','target','argc','payload_bytes','result_bytes','status','input_bytes','body_bytes','seen')};partial['body_remaining']=c['body_bytes']-c['seen'];partial['result_prefix_base64']=base64.b64encode(c['prefix']).decode()
  return {'complete_records':self.complete,'headers_received':self.headers,'plan_nodes':len(self.nodes),'remaining_not_fully_recorded':len(self.nodes)-self.complete,'header_partial_bytes':len(self.header),'header_partial_base64':base64.b64encode(self.header).decode(),'partial_body':partial,'logical_bytes':self.logical,'complete_ops':dict(self.ops),'complete_result_bytes_by_op':dict(self.result_bytes),'tail':list(self.tail),'next_actual_plan_nodes':[public_node(n) for n in self.nodes[self.complete:self.complete+8]],'all_complete_record_headers_and_full_input_bytes_match_actual_plan':True,'original_archive_zero_status_guard_passed':not self.nonzero,'nonzero_status_records':self.nonzero}

def read_journal(raw,nodes):
 replay=Replay(nodes);at=0;cache=[None]*8192;chunks=0;backrefs=0;modes=collections.Counter();logical_hash=hashlib.sha256();partial=None
 while at<len(raw):
  remaining=len(raw)-at
  if remaining<32:partial={'offset':at,'kind':'physical_header','available_bytes':remaining,'base64':base64.b64encode(raw[at:]).decode()};break
  magic,size,payload,mode=struct.unpack_from('<4Q',raw,at);signature=raw[at:at+8]
  assert 1<=size<=65504,('chunk_size',at,size)
  if signature==b'HIAQAZ03':
   assert payload==8 and mode==3
   if remaining<40:partial={'offset':at,'kind':'backref_body','required_bytes':40,'available_bytes':remaining};break
   prior=q(raw,at+32);assert prior<at and at-prior>=64
   assert raw[prior:prior+8] in (b'HIAQAZ01',b'HIAQAZ02')
   prior_size=q(raw,prior+8);prior_payload=q(raw,prior+16);encoded=prior_payload+32
   assert 32<=prior_payload<=65504 and encoded<=at-prior and prior_size==size
   body=raw[prior:prior+encoded];fp=fingerprint(body);assert cache[fp&8191]==(fp,prior+1,encoded),('backref_cache',at,prior)
   decoded=decode(body);assert len(decoded)==size;advance=40;backrefs+=1
  else:
   assert signature in (b'HIAQAZ01',b'HIAQAZ02') and 1<=payload<=65504
   encoded=payload+32
   if encoded>remaining:partial={'offset':at,'kind':'chunk_payload','encoded_bytes':encoded,'available_bytes':remaining,'raw_size':size,'mode':mode};break
   body=raw[at:at+encoded];decoded=decode(body);assert len(decoded)==size
   if encoded>=64:
    fp=fingerprint(body);cache[fp&8191]=(fp,at+1,encoded)
   advance=encoded
  replay.feed(decoded);logical_hash.update(decoded);modes[mode]+=1;chunks+=1;at+=advance
 return replay.summary()|{'journal':pin(raw),'physical_bytes_consumed':at,'physical_partial':partial,'chunks':chunks,'backrefs':backrefs,'chunk_modes':dict(modes),'logical_sha256':logical_hash.hexdigest(),'archive_seal_qualification_claimed':False}

def main():
 start=time.monotonic();result={'schema':'hepta.original-failed-cold-journal-plan-diagnostic.v2','run_id':49697254040,'job_id':153085508757,'artifact_id':16952804621,'source_head':'27cf72205df9af0c740f13c1f54acc078ee2b0df','product_execution':False,'first_failure':'original_native_180_second_deadline','later_five_chain_stages_executed':False,'passed':False,'phases':[]}
 try:
  with zipfile.ZipFile(ARCHIVE) as z:
   plan_names=sorted(n for n in z.namelist() if '/cold_plans/' in n and n.endswith('.hiacases'))
   plans={};inventory=[]
   for n in plan_names:
    raw=z.read(n);nodes=plan(raw);label=pathlib.PurePosixPath(n).stem;plans[label]=(raw,nodes,n)
    inventory.append({'label':label,'path':n,'nodes':len(nodes),**pin(raw)})
   assert len(plans)==60 and sum(len(p[1]) for p in plans.values())==479890
   result['plans']=inventory;result['all_plan_nodes']=479890
   actual=set(z.namelist());result['phase_file_inventory']=[{'label':label,'journal_present':'chain/cold/qualification/'+label+'/evidence.hiaqj' in actual,'archive_present':'chain/cold/qualification/'+label+'.hiaqar' in actual,'plan_nodes':len(p[1])} for label,p in sorted(plans.items())]
   for label in ('original-signed','modified-signed'):
    n='chain/cold/qualification/'+label+'/evidence.hiaqj';raw=z.read(n)
    analysis=read_journal(raw,plans[label][1]);analysis.update(label=label,journal_path=n,plan_path=plans[label][2],plan=pin(plans[label][0]));result['phases'].append(analysis)
    save(label+'-diagnostic-v4.json',analysis)
   result['passed']=True
 except BaseException as error:
  result['error']=type(error).__name__+': '+str(error);raise
 finally:
  result['seconds']=time.monotonic()-start;result['reader']=pin(pathlib.Path(__file__).read_bytes());result['decoder_source']=pin(common);result['exact_decoder_literal']=pin(decoder.encode());p=save('RESULT-diagnostic-v4.json',result)
  print(json.dumps({'result':p,'passed':result['passed'],'error':result.get('error'),'seconds':result['seconds'],'phases':[{k:r[k] for k in ('label','complete_records','headers_received','plan_nodes','remaining_not_fully_recorded','physical_partial','partial_body','chunks','backrefs')} for r in result['phases']]}))
if __name__=='__main__':main()
