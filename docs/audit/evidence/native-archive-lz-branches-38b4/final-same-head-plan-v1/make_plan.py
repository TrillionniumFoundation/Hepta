"""Data-only execution-plan assembly. It imports no product and launches nothing."""
from pathlib import Path
import ast
import hashlib
import json

BASE = Path(__file__).resolve().parent
REPOSITORY = 'TrillionniumFoundation/Hepta'
PRODUCT_PARENT = '307db4c5cc79d931f86914a502f2dde0895095b8'


def pin(raw):
    return {
        'bytes': len(raw),
        'sha256': hashlib.sha256(raw).hexdigest(),
        'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(),
    }


def literal(path, name):
    tree = ast.parse(path.read_text())
    found = [n for n in tree.body if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    assert len(found) == 1, name
    return ast.literal_eval(found[0].value)


prior = BASE / 'inputs/prior-observer.py'
construct = BASE / 'inputs/prior-construct-observer.py'
declarations = json.loads((BASE / 'PRIOR_INPUT_DECLARATIONS.json').read_bytes())
core = json.loads((BASE / 'CORE_TRIGGER_SUMMARY.json').read_bytes())
workflow_state = json.loads((BASE / 'CORE_WORKFLOW_STATE.json').read_bytes())
assert workflow_state['id'] == 413220734 and workflow_state['state'] == 'active'
build_plan = json.loads((BASE / 'inputs/examples/hia_bootstrap/cold_build_plans/build-plan.json').read_bytes())
lines = prior.read_bytes().splitlines(keepends=True)
owner1 = b''.join(lines[557:587])
owner2 = b''.join(lines[677:707])
assert owner1 == owner2
assert pin(owner1) == {
    'bytes': 1347,
    'sha256': '70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259',
    'git_blob': hashlib.sha1(b'blob 1347\0' + owner1).hexdigest(),
}
assert len(declarations['ROOT_ROWS']) == 7
assert len(declarations['EXPECTED_SEED_SOURCES']) == 16
assert len(declarations['EXPECTED_SEED_CALLS']) == 61
assert len(declarations['EXPECTED_PRODUCTS']) == 6
assert len(declarations['EXPECTED_CALL_LABELS']) == 11
assert core['on'] == ['push', 'pull_request', 'workflow_dispatch']
assert all(j['if'] is None and j['needs'] is None for j in core['jobs']
           if j['name'] in ('source', 'native', 'cold-native-transport-candidate'))
assert len(build_plan['stages']) == 7 and build_plan['total_nodes'] == 4751
assert sum(p['flags'] == 1 for p in build_plan['publications']) == 48
assert 'examples/hia_bootstrap/cold_master_archive.hepta' not in declarations['EXPECTED_SEED_SOURCES']
assert any(b.get('source') == 'examples/hia_bootstrap/cold_master_archive.hepta'
           for b in build_plan['stages'][1]['bindings'])

inputs = {}
for label, local, ref, path in [
    ('normal_observer', 'prior-observer.py', '63e3b41204ff3f8f2bd86effbdc607e97db962db', 'observe_native_prepare.py'),
    ('normal_workflow', 'prior-workflow.yml', '63e3b41204ff3f8f2bd86effbdc607e97db962db', '.github/workflows/hia-fresh-preseed-normal.yml'),
    ('construct_observer', 'prior-construct-observer.py', 'c76226bf0c7384ac78e6195d4760e391e7bb55ff', 'observe_native_construct_export.py'),
    ('construct_workflow', 'prior-construct-workflow.yml', 'c76226bf0c7384ac78e6195d4760e391e7bb55ff', '.github/workflows/hia-construct-export-authority-entry.yml'),
    ('core_workflow', 'current-core.yml', PRODUCT_PARENT, '.github/workflows/hia-core.yml'),
    ('preseed', 'tools/hia_native_cold_preseed.py', PRODUCT_PARENT, 'tools/hia_native_cold_preseed.py'),
    ('preparation', 'tools/hia_native_cold_prepare.py', PRODUCT_PARENT, 'tools/hia_native_cold_prepare.py'),
    ('construction', 'tools/hia_native_cold_construct.py', PRODUCT_PARENT, 'tools/hia_native_cold_construct.py'),
    ('native_source_export', 'tools/hia_native_cold_export.py', PRODUCT_PARENT, 'tools/hia_native_cold_export.py'),
    ('current_canonical_selection', 'current-canonical.py', PRODUCT_PARENT, 'tools/hia_current_composition_canonical_profile.py'),
    ('canonical_bootstrap_export', 'current-bootstrap-export.py', PRODUCT_PARENT, 'tools/export_hia_native_cold_bootstrap.py'),
    ('build_plan', 'examples/hia_bootstrap/cold_build_plans/build-plan.json', PRODUCT_PARENT, 'examples/hia_bootstrap/cold_build_plans/build-plan.json'),
]:
    inputs[label] = dict(repository=REPOSITORY, commit=ref, path=path,
                         **pin((BASE / 'inputs' / local).read_bytes()))

plan = {
    'schema': 'hepta.audit.final-same-head-native-preparation-plan.v1',
    'status': 'PLAN_ONLY_FINAL_SOURCE_UNBOUND',
    'product_or_native_executed_by_this_plan': False,
    'workflow_or_ref_created_by_this_plan': False,
    'qualification_transferred': False,
    'final_source': {'head': None, 'tree': None, 'file_count': None, 'total_bytes': None,
                     'full_source_map': None, 'own_source_control_result': None},
    'lz_candidate': {
        'commit': 'edc6dd09529e20241b59c21cd8cb195228926c6c',
        'tree': 'c6c6b8c1bf5b7fdc3a60fe25d90300d2a6d38f1f',
        'parent': PRODUCT_PARENT,
        'evidence_commit': '3cb67c7caba962eba6ccc0384aff8f87448d1072',
        'evidence_prefix': 'docs/audit/evidence/native-archive-lz-branches-38b4/',
        'file_count': 11251, 'total_bytes': 704727201,
        'normal_main_original_seconds': 2.806002463,
        'normal_main_candidate_seconds': 3.462803501,
        'full_candidate_qualification': False,
        'normal_main_scope': 'Actual complete module main with its real imports in an exact partial source closure; registration-only edits occurred afterward.',
        'changed_paths': [
            'tools/generate_hia_cold_master_archive.py',
            'tools/hia_cold_archive_lz_branches.py',
            'examples/hia_bootstrap/cold_master_archive.hepta',
            'tools/hia_selfhost_contract.py', 'MANIFEST.in'],
        'new_registered_paths': ['tools/hia_cold_archive_lz_branches.py'],
        'native_authority_input_change': ['examples/hia_bootstrap/cold_master_archive.hepta'],
        'preseed_16_input_changes_from_this_patch': [],
        'actual_consumer': {'stage_id': 1, 'stage_name': 'orchestration',
                           'publication': 'roots/artifact-001-archive'},
        'packer_unchanged': {'path': 'examples/hia_bootstrap/cold_master_archive_packer.hepta',
                            'bytes': 21669, 'git_blob': 'fccd763a77087d5d0af587774e15a935ec834582'},
    },
    'original_inputs': inputs,
    'root_transport': literal(prior, 'BOUND_INPUTS')['root_transport'],
    'original_root_receipt': {
        'bytes': 2059, 'git_blob': '2254b7c3c626ee9773fbf4d17011c5b9e41787d5',
        'sha256': 'be2029ae3dc8301a852db910ba4ef02b0424951941fc6f2a8464c4ecb321258e',
        'treatment': 'Preserve complete original bytes; derive only reversible physical path locators for all seven complete original files.'},
    'original_declarations': declarations,
    'environment': {
        'runner': 'ubuntu-24.04', 'python': '3.12.12',
        'dependencies': ['jsonschema==4.26.0', 'setuptools==78.1.1', 'z3-solver==4.15.4.0'],
        'actual_cpu_affinity': 'One CPU selected from the actual available set and recorded; no claim of original CPU24.',
        'nice': 10, 'cpu_quota_changed': False, 'memory_limit_added': False,
        'private_tmpdir': True, 'product_runner_evidence_venv_separate': True,
        'construction_execution_observer': '/usr/bin/strace',
        'preserve_artifacts_on_failure': True, 'retention_days': 30,
        'source_gate_timeout_or_coverage_changed': False,
    },
    'stages': [
        {'name': 'fresh-preseed', 'original_run': 49527365936,
         'argv': ['PYTHON', '-B', '-m', 'tools.hia_native_cold_preseed', '--source', 'SOURCE',
                  '--output', 'PRESEED', '--root-receipt', 'PROJECTED_ORIGINAL_ROOT_RECEIPT'],
         'native_calls': 61, 'source_inputs': 16, 'products': 6,
         'per_native_call_seconds': 30, 'outer_seconds': 600,
         'term_seconds': 3, 'kill_seconds': 3, 'owner_block': pin(owner1),
         'actual_execution_required': True,
         'postflight': 'All current source bytes, modes, complete physical map, HEAD and index unchanged; complete calls, initial/current roots, owner source-head and all actual product bytes retained.'},
        {'name': 'normal-preparation', 'original_run': 49527365936,
         'argv': ['PYTHON', '-B', '-m', 'tools.hia_native_cold_prepare', '--source', 'SOURCE',
                  '--base', 'FINAL_HEAD', '--preseed', 'PRESEED', '--output', 'PREPARATION',
                  '--ndu-profile', 'current-composition-ndu-v1',
                  '--source-phase-profile', 'current-source-length-frame-v1',
                  '--qualification-factory-profile', 'current-word-factory-v1'],
         'ordered_calls': declarations['EXPECTED_CALL_LABELS'],
         'host_module_seconds': 120, 'native_contract_producer_seconds': 30,
         'outer_seconds': 600, 'term_seconds': 3, 'kill_seconds': 3, 'owner_block': pin(owner2),
         'source_count': 1913, 'phase_count': 60, 'actual_execution_required': True,
         'postflight': 'Record the full actual source delta and all writer outputs; captured pins remain exact and only physical_identity_required=True items require unchanged physical stamps. The complete preseed physical map remains separately exact.',
         'changed_paths_are_not_preselected_by_an_expected_count': True},
        {'name': 'seven-stage-construction', 'original_run': 49538392332,
         'argv': ['PYTHON', '-B', '-m', 'tools.hia_native_cold_construct', '--source', 'SOURCE',
                  '--head', 'FINAL_HEAD', '--preparation', 'PREPARATION',
                  '--preseed', 'PRESEED', '--output', 'BUILD'],
         'outer_call_seconds': 480, 'internal_observer_seconds': 360,
         'native_seconds': 180, 'native_cleanup_seconds': 3, 'each_packer_seconds': 30,
         'source_count': 1913, 'stage_count': 7, 'expected_current_nodes': 4751,
         'expected_current_installed_products': 48,
         'actual_execution_required': True,
         'postflight': 'Original HIATBOK1/HIACOR01, source/tool manifests, every product bytes/mode, all seven journals and the native execution trace. Counts remain the closed current domain, and any final plan difference requires an explicit reviewed relation.'},
        {'name': 'native-source-export', 'original_run': 49538392332,
         'argv': ['PYTHON', '-B', '-m', 'tools.hia_native_cold_export', '--source', 'SOURCE',
                  '--build', 'BUILD', '--preparation', 'PREPARATION', '--output', 'EXPORT'],
         'outer_call_seconds': 180, 'each_native_mode_seconds': 60, 'modes': [0, 1],
         'source_count': 1913, 'actual_execution_required': True,
         'postflight': 'Every exported filename/byte/mode must equal the actual current HIASXM and source manifest; no report-head relabeling or product substitution.'},
    ],
    'identity_lifecycle': {
        'strict_current_canonical_requirements': [
            'preseed.current_root_derivations.hia-cold-process-owner.helper_source_head == final current HEAD',
            'build.source_head == final current HEAD',
            'preparation.base_commit == final current HEAD',
            'preparation.changed_sources == [] and changed_development_artifacts == []',
            'Every current file and named report/product byte must match the actual final capture.'
        ],
        'if_first_normal_prepare_changes_source':
            'Freeze those actual normal outputs as a distinct generated-source successor. The old run remains an authoring result bound to its own input HEAD. A fresh same-source preseed and unchanged normal preparation on that successor is required by the existing strict canonical reader before canonical qualification; it is not obtained by editing report identities. No automatic repeat is dispatched by this plan.',
        'raw_construct_distinction':
            'The existing raw construct/export observer legitimately supports the prior authoring source -> actual prepared successor relation and has its own HEAD. That result alone does not satisfy the stricter canonical same-HEAD/zero-delta requirement.',
        'contract_writer': {
            'path': 'tools/generate_hia_selfhost_contract.py',
            'git_blob': 'f6da215967fe8ee310778fb4a89ab92213a53724',
            'rule': 'The hosted generator refuses to overwrite an existing native contract. Use the original native inventory/contract producer through normal preparation; do not prefill a contract or alter the guard.'},
    },
    'automatic_ci': {
        'observed_source': PRODUCT_PARENT, 'same_in_lz_candidate': True,
        'core_workflow': inputs['core_workflow'],
        'events': core['on'], 'push_branch_filter': None, 'push_path_filter': None,
        'official_workflow_state': {'id': workflow_state['id'], 'state': workflow_state['state'],
                                    'original': pin((BASE / 'CORE_WORKFLOW_STATE.json').read_bytes())},
        'unconditional_jobs': [j['name'] for j in core['jobs'] if j['if'] is None and j['needs'] is None],
        'answer': 'A push of a branch containing this full source workflow automatically starts Core source/native/cold-transport jobs, and the extended chain. Opening a PR is not required.',
        'controlled_original_route': 'Keep the runner as an explicitly separate two-file tree with only its single-branch push workflow. Check out the complete product by exact commit into another directory. Publishing a code commit object without moving a product ref does not itself create a push event.',
        'final_composed_workflow_must_be_rechecked': True,
        'existing_workflows_are_not_removed_or_weakened': True,
    },
    'remaining_bindings': [
        'Root final composed commit/tree/full path-mode-size-Git/SHA map and installed fixed native profile.',
        'Actual final-source source-control result and its complete original artifact, without inheriting old32/45/52/19 qualification.',
        'Reviewed observer literal delta for the final source plus actual fixed input pins; no runnable new ref yet.',
        'Actual new preseed/preparation outputs and source delta, followed by explicit final-head settlement for canonical if needed.',
        'Actual seven-stage/export results before a separate original fullcold/post/canonical chain; old fullcold180s failure remains unchanged.'
    ],
    'out_of_scope': ['additional installed-entry fixture', 'new timeout or capacity',
                     'native fullcold replay before a changed final source is fixed',
                     'turning the old same-byte products into current-HEAD qualification'],
}
(BASE / 'NEXT_NORMAL_CHAIN_PLAN.json').write_text(json.dumps(plan, indent=2, ensure_ascii=False) + '\n')
(BASE / 'PLAN_INPUT_PINS.json').write_text(json.dumps(inputs, indent=2) + '\n')
(BASE / 'PLAN_READBACK.json').write_text(json.dumps({
    'schema': 'hepta.audit.same-head-plan-data-readback.v1',
    'status': 'PASS_DATA_ONLY', 'product_imported': False, 'native_executed': False,
    'plan': pin((BASE / 'NEXT_NORMAL_CHAIN_PLAN.json').read_bytes()),
    'inputs': pin((BASE / 'PLAN_INPUT_PINS.json').read_bytes()),
    'original_owner_blocks_identical': True, 'original_owner_block': pin(owner1),
    'counts': {'roots': 7, 'seed_inputs': 16, 'seed_calls': 61, 'seed_products': 6,
               'normal_calls': 11, 'stages': 7, 'nodes': 4751, 'installed_products': 48},
    'lz_archive_is_not_a_preseed_input': True,
    'lz_archive_is_stage1_actual_input': True,
    'full_candidate_push_triggers_core': True,
}, indent=2) + '\n')
print(json.dumps({name: pin((BASE / name).read_bytes()) for name in
                 ('NEXT_NORMAL_CHAIN_PLAN.json', 'PLAN_INPUT_PINS.json', 'PLAN_READBACK.json')}, indent=2))
