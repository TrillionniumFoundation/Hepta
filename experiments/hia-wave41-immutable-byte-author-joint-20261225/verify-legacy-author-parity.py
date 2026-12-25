"""Preserve exact original legacy selected18/19 source and same-wheel results."""
from pathlib import Path
import gzip,hashlib,json,shutil
W=Path(__file__).resolve().parent;T=Path('/tmp/hia-wave41-immutable-byte-author-joint');old=W.parent/'hia-wave33-operation-envelope-joint/developer-routes/source'
h=lambda b:hashlib.sha256(b).hexdigest()
pins={'18':('88343ad6e384fa50ca6b3880141df01b82a54252ee36271c0635418f2f58f01f','0c42646d4e144b743c73f885912dba4e11eee56932e295de47b6c45106377457'),'19':('e6f466f739f444ba1eb1c430b6d9ecb5898448a38cd89087b12750795b501786','862c65994592a86777ef2fdca9813eff769b90185fef284c2af6b7f2dc359b70')}
rows={};raw=W/'legacy-exact-raw';raw.mkdir(exist_ok=False)
for version,(z,rd) in pins.items():
 oldreport=(old/('envelope'+version)/'REPORT.json.gz').read_bytes();assert h(oldreport)==z
 for mode in ('source','installed'):
  label='legacy-selected'+version+'-'+mode;d=T/label;o=d/'output';b=(o/'REPORT.json.gz').read_bytes();c=(o/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes()
  assert b==oldreport and h(gzip.decompress(b))==rd and h(c)=='ee17477a8c4ce670f207d626cd9be6bd369a55fa0cca7bcb7b9071bb25208349' and h(gzip.decompress(c))=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95'
  rt=json.loads((o/'runtime.json').read_bytes());assert rt['compressed_sha256']==z and rt['raw_sha256']==rd and rt['overlay_only'] is False
  dst=W/label;dst.mkdir(exist_ok=False)
  for n in ('actual.stdout','actual.stderr'):shutil.copyfile(d/n,dst/n)
  shutil.copyfile(o/'runtime.json',dst/'runtime.json')
  rows[label]={'report_gzip_sha256':z,'report_raw_sha256':rd,'selected_raw_core_gzip_sha256':h(c),'selected_raw_core_sha256':h(gzip.decompress(c)),'actual_runtime_metadata':rt,'actual_stdout_sha256':h((d/'actual.stdout').read_bytes()),'actual_stderr_sha256':h((d/'actual.stderr').read_bytes()),'actual_prior_report_exact':True}
  if mode=='source':(raw/('REPORT-'+version+'.json.gz')).write_bytes(b)
  if mode=='source' and version=='18':(raw/'ACTUAL-SELECTED-RAW-CORE.json.gz').write_bytes(c)
report={'status':'ACTUAL_PREVIOUS_SELECTED18_AND_19_SDIST_AND_SAME_WHEEL_ALL4_EXACT_PASS','source_tree':'6e8abc278df6a687f5867f3125dba4bfe66153e5','source_support_sha256':'dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb','sdist_sha256':'a26f7777a4caad293be05bb0eee942b216843a56e8b0b764e3314ac5396e002d','wheel_sha256':'44b04d871aceb8b981d5f82d891cc9a507d526e55a0a268f7187c779fd8a933e','prior_actual_pr':2236,'prior_actual_commit':'4ad664ccafd9e9b9edcaa54fe46bc0d898aa2911','all_prior_report_gzip_and_core_exact':True,'actual_routes':rows,'current_cold_admission':False,'default_changed':False}
(W/'ACTUAL-LEGACY-AUTHOR-PARITY-READBACK.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(h((W/'ACTUAL-LEGACY-AUTHOR-PARITY-READBACK.json').read_bytes()))
