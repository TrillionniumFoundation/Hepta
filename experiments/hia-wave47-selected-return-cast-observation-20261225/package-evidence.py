"""Package small observation evidence; unchanged giant qualifier blobs use exact immutable references."""
from pathlib import Path
import hashlib,json,shutil
W=Path(__file__).resolve().parent;D=W/'actual-observation';P=W/'publication';P.mkdir(exist_ok=False)
H=lambda b:hashlib.sha256(b).hexdigest()
G=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
r=json.loads((D/'REPORT.json').read_bytes());assert r['status']=='ACTUAL_SELECTED_RETURN_CAST_OBSERVATION_EXACT_NO_SEMANTIC_CHANGE'
refs=json.loads((W/'PRIOR-REMOTE-REFERENCES.json').read_bytes());checks=json.loads((W/'PRIOR-REMOTE-CHECKS.json').read_bytes())
actual_by_name={'actual-overlay312/REPORT.json.gz':'REPORT.json.gz','actual-overlay19/ACTUAL-SELECTED-RAW-CORE.json.gz':'ACTUAL-SELECTED-RAW-CORE.json.gz'}
for ref in refs['references']:
    for art in ref['artifacts']:
        name=actual_by_name[art['original_path']];data=(D/'unchanged-qualifier-output'/name).read_bytes();assert len(data)==art['bytes'] and H(data)==art['sha256']
        off=0
        for part in art['parts']:
            value=data[off:off+part['bytes']];assert len(value)==part['bytes'] and H(value)==part['sha256'] and G(value)==part['git_blob_sha1'];off+=part['bytes']
        assert off==len(data) and any(c['commit']==ref['commit'] and c['artifact']==art['original_path'] and c['all_remote_git_oids_and_sizes_exact'] and c['sha']==H(data) for c in checks)
        art['actual_new_observation_output_path']=name;art['actual_new_output_all_bytes_and_part_git_identities_exact']=True
refs['status']='ACTUAL_NEW_OBSERVATION_UNCHANGED_QUALIFIER_BYTES_EXACT_IMMUTABLE_PRIOR_PARTS'
(P/'ACTUAL-UNCHANGED-QUALIFIER-REFERENCES.json').write_text(json.dumps(refs,sort_keys=True,indent=2)+'\n')
(P/'PRIOR-REMOTE-CHECKS.json').write_text(json.dumps(checks,sort_keys=True,indent=2)+'\n')
mapping={'observe.py':W/'observe.py','SOURCE-DESIGN.json':W/'SOURCE-DESIGN.json','package-evidence.py':W/'package-evidence.py','ACTUAL.log':W/'ACTUAL.log','ACTUAL.stderr':W/'ACTUAL.stderr','REPORT.json':D/'REPORT.json','CAPTURE.json.gz':D/'CAPTURE.json.gz','runtime.json':D/'unchanged-qualifier-output/runtime.json'}
evidence=[]
for name,f in mapping.items():
    raw=f.read_bytes();pub=raw
    if name in ('ACTUAL.log','ACTUAL.stderr','runtime.json'):
        pub=raw.replace(str(W.parent).encode(),b'<workspace>').replace(b'/tmp/hia-wave41-extracted',b'<actual-extracted-sdist>').replace(b'/tmp/hia-wave47-cast-home',b'<isolated-home>')
    (P/name).write_bytes(pub);evidence.append({'path':name,'original_bytes':len(raw),'original_sha256':H(raw),'published_bytes':len(pub),'published_sha256':H(pub),'published_git_blob_sha1':G(pub),'prefix_redaction_only':raw!=pub})
manifest={'status':'ACTUAL_SELECTED_ORIGINAL_RETURN_ADAPTATION_OBSERVATION','exact_evidence':evidence,'actual_full_qualifier_report_immutable_reference':'ACTUAL-UNCHANGED-QUALIFIER-REFERENCES.json','immutable_reference_sha256':H((P/'ACTUAL-UNCHANGED-QUALIFIER-REFERENCES.json').read_bytes()),'remote_reference_checks_sha256':H((P/'PRIOR-REMOTE-CHECKS.json').read_bytes()),'actual_full_exact_raw_report_sha256':r['full_original_report_raw_sha256'],'actual_full_exact_raw_report_gzip_sha256':H((D/'unchanged-qualifier-output/REPORT.json.gz').read_bytes()),'actual_full_exact_raw_report_retained_locally':True,'native_return_cast_owner_implemented':False,'current_cold_default_changed':False}
(P/'ARTIFACT-MANIFEST.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
(P/'README.md').write_text('''# Selected original compiler return adaptations: direct observation only\n\nAn unchanged, exact W41 extracted-sdist immutable-byte selected19 qualifier runs with a read-only wrapper of the original Builder.cast method. Only the exact selected ActionBuilder.statements code object and three CALL/cache-address ranges are observed, distinguishing RETURN and the IF_RETURN_SELECT then/else adaptation sites. The original method is invoked once with its original arguments and result. The expression planner direct self.op conversions and ordinary independent reference are not included.\n\nRecords bind native statement/arm coordinate and actual action packet/output SHA, before and after typed slots, target, operation counts, serial, operation delta and identity; independent raw coordinate and native operation JSON receipt joins distinguish the nine residual emitted u64→u32 return casts from 397 native expression-planned conversion requests (392 emitted other cast rows). Full original verifier, native leaf/owner receipts, selected raw Core, folded Core and assembly, all 18 original refusal controls and original fallback sentinels remain exact. Complete actual unchanged qualifier output is retained locally; identical remote full payload part identities are independently verified against immutable #2242/#2236 rather than uploading a duplicate 14 MB.\n\nThis is an actual observation of remaining host-owned return adaptation choices, not a new native adaptation implementation. No source/default/security changes, no general runtime or generated target execution, no new current cold.\n''')
print(json.dumps({'capture_sha256':r['capture_raw_sha256'],'manifest_sha256':H((P/'ARTIFACT-MANIFEST.json').read_bytes()),'files':len(list(P.iterdir()))},sort_keys=True))
