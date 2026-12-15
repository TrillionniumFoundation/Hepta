"""Expose only the actual normal artifact part count as an unbound data identity."""
import ast, difflib, hashlib, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
raw=(HERE.parent/'observe_native_construct_export_unbound.py').read_bytes()
def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
assert pin(raw)['git_blob']=='77ce43b5d0a44353ac560849d2fb9f0cfa3af793'
old=raw.decode()
changes=[
 ('NORMAL_ARCHIVE_MEMBER_COUNT = None\n','NORMAL_ARCHIVE_MEMBER_COUNT = None\nNORMAL_ARCHIVE_PART_COUNT = None\n'),
 ('ORIGINAL_NORMAL_OBSERVER_PIN, NORMAL_ARCHIVE_MEMBER_COUNT,\n',
  'ORIGINAL_NORMAL_OBSERVER_PIN, NORMAL_ARCHIVE_MEMBER_COUNT, NORMAL_ARCHIVE_PART_COUNT,\n'),
 ("assert type(expected['parts']) is tuple and len(expected['parts']) == 2",
  "assert type(expected['parts']) is tuple and len(expected['parts']) == NORMAL_ARCHIVE_PART_COUNT"),
 ('PUBLIC_INPUTS, ROOTS, NORMAL_ARCHIVE_MEMBER_COUNT, NORMAL_ARCHIVE_EXPANDED_BYTES,\n',
  'PUBLIC_INPUTS, ROOTS, NORMAL_ARCHIVE_MEMBER_COUNT, NORMAL_ARCHIVE_PART_COUNT, NORMAL_ARCHIVE_EXPANDED_BYTES,\n')]
new=old
for a,b in changes:
    assert new.count(a)==1
    new=new.replace(a,b,1)
restored=new
for a,b in reversed(changes):
    assert restored.count(b)==1
    restored=restored.replace(b,a,1)
assert restored==old
fn=lambda s:{n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
a,b=fn(old),fn(new)
assert a.keys()==b.keys() and len(a)==19
assert [name for name in a if a[name]!=b[name]]==['download_inputs']
assert b['download_inputs'].replace('len(expected[\'parts\']) == NORMAL_ARCHIVE_PART_COUNT',
                                    'len(expected[\'parts\']) == 2')==a['download_inputs']
assert new.encode()[-2544:]==raw[-2544:]
start=old.index('    sys.path.insert(0, str(SOURCE))\n    from tools.hia_native_cold_chain import capture_chain_command')
finish=old.index('\nexcept BaseException:\n    report',start)
owner=old[start:finish].encode()
assert len(owner)==2353 and pin(owner)['sha256']=='6275d5fdf86459d264e846be2afa284f1ac91e82406f804a4a47826258a8e35d'
assert old[start:finish] in new
literal=lambda text:{n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body
                    if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)
                    and isinstance(n.value,ast.Constant) and n.value.value is None}
old_none,new_none=literal(old),literal(new)
assert set(new_none)-set(old_none)=={'NORMAL_ARCHIVE_PART_COUNT'}
out=new.encode()
(HERE/'observe_native_construct_export_unbound.py').write_bytes(out)
diff=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='original-unbound/observer.py',tofile='actual-part-count-unbound/observer.py'))
(HERE/'SOURCE.diff').write_text(diff)
report={'schema':'hepta.construct-original-normal-part-count-unbound-review.v1','status':'UNBOUND_DATA_IDENTITY_SLOT_ONLY',
 'original':pin(raw),'successor':pin(out),'diff':pin(diff.encode()),'complete_inverse_equal':True,
 'original_top_level_functions':19,'whole_functions_unchanged':18,
 'only_changed_function':'download_inputs','only_function_change':'fixed 2 becomes the explicitly bound actual part count',
 'owner':pin(owner),'finally':pin(raw[-2544:]),'all_native_budgets_checks_stages_and_qualifiers_unchanged':True,
 'new_part_count':None,'part_count_required_before_any_evidence_creation':True,
 'actual_part_count_and_every_part_pin_must_come_from_complete_actual_zip':True,
 'each_published_part_must_be_at_most_6_MiB':True,'actual_normal_pass_not_yet_consumed':True,
 'reader_or_product_executed':False,'workflow_activated':False,'native_qualification_granted':False}
(HERE/'STATIC_REVIEW.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({'observer':pin(out),'review':pin((HERE/'STATIC_REVIEW.json').read_bytes()),'diff':pin(diff.encode())}))
