"""Compare both actual package modes to the independently published closed-source direct byte proof."""
from pathlib import Path
import hashlib,json,gzip,shutil
W=Path(__file__).resolve().parents[1];T=Path('/tmp/hia-wave62-native-author-tape-package-union');R=Path('<extracted>/hia_core-0.3.0')
h=lambda b:hashlib.sha256(b).hexdigest()
prior=W.parent/'hia-wave36-direct-native-core-verification-prep/actual-overlay312'
priorzip=(prior/'REPORT.json.gz').read_bytes();priorcore=(prior/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes()
assert h(priorzip)=='cb8ef90b60b34b80b33b6fb7d8bf9d8a2480a66c6c58eea075e1bd3b77d54a86' and h(gzip.decompress(priorzip))=='58acc11109d214b82ab4565898cd206d1a2c891dd7666e01bcbcd1a1edd961f3'
assert h(gzip.decompress(priorcore))=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95'
prior57=W.parent/'hia-wave57-residual-plan-compatibility-joint/selected19-verify-bytes-exact-raw'
assert priorzip==(prior57/'REPORT.json.gz').read_bytes() and priorcore==(prior57/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes()
rows={}
for mode in ('source','installed'):
 d=T/('selected19-verify-bytes-'+mode);o=d/'output';b=(o/'REPORT.json.gz').read_bytes();c=(o/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes();assert b==priorzip and c==priorcore
 rt=json.loads((o/'runtime.json').read_bytes());assert rt['raw_sha256']==h(gzip.decompress(b)) and rt['compressed_sha256']==h(b) and rt['overlay_only'] is False
 assert Path(rt['actual_generator_origin'])==R/'tools/generate_hia_selfhost.py'
 assert Path(rt['actual_package_origin'])==(R if mode=='source' else W/'sdist-wheel/installed')/'hepta/hia_original_author_source_envelope_native.py'
 doc=json.loads(gzip.decompress(b));obs=doc['selected_immutable_byte_verifier'];assert obs['original_calls']=={'_bounded_detached_snapshot':0,'_primitive_structure':1,'_structure':1,'_verify_function':126}
 print(mode,obs,flush=True)
 dst=W/('selected19-verify-bytes-'+mode);dst.mkdir(exist_ok=False)
 for name in ('actual.stdout','actual.stderr'):shutil.copyfile(d/name,dst/name)
 shutil.copyfile(o/'runtime.json',dst/'runtime.json')
 rows[mode]={'actual_raw_sha256':h(gzip.decompress(b)),'actual_gzip_sha256':h(b),'actual_selected_core_gzip_sha256':h(c),'actual_selected_core_raw_sha256':h(gzip.decompress(c)),'actual_runtime_metadata':rt,'actual_stdout_sha256':h((d/'actual.stdout').read_bytes()),'actual_stderr_sha256':h((d/'actual.stderr').read_bytes()),'actual_selected_immutable_byte_verifier':obs,'actual_prior_report_and_core_exact':True}
# retain one exact content copy for the two actual physical modes, and both original process/runtime receipts.
raw=W/'selected19-verify-bytes-exact-raw';raw.mkdir(exist_ok=False);(raw/'REPORT.json.gz').write_bytes(b);(raw/'ACTUAL-SELECTED-RAW-CORE.json.gz').write_bytes(c)
report={'status':'ACTUAL_EXTRACTED_SDIST_AND_SAME_INSTALLED_WHEEL_SELECTED19_DIRECT_IMMUTABLE_BYTES_PASS','source_tree':'c714fa07a60b70635bb0bc85c89248d2e9fc7193','source_support_sha256':'18de382b0be8a83cf41228b91f41576b79530c3ab758bba1395ab64ed1b17660','sdist_sha256':'b3e54d237b4c9fd4cc5b83af9216661b2e2c6d18cc294c7ec37cc7341f3f7406','wheel_sha256':'70590d5629bf154ce1b37b24d7ba761f8be36c290ab46aee1dab6c98def12678','prior_actual_pr':2242,'prior_package_scope_pr':2248,'prior_W57_package_scope_pr':2283,'prior_W57_actual_raw_both_exact':True,'separate_actual_groups':2,'prior_actual_commit':'365d15f8fed2262035ea9765b70818423a823b19','both_actual_modes_prior_exact':True,'actual_routes':rows,'default_changed':False,'whole_native_delivery':False,'current_cold_admission':False}
(W/'ACTUAL-DIRECT-BYTES-READBACK.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(h((W/'ACTUAL-DIRECT-BYTES-READBACK.json').read_bytes()))
