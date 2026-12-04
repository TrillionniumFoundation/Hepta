"""Adapt the already reviewed F24 full-data reader to the exact F25 artifact."""
from pathlib import Path
import ast

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
raw = (WORK / 'f24-root/read_native_authoring.py').read_text()
start = raw.index('EXPECTED={')
end = raw.index('\n\ndef pin', start)
raw = raw[:start] + '''EXPECTED={
 'docs/HIA_SELFHOST_CORE_SUPPORT.json':'d269d277757c62752839e5fbfbfdcb6cb55ea95d',
 'examples/hia_bootstrap/cold_build_plans/00-semantic-roots.hiacases':'d29dc6c62164e2a22aa4296cfc437cdf08cd29f6',
 'tests/test_hia_cold_construction_front.py':'7aebe158ea54b8ccbd271f5eef432f9fd8c2c990',
 'tools/generate_hia_cold_toolchain_build.py':'4a2636650a3ecebb18883bc1e6c5809c762aa77c'}
''' + raw[end:]
changes = [
 ('actual F24 native', 'actual F25 native'),
 ('WORK=HERE.parent', 'WORK=HERE.parents[1]'),
 ("ART=WORK/'nominal-publication-f24-authoring-v1/complete-artifact'", "ART=HERE.parent/'complete-artifact'"),
 ("BASE='9bc700ad066756e89f02071f6796804fd7fb21d9'", "BASE='19770161b2589ff80457482f96f8006b3da81693'"),
 ("TREE='3bec677c931562458f2351f4bb98c9ef02bd0c32'", "TREE='2de877afbc69f2f5dd81028499aec3d63f68014c'"),
 ("AFTER='2de877afbc69f2f5dd81028499aec3d63f68014c'", "AFTER='298381dd3d654ec436f9527eabde6d0d75fcec6b'"),
 ('len(raw)==7327838', 'len(raw)==8532235'),
 ('082d86035f9a058c0a9be37aed30a6b45d54a3b9b4fcf7afa68d53d819dbe21e', '9988af2f8e7f63a670724f2b2bbfe7ae33c4124995c640b904f1764fdafcbcf7'),
 ('range(112)', 'range(131)'),
 ('==263', '==289'),
 ('==45881266', '==47775742'),
 ("index['file_count']==262", "index['file_count']==288"),
 ("WORK/'f23-root/source-after.json'", "WORK/'f24-root/source-after.json'"),
 ('len(before)==8599', 'len(before)==8600'),
 ('==563683947', '==563788399'),
 ('for r in after)==563788399', 'for r in after)==563857282'),
 ("len(packet['changed'])==9", "len(packet['changed'])==4"),
 ("assert path=='tests/test_hia_core_publication_policy.py' and path not in b", "raise AssertionError('F25 must not add a source path')"),
 ("{'head':BASE,'tree':TREE,'status':''}", "{'head':'9bc700ad066756e89f02071f6796804fd7fb21d9','tree':'3bec677c931562458f2351f4bb98c9ef02bd0c32','status':''}"),
 ("'b1136b88d2966884d48cbfb4ff4a121671ba01da'", "'dff464bea3d66955b933e84541322ab252c9d770'"),
 ("'c46f470ea10db60c46d3d5e822ca807d2ba09ab5'", "'e50f98bee655a852f6591d1f6a89dd5ef7c74021'"),
 ("'nominal-source-controls'", "'policy-history-source-controls'"),
 ("b'Ran 13 tests'", "b'Ran 10 tests'"),
 ("files['nominal-source-controls.stderr']", "files['policy-history-source-controls.stderr']"),
 ("assert pin(metadata)['git_blob']=='8ac8cb06da978720e72bab5517159e95f23d7678'", "assert len(metadata)==139986 and pin(metadata)['sha256']=='6b83f6206d4a6acb1fcf59b028ec6f702487fdf3dcdc171cf9a17ac2010adc8d'"),
 ('hia-f24-nominal-publication-a0c846c577cc-v1', 'hia-f25-cold-policy-history-a0c846c577cc-v1'),
 ("'hepta.f24.root-actual-native-authoring-review.v1'", "'hepta.f25.root-actual-native-authoring-review.v1'"),
 ("'all263_complete_members_crc_sha_git_equal'", "'all289_complete_members_crc_sha_git_equal'"),
 ("'all112_version_pinned_read_responses_equal'", "'all131_version_pinned_read_responses_equal'"),
 ("'before_files':8599", "'before_files':8600"),
 ("'before_bytes':563683947,'after_bytes':563788399", "'before_bytes':563788399,'after_bytes':563857282"),
 ("'members':263", "'members':289"),
]
for before, after in changes:
    assert before in raw, before
    raw = raw.replace(before, after)
anchor = " result={'schema':'hepta.f25.root-actual-native-authoring-review.v1'"
assert raw.count(anchor) == 1
extra = ''' # Independently bind the actual four source files to the previously reviewed request.
 request=parse((HERE.parent/'native-authoring-v1/REQUEST.json').read_bytes())
 review=parse((HERE.parent/'native-authoring-v1/root-request-review.json').read_bytes())
 assert request['projected_after_tree_comparison_only']==tree(after)
 assert report['actual_complete_source_tree']==tree(after)
 assert set(b)==set(a) and len(preseed['invocations'])==53
 for row in packet['changed']:
  value=base64.b64decode(row['after_base64'],validate=True)
  assert pin(value)==review['all_four_candidate_paths_full_bytes_bound'][row['path']]
 previous_changes=parse((WORK/'f24-root/changes.json').read_bytes())
 preserved={item['path'] for item in previous_changes if item['path']!='docs/HIA_SELFHOST_CORE_SUPPORT.json'}
 assert len(preserved)==8 and set(report['f24_nominal_source_pins_preserved'])==preserved
 assert request['all_original_root_bytes_and_current_F24_nominal_paths_preserved'] is True
 for path,value in report['f24_nominal_source_pins_preserved'].items():
  assert value==b[path]==a[path] and path not in EXPECTED
 assert report['contract_changed_leaves']==[['source_identity','files','examples/hia_bootstrap/cold_build_plans/00-semantic-roots.hiacases']]
 assert report['original_plan_preserved_until_native_prepare'] is True
 assert len(preseed['historical_bootstrap_inputs'])==len(preseed['initial_roots'])==7
 old_preseed=parse((WORK/'nominal-publication-f24-authoring-v1/complete-artifact/files/preseed/report.json').read_bytes())
 def roots(values):return {v['name']:{k:v[k] for k in ('bytes','sha256')} for v in values}
 assert roots(preseed['historical_bootstrap_inputs'])==roots(old_preseed['historical_bootstrap_inputs'])
 for item in preseed['historical_bootstrap_inputs']+preseed['initial_roots']:
  value=files[relative(item['path'])]
  assert all(pin(value)[k]==item[k] for k in ('bytes','sha256'))
 assert all(row['path'] not in EXPECTED for row in before if row['path'].startswith('.github/workflows/'))
'''
raw = raw.replace(anchor, extra+anchor)
ast.parse(raw)
(HERE/'read_actual.py').write_text(raw)
print('created exact-artifact pure-data reader', len(raw.encode()))
