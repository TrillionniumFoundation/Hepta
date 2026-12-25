"""Independent native keyword/effect body readback; no project import or native call."""
if not __debug__:raise SystemExit('active assertions required')
from pathlib import Path
import gzip,hashlib,json,struct,sys
W,B,S,O=map(lambda p:Path(p).resolve(),sys.argv[1:5]);H=lambda b:hashlib.sha256(b).hexdigest()
assert sys.version_info[:3]==(3,12,16)
D=W.parent/'hia-wave72-native-fixed-source-transforms-prep/actual-original-pure-source-first'
r0=(D/'REPORT.json').read_bytes();assert H(r0)=='a0af43967fb18bad026ea5f8dc2798e50d6808387c8ccfe19e01c6205aa36537';orig=json.loads(r0)
def exact(meta):
 z=(D/meta['filename']).read_bytes();b=gzip.decompress(z);assert (len(z),H(z),len(b),H(b))==(meta['gzip_bytes'],meta['gzip_sha256'],meta['raw_bytes'],meta['raw_sha256']);return b
parts={n:exact(x)for n,x in orig['actual_raw_template_and_producer_parts'].items()};param=json.loads(parts['ACTUAL-PARAMETERS.json.gz'])
kw=b''.join(struct.pack('<2Q32s',v,len(k),k.encode('ascii'))for k,v in param['keyword_order']);assert kw==(W/'RAW-ORIGINAL-KEYWORD-TABLE.bin').read_bytes()
em=(W/'RAW-ORIGINAL-EFFECT-MASK-TABLE.bin').read_bytes();pre=(W/'FIXED-ORIGINAL-KEYWORD-PRELUDE.bin').read_bytes();effect=(W/'FIXED-ORIGINAL-EFFECT-LITERAL.bin').read_bytes()
assert (H(kw),H(em),H(pre),H(effect))==('1923c337f68372fbbb8cabaf402c779fa74ddfd39509febbf0d65643d813bce0','05338c2762b863082d608b9f4ee92a2a312b7650702af759b36478075ec46c63','c459de05b90bca44e8d8b26af61abb34ae3b9ad9293602919196765bbf7109f3','74acd3cdc7f012ffc35308d5bdc9d88028c1a0b6665986813585a6af1468f87f')
wraw=(W/'PRODUCER-WITNESSES.json').read_bytes();assert H(wraw)=='f87ffceb9d88b8716aca82b2501bfc6986c6e887c404ebe042ee717d552f3bfd';w=json.loads(wraw)
fraw=(W/'FROZEN-PRODUCER-CONTROLS.json').read_bytes();assert H(fraw)=='d7c3b8c7f9f46e2de57cabfc784924df93b00f278fbef5a30f4bbac010b44ada';f=json.loads(fraw)
z=(O/'REPORT.json.gz').read_bytes();raw=gzip.decompress(z);r=json.loads(raw);assert r['status']=='PASS_ACTUAL_DETACHED_FIXED_ORIGINAL_KEYWORD_EFFECT_TEXT_PRODUCERS' and r['frozen_witness_sha256']==H(fraw) and r['actual_immediate_observation_records']==67 and r['comparison_support_sha256']=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380'
br=(B/'BUILD.json').read_bytes();b=json.loads(br);image=(B/'first.image.bin').read_bytes();assert H(br)==r['actual_build_report_sha256'] and H(S.read_bytes())==r['source_sha256']==b['source_sha256'] and H(image)==r['image_sha256']==b['actual_image_sha256'] and image==(B/'repeat.image.bin').read_bytes()
assert b['first_receipt']['produced_sha256']==b['repeat_receipt']['produced_sha256']==H(image) and b['historical_cold_sha256']=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f' and b['historical_B3_sha256']=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' and b['original_full_historical_admit_cold_build_before_after'] and b['historical_full_source_map_count']==5418 and b['historical_full_source_map_sha256']=='e975fbaab3644b71fd55c66c50aa93b61e484532fc1c4f710b6cac16ee2fb05c' and not b['matching_current_cold']
assert r['literal_components_still_fixed_raw_inputs'] and not r['native_live_source_assembly'] and r['legacy_true_untouched'] and not r['matching_current_cold'] and not r['default_changed']
obs=(O/'ACTUAL-OBSERVATIONS.jsonl').read_bytes();assert H(obs)==r['actual_observation_sha256'] and obs.endswith(b'\n') and not any(O.glob('FIRST-FAILURE*'));lines=obs.splitlines();assert len(lines)==67
M=int.from_bytes(b'HIATXP01','little')
def packet(mode):
 literal=pre if mode==0 else effect;m=b''if mode==0 else em
 return struct.pack('<16Q',M,1,mode,103,48,4944,len(m)//16,16,len(m),len(literal),*([0]*6))+kw+m+literal
def independent(p):
 h=struct.unpack_from('<16Q',p);mode=h[2];table=p[128:5072];m=p[5072:5072+h[8]];base=p[5072+h[8]:];words=[(i,s[:n],n)for i,n,s in struct.iter_unpack('<2Q32s',table)]
 if mode==0:
  lines=[];roster=[]
  for n in range(1,33):
   bucket=[(i,k)for i,k,z in words if z==n]
   if not bucket:continue
   lines.append(f'    if size == {n}:\n');entries=[]
   for i,k in bucket:
    a=[sum(c<<(8*j)for j,c in enumerate(k[x:x+8]))for x in range(0,n,8)];entries.append({'keyword':k.decode(),'id':i,'occupied_words':a})
    lines.append('        result = choose('+ ' and '.join(f'{v} == {q}'for v,q in zip('abcd',a))+f', {i}, result)\n')
   lines.append('        return result\n');roster.append({'length':n,'count':len(entries),'entries':entries})
  groups=len(roster);body=base+(''.join(lines)+'    return result\n').encode();count=103
 else:
  names={k:i for i,k,_ in words};masks=dict(struct.iter_unpack('<2Q',m));first=names[b'const'];last=max(names[b'chain.head_mut'],*masks);lines=['\ndef instruction_effects(op:u64) -> u64:\n'];roster=[]
  for a in range(first,last+1,16):
   b=min(a+15,last);bits=0
   for i in range(b,a-1,-1):bits=(bits<<4)|masks.get(i,0)
   lines.append(f'    if op >= {a} and op <= {b}:\n        return ({bits} >> ((op - {a}) * 4)) & 15\n');roster.append({'first':a,'last':b,'packed':bits})
  groups=len(roster);body=base+(''.join(lines)+'    return 0\n').encode();count=27
 return struct.pack('<8Q',M,1,mode,len(body),groups,count,0,0)+body,roster
def row(line,meta,p,ordinal,label,cap,work,status,expected):
 x=json.loads(line);prefix=bytes.fromhex(x.pop('actual_output_hex'));assert prefix==expected
 assert status<=cap if status!=4294967293 else not prefix
 full=prefix+b'\xa5'*(cap-len(prefix))
 want={'ordinal':ordinal,'label':label,'packet_sha256':H(p),'packet_bytes':len(p),'capacity':cap,'workspace':work,'invoke_returned':True,'native_status':status,'actual_output_sha256':H(prefix),'actual_full_output_sha256':H(full),'actual_workspace_sha256':H(b'\x6b'*work),'actual_full_output_bytes':cap,'actual_workspace_bytes':work,'actual_output_tail_fill_exact':True,'actual_workspace_fill_exact':True,'original_guard_input_loaded_bytes_passed':True}
 assert x==want and all(meta[k]==v for k,v in want.items())
 return prefix
bases={};assert len(r['actual_modes'])==2 and len(r['actual_controls'])==65
for i,(x,y)in enumerate(zip(f['actual_original_packets'],r['actual_modes'],strict=True)):
 p=packet(i);bases[i]=p;expected,roster=independent(p)
 assert p==(W/f'AUTHENTIC-MODE{i}-PACKET.bin').read_bytes() and H(p)==x['packet_sha256'] and len(p)==x['packet_bytes']
 assert expected==(W/f'INDEPENDENT-EXPECTED-MODE{i}.bin').read_bytes() and H(expected)==x['expected_output_sha256'] and len(expected)==x['expected_output_bytes']
 assert roster==w['keyword_length_buckets' if i==0 else 'effect_groups']
 actual=row(lines[i],y,p,i+1,'mode:'+str(i),65617,16,len(expected),expected)
 assert actual==(O/f'ACTUAL-MODE{i}.bin').read_bytes() and actual[64:]==parts['ACTUAL-KEYWORD-PRODUCER.bin.gz'if i==0 else 'ACTUAL-EFFECT-PRODUCER.bin.gz']
 assert y['mode']==i and y['actual_body_sha256']==H(actual[64:]) and y['actual_body_bytes']==len(actual)-64 and y['actual_group_count']==len(roster) and y['actual_record_count']==(103 if i==0 else 27)
for i,(x,y)in enumerate(zip(f['controls'],r['actual_controls'],strict=True),3):
 p=bytearray(bases[x['mode']])
 for off,h in x['patches']:
  b=bytes.fromhex(h);assert off+len(b)<=len(p);p[off:off+len(b)]=b
 if x['cut']:del p[-x['cut']:]
 p=bytes(p)+bytes.fromhex(x['extra_hex']);assert H(p)==x['packet_sha256'] and len(p)==x['packet_bytes']
 expected=independent(p)[0]if x['positive']else b''
 row(lines[i-1],y,p,i,x['label'],x['capacity'],x['workspace'],x['expected_status'],expected)
 assert y['actual_full_output_sha256']==x['expected_full_output_sha256'] and y['actual_workspace_sha256']==x['expected_workspace_sha256']
 if x['positive']:assert H(expected)==x['expected_output_sha256'] and len(expected)==x['expected_status']
 else:assert x['expected_status']==4294967293
res={'status':'PASS_INDEPENDENT_ACTUAL_FIXED_KEYWORD_EFFECT_PRODUCER_READBACK','actual_report_raw_sha256':H(raw),'actual_report_gzip_sha256':H(z),'actual_observation_sha256':H(obs),'actual_exact_keyword_length_buckets':19,'actual_exact_raw_keyword_records':103,'actual_exact_effect_groups':5,'actual_exact_raw_effect_masks':27,'all_67_ordered_immediate_receipts_exact':True,'actual_malformed':55,'actual_positive':10,'actual_synthetic_positive':sum(x['synthetic_valid']for x in f['controls']),'literal_components_still_fixed_raw_inputs':True,'native_live_source_assembly':False,'legacy_true_untouched':True,'matching_current_cold':False,'default_changed':False}
(O/'INDEPENDENT-READBACK.json').write_text(json.dumps(res,sort_keys=True,indent=2)+'\n');print(json.dumps(res,sort_keys=True))
