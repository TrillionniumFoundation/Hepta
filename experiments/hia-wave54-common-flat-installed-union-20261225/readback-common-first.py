"""Read only, independent comparison of the two first actual W53 runs."""
import collections, gzip, hashlib, json, pathlib, sys
p=pathlib.Path(sys.argv[1])
sha=lambda x:hashlib.sha256(x).hexdigest()
modes=('source','installed')
base={s:p/f'actual-{s}-first' for s in modes}
files={}; reports={}; runtime={}
for s in modes:
    files[s]={}
    for f in sorted(base[s].iterdir()):
        assert f.is_file()
        b=f.read_bytes()
        row={'bytes':len(b),'sha256':sha(b)}
        if f.suffix=='.gz':
            raw=gzip.decompress(b); row.update(raw_bytes=len(raw),raw_sha256=sha(raw))
        files[s][f.name]=row
    reports[s]=json.load(gzip.open(base[s]/'REPORT.json.gz'))
    runtime[s]=json.loads((base[s]/'runtime.json').read_bytes())
    assert reports[s]['actual_package_scope']==runtime[s]['actual_package_scope']==s
    assert reports[s]['status']=='PASS_ACTUAL_EXPLICIT_COMMON_FLAT_ORIGINAL_AUTHOR_V2_POLARITY_GRAPH_LIVE_FINAL_NATIVE_BYTES'
    assert runtime[s]['compressed_sha256']==files[s]['REPORT.json.gz']['sha256']
    assert runtime[s]['raw_sha256']==files[s]['REPORT.json.gz']['raw_sha256']
    assert runtime[s]['overlay_only'] is False
    assert reports[s]['actual_source_support_sha256']=='bf453133a681b258c193c254f5c8786fe288c4ca1cf5e591866000dea9bcd120'
    assert runtime[s]['runtime'].startswith('3.12.16 ')
    assert runtime[s]['actual_generator_origin']=='<EXTRACTED>/hia_core-0.3.0/tools/generate_hia_selfhost.py'
    expected=('<EXTRACTED>/hia_core-0.3.0' if s=='source' else '<WORKSPACE>/hia-wave53-joint-flat-native-author-package-prep/sdist-wheel/installed')+'/hepta/hia_original_author_source_envelope_native.py'
    assert runtime[s]['actual_package_origin']==expected
r=reports['source']; q=reports['installed']
assert r.keys()==q.keys()
assert [k for k in r if r[k]!=q[k]]==['actual_package_scope']
assert files['source'].keys()==files['installed'].keys()
equal={k:v for k,v in files['source'].items() if files['installed'][k]==v}
assert len(equal)==7 and set(files['source'])-set(equal)=={'REPORT.json.gz','runtime.json'}
controls=collections.Counter(x['kind'] for x in json.load(gzip.open(base['source']/'POSTFOLD-CONTROLS.json.gz')))
assert sum(controls.values())==307 and controls['refusal']==267
counts={k:len(r[k]) for k in ('actual_all_manifest_pin_refusals','actual_all_required_pair_refusals','actual_expression_version_refusals','actual_wrong_closed_graph_refusals','actual_detached_renderer_controls')}
assert list(counts.values())==[26,27,2,1,6]
assert r['selected_immutable_byte_verifier']['original_calls']=={'_bounded_detached_snapshot':0,'_primitive_structure':1,'_structure':1,'_verify_function':126}
assert not any(r[k] for k in ('fixed_link_selected','runtime_execution','default_changed','matching_current_cold','hosted_fallback_sentinel_calls','actual_host_renderer_sentinel_calls'))
out={'status':'PASS_INDEPENDENT_READBACK_BOTH_FIRST_ACTUAL_W53_COMMON_SELECTED_PROOFS','source_tree':'07445d74c6c08fa2f0f4766a092e488be4d767e8','source_support_sha256':r['actual_source_support_sha256'],'sdist_sha256':'66e27bb8987c69b220c8ca48c89247eea9896549993c6aa69de2bf72f86f0a11','wheel_sha256':'e72b2d11ac2008f39c9b4cb78eb19a16b0e59b3e799e1672b999c37427f3cf82','runtime':runtime,'distinct_report_and_origin_files':{s:{k:files[s][k] for k in ('REPORT.json.gz','runtime.json')} for s in modes},'both_actual_byte_identical_files':equal,'report_keys_differ_only':['actual_package_scope'],'controls':dict(counts,postfold=dict(controls)),'selected_immutable_byte_verifier':r['selected_immutable_byte_verifier'],'actual_graph_comparison':r['actual_graph_comparison'],'actual_v2_comparison':r['actual_v2_comparison'],'actual_polarity_native_calls':r['actual_polarity_native_calls'],'actual_distinct_original_short_visits':r['actual_distinct_original_short_visits'],'actual_final_fragment_counts':r['actual_live_postfold_receipt']['actual_native_fragment_counts'],'actual_final_renderer_receipt':r['actual_final_renderer_receipt'],'actual_fixed_joint_comparison':r['actual_fixed_joint_comparison'],'actual_typed_final_comparison':r['actual_typed_final_comparison'],'no_current_cold_default_runtime_or_fixed_link_claim':True,'source_and_installed_local_directories':{s:str(base[s]) for s in modes},'source_and_installed_actual_first_logs':{s:{'bytes':len((p/f'actual-{s}-first.log').read_bytes()),'sha256':sha((p/f'actual-{s}-first.log').read_bytes())} for s in modes}}
print(json.dumps(out,sort_keys=True,indent=2))
