"""Read only the first complete subprocess record per original phase journal."""
import base64,collections,hashlib,importlib.util,json,pathlib,struct,time,zipfile
R=pathlib.Path('/workspace/scratch/38b49c2e4241/native-continuation-001/fullcold-original-001/analysis')
P=pathlib.Path('/workspace/scratch/38b49c2e4241/native-continuation-001/fullcold-original-001/analysis/read_journals_actual.py')
raw=P.read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='f0d7e4662b45ec17ceb59148f89103cd59ce9d24'
spec=importlib.util.spec_from_file_location('original_data_decoder',P);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Found(Exception):pass
class Prefix:
 def __init__(self,nodes):
  self.nodes=nodes;self.header=bytearray();self.current=None;self.index=0;self.logical=0;self.row=None
 def feed(self,data):
  at=0
  while at<len(data):
   if self.current is None:
    n=min(64-len(self.header),len(data)-at);self.header.extend(data[at:at+n]);at+=n;self.logical+=n
    if len(self.header)<64:continue
    h=struct.unpack('<8Q',self.header);assert self.header[:8]==b'HIAQJL01' and h[1]==self.index and h[7]==0
    node=self.nodes[self.index];assert h[2:6]==(node['op'],node['target'],node['argc'],node['payload_bytes'])
    self.current={'h':h,'node':node,'seen':0,'input_n':h[4]*8+h[5],'body_n':h[4]*8+h[5]+h[6],'prefix':bytearray(),'tail':bytearray(),'receipt':bytearray(),'rr':None}
    self.header.clear();self.index+=1
    if self.current['body_n']==0:self.current=None
   else:
    c=self.current;h=c['h'];n=min(c['body_n']-c['seen'],len(data)-at);part=data[at:at+n];begin=c['seen'];end=begin+n
    if begin<c['input_n']:
     k=min(n,c['input_n']-begin);assert part[:k]==c['node']['input'][begin:begin+k]
    if h[2]==5 and end>c['input_n']:
     b=part[max(0,c['input_n']-begin):];off=max(0,begin-c['input_n'])
     if off<64:c['prefix'].extend(b[:64-off])
     if len(c['prefix'])==64 and c['rr'] is None:
      rr=struct.unpack('<8Q',c['prefix']);assert c['prefix'][:8]==b'HIAQRR01'
      assert rr[3]==128 and 128<=rr[6]<=1048576 and rr[7]==0
      assert 64+rr[1]+rr[2]+rr[3]+rr[4]+rr[6]==h[6]
      c['rr']=rr
     if c['rr'] is not None:
      rr=c['rr'];a=64;z=a+rr[3]
      lo=max(off,a);hi=min(off+len(b),z)
      if hi>lo:c['receipt'].extend(b[lo-off:hi-off])
      c['tail'].extend(b)
      if len(c['tail'])>rr[6]:del c['tail'][:-rr[6]]
    c['seen']=end;self.logical+=n;at+=n
    if end==c['body_n']:
     if h[2]==5:
      request=bytes(c['tail']);receipt=bytes(c['receipt']);assert len(request)==c['rr'][6] and len(receipt)==128
      assert request[:8]==b'HIASUB01' and receipt[:8]==b'HIASBR01'
      rq=struct.unpack_from('<16Q',request);rc=struct.unpack('<16Q',receipt)
      self.row={'node_index':h[1],'target':h[3],'phase_driver_pid':rq[1],'global_deadline_ns':rq[2],'first_target_pid':rc[4],'request':m.pin(request),'request_base64':base64.b64encode(request).decode(),'receipt':m.pin(receipt),'receipt_base64':base64.b64encode(receipt).decode(),'result_bytes':h[6],'logical_prefix_bytes':self.logical,'plan_inputs_before_first_execution_matched':True}
      raise Found
     self.current=None

def prefix(z,path,nodes):
 p=Prefix(nodes);cache=[None]*8192;locations={};at=0;chunks=0;backrefs=0
 with z.open(path) as f:
  while at<z.getinfo(path).file_size:
   h=f.read(32);assert len(h)==32;magic,size,payload,mode=struct.unpack('<4Q',h);assert 1<=size<=65504
   if h[:8]==b'HIAQAZ03':
    assert payload==8 and mode==3
    prior=m.q(f.read(8));assert prior<at and at-prior>=64 and prior in locations
    fp,old_at,encoded,body=locations[prior]
    assert cache[fp&8191]==locations[prior] and m.fingerprint(body)==fp and encoded<=at-prior
    assert m.q(body,8)==size and body[:8] in (b'HIAQAZ01',b'HIAQAZ02')
    advance=40;backrefs+=1
   else:
    assert h[:8] in (b'HIAQAZ01',b'HIAQAZ02') and 1<=payload<=65504
    body=h+f.read(payload);assert len(body)==32+payload;advance=len(body)
    if len(body)>=64:
     fp=m.fingerprint(body);slot=fp&8191
     if cache[slot] is not None:locations.pop(cache[slot][1],None)
     cache[slot]=(fp,at,len(body),body);locations[at]=cache[slot]
   decoded=m.decode(body);assert len(decoded)==size;chunks+=1;at+=advance
   try:p.feed(decoded)
   except Found:return p.row|{'physical_prefix_bytes':at,'chunks':chunks,'backrefs':backrefs}
   assert at<32*1024*1024 and p.logical<128*1024*1024,('prefix limit',path,at,p.logical)
 raise AssertionError('no subprocess record: '+path)
def main():
 start=time.monotonic();rows=[]
 with zipfile.ZipFile(m.ARCHIVE) as z:
  names=sorted(n for n in z.namelist() if n.startswith('chain/cold/qualification/') and n.endswith('/evidence.hiaqj'))
  assert len(names)==24
  for name in names:
   label=name.split('/')[-2];pn='chain/cold/source/examples/hia_bootstrap/cold_plans/'+label+'.hiacases';plan=z.read(pn)
   row=prefix(z,name,m.plan(plan))|{'phase':label,'journal_member':name,'plan':m.pin(plan)}
   rows.append(row)
   print(label,row['phase_driver_pid'],row['node_index'],row['physical_prefix_bytes'],flush=True)
 result={'schema':'hepta.original-cold-prefix-phase-pid-map.v1','artifact_id':16952804621,'source_head':'27cf72205df9af0c740f13c1f54acc078ee2b0df','rows':rows,'product_execution':False,'archive_seal_or_full_phase_qualification_claimed':False,'passed':True,'seconds':time.monotonic()-start}
 b=(json.dumps(result,indent=2,sort_keys=True)+'\n').encode();(R/'PHASE_PREFIX_MAP.json').write_bytes(b)
 print(json.dumps({'result':m.pin(b),'seconds':result['seconds'],'phases':len(rows)}))
if __name__=='__main__':main()
