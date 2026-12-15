"""Read fixed source as data and retain the reviewed HEAD/write relations."""
from pathlib import Path
import ast
import hashlib
import json
import re

BASE = Path(__file__).resolve().parent
INPUTS = BASE / 'head-flow-inputs'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


expected = json.loads((BASE / 'HEAD_FLOW_INPUT_PINS.json').read_bytes())
texts = {}
scan = {}
for name, want in expected.items():
    raw = (INPUTS / name).read_bytes()
    assert pin(raw) == want, name
    text = raw.decode()
    texts[name] = text
    if not name.endswith('.py'):
        continue
    tree = ast.parse(text)
    functions = [(n.lineno, n.end_lineno, n.name) for n in ast.walk(tree)
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    record = {'pin': want, 'identity_text_sites': [], 'write_calls': []}
    for i, line in enumerate(text.splitlines(), 1):
        if re.search(r'\bHEAD\b|rev-parse|GITHUB_|base_commit|source_head|git_commit', line):
            record['identity_text_sites'].append({'line': i, 'text': line})
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ('write_bytes', 'write_text'):
            owner = [item for item in functions if item[0] <= node.lineno <= item[1]]
            record['write_calls'].append({'line': node.lineno,
                'function': min(owner, key=lambda x: x[1] - x[0])[2] if owner else '<module>',
                'expression': ast.get_source_segment(text, node)})
    scan[name] = record

prepare = texts['tools/hia_native_cold_prepare.py']
prep_tree = ast.parse(prepare)
head_loads = sorted(n.lineno for n in ast.walk(prep_tree)
                    if isinstance(n, ast.Name) and n.id == 'head' and isinstance(n.ctx, ast.Load))
assert head_loads == [49, 49, 53], head_loads
assert '"base_commit": head' in prepare
assert 'module("release-source-dependencies", "tools.hia_native_release_dependencies", ["--check-source-files"])' in prepare
assert 'if name != CONTRACT_PATH' in prepare
assert '"source_identity"]["files"] == {}' in prepare
assert 'json.loads(native_contract, object_pairs_hook=_object) == expected' in prepare
assert '(source / CONTRACT_PATH).write_bytes(native_contract)' in prepare
assert 'wire = b"HIASCG01" + struct.pack("<3Q", len(metadata_raw), len(inventory), 0) + metadata_raw + inventory' in prepare
metadata = json.loads(texts['docs/HIA_NATIVE_SELFHOST_METADATA.json'])
assert metadata['source_identity']['files'] == {}
assert '307db4c5cc79d931f86914a502f2dde0895095b8' not in texts['docs/HIA_NATIVE_SELFHOST_METADATA.json']
historical_fields = []


def historical(value, path=''):
    if isinstance(value, dict):
        for key, item in value.items():
            here = path + '/' + key
            if re.search(r'(^|_)(head|commit|revision)$', key, re.I):
                historical_fields.append({'field': here, 'value': item})
            historical(item, here)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            historical(item, path + '/' + str(i))


historical(metadata)
peer_raw = (BASE / 'HEAD_FLOW_PEER_REVIEW.json').read_bytes()
peer = json.loads(peer_raw)
assert pin(peer_raw)['git_blob'] == '3db1054b7538b14cb79b5b4973535ac67a44fcf8'
assert peer['scope']['native_executed'] is False

report = {
    'schema': 'hepta.audit.final-normal-current-head-dataflow.v1',
    'status': 'NO_CURRENT_HEAD_CONTENT_EDGE_IN_REVIEWED_PRESEED_AND_NORMAL_WRITERS',
    'source': '307db4c5cc79d931f86914a502f2dde0895095b8',
    'scope': {'files_read_in_full': len(expected), 'bytes_read': sum(p['bytes'] for p in expected.values()),
              'product_imported': False, 'tests_executed': False, 'native_executed': False,
              'future_composed_source_reviewed': False,
              'proof_scope': 'Actual current Git HEAD flow and concrete writer edges in the fixed source; not a general interpreter equivalence proof.'},
    'source_pins': expected,
    'current_head_read_and_use': [
        {'path': 'tools/hia_native_cold_preseed.py', 'consumer': 'load_current_owner_helper',
         'use': 'Read actual HEAD; select complete helper Git blob, compare actual file/capture, require HEAD stability; return helper metadata separately from derive function.'},
        {'path': 'tools/hia_native_cold_preseed.py', 'consumer': 'Builder.construct',
         'use': 'Invoke actual owner deriver first; only afterward add helper_git_blob and helper_source_head to the external derivation report.'},
        {'path': 'tools/hia_native_cold_prepare.py', 'load_lines': head_loads,
         'use': 'head is compared with --base and stored as report.base_commit. It is not a module argument, HIA input, contract frame field or tracked writer input.'},
    ],
    'outside_tracked_source_writes': [
        {'path': 'PRESEED/report.json', 'fields': ['current_root_derivations.hia-cold-process-owner.helper_source_head',
                                                 'current_root_derivations.hia-cold-process-owner.helper_git_blob'],
         'contains_current_head': True},
        {'path': 'PREPARATION/report.json', 'fields': ['base_commit'], 'contains_current_head': True},
        {'path': 'EVIDENCE/RESULT.json', 'fields': ['source_head', 'before_source_tree', 'state_before', 'prepared_tree'],
         'contains_current_head': True},
        {'path': 'EVIDENCE/SOURCE_BEFORE.commit and SOURCE_AFTER.commit',
         'fields': ['complete actual raw Git commit'], 'contains_current_head': True},
        {'path': 'PRESEED/current-bootstrap and PRESEED/products',
         'fields': ['actual policies, native compiled products and packer frames'], 'contains_current_head_from_derivation': False},
    ],
    'tracked_writer_relations': [
        {'entry': 'release-source-dependencies', 'path': 'tools/hia_native_release_dependencies.py',
         'actual_argv_mode': '--check-source-files without --write',
         'write_behavior': 'No authority or cold-files write in this invocation; synchronize_authorities is not selected.'},
        {'entry': 'release-stage-recipes', 'path': 'tools/generate_hia_release_stage_recipes.py',
         'write_behavior': 'Recipe.binary outputs are written to each declared source path. Inputs are actual role tables, fixed builder data and relative source names; no current Git HEAD read.'},
        {'entry': 'worker-native-authority', 'path': 'tools/generate_hia_native_worker_sources.py',
         'write_behavior': 'Preserved eleven-module order plus legacy Page case; inputs are the exact authority bytes, static module data, current source bytes and retained construction evidence. No HEAD argument is passed.',
         'ndu_history_boundary': 'The composition selector checks an explicitly fixed OBSERVED_HEAD in original retained evidence. It neither discovers the current Git HEAD nor overwrites that old evidence.'},
        {'entry': 'source-qualification-phases', 'path': 'tools/generate_hia_cold_source_phase_plans.py',
         'writes': ['examples/hia_bootstrap/cold_plans/{base,reference-names,reference-core,reference-exports,original-exports,modified-exports}.{hiacases,json}',
                    'docs/HIA_COLD_PLAN_CATALOG.json', 'docs/HIA_NATIVE_SELFHOST_METADATA.json'],
         'write_behavior': 'Compose six plans from actual source/cases, update exactly their complete catalog rows, and serialize metadata. Current HEAD is absent from the composer inputs.'},
        {'entry': 'normal two-pass recipe authoring', 'paths': ['tools/generate_hia_cold_toolchain_build.py',
                                                              'tools/generate_hia_cold_source_bootstrap.py'],
         'writes': ['original AUTHORITY, RECIPE, POST_RECIPE and selected BUNDLE_RECIPE paths',
                    'examples/hia_bootstrap/cold_build_plans/build-plan.json',
                    'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
                    'every plan declared by those seven plus one stage authors'],
         'write_behavior': 'Actual relative source names, plan bytes, counts and bindings are encoded; the original repeat verifies full bytes equal. Git HEAD is not read or encoded.'},
        {'entry': 'normal direct tracked writers', 'path': 'tools/hia_native_cold_prepare.py',
         'writes': ['docs/HIA_COLD_NATIVE_SOURCE_FILES.json',
                    'examples/hia_bootstrap/cold_report_admit.hepta',
                    'examples/hia_bootstrap/source_release_cold_admit.hepta'],
         'write_behavior': 'The explicit authority path set and actual catalog/metadata feed these fixed serializers; head is not referenced.'},
        {'entry': 'native-contract-producer', 'path': 'tools/hia_native_cold_prepare.py',
         'write': 'docs/HIA_SELFHOST_CORE_SUPPORT.json',
         'wire': 'HIASCG01 + lengths + actual metadata bytes + HIASPI01 path/hash inventory',
         'write_behavior': 'metadata.source_identity.files must be empty. The expected output copies metadata and binds current file digests while excluding the contract itself. Native stdout must parse exactly to that expected value; the fixed native producer receives no HEAD field or HEAD argument.'},
        {'entry': 'last six checks', 'write_behavior': 'worker-native-authority-check, two admission --check calls, recipes --check, phase --check and contract --check enforce actual generated bytes. None may update a HEAD field in tracked content.'},
    ],
    'metadata_fixed_historical_identity_fields': historical_fields,
    'metadata_historical_identity_explanation': 'These are fixed retained provenance values in actual source metadata, not reads of the current Git commit. They are preserved.',
    'owner_peer_review': pin(peer_raw),
    'conclusion': 'Changing only Git HEAD, while leaving the admitted complete source bytes and fixed historical inputs unchanged, does not create a tracked HIA/contract content change through the reviewed HEAD flow. Fresh report identities still change and are required by the existing same-HEAD consumer.',
    'limits': ['The final common source is not yet frozen. Any changed producer in this reviewed list must be compared before binding its source gate.',
               'This read does not claim all arbitrary source edits converge. Actual normal prepare still records every change and checks two-pass plan determinism.',
               'The new package data author is a separate earlier source-only stage; its input-commit relation is not relabeled as a completed 61/11 result.'],
}
(BASE / 'HEAD_FLOW_SOURCE_SCAN.json').write_text(json.dumps(scan, indent=2) + '\n')
(BASE / 'HEAD_FLOW_REVIEW.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'source_files': len(expected), 'source_bytes': sum(p['bytes'] for p in expected.values()),
                  'review': pin((BASE / 'HEAD_FLOW_REVIEW.json').read_bytes()),
                  'scan': pin((BASE / 'HEAD_FLOW_SOURCE_SCAN.json').read_bytes())}, indent=2))
