import gzip,hashlib,json
from pathlib import Path
d=Path(__file__).parent;w=d.parent;sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
p=d/'actual-overlay312/REPORT.json.gz';b=gzip.decompress(p.read_bytes());meta=json.loads((d/'actual-overlay312/runtime.json').read_bytes());assert meta['raw_sha256']==sha(b) and meta['compressed_sha256']==sha(p.read_bytes())
r=json.loads(b);a=read(w/'hia-author-layout-planner-prep/live-overlay-proof/eight.json.gz');s=read(w/'hia-wave24-original-author-package-prep/wave21-extracted-source-312/REPORT.json.gz')
assert r['actual_layout_receipt']==a['layout_receipt'] and all(v==a[k] for k,v in r['actual_legacy_seven'].items())
n=r['actual_parser_canonical_receipt'];assert {k:v for k,v in n.items() if k!='schema'}=={k:v for k,v in s['actual_receipt'].items() if k!='schema'}
assert len(r['negative_pins'])==13 and r['hosted_fallback_sentinel_calls']==[] and r['original_raw_core_sha256']==a['actual_raw_core_sha256'] and r['original_final_core_sha256']==a['actual_final_core_sha256'] and r['original_final_author_sha256']==a['actual_final_assembly_sha256']
l=r['actual_layout_receipt'];assert sum(l['counts'].values())==l['native_calls']==19924 and l['actual_functions']==126
report={'status':'PASS_INDEPENDENT_ACTUAL_13_OWNER_SOURCE_OVERLAY_READBACK','raw_sha256':sha(b),'gzip_sha256':sha(p.read_bytes()),'raw_bytes':len(b),'actual_layout_receipt_sha256':sha(pack(l)),'exact_legacy_seven_sha256':sha(pack(r['actual_legacy_seven'])),'prior_parser_canonical_operational_bytes_exact':True,'actual_13_pin_refusals':13,'actual_layout_calls':l['counts'],'actual_parser_native_calls':n['native_images'],'qualifier_sha256':sha((d/'delta/tools/qualify_hia_original_author_source_layout_native.py').read_bytes()),'overlay_generator_sha256':sha((d/'overlay/tools/generate_hia_selfhost.py').read_bytes()),'source_tree':'bd681547c4ae5c22ce911c5cc77cce1fdb72931d','support_sha256':'bea82e6831c3848170f0a03f6bb34b15e68e938859b5b05d16fb7f6edd2c2ddd','source_overlay_only':True,'current_cold_admission':False}
print(json.dumps(report,sort_keys=True,indent=2))
