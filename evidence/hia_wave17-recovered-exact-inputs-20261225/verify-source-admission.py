"""Independent exact recovered historical-input and current-source readback.
No original missing phase raw artifacts are reconstructed, and no release is activated.
"""
import hashlib,json,pathlib,subprocess,sys
from argparse import ArgumentParser
p=ArgumentParser();p.add_argument('--current',type=pathlib.Path,required=True);p.add_argument('--historical',type=pathlib.Path,required=True);p.add_argument('--cold',type=pathlib.Path,required=True);p.add_argument('--compiler',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
cold=json.load(a.cold.open());assert sha(a.cold)=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
assert sha(a.compiler)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
assert cold['status']=='COLD_SELFHOST_REPLAY_PASS' and cold['returncode']==0 and all(cold['checks'].values())
assert len(cold['source_manifest'])==5418 and all(sha(a.historical/k)==v for k,v in cold['source_manifest'].items())
support=a.current/'docs/HIA_SELFHOST_CORE_SUPPORT.json';assert sha(support)=='abfe86567f53e36e5d272146bd4f09cf0024654b4d845ee5e9c2e5cfe2e3ef8a'
mp=json.load(support.open())['source_identity']['files'];assert len(mp)==5441 and all(sha(a.current/k)==v for k,v in mp.items())
head,tree=subprocess.check_output(['git','-C',str(a.current),'rev-parse','HEAD','HEAD^{tree}'],text=True).splitlines()
assert head=='efc1b3748dae1f199dae75bde4f9e75aa12de377' and tree=='735f113561967e118d7a9e8814a820f70c38bee0'
assert subprocess.check_output(['git','-C',str(a.current),'status','--short','--untracked-files=no'])==b''
wrapper="""import json,sys,pathlib
from tools.build_hia_json_preflight import admit_cold_build
b=pathlib.Path(sys.argv[1]).read_bytes();c=pathlib.Path(sys.argv[2]).read_bytes()
try:
 s=admit_cold_build(b,c)
 print(json.dumps({'status':'admit','source_members':len(s)},sort_keys=True))
except ValueError as e:
 print(json.dumps({'status':'refused','reason':str(e)},sort_keys=True))
"""
def run(root):
 q=subprocess.run([sys.executable,'-B','-c',wrapper,str(a.compiler.resolve()),str(a.cold.resolve())],cwd=root,check=True,capture_output=True)
 return json.loads(q.stdout)
old=run(a.historical);new=run(a.current)
assert old=={'status':'admit','source_members':5418}
assert new=={'status':'refused','reason':'cold qualification source identity does not match current source'}
j={'status':'EXACT_HISTORICAL_INPUTS_RECOVERED_CURRENT_ADMISSION_REFUSED','current_head':head,'current_tree':tree,'current_clean_tracked_checkout':True,'current_exact_source_support_paths':len(mp),'historical_exact_source_manifest_paths':len(cold['source_manifest']),'original_published_cold_report_sha256':sha(a.cold),'matching_retained_compiler_sha256':sha(a.compiler),'unmodified_historical_admission':old,'unmodified_current_admission':new,'whole_original_raw_archive_recovered':False,'unpublished_interrupted_timing_recovered':False,'whole_native_delivery_qualified':False}
a.output.write_text(json.dumps(j,indent=2,sort_keys=True)+'\n')
print(json.dumps(j,sort_keys=True))
