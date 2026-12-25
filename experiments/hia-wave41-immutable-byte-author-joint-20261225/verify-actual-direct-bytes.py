"""Compare both actual package modes to the independently published closed-source direct byte proof."""
from pathlib import Path
import hashlib,json,gzip,shutil
W=Path(__file__).resolve().parent;T=Path('/tmp/hia-wave41-immutable-byte-author-joint')
h=lambda b:hashlib.sha256(b).hexdigest()
prior=W.parent/'hia-wave36-direct-native-core-verification-prep/actual-overlay312'
priorzip=(prior/'REPORT.json.gz').read_bytes();priorcore=(prior/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes()
assert h(priorzip)=='cb8ef90b60b34b80b33b6fb7d8bf9d8a2480a66c6c58eea075e1bd3b77d54a86' and h(gzip.decompress(priorzip))=='58acc11109d214b82ab4565898cd206d1a2c891dd7666e01bcbcd1a1edd961f3'
assert h(gzip.decompress(priorcore))=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95'
rows={}
for mode in ('source','installed'):
 d=T/('selected19-verify-bytes-'+mode);o=d/'output';b=(o/'REPORT.json.gz').read_bytes();c=(o/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes();assert b==priorzip and c==priorcore
 rt=json.loads((o/'runtime.json').read_bytes());assert rt['raw_sha256']==h(gzip.decompress(b)) and rt['compressed_sha256']==h(b) and rt['overlay_only'] is False
 doc=json.loads(gzip.decompress(b));obs=doc['selected_immutable_byte_verifier'];print(mode,obs,flush=True)
 dst=W/('selected19-verify-bytes-'+mode);dst.mkdir(exist_ok=False)
 for name in ('actual.stdout','actual.stderr'):shutil.copyfile(d/name,dst/name)
 shutil.copyfile(o/'runtime.json',dst/'runtime.json')
 rows[mode]={'actual_raw_sha256':h(gzip.decompress(b)),'actual_gzip_sha256':h(b),'actual_selected_core_gzip_sha256':h(c),'actual_selected_core_raw_sha256':h(gzip.decompress(c)),'actual_runtime_metadata':rt,'actual_stdout_sha256':h((d/'actual.stdout').read_bytes()),'actual_stderr_sha256':h((d/'actual.stderr').read_bytes()),'actual_selected_immutable_byte_verifier':obs,'actual_prior_report_and_core_exact':True}
# retain one exact content copy for the two actual physical modes, and both original process/runtime receipts.
raw=W/'selected19-verify-bytes-exact-raw';raw.mkdir(exist_ok=False);(raw/'REPORT.json.gz').write_bytes(b);(raw/'ACTUAL-SELECTED-RAW-CORE.json.gz').write_bytes(c)
report={'status':'ACTUAL_EXTRACTED_SDIST_AND_SAME_INSTALLED_WHEEL_SELECTED19_DIRECT_IMMUTABLE_BYTES_PASS','source_tree':'6e8abc278df6a687f5867f3125dba4bfe66153e5','source_support_sha256':'dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb','sdist_sha256':'a26f7777a4caad293be05bb0eee942b216843a56e8b0b764e3314ac5396e002d','wheel_sha256':'44b04d871aceb8b981d5f82d891cc9a507d526e55a0a268f7187c779fd8a933e','prior_actual_pr':2242,'prior_actual_commit':'365d15f8fed2262035ea9765b70818423a823b19','both_actual_modes_prior_exact':True,'actual_routes':rows,'default_changed':False,'whole_native_delivery':False,'current_cold_admission':False}
(W/'ACTUAL-DIRECT-BYTES-READBACK.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(h((W/'ACTUAL-DIRECT-BYTES-READBACK.json').read_bytes()))
