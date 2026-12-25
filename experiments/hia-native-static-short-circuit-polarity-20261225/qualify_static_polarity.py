"""Standalone bounded historical native static short-circuit polarity proof."""
from pathlib import Path
import argparse,ctypes,gzip,hashlib,json,struct,sys,collections
H=lambda b:hashlib.sha256(b).hexdigest()
B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
OBS='830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
SRC='e9f03b28b60d3d30652086237efa6aec3b244065ea9359c29e0beebd2b0009c0'
CORPUS='c92e6fa13dbd1f34e3ceb4656ad4c377ffe6f312a8a515ab99b14fcf31035233'
GUARD=bytes(range(32))
def need(ok,name):
 if not ok:raise AssertionError(name)
def main():
 p=argparse.ArgumentParser()
 for name in ('historical-root','compiler','cold','observer','source','corpus','output'):
  p.add_argument('--'+name,required=True,type=lambda x:Path(x).resolve())
 a=p.parse_args();need(sys.version_info[:3]==(3,12,16),'exact original runtime version');need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated original runtime')
 for f,pin in ((a.compiler,B3),(a.cold,COLD),(a.observer,OBS),(a.source,SRC),(a.corpus,CORPUS)):need(H(f.read_bytes())==pin,'exact frozen artifact '+f.name)
 sys.path.insert(0,str(a.historical_root))
 from tools import qualify_hia_selfhost as build
 from tools.build_hia_json_preflight import admit_cold_build,current_sources
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_json_preflight_native import NativeHiaJsonImage
 need(Path(build.__file__).resolve().is_relative_to(a.historical_root/'tools'),'historical compiler owner import origin')
 need(Path(sys.modules[assemble_program.__module__].__file__).resolve().is_relative_to(a.historical_root/'hepta'),'historical original verifier import origin')
 # Untouched historical source admission and original verifier.
 admitted=admit_cold_build(a.compiler.read_bytes(),a.cold.read_bytes());need(len(admitted)==5418,'exact historical source admission')
 src=a.source.read_bytes();checked=assemble_program(src)
 raw=a.corpus.read_bytes();data=json.loads(raw);need(data['actual_short_branch_pairs']==len(data['actual_rows'])==111 and data['short_expression_visits']==82,'source observed corpus extent')
 D=a.output;D.mkdir();(D/'ORIGINAL-VERIFIER.json').write_text(json.dumps({'status':'ACTUAL_UNCHANGED_ORIGINAL_ASSEMBLY_CORE_VERIFY_PASS','source_sha256':H(src),'canonical_core_sha256':checked.sha256,'historical_admitted_sources':len(admitted),'original_verifier_origin':'historical_source/hepta/hia_agent_assembly.py'},sort_keys=True,indent=2)+'\n')
 build.NATIVE_OBSERVER=a.observer
 first,fr=build.compile_stage(D,'first',a.compiler,src);second,sr=build.compile_stage(D,'second',a.compiler,src,workspace_fill=255)
 image=first.read_bytes();need(image==second.read_bytes(),'actual two independent workspace builds identical')
 native=NativeHiaJsonImage(image,H(image));rows=[];controls=[];counts=collections.Counter()
 def rx():
  need(ctypes.string_at(native._image_address,native._image_size)==image,'exact mapped native image')
  found=[]
  for line in Path('/proc/self/maps').read_text().splitlines():
   lo,hi=(int(v,16) for v in line.split()[0].split('-'))
   if lo<=native._image_address and native._image_address+native._image_size<=hi:found.append(line.split()[1])
  need(len(found)==1 and found[0].startswith('r-x'),'actual RX image mapping')
  return found[0]
 def call(frame,rc,expect,cap,workspace):
  initial=(frame,b'\xa5'*cap,b'\x6b'*workspace)
  buf=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in initial];addr=[ctypes.addressof(x)+32 for x in buf]
  before=rx();status=int(native._entry(addr[0],len(frame),addr[1],cap,addr[2],workspace));after=rx()
  actual=[bytes(x.raw[:-1]) for x in buf];need(all(x[:32]==GUARD and x[-32:]==GUARD for x in actual),'outer guards')
  src,out,work=(x[32:-32] for x in actual);need(src==frame and work==initial[2],'exact unchanged input/workspace')
  need(status==rc and len(out)==cap and out==expect+initial[1][len(expect):],('actual status/output/canaries',status,rc))
  return {'frame_hex':frame.hex(),'frame_sha256':H(frame),'actual_status':status,'actual_full_output_hex':out.hex(),'actual_full_output_sha256':H(out),'actual_result_hex':out[:len(expect)].hex(),'actual_input_unchanged':True,'actual_workspace_unchanged':True,'actual_outer_guards_unchanged':True,'actual_output_suffix_unchanged':True,'native_image_before_after_exact':True,'mapping_permissions_before_after':[before,after],'output_cap':cap,'workspace_bytes':workspace}
 try:
  for r in data['actual_rows']:
   frame=bytes.fromhex(r['source_frame_hex']);expected=bytes.fromhex(r['expected_output_hex'])
   need(H(frame)==r['source_frame_sha256'] and H(frame[96:])==r['native_residual_actual_output_sha256'],'new test projection bound to original actual residual output digest')
   need(H(expected)==r['expected_output_sha256'],'independent original expected target order')
   rec=call(frame,64,expected,81,32);rec.update({'row':r['row'],'function':r['function'],'original_visit':r['original_visit'],'original_branch_pair':r['original_branch_pair'],'operator':r['operator'],'tail_index':r['tail_index'],'original_residual_output_sha256':r['native_residual_actual_output_sha256'],'original_projection_only':True});rows.append(rec);counts[r['operator']]+=1
  need(counts=={'And':47,'Or':64},'complete observed polarity pairs')
  for i,r in enumerate(data['synthetic_positive']):
   cap=64 if i%2==0 else 256;ws=0 if i%2==0 else 256
   rec=call(bytes.fromhex(r['frame_hex']),64,bytes.fromhex(r['expected_output_hex']),cap,ws);rec.update({'name':r['name'],'kind':'new_synthetic_positive'});controls.append(rec)
  for r in data['synthetic_refusal']:
   frame=bytes.fromhex(r['frame_hex']);need(H(frame)==r['frame_sha256'],'exact synthetic refusal source')
   rec=call(frame,r['expected_status'],b'',r['output_cap'],r['workspace_bytes']);rec.update({'name':r['name'],'kind':'new_synthetic_refusal','actual_no_write':True});controls.append(rec)
 finally:native._mapping.close()
 need(current_sources()==admitted,'historical original full source pin recheck unchanged')
 need(all(H(f.read_bytes())==pin for f,pin in ((a.compiler,B3),(a.cold,COLD),(a.observer,OBS),(a.source,SRC),(a.corpus,CORPUS))),'frozen inputs unchanged')
 body=json.dumps({'rows':rows,'controls':controls},sort_keys=True,separators=(',',':')).encode();(D/'ACTUAL-ROWS.json.gz').write_bytes(gzip.compress(body,mtime=0))
 report={'status':'PASS_BOUNDED_ACTUAL_NATIVE_STATIC_SHORT_CIRCUIT_POLARITY_LEAF','compiler_sha256':B3,'historical_cold_sha256':COLD,'observer_sha256':OBS,'source_sha256':SRC,'corpus_sha256':CORPUS,'image_sha256':H(image),'image_bytes':len(image),'original_verifier_core_sha256':checked.sha256,'historical_admitted_sources':len(admitted),'historical_source_rechecked_exact':True,'two_actual_native_builds_exact':True,'actual_case_count':len(rows),'actual_case_operator_counts':dict(counts),'actual_distinct_original_visits':82,'excluded_preexisting_fixed_statement_pairs':569,'synthetic_positive':4,'synthetic_refusal':31,'all_guards_and_no_write_exact':True,'actual_rows_raw_sha256':H(body),'actual_rows_gzip_sha256':H((D/'ACTUAL-ROWS.json.gz').read_bytes()),'prior_observed_result_projection_not_recovered_original_receipt':True,'native_static_polarity_selected':True,'runtime_condition_evaluated':False,'live_selected_author_integration_tested':False,'generated_program_execution':False,'default_changed':False,'matching_current_cold':False,'whole_native_delivery':False}
 (D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True),flush=True)
if __name__=='__main__':main()
