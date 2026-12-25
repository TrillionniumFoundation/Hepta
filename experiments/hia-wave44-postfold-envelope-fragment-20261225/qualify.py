"""Actual standalone native final canonical graph envelope, fixed corpus only."""
from pathlib import Path
import ctypes,gzip,hashlib,json,sys
W=Path(__file__).resolve().parent;ROOT=W.parent
H=lambda b:hashlib.sha256(b).hexdigest()
HIST=ROOT/'hia-wave17-recovered/historical-source';HR=HIST.parent
B3=HR/'recovered-historical-B3.image.bin';COLD=HR/'2017-cold.json';OBS=ROOT/'hia-evidence-integrated1559-cold312-archive/qualification.evidence/native-observer.elf'
SOURCE=W/'postfold-envelope-fragment.hepta';CORPUS=W/'ENVELOPE-CORPUS.json.gz';PARTITION=W/'DISJOINT-PARTITION.json.gz'
PINS={B3:'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96',COLD:'17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f',OBS:'830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30',SOURCE:'0a7fd20b34f05991eb6ed931ff620fbcc07de86e51737411ec4c0e1a6405d270',CORPUS:'c3d70747d7504cc3f8d8e7e68454c436eecd062708b0727aa621e03d9b4e6d2b',PARTITION:'74739005f00e261602572260972a091bba6300f96e114a291abd718e676c78aa'}
for p,sha in PINS.items():assert H(p.read_bytes())==sha,(p,sha)
cr=gzip.decompress(CORPUS.read_bytes());pr=gzip.decompress(PARTITION.read_bytes())
assert H(cr)=='4e47e5ad8e645eff1a47ef12a321d97a053f34d78a6315830a471bc1ace5a202' and H(pr)=='e618f7bfa2d947587bb70acfec7267e6964f3d7644c586dedcf8bd6f06d6f534'
corpus=json.loads(cr);part=json.loads(pr)
original=gzip.decompress((ROOT/'hia-wave37-native-recomposed-core-downstream-proof/FINAL-CORE.json.gz').read_bytes())
assert H(original)==part['original_sha256']=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e' and len(original)==part['original_bytes']==1170914
seq=part['sequence'];offset=0;owner_offsets={'fen':0,'fbt':0,'fop':0};owner_rows={'fen':0,'fbt':0,'fop':0}
for r in seq:
    own=r['owner'];n=r['bytes']
    assert r['raw_offset']==offset and r['owner_row']==owner_rows[own] and r['owner_concat_offset']==owner_offsets[own]
    assert H(original[offset:offset+n])==r['sha256']
    offset+=n;owner_offsets[own]+=n;owner_rows[own]+=1
assert offset==len(original) and owner_offsets=={'fen':65238,'fop':725603,'fbt':380073} and owner_rows=={'fen':11456,'fop':8057,'fbt':1520}
fen=[r for r in seq if r['owner']=='fen'];assert len(fen)==len(corpus['envelope_rows'])==11456
sys.path.insert(0,str(HIST))
from tools import qualify_hia_selfhost as build
from tools.build_hia_json_preflight import admit_cold_build
from hepta.hia_program import verify_program
from hepta.hia_json_preflight_native import NativeHiaJsonImage
assert verify_program(original).canonical_bytes==original
admitted=admit_cold_build(B3.read_bytes(),COLD.read_bytes());assert len(admitted)==5418
D=W/'actual-proof';D.mkdir(exist_ok=False)
build.NATIVE_OBSERVER=OBS
first,r0=build.compile_stage(D,'first',B3,SOURCE.read_bytes())
second,r1=build.compile_stage(D,'second',B3,SOURCE.read_bytes(),workspace_fill=255)
image=first.read_bytes();assert image==second.read_bytes() and H(B3.read_bytes())==PINS[B3] and H(OBS.read_bytes())==PINS[OBS]
native=NativeHiaJsonImage(image,H(image));GUARD=bytes(range(32))
def rx():
    assert ctypes.string_at(native._image_address,native._image_size)==image
    found=[]
    for line in Path('/proc/self/maps').read_text().splitlines():
        lo,hi=(int(v,16) for v in line.split()[0].split('-'))
        if lo<=native._image_address and native._image_address+native._image_size<=hi:found.append(line.split()[1])
    assert len(found)==1 and found[0].startswith('r-x')
def call(p,rc,want,cap,wc,ofill,wfill):
    init=(p,bytes([ofill])*cap,bytes([wfill])*wc)
    buf=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in init];addr=[ctypes.addressof(x)+32 for x in buf]
    status=int(native._entry(addr[0],len(p),addr[1],cap,addr[2],wc))
    actual=[bytes(x.raw[:-1]) for x in buf];assert all(x[:32]==GUARD and x[-32:]==GUARD for x in actual),'outer guard'
    s,o,w=(x[32:-32] for x in actual);assert s==p and w==init[2],'immutable packet/workspace'
    assert (status,o)==(rc,want+init[1][len(want):]),('exact status/bytes/tail/no-write',status,rc,H(o),H(want+init[1][len(want):]))
    return {'packet_sha256':H(s),'actual_status':status,'actual_output_sha256':H(o[:len(want)]),'actual_full_output_sha256':H(o),'actual_workspace_sha256':H(w),'actual_output_bytes':len(want),'output_capacity':cap,'workspace_capacity':wc,'output_fill':ofill,'workspace_fill':wfill,'all_guards_input_workspace_tail_exact':True},o[:len(want)]
def positive(row,index):
    p=bytes.fromhex(row['packet_hex']);want=bytes.fromhex(row['expected_hex'])
    assert H(p)==row['packet_sha256'] and H(want)==row['expected_sha256'] and len(want)==row['expected_bytes']
    cap=len(want)+(17 if index%2 else 0);wc=(0,32,4096)[index%3]
    r,actual=call(p,len(want),want,cap,wc,(0xa5,0x5a)[index%2],(0x6b,0x94)[index%2]);r.update(label=row['label'],kind=row['kind'])
    return r,actual
rows=[];pos_controls=[];controls=[];outputs=[];concat_off=0
try:
    rx()
    for i,(row,pref) in enumerate(zip(corpus['envelope_rows'],fen,strict=True)):
        assert row['label']==pref['label'] and row['raw_fragment_offset']==pref['raw_offset'] and row['native_concat_offset']==pref['owner_concat_offset']==concat_off and row['expected_bytes']==pref['bytes'] and row['expected_sha256']==pref['sha256'] and pref['owner_row']==i
        r,actual=positive(row,i);assert H(actual)==pref['sha256'] and actual==original[pref['raw_offset']:pref['raw_offset']+pref['bytes']]
        r.update(owner='fen',owner_row=i,raw_fragment_offset=pref['raw_offset'],native_concat_offset=concat_off)
        outputs.append(actual);concat_off+=len(actual);rows.append(r)
    for i,row in enumerate(corpus['format_boundaries']):
        r,b=positive(row,i);pos_controls.append(r)
    for row in corpus['controls']:
        p=bytes.fromhex(row['packet_hex']);assert H(p)==row['packet_sha256']
        r,b=call(p,row['expected_status'],b'',row['output_capacity'],row['workspace_capacity'],0xa5,0x6b);assert b==b'';r.update(label=row['label'],expected_status=row['expected_status']);controls.append(r)
    rx()
finally:native._mapping.close()
assert len(rows)==11456 and len(pos_controls)==13 and len(controls)==100 and concat_off==65238
concat=b''.join(outputs);assert len(concat)==concat_off
for r in rows:
    a=r['native_concat_offset'];n=r['actual_output_bytes'];assert H(concat[a:a+n])==r['actual_output_sha256']
for path,sha in PINS.items():assert H(path.read_bytes())==sha
can=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
rr=can(rows);pp=can(pos_controls);cc=can(controls)
for name,content in [('ROWS.json.gz',rr),('FORMAT-POSITIVES.json.gz',pp),('CONTROLS.json.gz',cc),('NATIVE-ENVELOPE.bin.gz',concat)]: (D/name).write_bytes(gzip.compress(content,compresslevel=9,mtime=0))
report={'status':'PASS_ACTUAL_NATIVE_FINAL_CANONICAL_GRAPH_ENVELOPE','source_sha256':H(SOURCE.read_bytes()),'image_sha256':H(image),'image_bytes':len(image),'compiler_sha256':PINS[B3],'cold_report_sha256':PINS[COLD],'native_observer_sha256':PINS[OBS],'historical_admitted_sources':len(admitted),'two_native_builds_exact':True,'image_rx_before_after_exact':True,'actual_envelope_rows':len(rows),'actual_envelope_bytes':len(concat),'actual_envelope_concat_sha256':H(concat),'actual_rows_raw_sha256':H(rr),'actual_format_positives_raw_sha256':H(pp),'actual_controls_raw_sha256':H(cc),'actual_format_positives':len(pos_controls),'actual_refusal_controls':len(controls),'all_actual_native_rows_match_original_offsets_extents_and_sha':True,'all_guards_and_no_write_exact':True,'partition_raw_sha256':H(pr),'corpus_raw_sha256':H(cr),'original_input_full_verifier_exact':True,'original_final_core_sha256':H(original),'original_final_core_bytes':len(original),'final_recomposition_performed':False,'other_owner_bytes_emitted_here':False,'runtime_execution':False,'default_changed':False,'matching_current_cold':False}
(D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
