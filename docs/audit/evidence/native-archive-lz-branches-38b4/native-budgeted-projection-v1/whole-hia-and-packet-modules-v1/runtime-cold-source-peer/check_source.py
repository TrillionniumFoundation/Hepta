"""Independent stdlib source comparison; no observer import or product execution."""
from pathlib import Path
import ast
import hashlib
import json
import time

D = Path('/tmp/runtime-private-header-cold1919-001')
O = Path('/tmp/hia-native-cold1919-peer-001')


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def functions(raw):
    text = raw.decode(); lines = text.splitlines(True)
    return {n.name:''.join(lines[n.lineno-1:n.end_lineno]).encode()
            for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}


def value(raw,name):
    for n in ast.parse(raw).body:
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets):
            return ast.literal_eval(n.value)
    raise KeyError(name)


start = time.monotonic_ns()
old = (D/'RETAINED_OBSERVER.py').read_bytes()
new = (D/'observer/observe_native_cold_post.py').read_bytes()
edits = json.loads((D/'EDITS.json').read_bytes())
forward = old.decode()
for row in edits:
    assert forward.count(row['old']) == row['count']
    forward = forward.replace(row['old'],row['new'])
assert forward.encode() == new
reverse = new.decode()
for row in reversed(edits):
    assert reverse.count(row['new']) == row['count']
    reverse = reverse.replace(row['new'],row['old'])
assert reverse.encode() == old
of,nf = functions(old),functions(new)
same = [k for k in of if of[k] == nf[k]]
changed = [k for k in of if of[k] != nf[k]]
assert changed == ['capture','fetch_member_manifest','restore_original','admit_original_inputs']
assert set(nf)-set(of) == {'check_original_source_physical'}
tail = old[old.rindex(b'\nexcept BaseException:'):]
assert len(tail) == 3431 and new[new.rindex(b'\nexcept BaseException:'):] == tail
final = old[old.index(b'\nfinally:\n    errors = []'):]
assert len(final) == 3308 and new[new.index(b'\nfinally:\n    errors = []'):] == final
assert value(new,'STAGES') == (('full-cold',360),)
assert value(new,'AGGREGATE_OBSERVER_SECONDS') == 660
assert value(new,'EXPECTED_PHASES') == 60 and value(new,'EXPECTED_NODES') == 479890
assert value(new,'COUNT') == 11465
chain = (O/'hia_native_cold_chain.py').read_bytes()
assert pin(chain)['git_blob'] == '2a173b1f21d6c168be659f4da62b59d543ada94e'
main = chain[chain.index(b'\ndef main():')+1:chain.index(b'\n\nif __name__')]
assert len(main) == 22518 and hashlib.sha256(main).hexdigest() == '40c41a342592b8ddfb2092de8635a8b5faf43b500689645e38f6084057afe146'
stop = main.index(b'        if args.stop_after_cold:')
assert main.index(b'        check_sources()\n        report.update(whole_cold_qualified=True') < stop
assert main.index(b'qualification_scope="NATIVE_COLD_COMPILER_ONLY"',stop) < main.index(b'        post = output',stop)
assert main.index(b'source_pins_preserved=True') > stop
assert main.count(b'qualification_wall_limit_seconds=180, cleanup_wall_limit_seconds=3') == 1
assert b'def run(label, argv, *, timeout=360' in main
assert b'"peak_phase_workers"' in main and b'"peak_archive_workers"' in main
assert b'"peak_pending_archives"' in main and b'"peak_unsealed_phases"' in main
workflow = (D/'observer/.github/workflows/hia-final-common-full-cold-post.yml').read_bytes()
assert pin(workflow)['git_blob'] == 'c5ddcb65de6e48a6970603a5ffc4883e19c1d8b3'
report = {
 'schema':'hepta.native-cold1919.source-peer.v1','status':'SOURCE_REVIEW_GO',
 'observer':pin(new),'original_observer':pin(old),'workflow':pin(workflow),
 'actual_product_chain':pin(chain),'actual_complete_main':pin(main),
 'edits':len(edits),'complete_forward_and_inverse_equal':True,
 'original_functions':len(of),'unchanged_functions':same,'changed_functions':changed,
 'added_function':'check_original_source_physical','original_exception_finally_exit':pin(tail),
 'first_stage_contract':{'phases':60,'nodes':479890,'native_seconds':180,'cleanup_seconds':3,
   'stage_observer_seconds':360,'external_seconds':660,'phase_workers':2,
   'all_original_generations_archives_and_journals_retained':True},
 'physical_source_relation':'Original full source physical maps are compared to their own captured records; current checkout independently captures a new full before/after map. No old inode transfer.',
 'report_shape_review':{'existing_stop_returns_before_post_source_pins_field':True,
   'check_sources_runs_before_early_return':True,'four_scheduler_peak_fields_are_real':True,
   'post_bootstrap_release_install_and_rebuild_not_selected':True},
 'scope':'Complete source/diff and actual pinned product first-stage report semantics; no repeat of 111 MB artifact reader.',
 'project_imports':0,'observer_executions':0,'native_calls':0,'cold_qualification':False,
 'elapsed_ns':time.monotonic_ns()-start}
(O/'REVIEW.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':report['status'],'elapsed_ns':report['elapsed_ns'],'review':pin((O/'REVIEW.json').read_bytes())}))
