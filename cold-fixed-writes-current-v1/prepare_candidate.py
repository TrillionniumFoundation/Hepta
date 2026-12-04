"""Materialize an isolated author-source candidate; execute no HIA/native code."""
import ast
from hashlib import sha1, sha256
import difflib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
GENERATOR = 'tools/generate_hia_cold_qualification_driver.py'
HELPER = 'tools/hia_cold_fixed_write_groups.py'
BEFORE_SHA = 'a0da5ff93b263e5d1de33954748aa621719f2a8df6b90e016bc177dbb0484c49'
HELPER_SHA = '207d59f6d233ab82ed55bbed6d7deefaeb1fdfa616f1c1278056a3fac65d2934'
OLD = b'    return guarded_driver_frame(text) if word else text\n'
NEW = (b'    text = guarded_driver_frame(text) if word else text\n'
       b'    if word is True and digest_memo is True:\n'
       b'        from tools.hia_cold_fixed_write_groups import guarded_literal_write_groups\n'
       b'        text, _groups = guarded_literal_write_groups(text)\n'
       b'    return text\n')


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def save(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    assert path.read_bytes() == raw


def main():
    before = (WORK / 'f25-original-ci-root/official-source/generate_hia_cold_qualification_driver.py').read_bytes()
    helper = (WORK / 'f25-cold-fixed-writes-v1' / HELPER).read_bytes()
    assert sha256(before).hexdigest() == BEFORE_SHA
    assert sha256(helper).hexdigest() == HELPER_SHA
    assert before.count(OLD) == 1 and NEW not in before
    after = before.replace(OLD, NEW, 1)
    assert after.count(NEW) == 1 and after.replace(NEW, OLD, 1) == before
    oldtree, newtree = ast.parse(before), ast.parse(after)
    oldnodes = {getattr(n, 'name', f'ordinal-{i}'): ast.dump(n, include_attributes=False)
                for i, n in enumerate(oldtree.body)}
    newnodes = {getattr(n, 'name', f'ordinal-{i}'): ast.dump(n, include_attributes=False)
                for i, n in enumerate(newtree.body)}
    assert oldnodes.keys() == newnodes.keys()
    changed = [key for key in oldnodes if oldnodes[key] != newnodes[key]]
    assert changed == ['policy_source']
    oldfn = next(n for n in oldtree.body if isinstance(n, ast.FunctionDef) and n.name == 'policy_source')
    newfn = next(n for n in newtree.body if isinstance(n, ast.FunctionDef) and n.name == 'policy_source')
    assert ast.dump(ast.arguments(posonlyargs=[], args=[], vararg=None, kwonlyargs=oldfn.args.kwonlyargs,
                                  kw_defaults=oldfn.args.kw_defaults, kwarg=None, defaults=[])) == ast.dump(newfn.args)
    assert [ast.dump(n, include_attributes=False) for n in oldfn.body[:-1]] == [ast.dump(n, include_attributes=False) for n in newfn.body[:-3]]
    save(HERE / 'before' / GENERATOR, before)
    save(HERE / 'candidate' / GENERATOR, after)
    save(HERE / 'candidate' / HELPER, helper)
    diff = ''.join(difflib.unified_diff(before.decode().splitlines(True), after.decode().splitlines(True),
                                      fromfile='a/' + GENERATOR, tofile='b/' + GENERATOR)).encode()
    save(HERE / 'generator.patch', diff)
    report = {'schema': 'hepta.cold-fixed-write-current-author-hook.v1',
              'base_commit': '524da27dc40a5f88911699710be27be7696259ab',
              'generator': {'path': GENERATOR, 'before': pin(before), 'after': pin(after)},
              'helper': {'path': HELPER, **pin(helper)},
              'changed_top_level_nodes': changed,
              'all_existing_policy_statements_except_final_return_unchanged': True,
              'full_byte_inverse': True,
              'selected_lane': 'word is True and digest_memo is True',
              'word_false_or_digest_memo_false_dispatch_not_changed': True,
              'old_truthy_non_bool_word_values_keep_original_output': True,
              'helper_import_inside_selected_current_lane_only': True,
              'source_control_execution_pending': True,
              'generated_native_source_pending': True,
              'hosted_source_inventory_addition_pending_f26_freeze': True,
              'native_authoring_executed': False,
              'original_full_cold_executed': False,
              'performance_gain_claimed': False,
              'frozen_product_modified': False}
    save(HERE / 'source-review.json', (json.dumps(report, indent=2, sort_keys=True) + '\n').encode())
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
