"""Read original op5 region headers and exact constant RLE runs as data only.

The existing full original reader already compared every logical record input.
This targeted pass decodes only chunks intersecting headers, node inputs or the
first 24 stdout bytes. It does not repeat or replace full journal qualification.
"""
from pathlib import Path
import collections,hashlib,importlib.util,json,struct,time,zipfile
R=Path(__file__).resolve().parent

def pin(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

class Headers:
    def __init__(self,nodes):
        self.nodes=nodes;self.logical=0;self.index=0;self.header=bytearray();self.current=None;self.rows=[]
    def done(self):
        c=self.current
        if c['h'][2]==5:
            assert len(c['result_header'])==64 and len(c['stdout_header'])==min(24,c['rr'][1])
            rr=c['rr'];at=c['result_start']+64;regions=[dict(name='result_header',begin=c['result_start'],end=at,bytes=64)]
            for name,size in [('receipt',rr[3]),('stdout',rr[1]),('stderr',rr[2]),('shared_prefix',min(8,rr[4])),('shared_body',max(0,rr[4]-8)),('request',rr[6])]:
                if size:regions.append(dict(name=name,begin=at,end=at+size,bytes=size))
                at+=size
            assert at==c['result_start']+c['h'][6]
            self.rows.append(dict(node_index=c['h'][1],target=c['h'][3],arguments=c['node']['args'],result_start=c['result_start'],result_bytes=c['h'][6],
                header_words=list(rr),header_hex=bytes(c['result_header']).hex(),stdout_prefix_hex=bytes(c['stdout_header']).hex(),
                stdout_magic=bytes(c['stdout_header'][:8]).decode('ascii','backslashreplace'),regions=regions))
        self.current=None
    def want(self):
        c=self.current
        if c is None or c['h'][2]!=5:return []
        if c['rr'] is None:return [(c['input_n'],c['input_n']+64)]
        start=c['input_n']+64+c['rr'][3]
        return [(start,start+min(24,c['rr'][1]))]
    def can_skip(self,n):
        c=self.current
        if c is None or c['seen']<c['input_n'] or n>c['body_n']-c['seen']:return False
        return all(c['seen']+n<=a or c['seen']>=b for a,b in self.want())
    def skip(self,n):
        assert self.can_skip(n);c=self.current;c['seen']+=n;self.logical+=n
        if c['seen']==c['body_n']:self.done()
    def feed(self,data):
        at=0
        while at<len(data):
            if self.current is None:
                amount=min(64-len(self.header),len(data)-at);self.header.extend(data[at:at+amount]);at+=amount;self.logical+=amount
                if len(self.header)<64:continue
                h=struct.unpack('<8Q',self.header);assert self.header[:8]==b'HIAQJL01' and h[1]==self.index and h[7]==0
                node=self.nodes[self.index];assert h[2:6]==(node['op'],node['target'],node['argc'],node['payload_bytes'])
                input_n=h[4]*8+h[5]
                self.current=dict(h=h,node=node,input_n=input_n,body_n=input_n+h[6],seen=0,result_header=bytearray(),stdout_header=bytearray(),rr=None,result_start=self.logical+input_n)
                self.index+=1;self.header.clear()
                if self.current['body_n']==0:self.done()
            else:
                c=self.current;h=c['h'];amount=min(c['body_n']-c['seen'],len(data)-at);part=data[at:at+amount];begin=c['seen'];end=begin+amount
                if begin<c['input_n']:
                    k=min(amount,c['input_n']-begin);assert part[:k]==c['node']['input'][begin:begin+k]
                if h[2]==5:
                    lo=max(begin,c['input_n']);hi=min(end,c['input_n']+64)
                    if hi>lo:c['result_header'].extend(part[lo-begin:hi-begin])
                    if len(c['result_header'])==64 and c['rr'] is None:
                        rr=struct.unpack('<8Q',c['result_header']);assert c['result_header'][:8]==b'HIAQRR01' and rr[3]==128 and rr[5]<=1 and rr[7]==0
                        assert 128<=rr[6]<=1048576 and 64+rr[1]+rr[2]+rr[3]+rr[4]+rr[6]==h[6];c['rr']=rr
                    if c['rr'] is not None:
                        a=c['input_n']+64+c['rr'][3];b=a+min(24,c['rr'][1]);lo=max(begin,a);hi=min(end,b)
                        if hi>lo:c['stdout_header'].extend(part[lo-begin:hi-begin])
                c['seen']=end;at+=amount;self.logical+=amount
                if end==c['body_n']:self.done()

def one(z,m,label,expected,expected_plan):
    name='chain/cold/qualification/'+label+'/evidence.hiaqj';raw=z.read(name);assert pin(raw)==expected
    plan_name='chain/cold/source/examples/hia_bootstrap/cold_plans/'+label+'.hiacases';plan=z.read(plan_name);assert pin(plan)==expected_plan;nodes=m.plan(plan)
    p=Headers(nodes);cache=[None]*8192;physical=0;chunks=0;skipped_chunks=0;decoded_chunks=0;uniform=[];all_modes=collections.Counter()
    while physical<len(raw):
        assert len(raw)-physical>=32;h=raw[physical:physical+32];magic,size,payload,mode=struct.unpack('<4Q',h);assert 1<=size<=65504
        if h[:8]==b'HIAQAZ03':
            assert payload==8 and mode==3 and len(raw)-physical>=40
            prior=m.q(raw,physical+32);assert prior<physical and physical-prior>=64 and raw[prior:prior+8] in (b'HIAQAZ01',b'HIAQAZ02')
            encoded=m.q(raw,prior+16)+32;assert 64<=encoded<=65536 and encoded<=physical-prior
            body=raw[prior:prior+encoded];assert m.q(body,8)==size;fp=m.fingerprint(body);assert cache[fp&8191]==(fp,prior+1,encoded)
            advance=40
        else:
            assert h[:8] in (b'HIAQAZ01',b'HIAQAZ02') and 1<=payload<=65504
            encoded=payload+32;assert encoded<=len(raw)-physical;body=raw[physical:physical+encoded];advance=encoded
            if encoded>=64:
                fp=m.fingerprint(body);cache[fp&8191]=(fp,physical+1,encoded)
        if m.q(body,24)==1 and len(body)==48:
            token=m.q(body,32);assert token&1 and (token>>1)*8==size
            uniform.append((p.logical,p.logical+size,body[40:48].hex(),physical,advance))
        if p.can_skip(size):p.skip(size);skipped_chunks+=1
        else:
            decoded=m.decode(body);assert len(decoded)==size;p.feed(decoded);decoded_chunks+=1
        physical+=advance;chunks+=1;all_modes[mode]+=1
    assert physical==len(raw) and p.index==len(nodes)==22544 and p.current is None and not p.header and p.logical==1171748223
    assert len(p.rows)==1176
    intervals=[];totals=collections.Counter();protocols=collections.Counter()
    for row in p.rows:
        protocols[row['stdout_magic']]+=1
        for region in row['regions']:
            intervals.append((region['begin'],region['end'],region['name'],row['node_index'],row['stdout_magic']))
            totals[region['name']]+=region['bytes']
    assert sum(totals.values())==sum(row['result_bytes'] for row in p.rows)
    intervals.sort();at=0;exact=collections.Counter();zero=collections.Counter();runs=[];previous=None
    for begin,end,word,offset,encoded in uniform:
        while at<len(intervals) and intervals[at][1]<=begin:at+=1
        if at==len(intervals) or not intervals[at][0]<=begin or end>intervals[at][1]:previous=None;continue
        region=intervals[at];key=(region[2],region[4]);exact[key]+=end-begin
        if word=='0000000000000000':zero[key]+=end-begin
        if previous is not None and previous['end']==begin and previous['word']==word and previous['node_index']==region[3] and previous['region']==region[2]:
            previous['end']=end;previous['bytes']+=end-begin;previous['old_chunks']+=1
        else:
            previous=dict(begin=begin,end=end,bytes=end-begin,word=word,node_index=region[3],region=region[2],stdout_magic=region[4],old_chunks=1);runs.append(previous)
    eligible=collections.Counter();wide_counts=collections.Counter()
    for r in runs:
        if r['bytes']>=65504:
            k=(r['region'],r['stdout_magic']);eligible[k]+=(r['bytes']//65504)*65504;wide_counts[k]+=r['bytes']//65504
    def rows(c):return [dict(region=k[0],stdout_magic=k[1],bytes=v) for k,v in sorted(c.items())]
    return dict(phase=label,journal_member=name,journal=pin(raw),plan_member=plan_name,plan=pin(plan),logical_bytes=p.logical,complete_header_inventory=22544,op5_records=len(p.rows),
        decoded_chunks=decoded_chunks,skipped_body_chunks=skipped_chunks,physical_chunks=chunks,physical_modes=dict(all_modes),
        scope='Headers, original node inputs, first 24 stdout bytes and complete physical RLE constant-run tokens only. Other logical body bytes are not requalified by this pass.',
        actual_region_bytes=dict(totals),stdout_protocol_records=dict(protocols),exact_uniform_word_region_bytes=rows(exact),exact_zero_word_region_bytes=rows(zero),
        complete_65504_windows_within_exact_contiguous_uniform_runs=rows(eligible),complete_65504_window_counts=[dict(region=k[0],stdout_magic=k[1],windows=v) for k,v in sorted(wide_counts.items())],
        runs=[r for r in runs if r['bytes']>=65504],op5_header_rows=p.rows)

def main():
    started=time.monotonic();source=R/'read_journals_actual.py';raw=source.read_bytes();assert pin(raw)['git_blob']=='cabc5dcbc1cb7e9837d2700b7c8904bdb17f1164'
    spec=importlib.util.spec_from_file_location('fixed_original_data_reader',source);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    manifest_raw=(R.parent/'readback/MANIFEST.json').read_bytes();assert pin(manifest_raw)['git_blob']=='e3dacee79405a11a14ac7580feb82e9b21aef29c'
    manifest=json.loads(manifest_raw)
    rows=manifest['members'];byname={r['path']:r for r in rows}
    result=dict(schema='hepta.original-cold-result-partition-header-data.v1',source_head='1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0',run_id=49752910836,artifact_id=16978330555,native_calls=0,product_imports=0,full_journal_requalification=False,passed=False,phases=[])
    with zipfile.ZipFile(R.parent/'original.zip') as z:
        for label in ('original-signed','modified-signed'):
            row=byname['chain/cold/qualification/'+label+'/evidence.hiaqj'];expected={k:row[k] for k in ('bytes','sha256','git_blob')}
            pr=byname['chain/cold/source/examples/hia_bootstrap/cold_plans/'+label+'.hiacases'];expected_plan={k:pr[k] for k in ('bytes','sha256','git_blob')}
            result['phases'].append(one(z,m,label,expected,expected_plan))
    result['passed']=True;result['seconds']=time.monotonic()-started
    out=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    with (R/'RESULT_PARTITION_HEADERS.json').open('xb') as f:f.write(out)
    print(json.dumps(dict(passed=True,result=pin(out),seconds=result['seconds'],summary=[{k:r[k] for k in ('phase','op5_records','decoded_chunks','skipped_body_chunks','actual_region_bytes','stdout_protocol_records','exact_uniform_word_region_bytes','complete_65504_windows_within_exact_contiguous_uniform_runs')} for r in result['phases']])))

if __name__=='__main__':main()
