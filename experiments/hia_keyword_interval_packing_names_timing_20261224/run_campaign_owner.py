import pathlib,sys,json,math,shutil
p=pathlib.Path(__file__).resolve().parent;root=pathlib.Path('/tmp/hia24d-current/2017-cold.cold/source');sys.path.insert(0,str(root))
from tools.hia_selfhost_process_owner import run_owned
setup=p/'campaign-inputs-corrected';sr=json.loads((setup/'setup.json').read_bytes());assert sr['status']=='SCOPED_EXACT_NAMES_INPUT_SETUP_PASS';so=json.loads((p/'setup-owner-corrected/owner.json').read_bytes());assert so['status']=='OWNED_PROCESS_COMPLETED' and so['returncode']==0 and so['cleanup']['observed_echild']
rows=[]
for label in ('ABBA','BAAB'):
 d=p/('campaign-owner-'+label);d.mkdir();tmp=d/'tmp';tmp.mkdir();o=p/('names-campaign-'+label);print(json.dumps({'scope':label,'available_tmp_bytes_before':shutil.disk_usage('/tmp').free,'qualification_seconds':180,'cleanup_seconds':3},sort_keys=True),flush=True)
 cmd=[sys.executable,'-I','-S','-B',str(p/'names_campaign.py'),'--setup',str(setup),'--campaign',label,'--output',str(o)]
 r=run_owned(cmd,cwd=d,env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=d/'stdout.log',stderr_path=d/'stderr.log',receipt_path=d/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 passed=r['status']=='OWNED_PROCESS_COMPLETED' and r['returncode']==0 and r['cleanup']['complete'] and r['cleanup']['observed_echild'] and (o/'result.json').is_file();print(json.dumps({'side':label,'status':'SCOPED_NAMES_CAMPAIGN_PASS' if passed else 'REFUSED_OR_INCOMPLETE','returncode':r['returncode'],'cleanup':r['cleanup']},sort_keys=True),flush=True)
 if not passed:raise SystemExit(1)
 row=json.loads((o/'result.json').read_bytes());assert row['status']=='SCOPED_NAMES_CAMPAIGN_COMPLETE';rows.append(row)
# Four predeclared pairs only; no pooling with setup/other proposals. Same ordinary receipts all 8 arms, per-profile exact full native receipt hashes across both campaigns.
all_arms=[x for r in rows for x in r['rows']];pairs=[{'campaign':r['order'],**x} for r in rows for x in r['pairs']];assert len(pairs)==4 and len({x['ordinary_semantic_sha256'] for x in all_arms})==1
for profile in ('old','new'):assert len({x['profile_full_native_semantic_sha256'] for x in all_arms if x['profile']==profile})==1
geo=lambda k:math.exp(sum(math.log(x[k]) for x in pairs)/4);wc,cc=geo('wall_ratio'),geo('cpu_ratio');passed=all(x['saved_wall_ns']>=1_000_000_000 for x in pairs) and wc<=.95 and cc<=.95
report={'status':'SCOPED_EXACT_NAMES_TWO_CAMPAIGN_COMPLETE','predeclared':'all four paired family wall saves >=1s and geometric CPU and wall ratios <=.95','scoped_robust_positive':passed,'geometric_wall_ratio':wc,'geometric_cpu_ratio':cc,'pairs':pairs,'campaigns':rows,'all_eight_arms_same_ordinary_receipt_semantics':True,'each_profile_full_native_receipt_semantics_equal_across_campaigns':True,'original_max_two_workers':True,'original_180_plus_3_per_campaign':True,'matching_candidate_cold':False,'whole_keyword_qualified':False,'default_changed':False,'authority':'DENY_ALL'};(p/'timing-result.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='campaigns'},sort_keys=True),flush=True)
