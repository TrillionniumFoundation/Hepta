"""Prepare an unbound two-file runner without importing or running the product."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parent
ORIGINAL = ROOT.parent / 'final-normal-runner-draft-v1/before'
OBSERVER = 'observe_native_construct_export.py'
WORKFLOW = '.github/workflows/hia-construct-export-authority-entry.yml'
BRANCH = 'audit/hia-final-common-construct-export-actions-38b4-v1'


def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest())


def functions(text):
    return {node.name: ast.get_source_segment(text, node)
            for node in ast.parse(text).body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}


def main():
    source = (ORIGINAL / OBSERVER).read_text()
    workflow = (ORIGINAL / WORKFLOW).read_text()
    assert pin(source.encode())['git_blob'] == '9093b3e7390e32f0729b89a249e2f2c643915516'
    assert len(source.encode()) == 53993 and len(workflow.encode()) == 3375
    nodes = {node.targets[0].id: node for node in ast.parse(source).body
             if isinstance(node, ast.Assign) and len(node.targets) == 1
             and isinstance(node.targets[0], ast.Name)}
    slots = (
        'PREPARED_FROM_TREE', 'PREPARED_FROM_BYTES', 'ORIGINAL_NORMAL_RUN',
        'ORIGINAL_NORMAL_JOB', 'ORIGINAL_NORMAL_RUNNER', 'ORIGINAL_NORMAL_RUNNER_TREE',
        'ORIGINAL_NORMAL_OBSERVER_PIN', 'NORMAL_ARCHIVE_MEMBER_COUNT',
        'NORMAL_ARCHIVE_EXPANDED_BYTES', 'NORMAL_OUTER_PIN', 'NORMAL_CHANGED_COUNT',
        'NORMAL_CHANGED_PATHS', 'HEAD', 'TREE', 'PREPARED_FROM', 'COUNT', 'SOURCE_BYTES',
        'PREPARATION_PIN', 'PRESEED_PIN', 'PUBLIC_INPUTS', 'ROOTS')
    changes = []
    result = source
    for name in slots:
        before = ast.get_source_segment(source, nodes[name])
        after = name + ' = None'
        assert result.count(before) == 1, name
        result = result.replace(before, after, 1)
        changes.append(dict(kind='unbound_input_declaration', name=name, before=before, after=after))
    old_branch = ast.get_source_segment(source, nodes['RUNNER_BRANCH'])
    new_branch = 'RUNNER_BRANCH = ' + repr(BRANCH)
    assert result.count(old_branch) == 1
    result = result.replace(old_branch, new_branch, 1)
    changes.append(dict(kind='runner_branch', name='RUNNER_BRANCH', before=old_branch, after=new_branch))
    guard = ('# This draft cannot create evidence or invoke the product before exact actual input binding.\n'
             'assert all(value is not None for value in (\n' +
             ''.join('    ' + ', '.join(slots[at:at+4]) + ',\n' for at in range(0, len(slots), 4)) +
             ")), 'final same-head construction inputs are UNBOUND'\n\n")
    marker = 'parser = argparse.ArgumentParser(description=__doc__)\n'
    assert result.count(marker) == 1
    result = result.replace(marker, guard + marker, 1)
    restored = result.replace(guard, '', 1)
    for row in reversed(changes):
        original_line = row['after'] + '\n'
        assert restored.splitlines(keepends=True).count(original_line) == 1, row['name']
        restored = restored.replace('\n' + original_line, '\n' + row['before'] + '\n', 1)
    assert restored == source
    old_workflow_branch = 'audit/hia-authority-entry-construct-export-actions-38b4-v1'
    assert workflow.count(old_workflow_branch) == 1
    updated_workflow = workflow.replace(old_workflow_branch, BRANCH, 1)
    old_group = 'group: hia-authority-entry-construct-export-actions-38b4-v1'
    new_group = 'group: hia-final-common-construct-export-actions-38b4-v1'
    assert updated_workflow.count(old_group) == 1
    updated_workflow = updated_workflow.replace(old_group, new_group, 1)
    old_ref = 'ref: da664843dc2673e731a3d3cc0086ca8d3741c4e8'
    new_ref = 'ref: UNBOUND_FINAL_PRODUCT_COMMIT'
    assert updated_workflow.count(old_ref) == 1
    updated_workflow = updated_workflow.replace(old_ref, new_ref, 1)
    workflow_inverse = updated_workflow.replace(new_ref, old_ref, 1).replace(new_group, old_group, 1).replace(BRANCH, old_workflow_branch, 1)
    assert workflow_inverse == workflow
    assert functions(result) == functions(source)
    execution_start = source.index('    sys.path.insert(0, str(SOURCE))\n')
    execution_end = source.index('\nexcept BaseException:\n    report', execution_start)
    execution = source[execution_start:execution_end]
    assert len(execution.encode()) == 2353
    assert pin(execution.encode())['sha256'] == '6275d5fdf86459d264e846be2afa284f1ac91e82406f804a4a47826258a8e35d'
    assert result.count(execution) == 1
    tail = source[execution_end:]
    assert result.endswith(tail)
    ast.parse(result)
    assert result.index(guard) < result.index('EVIDENCE.mkdir(')
    for label, text, name in [('before', source, OBSERVER), ('before', workflow, WORKFLOW),
                              ('after', result, OBSERVER), ('after', updated_workflow, WORKFLOW)]:
        path = ROOT / label / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    delta = ''.join(difflib.unified_diff(source.splitlines(True), result.splitlines(True),
                                      fromfile='a/' + OBSERVER, tofile='b/' + OBSERVER))
    delta += ''.join(difflib.unified_diff(workflow.splitlines(True), updated_workflow.splitlines(True),
                                        fromfile='a/' + WORKFLOW, tofile='b/' + WORKFLOW))
    (ROOT / 'SOURCE.diff').write_text(delta)
    (ROOT / 'CHANGES.json').write_text(json.dumps(changes, indent=2) + '\n')
    review = dict(
        schema='hepta.audit.final-common-construct-runner-draft.v1',
        status='UNBOUND_NO_REF_NO_EXECUTION',
        predecessor={'runner': 'c76226bf0c7384ac78e6195d4760e391e7bb55ff',
                     'normal_run': 49527365936, 'construct_export_run': 49538392332},
        input_slots=list(slots), branch=BRANCH, workflow_product_ref='UNBOUND_FINAL_PRODUCT_COMMIT',
        old_observer=pin(source.encode()), observer=pin(result.encode()),
        old_workflow=pin(workflow.encode()), workflow=pin(updated_workflow.encode()), diff=pin(delta.encode()),
        whole_observer_inverse_exact=True, whole_workflow_inverse_exact=True,
        all_top_level_function_bodies_exact=list(functions(source)),
        execution_block=pin(execution.encode()), complete_exception_finally_tail=pin(tail.encode()),
        original_locator_projection_12_fields_full_body_exact=True,
        original_captured_input_identity_flag_policy_full_body_exact=True,
        original_source_map_git_and_native_1913_admission_full_body_exact=True,
        fixed_16_preseed_sources_and_3_drivers_actual_input478453_verified=True,
        original_seven_root_names_and_complete_historical_pins_unchanged=True,
        budgets={'stage_native_seconds': 180, 'stage_cleanup_seconds': 3,
                 'construct_command_seconds': 480, 'export_command_seconds': 180,
                 'packer_seconds': 30, 'workflow_job_minutes': 30, 'workflow_run_step_minutes': 15},
        limits={'stages': 7, 'native_sources': 1913, 'native_phases': 60,
                'normal_calls': 11, 'preseed_calls': 61, 'preseed_sources': 16,
                'preseed_products': 6, 'historical_roots': 7},
        protocol='Only actual later normal artifact manifest, complete source maps, raw reports, streams, and current roots may fill the None slots. This draft preserves the old reader protocol and does not adapt a different protocol silently.',
        source_identity='HEAD is the exact source with actual normal generated bytes. PREPARED_FROM is the real normal input commit. These are distinct if generation changed source. The later strict canonical same-head path still requires its own matching final-source receipts; this raw construct draft does not waive that constraint.',
        native_executed=False, source_tests_executed=False, runner_ref_created=False)
    (ROOT / 'SOURCE_REVIEW.json').write_text(json.dumps(review, indent=2) + '\n')
    print(json.dumps({key: review[key] for key in ('status', 'observer', 'workflow', 'diff', 'execution_block', 'complete_exception_finally_tail')}, indent=2))


if __name__ == '__main__':
    main()
