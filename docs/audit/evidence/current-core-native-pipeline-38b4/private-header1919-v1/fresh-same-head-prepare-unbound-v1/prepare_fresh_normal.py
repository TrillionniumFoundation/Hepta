"""Build a data-only exact successor of the retained 1919 preparation observer."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'fresh-normal-unbound'
base = (ROOT / 'RETAINED_NORMAL1919_OBSERVER.py').read_text()
fresh = (ROOT / 'RETAINED_FRESH_NORMAL_OBSERVER.py').read_text()

def pin(raw):
    if isinstance(raw, str):
        raw = raw.encode()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest())

assert pin(base)['git_blob'] == 'f7c4f03ba5056505bbec27d8136223263d42031d'
assert pin(fresh)['git_blob'] == '59a684fa86d4f326e3806629464c4270a5bca14c'

def functions(text):
    lines = text.splitlines(keepends=True)
    return {node.name: ''.join(lines[node.lineno-1:node.end_lineno])
            for node in ast.parse(text).body if isinstance(node, ast.FunctionDef)}

def value(text, name):
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name:
            return ast.literal_eval(node.value)
    raise AssertionError(name)

edits = []
result = base

def edit(before, after, label):
    global result
    assert before != after and result.count(before) == 1, label
    result = result.replace(before, after, 1)
    edits.append(dict(label=label, before=before, after=after))

edit(base[:base.index('from pathlib import Path')],
     '"""Observe fresh native preseed and exact same-HEAD 1919 normal preparation.\n\n'
     'The fixed package output source is a new physical checkout. The original\n'
     '61 native preseed calls and 11 normal preparation calls retain their owners\n'
     'and limits. All source bytes must remain unchanged. This does not grant\n'
     'cold, publication, installation or prior-execution qualification.\n"""\n',
     'explicit fresh same-HEAD scope')
start = result.index("RESTORED = Path(")
end = result.index("PREPARATION = OUT / 'preparation'", start)
new_locations = (
    "SUPPLIER = OUT / 'inputs'\nPRESEED = OUT / 'fresh-preseed'\n"
    "CORE_COMPONENT_PROFILE = 'current-budgeted-core-components-v1'\n"
    "CORE_PIPELINE_PROFILE = 'current-core-native-pipeline-v1'\n"
    "PRIVATE_HEADER_PROFILE = 'private-header-core-native-pipeline-v1'\n"
    "BOUND_INPUTS = " + repr({'root_transport': value(fresh, 'BOUND_INPUTS')['root_transport']}) + '\n'
    "ROOT_RECEIPT_PIN = " + repr(value(fresh, 'ROOT_RECEIPT_PIN')) + '\n')
edit(result[start:end], new_locations, 'new fresh paths and unchanged seven original roots')
edit("# Bind these literals only to the final source and its actual source53 original.\n",
     "# Bind these four literals only to the final actual three-output package child.\n",
     'source binding scope')
for name in ('HEAD', 'TREE', 'SOURCE_COUNT', 'SOURCE_BYTES'):
    old = name + ' = ' + repr(value(base, name)) + '\n'
    edit(old, name + ' = None\n', 'unbound ' + name)
edit("RUNNER_BRANCH = 'audit/hia-private-header-core-pipeline-native-prepare-retained-38b4-v1'",
     "RUNNER_BRANCH = 'audit/hia-private-header-core-pipeline-fresh61-normal-38b4-v1'", 'dedicated fresh branch')
edit("RUNNER_FILES = ('.github/workflows/hia-private-header-core-pipeline-native-prepare.yml', 'observe_native_prepare.py')",
     "RUNNER_FILES = ('.github/workflows/hia-private-header-core-pipeline-fresh61-normal.yml', 'observe_native_prepare.py')", 'dedicated workflow path')
edit("if OUT.exists() or TMP.exists() or RESTORED.exists():",
     "if OUT.exists() or TMP.exists():", 'new output directory ownership')
edit("TMP.mkdir(mode=0o700)\nos.environ['TMPDIR']",
     "TMP.mkdir(mode=0o700)\nSUPPLIER.mkdir(mode=0o700)\nos.environ['TMPDIR']", 'supplier under new owned output')
edit("'schema': 'hepta.audit.private-header-core-pipeline-retained-preseed-normal.v1'",
     "'schema': 'hepta.audit.private-header-core-pipeline-fresh-preseed-normal.v1'", 'new observation identity')
before = functions(result)
original_fresh_functions = functions(fresh)
start = result.index('def validate_retained_preseed():')
end = result.index('\ntry:\n    setup_runner()', start)
added_functions = ('download_bound_zip', 'project_original_roots', 'validate_fresh_preseed', 'run_fresh_preseed')
replacement = '\n\n'.join(original_fresh_functions[name].rstrip('\n') for name in added_functions) + '\n\n'
edit(result[start:end], replacement, 'replace retained transport with four exact original fresh functions')
edit("require(len(starts) == 1 and all(pin(own_raw[at:at + 1347]) == {",
     "require(len(starts) == 2 and all(pin(own_raw[at:at + 1347]) == {", 'two original owner blocks')
edit("'the original 600+3+3 preparation owner differs'",
     "'the original two 600+3+3 process owner blocks differ'", 'owner diagnostic')
edit("report['original_preparation_owner'] = PREPARATION_OWNER_PIN",
     "report['original_preseed_and_preparation_owner'] = PREPARATION_OWNER_PIN", 'two-owner recording')
start = fresh.index("    report['preseed_source_physical_before'] = physical_source_snapshot(")
end = fresh.index("    report['native_preparation_attempted'] = True", start)
fresh_execution = fresh[start:end]
assert fresh_execution.count("capture('PRESEED_SOURCE_AFTER', True)") == 1
fresh_execution = fresh_execution.replace("capture('PRESEED_SOURCE_AFTER', True)", "capture('PRESEED_SOURCE_AFTER', False)")
edit("    restore_preseed()\n    fresh_seed = validate_retained_preseed()\n    report['prior_preseed_execution_reused'] = True\n    report['preseed_readback_not_a_new_qualification'] = True\n",
     "    root_receipt = project_original_roots()\n" + fresh_execution,
     'actual fresh preseed and complete original before-after checks')
edit("    assert body['source_count'] == NATIVE_AUTHORITY_COUNT and body['phase_count'] == 60 and body['plan_regeneration_twice_exact']\n",
     "    assert body['source_count'] == NATIVE_AUTHORITY_COUNT and body['phase_count'] == 60 and body['plan_regeneration_twice_exact']\n"
     "    require(body['changed_sources'] == [] and body['changed_development_artifacts'] == [],\n"
     "            'same-HEAD construction preparation changed a native or development input')\n",
     'same-HEAD empty native and plan change lists')
postflight = """if report['status'] == 'PASS':
    try:
        require(report['source_modified'] is False and report['changed_sources'] == []
                and report['prepared_tree'] == TREE and report['state_after'] == report['state_before']
                and report['fresh_preseed_passed'] is True and report['preseed_source_unchanged'] is True
                and report['prior_preseed_execution_reused'] is False,
                'final same-HEAD complete source, Git or fresh-input postcondition differs')
        report['same_head_preseed_and_preparation'] = True
    except BaseException:
        report['status'] = 'FAIL'
        report['postflight_errors'].append({'phase': 'same-head-complete-source', 'error': traceback.format_exc()})
    save()
    print('FRESH_SAME_HEAD_FINAL', report['status'], flush=True)
"""
edit("raise SystemExit(0 if report['status'] == 'PASS' else 1)\n", postflight + "raise SystemExit(0 if report['status'] == 'PASS' else 1)\n", 'additional strict same-HEAD completion gate')

ast.parse(result)
restored = result
for row in reversed(edits):
    assert restored.count(row['after']) == 1, row['label']
    restored = restored.replace(row['after'], row['before'], 1)
assert restored == base
old_functions, new_functions = functions(base), functions(result)
removed_functions = ('validate_retained_preseed', 'download_original', 'restore_preseed')
preserved = [name for name in old_functions if name not in removed_functions]
assert all(old_functions[name] == new_functions[name] for name in preserved)
assert all(new_functions[name] == original_fresh_functions[name] for name in added_functions)
old_finally = base[base.rindex('\nfinally:\n'):base.rindex("raise SystemExit(")]
new_finally = result[result.index('\nfinally:\n    post_errors = []'):result.index(postflight)]
assert old_finally == new_finally
owner_marker = '    begin, timed = time.monotonic(), False\n'
owner = value(base, 'PREPARATION_OWNER_PIN')
positions = [i for i in range(len(result)) if result.startswith(owner_marker, i)]
assert len(positions) == 2
assert all({k:pin(result[i:i+1347])[k] for k in ('bytes','sha256')} == owner for i in positions)
report = dict(schema='hepta.private-header-fresh-normal-observer-static.v1',
    status='STATIC_PASS_UNBOUND_NOT_EXECUTED', before=pin(base), original_fresh=pin(fresh), after=pin(result),
    exact_inverse_to_retained1919=True, same_bytes_common_functions=preserved,
    added_original_fresh_functions={name:pin(new_functions[name]) for name in added_functions},
    original_finally=pin(old_finally), original_owner_block=owner, owner_copies=2,
    source_bindings={name:value(result,name) for name in ('HEAD','TREE','SOURCE_COUNT','SOURCE_BYTES')},
    original_seven_roots_unchanged=value(base,'ROOT_ROWS')==value(result,'ROOT_ROWS')==value(fresh,'ROOT_ROWS'),
    original_61_labels_unchanged=value(base,'EXPECTED_SEED_CALLS')==value(result,'EXPECTED_SEED_CALLS')==value(fresh,'EXPECTED_SEED_CALLS'),
    original_11_labels_unchanged=value(base,'EXPECTED_CALL_LABELS')==value(result,'EXPECTED_CALL_LABELS'),
    ordinary_source_entry_unchanged='tools.hia_private_header_core_pipeline_native_prepare',
    whole_source_bytes_must_remain_unchanged=True,
    inherited_1919_physical_protocol_unchanged=True,
    source_gate_reexecuted=False, native_executed=False, cold_or_installed_qualification=False)
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'observe_native_prepare.py').write_text(result)
(OUT/'SOURCE.diff').write_text(''.join(difflib.unified_diff(base.splitlines(True),result.splitlines(True),fromfile='f7c4f03/observe_native_prepare.py',tofile='fresh-same-head/observe_native_prepare.py')))
(OUT/'EDITS.json').write_text(json.dumps(edits,sort_keys=True,indent=2)+'\n')
(OUT/'STATIC.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
