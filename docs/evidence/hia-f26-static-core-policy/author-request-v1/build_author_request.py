"""Build a review-only successor of the actually executed F25 source author."""
import ast
import base64
import difflib
import gzip
import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
PRIOR = BASE.parent / 'f25-cold-policy-history-v1/native-authoring-v1'
DEST = BASE / 'native-authoring-v2'
HEAD = '524da27dc40a5f88911699710be27be7696259ab'
TREE = '298381dd3d654ec436f9527eabde6d0d75fcec6b'
REMOTE = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-static-core-policy-a0c846c577cc-v1'
REFERENCE = '/home/qian-qi/HeptaRuntimeTasks/hia-f25-core-package-a0c846c577cc-v1/frozen-source'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
POLICY = 'examples/hia_bootstrap/source_core_application.hepta'
OVERLAYS = ['tools/generate_hia_core_edit_templates.py', 'tools/hia_core_static_policy.py',
            'tests/test_hia_core_static_policy.py', 'tools/hia_selfhost_contract.py']
NEW_PATHS = {'tools/hia_core_static_policy.py', 'tests/test_hia_core_static_policy.py'}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def write(name, raw):
    path = DEST / name
    path.parent.mkdir(parents=True, exist_ok=True)
    assert not path.exists(), str(path)
    path.write_bytes(raw)
    assert path.read_bytes() == raw
    return pin(raw)


def main():
    DEST.mkdir(exist_ok=False)
    prior_raw = (PRIOR / 'native_source_author.py').read_bytes()
    assert pin(prior_raw) == {
        'bytes': 35810, 'git_blob': 'dff464bea3d66955b933e84541322ab252c9d770',
        'sha256': 'c1e91790edaeee65d94eeb18f8527a64e6ea9682c166166628c2b070d121a198'}
    prior_request = json.loads((PRIOR / 'REQUEST.json').read_bytes())
    prior_payload = json.loads((PRIOR / 'payload.json').read_bytes())
    review = json.loads((BASE / 'source-review-v2.json').read_bytes())
    changes = {row['path']: row for row in review['changes']}
    payload = {
        'schema': 'hepta.f26-static-core-policy-source-authoring.payload.v1',
        'base_commit': HEAD, 'base_tree': TREE,
        'before_files': review['base_files'], 'before_bytes': review['base_bytes'],
        'after_files': review['candidate_files'], 'after_bytes': review['candidate_bytes'],
        'after_tree': review['candidate_tree_expected'],
        'contract_changed_leaves': [POLICY],
        'preserved_f25_paths': [name for name in prior_payload['preserved_f24_nominal_paths']
                                if name != 'tools/hia_selfhost_contract.py'] + [
            'examples/hia_bootstrap/cold_build_plans/00-semantic-roots.hiacases',
            'tools/generate_hia_cold_toolchain_build.py',
            'tests/test_hia_cold_construction_front.py'],
        'overlays': [],
    }
    for name in OVERLAYS:
        row = changes[name]
        raw = (BASE / 'source' / name).read_bytes()
        assert pin(raw) == row['after']
        payload['overlays'].append({'path': name, 'mode': '100644', 'encoding': 'utf-8',
                                    'before': row['before'], 'candidate': row['after'],
                                    'content': raw.decode('utf-8')})
    for label, name, folder in [('contract', CONTRACT, 'expected'), ('policy', POLICY, 'source')]:
        row = changes[name]
        raw = (BASE / folder / name).read_bytes()
        assert pin(raw) == row['after']
        payload['expected_' + label + '_comparison_only'] = {
            'path': name, 'mode': '100644', 'encoding': 'utf-8',
            'before': row['before'], 'candidate': row['after'],
            'write_to_source_permitted': False, 'content': raw.decode('utf-8')}
    payload_raw = encoded(payload)
    compressed = gzip.compress(payload_raw, mtime=0)
    assert gzip.decompress(compressed) == payload_raw
    carrier = {'schema': 'hepta.f26-source-authoring.data-carrier.v1', 'compression': 'gzip',
               'payload': pin(payload_raw), 'compressed': pin(compressed),
               'base64': base64.b64encode(compressed).decode('ascii')}
    carrier_raw = encoded(carrier)
    assert len(carrier_raw) < 1024 * 1024
    text = prior_raw.decode('utf-8')
    hunks = []

    def replace(old, new):
        nonlocal text
        assert text.count(old) == 1, (old[:160], text.count(old))
        text = text.replace(old, new, 1)
        hunks.append({'before': old, 'after': new})

    def replace_all(old, new, count):
        nonlocal text
        assert text.count(old) == count, (old, text.count(old), count)
        text = text.replace(old, new)
        hunks.append({'before': old, 'after': new, 'occurrences': count})

    replace('"""Author the policy source-history candidate from exact F24; no qualification is inherited."""',
            '"""Author exact current Core record digests from F25; no qualification is inherited."""')
    begin = text.index('HEAD = ')
    end = text.index('REFERENCE_BLOBS = ')
    replace(text[begin:end], f'''HEAD = {HEAD!r}
TREE = {TREE!r}
REFERENCE_SOURCE = Path({REFERENCE!r})
TASK_ROOT = Path({REMOTE!r})
ROOT_NAMES = ("hia-seed-assembly", "hia-seed-projector", "hia-seed-backend",
              "hia-seed-filter-pack", "hia-cold-qualification-driver",
              "hia-independent-subprocess", "hia-cold-process-owner")
EXTRAS = ("examples/hia_bootstrap/cold_build_plans/build-plan.json",
          "examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json")
CONTRACT = {CONTRACT!r}
POLICY = {POLICY!r}
REFERENCE_HEAD = HEAD
REFERENCE_TREE = TREE
NEW_PATHS = {{'tools/hia_core_static_policy.py', 'tests/test_hia_core_static_policy.py'}}
OVERLAY_PATHS = {{{', '.join(repr(p) for p in OVERLAYS)}}}
ALLOWED = OVERLAY_PATHS | {{CONTRACT, POLICY}}
NATIVE_LEAVES = {{POLICY}}
''')
    replace('    "tools/hia_selfhost_process_owner.py": "6f600ab75894859b9840c0311cc8891a67b6c53a",\n',
            '    "tools/hia_selfhost_process_owner.py": "6f600ab75894859b9840c0311cc8891a67b6c53a",\n'
            '    "tests/hia_hosted_contract_source_fixture.py": "1bd1f24da19c8a6742e8e60b765102883ec3ac5a",\n')
    for key, value in [('PAYLOAD_PIN', pin(payload_raw)), ('COMPRESSED_PIN', pin(compressed)),
                       ('CARRIER_PIN', pin(carrier_raw)),
                       ('EXPECTED_CONTRACT_PIN', changes[CONTRACT]['after'])]:
        line = next(line for line in text.splitlines(True) if line.startswith(key + ' = '))
        replace(line, key + ' = ' + repr(value) + '\n')
    replace_all('hepta.f25-source-authoring', 'hepta.f26-source-authoring', 2)
    replace('hepta.f25-policy-history-source-authoring.payload.v1',
            'hepta.f26-static-core-policy-source-authoring.payload.v1')
    replace_all('563788399', '563857282', 3)
    replace('assert payload["after_files"] == 8600', 'assert payload["after_files"] == 8602')
    replace('assert len(rows) == 2 and {r["path"] for r in rows} == OVERLAY_PATHS',
            'assert len(rows) == 4 and {r["path"] for r in rows} == OVERLAY_PATHS')
    replace('assert all(r["before"] is not None for r in rows)',
            'assert {r["path"] for r in rows if r["before"] is None} == NEW_PATHS')
    replace('''    plan = payload["expected_plan_comparison_only"]
    assert plan["path"] == PLAN and plan["write_to_source_permitted"] is False
    assert plan["encoding"] == "base64" and pin(comparison_bytes(plan)) == plan["candidate"]
    assert {CONTRACT, PLAN}.isdisjoint(OVERLAY_PATHS)
''', '''    policy = payload["expected_policy_comparison_only"]
    assert policy["path"] == POLICY and policy["write_to_source_permitted"] is False
    assert policy["encoding"] == "utf-8" and pin(comparison_bytes(policy)) == policy["candidate"]
    assert {CONTRACT, POLICY}.isdisjoint(OVERLAY_PATHS)
''')
    start = text.index('def materialize_f24_objects(')
    end = text.index('\ndef main():', start)
    replace(text[start:end], '')
    replace('hepta.policy-history.actual-native-source-authoring.v1',
            'hepta.static-core-policy.actual-native-source-authoring.v1')
    replace('"direct_reference_author_git_blob": "b1136b88d2966884d48cbfb4ff4a121671ba01da"',
            '"direct_reference_author_git_blob": "dff464bea3d66955b933e84541322ab252c9d770"')
    replace('''        report["f24_base_materialization"] = materialize_f24_objects(payload, output, env, reference_git)
''', '''        def reference_snapshot():
            rows = []
            for record in reference_git("ls-tree", "-rz", "--full-tree", HEAD).split(b"\\0"):
                if not record:
                    continue
                header, path = record.split(b"\\t", 1)
                mode, kind, oid = header.decode("ascii").split()
                assert kind == "blob" and mode in ("100644", "100755")
                name = path.decode("utf-8")
                raw, info = physical(REFERENCE_SOURCE / name)
                identity = pin(raw)
                assert identity["git_blob"] == oid
                assert stat.S_IMODE(info.st_mode) == (0o755 if mode == "100755" else 0o644)
                rows.append({"path": name, "mode": mode, **identity,
                             "stamp": {"dev": info.st_dev, "ino": info.st_ino,
                                       "mode": info.st_mode, "uid": info.st_uid, "gid": info.st_gid,
                                       "nlink": info.st_nlink, "size": info.st_size,
                                       "mtime_ns": info.st_mtime_ns, "ctime_ns": info.st_ctime_ns}})
            assert len(rows) == 8600 and sum(row["bytes"] for row in rows) == 563857282
            assert complete_tree(rows) == TREE
            return rows
        reference_files_before = reference_snapshot()
        report["reference_source_before"] = save(output / "reference-source-before.json", reference_files_before)
''')
    replace('assert {CONTRACT, PLAN} <= set(native_paths)', 'assert {CONTRACT, POLICY} <= set(native_paths)')
    replace('''        plan_comparison = payload["expected_plan_comparison_only"]
        old_plan_raw = physical(source / PLAN)[0]
        assert pin(old_plan_raw) == plan_comparison["before"]
''', '''        policy_comparison = payload["expected_policy_comparison_only"]
        old_policy_raw = physical(source / POLICY)[0]
        assert pin(old_policy_raw) == policy_comparison["before"]
''')
    replace('assert name == NEW_TEST and name not in by_name', 'assert name in NEW_PATHS and name not in by_name')
    replace('''        def module(label, name, arguments=(), seconds=60):
            code = ("import sys,runpy;sys.path.insert(0," + repr(str(source))
                    + ");sys.argv=[" + repr(name) + "]+" + repr(list(arguments))
                    + ";runpy.run_module(" + repr(name) + ",run_name='__main__')")
''', '''        def module(label, name, arguments=(), seconds=60):
            prelude = ""
            if label == "static-core-policy-source-controls":
                assert name == "unittest" and list(arguments) == ["tests.test_hia_core_static_policy", "-v"]
                assert seconds == 60
                prelude = (";from tools.generate_hia_core_edit_templates import refresh_static_adapter_pins"
                           ";refresh_static_adapter_pins()"
                           ";from pathlib import Path;import json,os"
                           ";from tools.hia_selfhost_contract import file_digests"
                           ";from tests.hia_hosted_contract_source_fixture import _names"
                           ";_root=Path(" + repr(str(source)) + ")"
                           ";_files=file_digests(_root)"
                           ";_copy_names=_names(_root,{'source_identity':{'files':_files}})"
                           ";assert {'tools/hia_core_static_policy.py','tests/test_hia_core_static_policy.py'}<=set(_files)&_copy_names"
                           ";_export={'schema':'hepta.f26.actual-hosted-source-export.v1',"
                           "'source_identity':{'files':_files},'fixture_copy_names':sorted(_copy_names),"
                           "'hosted_contract_generated':False,'native_executed':False}"
                           ";_raw=(json.dumps(_export,indent=2,sort_keys=True)+chr(10)).encode()"
                           ";_path=Path(" + repr(str(output / "hosted-source-export.json")) + ")"
                           ";_stream=_path.open('xb');_stream.write(_raw);_stream.flush();os.fsync(_stream.fileno());_stream.close()")
            code = ("import sys,runpy;sys.path.insert(0," + repr(str(source))
                    + ");sys.argv=[" + repr(name) + "]+" + repr(list(arguments))
                    + prelude + ";runpy.run_module(" + repr(name) + ",run_name='__main__')")
''')
    replace('print("POLICY_SOURCE_AUTHORING_STAGE",', 'print("STATIC_CORE_SOURCE_AUTHORING_STAGE",')
    replace('''        module("policy-history-source-controls", "unittest", ["tests.test_hia_cold_construction_front", "-v"])
''', '''        assert physical(source / POLICY)[0] == old_policy_raw
        module("static-core-policy-source-controls", "unittest", ["tests.test_hia_core_static_policy", "-v"])
        actual_policy_raw = physical(source / POLICY)[0]
        assert actual_policy_raw == comparison_bytes(policy_comparison)
        report["actual_generated_policy"] = pin(actual_policy_raw)
        report["policy_generated_from_current_complete_literal_records"] = True
        export_raw = physical(output / "hosted-source-export.json")[0]
        exported = data_json(export_raw)
        assert exported["schema"] == "hepta.f26.actual-hosted-source-export.v1"
        assert exported["hosted_contract_generated"] is False and exported["native_executed"] is False
        stage_rows = dict(by_name)
        for row in payload["overlays"]:
            stage_rows[row["path"]] = {"path": row["path"], "mode": row["mode"], **row["candidate"]}
        stage_rows[POLICY] = {"path": POLICY, "mode": "100644", **pin(actual_policy_raw)}
        assert set(exported["fixture_copy_names"]) <= set(stage_rows)
        assert NEW_PATHS <= set(exported["source_identity"]["files"]) & set(exported["fixture_copy_names"])
        for name, digest in exported["source_identity"]["files"].items():
            assert digest == stage_rows[name]["sha256"], name
        report["actual_hosted_source_export"] = pin(export_raw)
        report["new_helper_and_original12_controls_in_hosted_copy_set"] = True
''')
    replace('''        assert physical(source / PLAN)[0] == old_plan_raw
        report["original_plan_preserved_until_native_prepare"] = True
''', '''        assert physical(source / POLICY)[0] == actual_policy_raw
        report["generated_policy_preserved_through_native_preseed"] = True
''')
    replace('''        assert prepared["changed_sources"] == [CONTRACT, PLAN]
        actual_plan_raw = physical(source / PLAN)[0]
        assert actual_plan_raw == comparison_bytes(plan_comparison)
        report["actual_generated_plan"] = pin(actual_plan_raw)
''', '''        assert prepared["changed_sources"] == [CONTRACT]
        assert physical(source / POLICY)[0] == actual_policy_raw
        report["generated_policy_preserved_through_native_prepare"] = True
''')
    replace('assert untracked == set(EXTRAS), untracked', 'assert untracked == set(EXTRAS) | NEW_PATHS, untracked')
    replace('''        all_entries = entries
''', '''        all_entries = entries + [{"path": name, "mode": "100644"} for name in sorted(NEW_PATHS)]
''')
    replace('assert len(after) == 8600 and sum(r["bytes"] for r in after)',
            'assert len(after) == 8602 and sum(r["bytes"] for r in after)')
    replace('expected[PLAN] = plan_comparison', 'expected[POLICY] = policy_comparison')
    replace_all('preserved_f24_nominal_paths', 'preserved_f25_paths', 2)
    replace('report["f24_nominal_source_pins_preserved"]', 'report["f25_nominal_and_history_source_pins_preserved"]')
    replace('assert set(git("diff", "--name-only").decode().splitlines()) == ALLOWED',
            'assert set(git("diff", "--name-only").decode().splitlines()) == ALLOWED - NEW_PATHS')
    replace('assert git("ls-files", "--others", "--exclude-standard").decode().splitlines() == []',
            'assert set(git("ls-files", "--others", "--exclude-standard").decode().splitlines()) == NEW_PATHS')
    replace('''        assert reference_after == reference_before
''', '''        assert reference_after == reference_before
        reference_files_after = reference_snapshot()
        report["reference_source_after"] = save(output / "reference-source-after.json", reference_files_after)
        assert reference_files_after == reference_files_before
        report["reference_complete_source_and_nine_field_stamps_unchanged"] = True
''')
    replace('hepta.policy-history.complete-authoring-before-after.v1',
            'hepta.static-core-policy.complete-authoring-before-after.v1')
    replace('print("POLICY_NATIVE_SOURCE_AUTHORING_PASS",', 'print("STATIC_CORE_NATIVE_SOURCE_AUTHORING_PASS",')
    author_raw = text.encode('utf-8')
    ast.parse(author_raw)
    restored = text
    for hunk in reversed(hunks):
        n = hunk.get('occurrences', 1)
        assert restored.count(hunk['after']) == n if hunk['after'] else True
        if not hunk['after']:
            assert hunk['before'].startswith('def materialize_f24_objects(')
            marker = '\ndef main():'
            assert restored.count(marker) == 1
            restored = restored.replace(marker, hunk['before'] + marker, 1)
        else:
            restored = restored.replace(hunk['after'], hunk['before'], n)
    assert restored.encode('utf-8') == prior_raw
    before_ast = ast.parse(prior_raw)
    after_ast = ast.parse(author_raw)
    old_functions = {n.name: n for n in before_ast.body if isinstance(n, ast.FunctionDef)}
    new_functions = {n.name: n for n in after_ast.body if isinstance(n, ast.FunctionDef)}
    unchanged = []
    for name in ('pin', 'save', 'physical', 'unique_object', 'reject_constant', 'data_json',
                 'write_exact', 'leaves', 'complete_tree', 'comparison_bytes'):
        assert ast.dump(old_functions[name], include_attributes=False) == ast.dump(new_functions[name], include_attributes=False)
        unchanged.append(name)
    # The original native stage invocations and their owner result guards remain literal.
    for begin, end in [('        module("native-preseed",', '        preseed ='),
                       ('        module("native-source-prepare",', '        prepared ='),
                       ('            argv = [sys.executable,', '        assert physical(source / POLICY)')]:
        if begin.startswith('            argv'):
            continue
        original = prior_raw.decode('utf-8')
        assert text[text.index(begin):text.index(end, text.index(begin))] == original[original.index(begin):original.index(end, original.index(begin))]
    native_modules = prior_request['exact_native_modules']
    command = ['/usr/bin/python3', '-I', '-B', REMOTE + '/request/native_source_author.py',
               '--source', REMOTE + '/source', '--output', REMOTE + '/source-authoring-v1/evidence',
               '--payload-carrier', REMOTE + '/request/payload-carrier.json']
    request = {
        'schema': 'hepta.f26-static-core-policy-source-authoring.review-request.v1',
        'execution_status': 'NOT_RUN', 'repository': 'TrillionniumFoundation/Hepta',
        'base_commit': HEAD, 'base_tree': TREE,
        'before_files': payload['before_files'], 'before_bytes': payload['before_bytes'],
        'after_files': payload['after_files'], 'after_bytes': payload['after_bytes'],
        'projected_after_tree_comparison_only': payload['after_tree'],
        'expected_changed_paths': sorted(changes), 'overlay_count': len(OVERLAYS),
        'new_paths': sorted(NEW_PATHS), 'generated_path_count': 2,
        'expected_policy_comparison_only': {'path': POLICY, **changes[POLICY]['after']},
        'expected_contract_comparison_only': {'path': CONTRACT, **changes[CONTRACT]['after']},
        'expected_policy_and_contract_never_prewritten_to_source': True,
        'source_policy_generation': 'The exact new generator refresh_static_adapter_pins function runs once before the 12 source tests, inside their original 60+3 owner. It reads all 13 complete current literal records and physical source bytes. Original file_digests and original fixture._names then produce the complete current source export map and copy set. No full template renderer, assembler, VM or native producer is used for this pure-data step.',
        'hosted_export_control': 'Real original file_digests reads every declared current source; real original fixture._names computes the copy set. Preserve the full map and set; match all map values against the current complete source inventory and require both new paths. This does not generate a hosted contract or rerun Source33/977.',
        'candidate_author': pin(author_raw), 'direct_reference_author': pin(prior_raw),
        'original_author': prior_request['original_author'],
        'exact_native_modules': native_modules, 'command': command,
        'host': 'rog', 'cwd': REFERENCE,
        'idempotency_key': 'hia-f26-static-core-policy-source-authoring-a0c846c577cc-v1',
        'new_owned_root': REMOTE, 'new_worktree': REMOTE + '/source',
        'reference_worktree': REFERENCE, 'worktree_create_only': True,
        'base_materialization': 'New detached worktree directly from the already complete clean exact F25 canonical commit. No pack import, network fetch, reference-source edit or ref update.',
        'reference_complete_bytes_and_nine_stamps_before_after_required': True,
        'reference_and_new_source_posix_mode_profile': {'100644': '0644', '100755': '0755'},
        'evidence': REMOTE + '/source-authoring-v1/evidence',
        'payload_decoded': pin(payload_raw), 'payload_compressed': pin(compressed),
        'payload_carrier': pin(carrier_raw),
        'transport_files': {'native_source_author.py': pin(author_raw), 'payload-carrier.json': pin(carrier_raw)},
        'initial_root_count': 7, 'native_source_count': 1897,
        'native_source_bytes_expected': 343429870, 'native_contract_source_identity_count': 1896,
        'qualification_phase_count': 60, 'qualification_nodes': 479882,
        'original_native_invocation_seconds': 30, 'original_prepare_host_invocation_seconds': 120,
        'original_prepare_calls': 9, 'original_authoring_overall_job_seconds': 1200,
        'stages': [
            {'label': 'static-core-policy-source-controls', 'module': 'unittest',
             'args': ['tests.test_hia_core_static_policy', '-v'],
             'prelude': 'tools.generate_hia_core_edit_templates.refresh_static_adapter_pins()',
             'qualification_seconds': 60, 'cleanup_seconds': 3},
            {'label': 'native-preseed', 'module': 'tools.hia_native_cold_preseed',
             'qualification_seconds': 180, 'cleanup_seconds': 3},
            {'label': 'native-source-prepare', 'module': 'tools.hia_native_cold_prepare',
             'qualification_seconds': 180, 'cleanup_seconds': 3}],
        'preserved_f25_paths': payload['preserved_f25_paths'],
        'all_original_seven_root_bytes_preserved': True,
        'development_plan_artifacts': prior_request['development_plan_artifacts'],
        'host_authoring_tmpdir': REMOTE + '/source-authoring-v1/evidence/host-tmp',
        'host_tmpdir_reason': prior_request['host_tmpdir_reason'],
        'tmpdir_scope': prior_request['tmpdir_scope'],
        'storage_observation': prior_request['storage_observation'],
        'source_control_evidence': {'data_commit': '451e14fe2926c2278438f9e9912a5d02e8d6ed3d',
                                    'index_blob': 'd07bae75556506a340346e8752ced632e9614a95',
                                    'root_review_blob': 'e9e9a63bdf02f1361019bc0ddb39d86ad2285807',
                                    'old_refusal_tests': 1, 'candidate_tests_passed': 12,
                                    'scope': 'source and data; no native qualification',
                                    'hosted_export_source_review': pin((BASE / 'hosted-export-review.json').read_bytes())},
        'actual_fixed_original_failure': {'job_id': '1a240feb82f-e37d-97d0',
                                          'step': 11, 'original_status': 'FAILURE_RC18',
                                          'failure_memfd_wire_captured': False,
                                          'cause_scope': 'Complete static row mismatch independently established; no at-failure branch trace claimed.'},
        'qualification_claims': {'whole_cold': False, 'whole_native_delivery': False,
                                 'installed': False, 'original_failed_gates_relabelled': False},
        'scope_excludes': ['the rejected new Worker43 observer experiment',
                           'the rejected dynamic write-address/alias experiment',
                           'production activation', 'product ref publication',
                           'whole cold or original-five execution'],
        'requires_root_source_review_before_launch': True,
        'retention': prior_request['retention'][:-1] + [
            'complete 8600-file reference bytes identities and nine-field POSIX stamps before/after',
            'complete six changed source before/after bytes, including the two generated comparison-only paths',
            'complete actual original file_digests map and original hosted fixture copy-name set'],
    }
    for name, raw in [('payload.json', payload_raw), ('payload-carrier.json', carrier_raw),
                      ('native_source_author.py', author_raw), ('REQUEST.json', encoded(request)),
                      ('author-forward.diff', ''.join(difflib.unified_diff(prior_raw.decode().splitlines(True), text.splitlines(True), fromfile='exact-F25-author-dff464', tofile='F26-native-source-author')).encode()),
                      ('author-inverse.diff', ''.join(difflib.unified_diff(text.splitlines(True), prior_raw.decode().splitlines(True), fromfile='F26-native-source-author', tofile='exact-F25-author-dff464')).encode()),
                      ('author-exact-replacements.json', encoded(hunks))]:
        write(name, raw)
    audit = {'schema': 'hepta.f26-static-core-policy.author-source-audit.v1',
             'reference_author': pin(prior_raw), 'candidate_author': pin(author_raw),
             'hunk_count': len(hunks), 'whole_inverse_byte_equal': True,
             'unchanged_original_function_ast': unchanged,
             'original_native_stage_calls_literal_equal': True,
             'payload_full_decompression_equal': True, 'payload': pin(payload_raw),
             'carrier': pin(carrier_raw), 'request': pin(encoded(request)),
             'candidate_source_review': pin((BASE / 'source-review-v2.json').read_bytes()),
             'native_executed': False, 'source_tests_repeated': False,
             'product_frozen': False, 'expected_contract_native_generated': False}
    write('source-audit.json', encoded(audit))
    print(json.dumps(audit, sort_keys=True))


if __name__ == '__main__':
    main()
