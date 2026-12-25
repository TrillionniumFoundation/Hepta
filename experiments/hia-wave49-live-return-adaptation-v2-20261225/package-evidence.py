"""Exact live v2 full report, overlay and original/raw refusal custody."""
from pathlib import Path
import gzip,hashlib,json,zipfile,shutil
W=Path(__file__).resolve().parent;D=W/'actual-live';P=W/'publication';P.mkdir(exist_ok=False)
H=lambda b:hashlib.sha256(b).hexdigest()
G=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
proc=json.loads((D/'PROCESS.json').read_bytes());assert proc['exit']==0
report_gz=(D/'output/REPORT.json.gz').read_bytes();raw_report=gzip.decompress(report_gz);report=json.loads(raw_report)
assert report['status']=='PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_19_VERIFY_BYTES_RETURN_V2' and report['actual_return_v2_readback']['complete_prior_report_projection_byte_exact'] is True
assert str(W.parent).encode() not in raw_report and b'/tmp/' not in raw_report
def split(name,b):
    parts=[]
    for i,s in enumerate(range(0,len(b),450000)):
        x=b[s:s+450000];f=P/f'{name}.part{i:03d}';f.write_bytes(x);parts.append({'path':f.name,'bytes':len(x),'sha256':H(x),'git_blob_sha1':G(x)})
    assert b==b''.join((P/x['path']).read_bytes() for x in parts)
    return {'bytes':len(b),'sha256':H(b),'parts':parts}
def item(z,n,data):
    info=zipfile.ZipInfo(n,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,data,compresslevel=9)
source=['prepare-delta.py','prepare-qualifier.py','qualify-live-v2.py','run-live-v2.py','static-readback.py','package-evidence.py','DELTA-PINS.json','SOURCE-STATIC-READBACK.json','FIRST-REFUSAL-CORRECTION.json']
for n in source:shutil.copyfile(W/n,P/n)
delta=json.loads((W/'DELTA-PINS.json').read_bytes())
sourcezip=W/'SOURCE-OVERLAY.zip'
with zipfile.ZipFile(sourcezip,'x') as z:
    for row in delta['overlay_rows']:
        b=(W/'overlay'/row['path']).read_bytes();assert H(b)==row['overlay_sha256'];item(z,'overlay/'+row['path'],b)
    for n in ('selection/manifest.json','selection/native-author-expression-plan-return-v2.image.bin'):
        item(z,n,(W/n).read_bytes())
with zipfile.ZipFile(sourcezip) as z:
    assert z.testzip() is None and len(z.namelist())==8
    for row in delta['overlay_rows']:assert H(z.read('overlay/'+row['path']))==row['overlay_sha256']
files=sorted([p.relative_to(W).as_posix() for p in D.rglob('*') if p.is_file() and p.name!='REPORT.json.gz']+[p.relative_to(W).as_posix() for p in (W/'initial-refused-live').rglob('*') if p.is_file()])
rows=[];rawzip=W/'EXACT-RAW.zip';publiczip=W/'PUBLIC-RAW.zip'
with zipfile.ZipFile(rawzip,'x') as orig,zipfile.ZipFile(publiczip,'x') as pub:
    for n in files:
        raw=(W/n).read_bytes();b=raw
        if Path(n).suffix in ('.json','.stderr','.stdout'):
            b=raw.replace(str(W.parent).encode(),b'<workspace>').replace(b'/tmp/hia-wave41-extracted',b'<actual-extracted-sdist>').replace(b'/tmp/hia-wave49-live-return-home-corrected1',b'<isolated-home>')
        item(orig,n,raw);item(pub,n,b)
        rows.append({'path':n,'original_bytes':len(raw),'original_sha256':H(raw),'published_bytes':len(b),'published_sha256':H(b),'prefix_redaction_only':raw!=b})
for path,var in [(rawzip,'original'),(publiczip,'published')]:
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and z.namelist()==files
        for row in rows:
            b=z.read(row['path']);assert (len(b),H(b))==(row[var+'_bytes'],row[var+'_sha256'])
manifest={'status':'ACTUAL_LIVE_SELECTED19_EXISTING_EXPRESSION_OWNER_RETURN_V2','source_overlay':split(sourcezip.name,sourcezip.read_bytes()),'source_overlay_files':delta['overlay_rows'],'full_actual_report':{**split('REPORT.json.gz',report_gz),'raw_sha256':H(raw_report),'raw_bytes':len(raw_report),'path_redaction':False},'original_exact_other_raw_archive':{'bytes':rawzip.stat().st_size,'sha256':H(rawzip.read_bytes())},'published_other_raw_archive':split(publiczip.name,publiczip.read_bytes()),'members':rows,'exact_source_scripts':[{ 'path':n,'sha256':H((P/n).read_bytes()),'bytes':(P/n).stat().st_size,'git_blob_sha1':G((P/n).read_bytes())} for n in source],'first_refusal_retained':True,'private_path_prefix_replacements_only':True,'actual_prior_v2_leaf_pr':2270,'actual_prior_return_observation_pr':2263,'new_owner_count':0,'production_source_integration_performed':False,'default_changed':False}
(P/'ARTIFACT-MANIFEST.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
(P/'README.md').write_text('''# Explicit live selected19 typed expression owner v2 return adaptation\n\nThis source-only overlay is based on the exact W41 extracted sdist and #2270 native HIARET02 image. It adds a separate opt-in author route, reusing the existing expression owner with a fixed v2 manifest and the original native expression traversal/canonical serializer, native statement action, memo/operation materialization, raw envelope/operation byte producers and unchanged public verifier. No additional semantic owner. Original public wrappers remain AST-exact; the old return path remains the default of the optional statement callback. No production integration.\n\nActual selected new route prohibits hosted Builder.cast. All 4,068 live prior 392-byte expression packets and receipts match original native plans and the actual #2270 standalone v2 byte receipts. All 412 live fresh return packets/receipts match #2270 and all original #2263 typed pre/post/action/operation deltas, including 403 identity relays and 9 wrap-cast requests actually materialized by the original native op/memo route. Exact original immutable byte verifier (126 functions), all original refusal and fallback controls, raw/final Core/assembly, native byte envelope and operation receipts unchanged. Complete old report projection comparison is byte-exact with only explicit new status/return proof and truthful v2 expression image/source/core/manifest/schema/status metadata changed. The actual full new report is supplied, not relabelled prior bytes.\n\nFirst attempt refused before any native mapping because the isolated changed statement helper expected a sibling .hepta at its overlay path. Exact unchanged W41 action source mirror correction only; all original five source delta pins and qualifier unchanged. First refusal and corrected raw proof preserved.\n\nReconstruct source overlay, full actual report gzip and other raw evidence archive from ordered manifest parts; verify exact checksums and all original/published member digests. Original local raw artifacts retained. Only path prefix redaction in auxiliary logs. No runtime execution, new current cold qualification, semantic verifier bypass, additional owner, or default/production change.\n''')
print(json.dumps({'report_sha256':H(raw_report),'report_gzip_sha256':H(report_gz),'report_parts':len(manifest['full_actual_report']['parts']),'archive_sha256':manifest['published_other_raw_archive']['sha256'],'files':len(list(P.iterdir()))},sort_keys=True))
