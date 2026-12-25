"""Actual exact historical v2 of existing typed expression owner, fixed corpus only."""
from pathlib import Path
import ctypes,gzip,hashlib,json,struct,sys
W=Path(__file__).resolve().parent;ROOT=W.parent;H=lambda b:hashlib.sha256(b).hexdigest()
HIST=ROOT/'hia-wave17-recovered/historical-source';HR=HIST.parent;R=Path('/tmp/hia-wave41-extracted/hia_core-0.3.0')
B3=HR/'recovered-historical-B3.image.bin';COLD=HR/'2017-cold.json';OBS=ROOT/'hia-evidence-integrated1559-cold312-archive/qualification.evidence/native-observer.elf'
SOURCE=W/'author-expression-plan-return-v2.hepta';RET=W/'RETURN-CORPUS.json.gz';LEG=W/'LEGACY-EXPRESSION-CORPUS.json.gz'
OLD=ROOT/'hia-wave17-expression-selection';D=W/'actual-proof'
PINS={B3:'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96',COLD:'17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f',OBS:'830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30',SOURCE:'c3c390c350e484b2322cdd6f78ccce2d3db5665d1b8a23d6d91b95bb215fca84',RET:'e4ad5ae5fd8ac912a007e6c0c5c22f90d3ffc76e8d68a6381c4bd75c62e87084',LEG:'9eea601155fed0a411c6bb9c3099915b02f7272f61ad4c8bfc1388419c2baa9f',R/'docs/HIA_SELFHOST_CORE_SUPPORT.json':'dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb',R/'tools/generate_hia_author_expression_plan.py':'243e24f08963077347c5062048083f70098cf3aed119ab253158df4ddfecead6',R/'hepta/hia_author_expression_plan.hepta':'f70e8193880c9bdb6827722f852cb0cf026277785be68da284d7fa6770774cda',OLD/'manifest.json':'257b83ecd305cb773b6dbd76e9af2f55ce97b8ac18c803b541f0baae9453ac36',OLD/'native-author-expression-plan.image.bin':'d805a8e17d55fd541f7b0784f07b93996bfb22a3d42e42c3489f1082ae17daae'}
for path,sha in PINS.items():assert H(path.read_bytes())==sha,(path,sha)
prior_capture=ROOT/'hia-wave47-selected-return-cast-observation-prep/actual-observation/CAPTURE.json.gz';pc=gzip.decompress(prior_capture.read_bytes());assert H(pc)=='02359cb7f8086568494a8b4de54fb827ebe95a359da862f9a0906e38adc0040e';capture=json.loads(pc)
cr=gzip.decompress(RET.read_bytes());lr=gzip.decompress(LEG.read_bytes());assert H(cr)=='961c338430c786f4d689ad5a575abe085adaa7a6f00b0cdd9cbbcd6e8a6bbbce' and H(lr)=='74de31eda438b13a5f8c578c1fc13b87cea7732179aa53fdca15a9868627ecd6'
returns=json.loads(cr);legacy=json.loads(lr);assert len(returns['rows'])==412 and len(returns['format_positives'])==5 and len(returns['controls'])==128 and len(legacy['rows'])==4068
sys.path.insert(0,str(HIST))
from tools import qualify_hia_selfhost as build
from tools.build_hia_json_preflight import admit_cold_build
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_json_preflight_native import NativeHiaJsonImage
assert assemble_program(SOURCE.read_bytes()).sha256=='1d1d67c845de23019827c81cbfb129611e2761ac2ce31a0358e8d891d923b818'
assert assemble_program((R/'hepta/hia_author_expression_plan.hepta').read_bytes()).sha256=='47f905669c6e90837b74ed1fa28d54aede9255aa88fcb4579e38bba6504c6153'
admitted=admit_cold_build(B3.read_bytes(),COLD.read_bytes());assert len(admitted)==5418
D.mkdir(exist_ok=False);build.NATIVE_OBSERVER=OBS
first,r0=build.compile_stage(D,'first',B3,SOURCE.read_bytes())
second,r1=build.compile_stage(D,'second',B3,SOURCE.read_bytes(),workspace_fill=255)
image=first.read_bytes();assert image==second.read_bytes() and H(image)!=PINS[OLD/'native-author-expression-plan.image.bin']
native=NativeHiaJsonImage(image,H(image));GUARD=bytes(range(32));current={}
def rx():
    assert ctypes.string_at(native._image_address,native._image_size)==image
    found=[]
    for line in Path('/proc/self/maps').read_text().splitlines():
        lo,hi=(int(v,16) for v in line.split()[0].split('-'))
        if lo<=native._image_address and native._image_address+native._image_size<=hi:found.append(line.split()[1])
    assert len(found)==1 and found[0].startswith('r-x')
def call(row,rc,want,cap,wc,fill,wfill):
    p=bytes.fromhex(row['packet_hex']);assert H(p)==row['packet_sha256']
    init=(p,bytes([fill])*cap,bytes([wfill])*wc);buf=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in init];addr=[ctypes.addressof(x)+32 for x in buf]
    current.clear();current.update(label=row['label'],packet_sha256=H(p),expected_status=rc,expected_sha256=H(want),output_capacity=cap,workspace_capacity=wc)
    status=int(native._entry(addr[0],len(p),addr[1],cap,addr[2],wc))
    actual=[bytes(x.raw[:-1]) for x in buf];outer=all(x[:32]==GUARD and x[-32:]==GUARD for x in actual)
    s,o,w=(x[32:-32] for x in actual)
    current.update(actual_status=status,actual_full_output_sha256=H(o),actual_output_prefix_hex=o[:len(want)].hex(),actual_input_sha256=H(s),actual_workspace_sha256=H(w),outer_guard_exact=outer,input_unchanged=s==p,workspace_unchanged=w==init[2])
    assert outer and s==p and w==init[2],'outer/input/workspace'
    assert status==rc and o==want+init[1][len(want):],('exact status/receipt/tail/no-write',status,rc)
    return {'label':row['label'],'packet_sha256':H(p),'actual_status':status,'actual_output_sha256':H(o[:len(want)]),'actual_full_output_sha256':H(o),'actual_workspace_sha256':H(w),'actual_output_bytes':len(want),'output_capacity':cap,'workspace_capacity':wc,'output_fill':fill,'workspace_fill':wfill,'all_guards_input_workspace_tail_exact':True},o[:len(want)]
def positive(row,i,cap):
    expected=bytes.fromhex(row['expected_hex']);assert H(expected)==row['expected_sha256'] and len(expected)==row['expected_bytes']
    return call(row,len(expected),expected,cap+(17 if i%2 else 0),(16,32,64)[i%3],(0xa5,0x5a)[i%2],(0x6b,0x94)[i%2])
CAN=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def write(name,data):
    b=CAN(data) if not isinstance(data,bytes) else data;(D/name).write_bytes(gzip.compress(b,mtime=0))
records_old=[];old_bytes=[];records_new=[];new_bytes=[];bounded=[];refused=[]
try:
    rx()
    for i,row in enumerate(legacy['rows']):
        rec,actual=positive(row,i,184)
        rec.update(legacy_event_ordinal=i,actual_scope=row['actual_scope'],prior_native_receipt_sha256=row['expected_sha256'])
        records_old.append(rec);old_bytes.append(actual)
    for i,row in enumerate(returns['rows']):
        assert row['actual_capture_ordinal']==i and row['category']==capture[i]['category']
        rec,actual=positive(row,i,112);v=struct.unpack('<14Q',actual);magic,version,decision,fi,bi,stmt,arm,role,slot,t,dest,op,mode,res=v
        assert magic==int.from_bytes(b'HIARET02','little') and version==2 and res==0
        assert (decision,op,mode)==((1,0,0) if capture[i]['category']=='identity' else (2,26,1))
        assert 'v'+str(slot-1)==capture[i]['pre_slot_type'][0] and ({1:'u64',3:'u32'}[t],{1:'u64',3:'u32'}[dest])==(capture[i]['pre_slot_type'][1],capture[i]['target_type'])
        rec.update(actual_capture_ordinal=i,actual_return_adaptation_receipt_hex=actual.hex(),decision=decision,opcode=op,mode=mode,actual_statement=stmt,actual_arm=arm,actual_role=role,actual_function_index=fi,actual_block_id=bi,actual_typed_operand_slot=slot,actual_operand_type=t,actual_declared_return_type=dest,prior_actual_action_output_sha256=row['actual_action_output_sha256'],prior_observation_category=row['category'])
        records_new.append(rec);new_bytes.append(actual)
    for i,row in enumerate(returns['format_positives']):
        rec,actual=positive(row,i,112);rec['format_relation_only']=True
        bounded.append(rec)
    for row in returns['controls']:
        rec,actual=call(row,row['expected_status'],b'',row['output_capacity'],row['workspace_capacity'],0xa5,0x6b)
        assert actual==b'';rec.update(kind=row['kind'],actual_refusal_status=row['expected_status']);refused.append(rec)
    rx()
except BaseException as exc:
    # Preserve first unexpected result and completed receipts before propagating.
    current['error_type']=type(exc).__name__;current['legacy_completed']=len(records_old);current['actual_return_completed']=len(records_new);current['format_completed']=len(bounded);current['refusals_completed']=len(refused)
    (D/'FIRST-REFUSAL.json').write_text(json.dumps(current,sort_keys=True,indent=2)+'\n')
    for n,rr in [('FIRST-PARTIAL-LEGACY.json.gz',records_old),('FIRST-PARTIAL-RETURN.json.gz',records_new),('FIRST-PARTIAL-FORMAT.json.gz',bounded),('FIRST-PARTIAL-CONTROLS.json.gz',refused)]:write(n,rr)
    raise
finally:native._mapping.close()
assert (len(records_old),len(records_new),len(bounded),len(refused))==(4068,412,5,128)
assert sum(r['decision']==1 for r in records_new)==403 and sum(r['decision']==2 for r in records_new)==9
for path,sha in PINS.items():assert H(path.read_bytes())==sha
ob=b''.join(old_bytes);nb=b''.join(new_bytes);assert len(ob)==4068*184 and len(nb)==412*112
for name,value in [('LEGACY-ROWS.json.gz',records_old),('LEGACY-ACTUAL-RECEIPTS.bin.gz',ob),('RETURN-ROWS.json.gz',records_new),('RETURN-ACTUAL-RECEIPTS.bin.gz',nb),('FORMAT-POSITIVES.json.gz',bounded),('CONTROLS.json.gz',refused)]:write(name,value)
report={'status':'PASS_ACTUAL_EXISTING_TYPED_EXPRESSION_OWNER_V2_RETURN_ADAPTATION_RELATION','source_sha256':H(SOURCE.read_bytes()),'core_sha256':'1d1d67c845de23019827c81cbfb129611e2761ac2ce31a0358e8d891d923b818','image_sha256':H(image),'image_bytes':len(image),'two_native_builds_byte_exact':True,'image_rx_before_after_exact':True,'historical_admitted_sources':len(admitted),'historical_compiler_sha256':PINS[B3],'native_observer_sha256':PINS[OBS],'historical_cold_report_sha256':PINS[COLD],'old_v1_image_source_and_manifest_before_after_exact':True,'old_v1_image_sha256':PINS[OLD/'native-author-expression-plan.image.bin'],'legacy_actual_prior_native_receipts_exact':4068,'legacy_actual_receipts_sha256':H(ob),'legacy_actual_rows_raw_sha256':H(CAN(records_old)),'actual_return_adaptation_rows':412,'actual_identity_relays':403,'actual_wrap_cast_requests':9,'actual_return_receipts_sha256':H(nb),'actual_return_rows_raw_sha256':H(CAN(records_new)),'actual_relation_format_positives':5,'actual_new_refusal_controls':sum(x['kind']=='return-v2' for x in refused),'actual_old_refusal_controls':sum(x['kind']=='legacy-v1' for x in refused),'actual_format_positives_raw_sha256':H(CAN(bounded)),'actual_controls_raw_sha256':H(CAN(refused)),'all_guard_input_workspace_output_tail_no_write_exact':True,'return_corpus_raw_sha256':H(cr),'legacy_corpus_raw_sha256':H(lr),'native_owner_count_added':0,'existing_self_op_memo_materialization_replaced':False,'live_v2_return_adaptation_integration_performed':False,'semantic_verifier_replaced':False,'runtime_execution':False,'default_changed':False,'matching_current_cold':False}
(D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
