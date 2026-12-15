"""Statically prepare the original full cold/post consumer for actual successors.

Only files and ASTs are read. This helper never imports or executes the observer
or product. Every former input remains an explicit unbound slot until actual
same-source construction and export originals have been fully retained.
"""
from pathlib import Path
import ast
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parent

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest())

def functions(text):
    return {node.name: ast.get_source_segment(text, node) for node in ast.parse(text).body
            if isinstance(node, ast.FunctionDef)}

def main():
    old = (ROOT / 'before/observe_native_cold_post.py').read_bytes()
    old_workflow = (ROOT / 'before/hia-da664-full-cold-post.yml').read_bytes()
    assert pin(old)['git_blob'] == '92e2182425f92047e6271835fc85fd034f069fd9'
    assert pin(old_workflow)['git_blob'] == '376976827c59ca1d0718d71962846d4719d457b1'
    source = old.decode()
    fields = ('HEAD', 'TREE', 'COUNT', 'SOURCE_BYTES', 'ORIGINAL_RUN', 'ORIGINAL_JOB',
        'ORIGINAL_RUNNER', 'ARTIFACT_ID', 'ARTIFACT_PIN', 'ARCHIVE_MEMBERS', 'ARCHIVE_BYTES',
        'CUSTODY_COMMIT', 'CUSTODY_PREFIX', 'MANIFEST_PIN', 'ORIGINAL_PINS',
        'ORIGINAL_SUPPLIER', 'EXPECTED_NODES')
    changes = []
    tree = ast.parse(source)
    for name in fields:
        nodes = [node for node in tree.body if isinstance(node, ast.Assign)
                 and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                 and node.targets[0].id == name]
        assert len(nodes) == 1
        before = ast.get_source_segment(source, nodes[0])
        changes.append((before + '\n', name + ' = None\n'))
    changes += [
        ('Consume the exact successful da664 construction through the original full chain.',
         'Consume actual same-source construction through the original full chain.'),
        ("RUNNER_BRANCH = 'audit/hia-da664-full-cold-post-actions-38b4-v1'",
         "RUNNER_BRANCH = 'audit/hia-final-common-full-cold-post-actions-38b4-v1'"),
        ("RUNNER_FILES = ('.github/workflows/hia-da664-full-cold-post.yml', 'observe_native_cold_post.py')",
         "RUNNER_FILES = ('.github/workflows/hia-final-common-full-cold-post.yml', 'observe_native_cold_post.py')"),
        ('EXPECTED_NODES = None\n', 'EXPECTED_NODES = None\nNATIVE_SOURCE_BYTES = None\n'),
        ("    assert exported_bytes == exported['source_bytes'] == 350591078\n",
         "    assert exported_bytes == exported['source_bytes'] == NATIVE_SOURCE_BYTES\n"),
    ]
    guard = ('# No restoration, evidence creation or product execution is possible while unbound.\n'
             'assert all(value is not None for value in (\n'
             '    HEAD, TREE, COUNT, SOURCE_BYTES, ORIGINAL_RUN, ORIGINAL_JOB, ORIGINAL_RUNNER,\n'
             '    ARTIFACT_ID, ARTIFACT_PIN, ARCHIVE_MEMBERS, ARCHIVE_BYTES, CUSTODY_COMMIT,\n'
             '    CUSTODY_PREFIX, MANIFEST_PIN, ORIGINAL_PINS, ORIGINAL_SUPPLIER, EXPECTED_NODES,\n'
             '    NATIVE_SOURCE_BYTES,\n'
             ")), 'actual same-source construction/export inputs are UNBOUND'\n\n")
    changes.append(('parser = argparse.ArgumentParser(description=__doc__)\n',
                    guard + 'parser = argparse.ArgumentParser(description=__doc__)\n'))
    current = source
    for before, after in changes:
        assert current.count(before) == 1, before
        current = current.replace(before, after, 1)
    inverse = current
    for before, after in reversed(changes):
        assert inverse.count(after) == 1, after
        inverse = inverse.replace(after, before, 1)
    assert inverse == source
    old_functions, new_functions = functions(source), functions(current)
    assert set(old_functions) == set(new_functions)
    altered = [name for name in old_functions if old_functions[name] != new_functions[name]]
    assert altered == ['admit_original_inputs']
    assert new_functions['admit_original_inputs'].replace('== NATIVE_SOURCE_BYTES\n', '== 350591078\n', 1) == old_functions['admit_original_inputs']
    start = source.index('    sys.path.insert(0, str(SOURCE))\n')
    end = source.index('\nexcept BaseException:\n    report', start)
    original_execution = source[start:end].encode()
    assert current[current.index('    sys.path.insert(0, str(SOURCE))\n'):current.index('\nexcept BaseException:\n    report', current.index('    sys.path.insert(0, str(SOURCE))\n'))].encode() == original_execution
    tail = source[source.index('\nfinally:\n    errors = []\n'):].encode()
    assert current[current.index('\nfinally:\n    errors = []\n'):].encode() == tail
    constants = {node.targets[0].id: node.value for node in ast.parse(current).body
                 if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)}
    assert all(ast.literal_eval(constants[name]) is None for name in fields + ('NATIVE_SOURCE_BYTES',))
    assert ast.literal_eval(constants['STAGES']) == (('full-cold', 360), ('post-bootstrap', 360),
        ('ordinary-release', 1830), ('depot-install', 360), ('depot-verify', 360), ('installed-source-rebuild', 1830))
    assert ast.literal_eval(constants['AGGREGATE_OBSERVER_SECONDS']) == 5400
    assert ast.literal_eval(constants['EXPECTED_PHASES']) == 60
    workflow = old_workflow.decode()
    workflow_changes = [
        ('Exact da664 full native cold and post chain', 'Actual same-source full native cold and post chain'),
        ('hia-da664', 'hia-final-common'),
        ('da664843dc2673e731a3d3cc0086ca8d3741c4e8', 'UNBOUND_FINAL_PRODUCT_COMMIT'),
    ]
    new_workflow = workflow
    counts = []
    for before, after in workflow_changes:
        count = new_workflow.count(before)
        assert count > 0 and after not in new_workflow
        counts.append(count)
        new_workflow = new_workflow.replace(before, after)
    inverse_workflow = new_workflow
    for (before, after), count in reversed(list(zip(workflow_changes, counts))):
        assert inverse_workflow.count(after) == count
        inverse_workflow = inverse_workflow.replace(after, before)
    assert inverse_workflow == workflow
    review = dict(schema='hia.actual-same-source-cold-post-unbound-static-review.v1',
        status='STATIC_UNBOUND_NOT_ACTIVATED', original_run=49550659308,
        original_runner='40114d4e4f5729c3f81d1b045f54664f0311b879',
        original_result_preserved='FAIL_180_SECOND_DEADLINE',
        unbound_fields=list(fields + ('NATIVE_SOURCE_BYTES',)), complete_source_inverse=True,
        complete_workflow_inverse=True, whole_functions_unchanged=len(old_functions)-1,
        only_changed_function='admit_original_inputs',
        changed_function_scope='One actual exported source-byte-count input replaces the old inline literal; all other bytes match.',
        original_complete_execution=pin(original_execution), complete_finally=pin(tail),
        actual_original_chain_file=dict(bytes=40341, sha256='fb49df0f0c99de6b39368c4465fd937c7997cd16e18e93dec27d40459e7f11cb', git_blob='2a173b1f21d6c168be659f4da62b59d543ada94e'),
        original_chain_main=dict(bytes=22518, sha256='40c41a342592b8ddfb2092de8635a8b5faf43b500689645e38f6084057afe146'),
        original_stage_budgets=ast.literal_eval(constants['STAGES']),
        original_aggregate_seconds=5400, original_inner_cold_seconds=180, original_inner_cleanup_seconds=3,
        original_release_timeout_seconds=1800, product_executed=False, extra_installed_entry_fixture_added=False,
        original_cold_reexecuted=False, native_qualification_transferred=False,
        same_source_bind_before_activation=['all original normal/preseed/construct/export source heads identical to final HEAD',
            'normal outer and inner changed-source lists empty', 'all original complete maps and member bytes exact',
            'actual immutable source, run, artifact, manifest and supplier locators fully bound'],
        runner_files={'observe_native_cold_post.py':pin(current.encode()),
            '.github/workflows/hia-final-common-full-cold-post.yml':pin(new_workflow.encode())})
    outputs = {
        'observe_native_cold_post.py':current.encode(), 'hia-final-common-full-cold-post.yml':new_workflow.encode(),
        'STATIC_REVIEW.json':(json.dumps(review, sort_keys=True, indent=2)+'\n').encode(),
        'CHANGES.json':(json.dumps({'observer':changes,'workflow':workflow_changes,'workflow_counts':counts},sort_keys=True,indent=2)+'\n').encode(),
        'SOURCE.diff':''.join(difflib.unified_diff(source.splitlines(True),current.splitlines(True),fromfile='original/observer.py',tofile='unbound/observer.py')).encode(),
        'WORKFLOW.diff':''.join(difflib.unified_diff(workflow.splitlines(True),new_workflow.splitlines(True),fromfile='original/workflow.yml',tofile='unbound/workflow.yml')).encode(),
    }
    out = ROOT / 'after'
    out.mkdir(mode=0o700)
    for name, raw in outputs.items():
        with (out/name).open('xb') as stream:
            stream.write(raw)
    print(json.dumps({name:pin(raw) for name,raw in outputs.items()},sort_keys=True,indent=2))

if __name__ == '__main__':
    main()
