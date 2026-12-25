"""Actual fixed native postfold final operation author leaf test. No generated target runs."""
from pathlib import Path
import ctypes,gzip,hashlib,json,sys
W=Path(__file__).resolve().parent;ROOT=W.parent
H=lambda b:hashlib.sha256(b).hexdigest()
HIST=ROOT/'hia-wave17-recovered/historical-source';CURRENT=Path('/tmp/hia-wave41-immutable-byte-author-joint/source');HIST_ROOT=HIST.parent
B3=HIST_ROOT/'recovered-historical-B3.image.bin';COLD=HIST_ROOT/'2017-cold.json'
OBS=ROOT/'hia-evidence-integrated1559-cold312-archive/qualification.evidence/native-observer.elf'
SOURCE=W/'final-operation.hepta';CORPUS=W/'CORPUS.json.gz';PRIOR=ROOT/'hia-wave37-native-recomposed-core-downstream-proof'
PINS={B3:'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96',COLD:'17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f',OBS:'830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30',SOURCE:'75b7c24e0861bb16c437d17748d22bb8ad82dd3c6f9230d0b381de3593dc9506',CORPUS:'7166d43624c86512547541ecd5fd3467e5b2687094e15ec026cab4b849eec4bd'}
for path,sha in PINS.items():assert H(path.read_bytes())==sha,(path,sha)
for name,sha in [('hepta/hia_program.py','67c71705496427272407f63549798963b74ac8d32ec2251e04f146859aa34ddd'),('hepta/hia_agent_assembly.py','1c118aa592b7381949e212ba2225885660c5c9c08b9a5f5ce9ad5ac81cb8f7c6')]:
    assert H((HIST/name).read_bytes())==H((CURRENT/name).read_bytes())==sha
corpus_raw=gzip.decompress(CORPUS.read_bytes());assert H(corpus_raw)=='d1788266f1e9950dc5e0dd3b9f236c201a392e22314e6b686d2748929f4ad742';corpus=json.loads(corpus_raw)
raw=gzip.decompress((PRIOR/'FINAL-CORE.json.gz').read_bytes());asm=gzip.decompress((PRIOR/'FINAL-AUTHOR.hepta.gz').read_bytes())
assert H(raw)=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e' and H(asm)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
sys.path.insert(0,str(HIST))
from tools import qualify_hia_selfhost as build
from tools.build_hia_json_preflight import admit_cold_build
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
assert verify_program(raw).canonical_bytes==raw
admitted=admit_cold_build(B3.read_bytes(),COLD.read_bytes());assert len(admitted)==5418
D=W/'actual-proof';D.mkdir(exist_ok=False)
build.NATIVE_OBSERVER=OBS
first,r0=build.compile_stage(D,'first',B3,SOURCE.read_bytes())
second,r1=build.compile_stage(D,'second',B3,SOURCE.read_bytes(),workspace_fill=255)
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
def call(p,rc,want,cap,wc,ofill,wfill):
    init=(p,bytes([ofill])*cap,bytes([wfill])*wc)
    buffers=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in init];addresses=[ctypes.addressof(x)+len(GUARD) for x in buffers]
    status=int(native._entry(addresses[0],len(p),addresses[1],cap,addresses[2],wc))
    actual=[bytes(x.raw[:-1]) for x in buffers]
    assert all(x[:32]==GUARD and x[-32:]==GUARD for x in actual),'outer guard'
    s,o,w=(x[32:-32] for x in actual)
    assert s==p and w==init[2],'unchanged input/workspace'
    if (status,o)!=(rc,want+init[1][len(want):]):
        (D/'FIRST-MISMATCH.json').write_text(json.dumps({'packet_hex':p.hex(),'expected_status':rc,'actual_status':status,'expected_hex':want.hex(),'actual_output_hex':o.hex(),'cap':cap,'work':wc},indent=2)+'\n')
        raise AssertionError(('exact output/status/no-write/tail',status,rc,H(o),H(want+init[1][len(want):])))
    return {'actual_status':status,'packet_sha256':H(s),'actual_output_sha256':H(o[:len(want)]),'actual_full_output_sha256':H(o),'actual_workspace_sha256':H(w),'output_capacity':cap,'workspace_capacity':wc,'output_fill':ofill,'workspace_fill':wfill,'actual_output_bytes':len(want),'all_guards_input_workspace_tail_exact':True},o[:len(want)]
rows=[];controls=[];native_fragments=[];recomposed=bytearray();pos=0
try:
    rx()
    for i,row in enumerate(corpus['rows']):
        p=bytes.fromhex(row['packet_hex']);want=bytes.fromhex(row['expected_hex']);assert H(p)==row['packet_sha256'] and H(want)==row['expected_sha256']
        cap=len(want)+(17 if i%2 else 0);wc=(0,32,4096)[i%3];ofill=(0xa5,0x5a)[i%2];wfill=(0x6b,0x94)[i%2]
        r,actual=call(p,len(want),want,cap,wc,ofill,wfill);r.update(label=row['label'],kind=row['kind'])
        if row['kind']=='actual':
            offset=row['raw_fragment_offset'];assert offset>=pos and raw[offset:offset+len(want)]==want
            recomposed.extend(raw[pos:offset]);recomposed.extend(actual);pos=offset+len(want);native_fragments.append(actual)
            r['raw_fragment_offset']=offset
        rows.append(r)
    for i,row in enumerate(corpus['controls']):
        p=bytes.fromhex(row['packet_hex']);assert H(p)==row['packet_sha256']
        r,actual=call(p,row['expected_status'],b'',row['output_capacity'],row['workspace_capacity'],0xa5,0x6b);assert actual==b'';r.update(label=row['label'],expected_status=row['expected_status']);controls.append(r)
    rx()
finally:native._mapping.close()
recomposed.extend(raw[pos:]);whole=bytes(recomposed);assert whole==raw and len(native_fragments)==8057 and len(rows)==8079 and len(controls)==99
checked=verify_program(whole);assert checked.canonical_bytes==whole and checked.sha256==H(raw);assert render_assembly(json.loads(whole)).encode()==asm
for path,sha in PINS.items():assert H(path.read_bytes())==sha
can=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
raw_rows=can(rows);raw_controls=can(controls);concat=b''.join(native_fragments)
for name,content in [('ROWS.json.gz',raw_rows),('CONTROLS.json.gz',raw_controls),('NATIVE-FRAGMENTS.bin.gz',concat),('ACTUAL-RECOMPOSED-FINAL-CORE.json.gz',whole)]:(D/name).write_bytes(gzip.compress(content,compresslevel=9,mtime=0))
report={'status':'PASS_ACTUAL_NATIVE_POSTFOLD_FINAL_CANONICAL_OPERATION_ROWS','source_sha256':H(SOURCE.read_bytes()),'image_sha256':H(image),'image_bytes':len(image),'compiler_sha256':PINS[B3],'cold_report_sha256':PINS[COLD],'native_observer_sha256':PINS[OBS],'historical_admitted_sources':len(admitted),'two_native_builds_exact':True,'image_rx_before_after_exact':True,'actual_original_fragments':len(native_fragments),'actual_format_bounds_positive':len(rows)-len(native_fragments),'actual_refusal_controls':len(controls),'actual_native_bytes_total':len(concat),'native_fragments_sha256':H(concat),'all_guards_and_no_write_exact':True,'actual_rows_raw_sha256':H(raw_rows),'actual_controls_raw_sha256':H(raw_controls),'actual_native_output_full_recomposition_exact':True,'actual_final_core_sha256':H(whole),'actual_original_full_verifier_recomposition_exact':True,'actual_original_rendered_assembly_sha256':H(asm),'host_fragment_reference_used_for_comparison_only':True,'other_raw_core_bytes_mechanically_relayed':True,'all_postfold_bytes_native':False,'semantic_verification_replaced':False,'runtime_execution':False,'default_changed':False,'matching_current_cold':False,'corpus_raw_sha256':H(corpus_raw)}
(D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
