from pathlib import Path
import ast,difflib,hashlib,json,textwrap
base=Path('/home/hia-a280-release-custody-failure-b1359-v1')
old=(base/'workflow.yml').read_bytes()
new=Path('/home/hia-root-continuation-b1359-v2/release-custody-current-profile.yml').read_bytes()
assert len(old)==9491 and len(new)==10554
assert hashlib.sha256(new).hexdigest()=='bd579fd060f743e329277d5b7d4001ae52b3ad21787bc5388d5e51fc214f2fe1'
s=new.decode()
for dep in ['tools/capture_hia_front_word_c2_source_manifest.py','tools/hia_front_word_c2_profile.py','tools/hia_front_inline_c2_profile.py','tests/test_hia_front_word_c2_source_capture.py','tests/hia_front_word_c2_retained_scope.py']:
 line="      - '"+dep+"'\n";assert s.count(line)==2;s=s.replace(line,'')
line='            tests.test_hia_front_word_c2_source_capture \\\n'
assert s.count(line)==1;s=s.replace(line,'')
a="      HIA_SOURCE_AUTHORITY_PROFILE: 'inline-read-guarded-word-c2-1910'"
b="      HIA_SOURCE_AUTHORITY_PROFILE: 'common-1898'"
assert s.count(a)==1;s=s.replace(a,b)
addition='''          from tools.capture_hia_front_word_c2_source_manifest import (
              PROFILE as CURRENT_AUTHORITY_PROFILE,
              selected_authority_paths as selected_current_authority_paths)
'''
assert s.count(addition)==1;s=s.replace(addition,'')
addition='''          if authority_profile == CURRENT_AUTHORITY_PROFILE:
              authority_paths = selected_current_authority_paths(authority_raw, authority_profile)
              assert source_domain(contract) == 'native' and set(sources) == set(authority_paths)
          elif authority_profile == 'retained-1881':
'''
original="          if authority_profile == 'retained-1881':\n"
assert s.count(addition)==1;s=s.replace(addition,original)
assert s.encode()==old
a=new.decode().index("          python -B - <<'PY'\n")+len("          python -B - <<'PY'\n")
b=new.decode().index("\n          PY",a)
embedded=textwrap.dedent(new.decode()[a:b]);ast.parse(embedded)
deps=json.loads((base/'REVIEW-DEPENDENCIES.json').read_bytes())
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
report={
 'schema':'hepta.release-custody-1910-independent-source-review.v1',
 'reviewer':'maintenance_economics','source_head':'a2801356f4bf1c05caeee0ef88179992b725cd8f',
 'old_workflow':pin(old),'new_workflow':pin(new),
 'whole_inverse_equal':True,'embedded_python_parses':True,
 'dependency_complete_source_pins':{p:pin(v.encode()) for p,v in deps.items()},
 'findings':[],
 'conclusion':'No blocking source finding in the exact one-file profile wiring change.',
 'verified_scope':[
  'The new explicit PROFILE string matches the existing combined capture selector.',
  'The existing selector requires canonical exact 1910 paths, complete inverse to fixed 1907 and fixed 1898 authority, and original common selector validation.',
  'current_sources returns the full contract source map plus the contract file itself; the new workflow compares its complete key set to the admitted authority.',
  'The old retained-1881 and common-1898 branches remain byte-identical after removing the added current branch.',
  'The original capture implementation and CAPTURE_PIN remain unchanged.',
  'All staging, full source digest, Git identity, complete materialized-source and terminal unchanged assertions remain byte-identical.',
  'Original 15-minute job budget and cold qualification false declarations remain unchanged.',
  'The only other edits add the existing current capture controls and their five existing dependency paths to both triggers.'
 ],
 'limits':{'product_execution':False,'native_execution':False,'controls_rerun':False,'actual_custody_gate_pass_claimed':False,'cold_qualification':False},
 'original_failure':{'run':47430076326,'job':145380719676,'full_job_log_git_blob':'0e882d01035d5613674b1227baf18849471d7382','failure':'original complete source path authority differs','preserved':True}
}
(base/'INDEPENDENT-REVIEW.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
(base/'INDEPENDENT-SOURCE.patch').write_text(''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),fromfile='a/workflow.yml',tofile='b/workflow.yml')))
print(json.dumps({'report':str(base/'INDEPENDENT-REVIEW.json'),'pin':pin((base/'INDEPENDENT-REVIEW.json').read_bytes()),'whole_inverse_equal':True}))
