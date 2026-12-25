"""Compare new actual source + installed common receipts against original W53."""
import pathlib,hashlib,json,gzip,sys
base=pathlib.Path(sys.argv[1]);old=pathlib.Path(sys.argv[2]);R=pathlib.Path(sys.argv[3]).resolve();P=pathlib.Path(sys.argv[4]).resolve()
H=lambda b:hashlib.sha256(b).hexdigest()
def read(p):
 b=p.read_bytes();return json.loads(gzip.decompress(b)),{'bytes':len(b),'sha256':H(b),'raw_sha256':H(gzip.decompress(b))}
out={}
for mode in ('source','installed'):
 d=base/f'actual-{mode}-first';prior=old/f'actual-{mode}-first'
 a,af=read(d/'REPORT.json.gz');b,bf=read(prior/'REPORT.json.gz')
 changes=[k for k in a if a[k]!=b.get(k)]
 assert a.keys()==b.keys() and changes==['actual_source_support_sha256'],changes
 assert a['actual_source_support_sha256']=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380'
 assert b['actual_source_support_sha256']=='bf453133a681b258c193c254f5c8786fe288c4ca1cf5e591866000dea9bcd120'
 runtime=json.loads((d/'runtime.json').read_bytes());assert runtime['actual_package_origin']==str((R if mode=='source' else P)/'hepta/hia_original_author_source_envelope_native.py') and runtime['actual_generator_origin']==str(R/'tools/generate_hia_selfhost.py')
 assert runtime['raw_sha256']==af['raw_sha256'] and runtime['compressed_sha256']==af['sha256']
 equal={}
 for f in sorted(d.iterdir()):
  if f.name in ('REPORT.json.gz','runtime.json'):continue
  x=f.read_bytes();assert x==(prior/f.name).read_bytes();equal[f.name]={'bytes':len(x),'sha256':H(x)}
 assert len(equal)==7
 out[mode]={'report':af,'prior_W53_report':bf,'report_changes':changes,'actual_runtime_origin':runtime,'all_seven_auxiliary_gzip_exact_prior_W53':equal}
s,_=read(base/'actual-source-first/REPORT.json.gz');i,_=read(base/'actual-installed-first/REPORT.json.gz')
assert s.keys()==i.keys() and [k for k in s if s[k]!=i[k]]==['actual_package_scope']
assert out['source']['all_seven_auxiliary_gzip_exact_prior_W53']==out['installed']['all_seven_auxiliary_gzip_exact_prior_W53']
print(json.dumps({'status':'PASS_INDEPENDENT_W57_COMMON_BOTH_FIRST_READBACK','actual_source_tree':'511a9a6e1fc26e0a23c61d0cf33aa909ff93aec3','actual_current_support_sha256':'81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380','report_changes_W53_support_only':True,'report_changes_W57_scope_only':True,'modes':out,'no_current_cold_default_or_runtime_claim':True},sort_keys=True,indent=2))
