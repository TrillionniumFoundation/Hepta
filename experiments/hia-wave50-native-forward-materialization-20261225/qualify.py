"""Actual fixed original fold materialization; no arbitrary/generated program execution."""
from pathlib import Path
from copy import deepcopy
import ctypes,gzip,hashlib,json,sys,base64,struct
from generate import OUT,TYPES
W=Path(__file__).resolve().parent;ROOT=W.parent
H=lambda b:hashlib.sha256(b).hexdigest()
HIST=ROOT/'hia-wave17-recovered/historical-source';CURRENT=Path('/tmp/hia-wave41-immutable-byte-author-joint/source')
B3=HIST.parent/'recovered-historical-B3.image.bin';COLD=HIST.parent/'2017-cold.json'
OBS=ROOT/'hia-evidence-integrated1559-cold312-archive/qualification.evidence/native-observer.elf'
SOURCE=W/'forward-materialization.hepta';CORPUS=W/'CORPUS.json.gz';CONTROLS=W/'CONTROLS.json.gz'
PINS={B3:'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96',COLD:'17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f',OBS:'830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30',SOURCE:'127c57f16c26133283fd46342892e7df94a8b9372d3e31e9b2050ed684492f8a',CORPUS:'aeb0cf4ef95a2fa54ae198f15e8e8b37caf778389f0f0cf890546f90a7213718',CONTROLS:'40ed0996fe804bc23491623ab23248479aadaaf1d727bdbce80459092addf973'}
for path,sha in PINS.items():assert H(path.read_bytes())==sha,(path,sha)
for name,sha in [('hepta/hia_program.py','67c71705496427272407f63549798963b74ac8d32ec2251e04f146859aa34ddd'),('hepta/hia_agent_assembly.py','1c118aa592b7381949e212ba2225885660c5c9c08b9a5f5ce9ad5ac81cb8f7c6')]:
    assert H((HIST/name).read_bytes())==H((CURRENT/name).read_bytes())==sha
corpus_raw=gzip.decompress(CORPUS.read_bytes());ctrl_raw=gzip.decompress(CONTROLS.read_bytes())
assert H(corpus_raw)=='95464edf52aa97ef1426e6bcfe49f6d1fa44307fdf230db6e17355d5fc2555b9' and H(ctrl_raw)=='43e23a6fed309ce021b5aea5e80fda670ff1194aab7384a29b441a192b683a94'
corpus=json.loads(corpus_raw);ctrl=json.loads(ctrl_raw)
capz=(ROOT/'hia-wave48-native-transform-materialization-capture/ACTUAL-CAPTURE.json.gz').read_bytes();assert H(capz)==corpus['capture_sha256'];capture=json.loads(gzip.decompress(capz))
def graph(key):
    r=capture['graphs'][key];x=base64.b64decode(capture['actual_byte_objects'][r['sha256']]['base64'],validate=True);assert H(x)==r['sha256'] and len(x)==r['bytes'];return x
before=graph('after_liveness');after=graph('after_forwarding');assert H(before)==corpus['before_graph_sha256'] and H(after)==corpus['after_graph_sha256']
sys.path.insert(0,str(HIST))
from tools import qualify_hia_selfhost as build
from tools.build_hia_json_preflight import admit_cold_build
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
assert verify_program(before).canonical_bytes==before and verify_program(after).canonical_bytes==after
admitted=admit_cold_build(B3.read_bytes(),COLD.read_bytes());assert len(admitted)==5418
D=Path(sys.argv[1]).resolve();D.mkdir(exist_ok=False)
build.NATIVE_OBSERVER=OBS
first,r0=build.compile_stage(D,'first',B3,SOURCE.read_bytes());second,r1=build.compile_stage(D,'second',B3,SOURCE.read_bytes(),workspace_fill=255)
image=first.read_bytes();assert image==second.read_bytes()
assert H(B3.read_bytes())==PINS[B3] and H(OBS.read_bytes())==PINS[OBS]
native=NativeHiaJsonImage(image,H(image))
GUARD=bytes(range(32))
def rx():
    assert ctypes.string_at(native._image_address,native._image_size)==image
    found=[]
    for line in Path('/proc/self/maps').read_text().splitlines():
        lo,hi=(int(v,16) for v in line.split()[0].split('-'))
        if lo<=native._image_address and native._image_address+native._image_size<=hi:found.append(line.split()[1])
    assert len(found)==1 and found[0].startswith('r-x')
def call(p,rc,want,cap,wc,ofill,wfill,label):
    init=(p,bytes([ofill])*cap,bytes([wfill])*wc)
    buffers=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in init];addresses=[ctypes.addressof(x)+len(GUARD) for x in buffers]
    status=int(native._entry(addresses[0],len(p),addresses[1],cap,addresses[2],wc))
    actual=[bytes(x.raw[:-1]) for x in buffers];s,o,w=(x[32:-32] for x in actual)
    guards=all(x[:32]==GUARD and x[-32:]==GUARD for x in actual)
    if not (guards and s==p and w==init[2] and (status,o)==(rc,want+init[1][len(want):])):
        (D/'FIRST-MISMATCH.json').write_text(json.dumps({'label':label,'packet_hex':p.hex(),'expected_status':rc,'actual_status':status,'expected_hex':want.hex(),'actual_output_hex':o.hex(),'cap':cap,'work':wc,'guards':guards,'input_unchanged':s==p,'workspace_unchanged':w==init[2]},indent=2)+'\n')
        raise AssertionError((label,status,rc,H(o),H(want+init[1][len(want):])))
    return {'actual_status':status,'packet_sha256':H(s),'actual_output_sha256':H(o[:len(want)]),'actual_full_output_sha256':H(o),'actual_workspace_sha256':H(w),'output_capacity':cap,'workspace_capacity':wc,'output_fill':ofill,'workspace_fill':wfill,'actual_output_bytes':len(want),'all_guards_input_workspace_tail_exact':True},o[:len(want)]

# Native result mechanically selects original active blocks by raw ID, and supplies
# the revised ordered edge targets and argument vectors. No host route choice.
def unpack(x,p,n):return struct.unpack_from('<'+'Q'*n,x,p)
def slotname(n,t,types):
    assert n>0 and 1<=t<=len(TYPES);name='v'+str(n-1);assert types[name]==TYPES[t-1];return name
def edges(b):
    t=b['term'];return [t] if t['op']=='jump' else [t['then'],t['else']] if t['op']=='branch' else []
def decode(x,f,fn):
    magic,version,z,ni,no,ne,entry,zero=unpack(x,0,8);assert (magic,version,z,ni,zero)==(OUT,1,fn,len(f['blocks']),0)
    originals={b['id']:b for b in f['blocks']};indices={b['id']:i for i,b in enumerate(f['blocks'])}
    p=64;blocks=[];previous=-1;ec=0
    for _ in range(no):
        bid,n=unpack(x,p,2);p+=16;name='b'+str(bid-1)
        assert previous<indices[name];previous=indices[name]
        b=deepcopy(originals[name]);es=edges(b);assert n==len(es)
        types={v['name']:v['type'] for v in b['params']+[v for o in b['ops'] for v in o['out']]}
        for k,edge in enumerate(es,1):
            arm,target,argc=unpack(x,p,3);p+=24;assert arm==k
            assert 'b'+str(target-1) in originals
            args=[]
            for _ in range(argc):
                args.append(slotname(*unpack(x,p,2),types));p+=16
            edge.update(target='b'+str(target-1),args=args);ec+=1
        blocks.append(b)
    assert p==len(x) and ec==ne and f['entry']=='b'+str(entry-1)
    out=deepcopy(f);out['blocks']=blocks
    return out
bdoc=json.loads(before);adoc=json.loads(after);am={f['name']:f for f in adoc['functions']};bm={f['name']:f for f in bdoc['functions']}
rows=[];controls=[];actual_records=[];seen=set();offset=0
try:
    rx()
    for i,row in enumerate(corpus['rows']):
        p=base64.b64decode(row['packet'],validate=True);want=base64.b64decode(row['expected'],validate=True);assert H(p)==row['packet_sha256'] and H(want)==row['expected_sha256']
        c=row['function'];assert c not in seen;seen.add(c)
        cap=len(want)+(17 if i%2 else 0);wc=(0,32,4096)[i%3];ofill=(0xa5,0x5a)[i%2];wfill=(0x6b,0x94)[i%2]
        r,actual=call(p,len(want),want,cap,wc,ofill,wfill,c);r.update(function=c,native_offset=offset)
        decoded=decode(actual,bm[c],int(c[1:])+1);assert decoded==am[c]
        bm[c].clear();bm[c].update(decoded);actual_records.append(actual);offset+=len(actual);rows.append(r)
    for i,row in enumerate(ctrl['rows']):
        p=base64.b64decode(row['packet'],validate=True);want=base64.b64decode(row['expected'],validate=True)
        r,actual=call(p,row['status'],want,row['output_cap'],row['workspace_cap'],0xa5,0x6b,row['name']);r['name']=row['name'];controls.append(r)
    rx()
finally:native._mapping.close()
assert seen==am.keys() and len(rows)==126 and len(controls)==84
assert bdoc==adoc
checked=verify_program(bdoc);assert checked.canonical_bytes==after
asm=render_assembly(bdoc).encode();assert render_assembly(adoc).encode()==asm
for path,sha in PINS.items():assert H(path.read_bytes())==sha
can=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
raw_rows=can(rows);raw_controls=can(controls);concat=b''.join(actual_records)
for name,content in [('ROWS.json.gz',raw_rows),('CONTROLS.json.gz',raw_controls),('NATIVE-RECORDS.bin.gz',concat),('ACTUAL-RECOMPOSED-CORE.json.gz',checked.canonical_bytes)]:(D/name).write_bytes(gzip.compress(content,compresslevel=9,mtime=0))
report={'status':'PASS_ACTUAL_NATIVE_FORWARDING_RECEIPT_MATERIALIZATION','source_sha256':H(SOURCE.read_bytes()),'image_sha256':H(image),'image_bytes':len(image),'compiler_sha256':PINS[B3],'cold_report_sha256':PINS[COLD],'native_observer_sha256':PINS[OBS],'historical_admitted_sources':len(admitted),'two_native_builds_exact':True,'image_rx_before_after_exact':True,'actual_original_functions':len(rows),'counts':corpus['counts'],'actual_positive_controls':9,'actual_refusal_controls':75,'actual_native_bytes_total':len(concat),'native_records_sha256':H(concat),'all_guards_and_no_write_exact':True,'actual_rows_raw_sha256':H(raw_rows),'actual_controls_raw_sha256':H(raw_controls),'actual_native_records_graph_recomposition_exact':True,'actual_after_forwarding_core_sha256':H(after),'actual_original_full_verifier_recomposition_exact':True,'actual_original_rendered_assembly_sha256':H(asm),'host_numeric_graph_relay_mechanical':True,'expected_after_graph_used_for_comparison_only':True,'forward_candidate_cycle_or_rewrite_recomputed':False,'semantic_verification_replaced':False,'runtime_execution':False,'default_changed':False,'matching_current_cold':False,'corpus_raw_sha256':H(corpus_raw)}
(D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
