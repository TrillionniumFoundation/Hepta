from pathlib import Path
import ast,difflib,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parent
def pin(raw):
 return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
fixes=[]
for row in json.loads((ROOT/'original-inputs.json').read_text()):
 path=ROOT/row['path'];raw=path.read_bytes()
 if pin(raw)!= {k:row[k] for k in ('bytes','sha256','git_blob')}:
  assert raw.endswith(b'\n') and pin(raw[:-1])=={k:row[k] for k in ('bytes','sha256','git_blob')}
  fixes.append(dict(path=row['path'],accidental_added_lf=pin(raw),restored=pin(raw[:-1])))
  path.write_bytes(raw[:-1])
 assert pin(path.read_bytes())=={k:row[k] for k in ('bytes','sha256','git_blob')}
(ROOT/'initial-transport-lf-correction.json').write_text(json.dumps(fixes,sort_keys=True,indent=2)+'\n')
spec=importlib.util.spec_from_file_location('original_fixed_groups',ROOT/'before/tools/hia_cold_fixed_write_groups.py')
fixed=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixed)
parent=(ROOT/'before/private-policy-parent.txt').read_text()
current,groups=fixed.guarded_literal_write_groups(parent)
assert hashlib.sha256(current.encode()).hexdigest()=='8c15c7099315806b9faf9b1c04078f5ffe24e9cd68a9f68785b173be56d8956f'
old='''        previous = byte(w, at) | byte(w, at + 1) << 8
        store(w, at, pos + 1 & 255)
        store(w, at + 1, pos + 1 >> 8)'''
new='''        cold_dictionary_word = word_load(w, at)
        previous = cold_dictionary_word & 65535
        word_store(w, at, cold_dictionary_word & 18446744073709486080 | pos + 1)'''
assert current.count(old)==1 and 'cold_dictionary_word' not in current
candidate=current.replace(old,new,1)
before_sha=hashlib.sha256(current.encode()).hexdigest()
after_sha=hashlib.sha256(candidate.encode()).hexdigest()
assert ast.unparse(ast.parse(current))+'\n'==current
assert ast.unparse(ast.parse(candidate))+'\n'==candidate
helper='''

# Private-driver-only relation. This does not change the public codec or
# authorize foreign alias views. The complete original driver admits exactly
# four MiB of exclusive workspace; slot 8191 ends at 3293190, inside that view.
# Each word store writes its upper six bytes back unchanged. The dictionary,
# every clear, the slot selector, positions and all match/encoding checks remain.
WORD_DICTIONARY_PARENT_SHA256 = PARENT_REPR
WORD_DICTIONARY_CURRENT_SHA256 = CURRENT_REPR
_WORD_DICTIONARY_BEFORE = OLD_REPR
_WORD_DICTIONARY_AFTER = NEW_REPR


def guarded_word_dictionary(source):
    if type(source) is not str or sha256(source.encode()).hexdigest() != WORD_DICTIONARY_PARENT_SHA256:
        raise ValueError('complete current private codec policy differs')
    if source.count(_WORD_DICTIONARY_BEFORE) != 1 or 'cold_dictionary_word' in source:
        raise ValueError('private dictionary access preimage differs')
    result = source.replace(_WORD_DICTIONARY_BEFORE, _WORD_DICTIONARY_AFTER, 1)
    if sha256(result.encode()).hexdigest() != WORD_DICTIONARY_CURRENT_SHA256:
        raise ValueError('complete private dictionary successor differs')
    if original_word_dictionary(result) != source:
        raise ValueError('private dictionary complete inverse differs')
    return result


def original_word_dictionary(source):
    if type(source) is not str or sha256(source.encode()).hexdigest() != WORD_DICTIONARY_CURRENT_SHA256:
        raise ValueError('complete private dictionary successor differs')
    if source.count(_WORD_DICTIONARY_AFTER) != 1:
        raise ValueError('private dictionary inverse preimage differs')
    result = source.replace(_WORD_DICTIONARY_AFTER, _WORD_DICTIONARY_BEFORE, 1)
    if sha256(result.encode()).hexdigest() != WORD_DICTIONARY_PARENT_SHA256:
        raise ValueError('complete private dictionary parent differs')
    return result
'''.replace('PARENT_REPR',repr(before_sha)).replace('CURRENT_REPR',repr(after_sha)).replace('OLD_REPR',repr(old)).replace('NEW_REPR',repr(new))
codec=(ROOT/'before/tools/hia_cold_codec_loops.py').read_text()
driver=(ROOT/'before/tools/generate_hia_cold_qualification_driver.py').read_text()
before_call='        text, _groups = guarded_literal_write_groups(text)\n'
after_call=before_call+'        from tools.hia_cold_codec_loops import guarded_word_dictionary\n        text = guarded_word_dictionary(text)\n'
assert driver.count(before_call)==1
after_driver=driver.replace(before_call,after_call,1)
changes=[
 ('tools/hia_cold_codec_loops.py',codec,codec+helper),
 ('tools/generate_hia_cold_qualification_driver.py',driver,after_driver),
]
paths=[]
for path,before,after in changes:
 target=ROOT/'candidate'/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(after)
 assert (after[:-len(helper)]==before) if path.endswith('hia_cold_codec_loops.py') else (after.replace(after_call,before_call,1)==before)
 paths.append(dict(path=path,before=pin(before.encode()),after=pin(after.encode())))
(ROOT/'current-policy.txt').write_text(current)
(ROOT/'candidate-policy.txt').write_text(candidate)
(ROOT/'source.patch').write_text(''.join(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/'+p,tofile='b/'+p)) for p,a,b in changes))
functions=lambda text:{n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body}
old_functions=functions(current);new_functions=functions(candidate)
assert old_functions.keys()==new_functions.keys()
changed=[name for name in old_functions if old_functions[name]!=new_functions[name]]
assert changed==['pack_lz']
report=dict(schema='hepta.cold.private-dictionary-source-candidate.v1',source_only=True,native_executed=False,
 original_source_head='e8a5be5ee8da35f89abd7205ca7da2af1e03c105',whole_private_policy_before=pin(current.encode()),
 whole_private_policy_after=pin(candidate.encode()),changed_private_functions=changed,
 complete_current_inverse=candidate.replace(new,old,1)==current,
 historical_lanes_unchanged_by_current_only_call=True,
 existing_guarded_write_groups=len(groups),paths=paths,
 dictionary_base=3276800,dictionary_entries=8192,dictionary_stride_unchanged=2,
 greatest_word_start=3276800+8191*2,greatest_word_end=3276800+8191*2+8,
 original_private_workspace=4194304,neighbor_six_bytes_preserved=True,
 literal_high_mask=18446744073709486080,original_maximum_position_plus_one=65504,
 no_new_alias_domain=True,no_checker_change=True,no_budget_change=True,
 no_native_or_worker_or_address_experiment=True,qualification_granted=False)
(ROOT/'source-review.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
