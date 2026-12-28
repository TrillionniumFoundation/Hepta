"""Build the explicitly selected HIA JSON candidate with a qualified native image.

Consumes a flat compiler from a completed cold run of the current complete
source contract; does not synthesize successors with Python or activate a
service. The output manifest is an operator-local trusted code selection, not
a proof of all-input equivalence or a release promotion.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))


def current_sources():
    from tools.hia_selfhost_contract import CONTRACT_PATH, validate_contract
    contract = validate_contract()
    return {**contract['source_identity']['files'],
            CONTRACT_PATH: sha256((ROOT / CONTRACT_PATH).read_bytes()).hexdigest()}


def admit_cold_build(compiler_bytes: bytes, cold_bytes: bytes):
    """Admit frozen build inputs without creating directories or artifacts.

    Outer application builders use this same gate before creating their parent
    output. They retain their own input readback and recheck the returned full
    source map before publishing executable bytes.
    """
    from tools.hia_selfhost_contract import PROFILE
    qualification = json.loads(cold_bytes)
    compiler_sha = sha256(compiler_bytes).hexdigest()
    required_checks = {
        'export_manifest_matches_qualification', 'isolated_python_without_site',
        'nested_full_qualification_pass', 'nested_process_exit_zero',
        'no_ancestor_git_identity', 'no_bytecode_cache_created',
        'no_inherited_home_or_python_cache', 'no_inherited_seed_or_successor_images',
        'origin_hashes_preserved', 'owned_process_tree_cleanup_confirmed',
        'source_export_hashes_preserved'}
    if (type(qualification) is not dict
            or qualification.get('schema') != 'hepta.hia.selfhost-cold-replay.v1'
            or qualification.get('profile') != PROFILE
            or qualification.get('status') != 'COLD_SELFHOST_REPLAY_PASS'
            or type(qualification.get('returncode')) is not int or qualification['returncode'] != 0
            or type(qualification.get('checks')) is not dict
            or set(qualification['checks']) != required_checks
            or any(value is not True for value in qualification['checks'].values())
            or type(qualification.get('generation_sha256')) is not list
            or len(qualification['generation_sha256']) != 3
            or any(value != compiler_sha for value in qualification['generation_sha256'])):
        raise ValueError('a completed matching native cold qualification is required')
    sources = current_sources()
    if qualification.get('source_manifest') != sources:
        raise ValueError('cold qualification source identity does not match current source')
    return sources


CANDIDATES = {'assembly-renderer': ('assembly_renderer', 'assembly-renderer'),
               'assembly-core': ('assembly_core_frontend', 'assembly-core'),
               'machine-plan': ('machine_plan', 'machine-plan'),
               'machine-encoding': ('machine_encoding', 'machine-encoding'),
               'arm64-encoding': ('arm64_encoding', 'arm64-encoding'),
               'arm64-object-container': ('arm64_object_container', 'arm64-object-container'),
               'arm64-scalar-lowering': ('arm64_scalar_lowering', 'arm64-scalar-lowering'),
               'arm64-scalar-packet': ('arm64_scalar_packet', 'arm64-scalar-packet'),
               'scalar-module-object': ('scalar_module_object', 'scalar-module-object'),
               'scalar-helper-module-object': ('scalar_helper_module_object', 'scalar-helper-module-object'),
               'scalar-helper-module-frontend': ('scalar_helper_module_frontend', 'scalar-helper-module-frontend'),
               'borrowed-module-object': ('borrowed_module_object', 'borrowed-module-object'),
               'borrowed-module-frontend': ('borrowed_module_frontend', 'borrowed-module-frontend'),
               'borrowed-module-linker': ('borrowed_module_linker', 'borrowed-module-linker'),
               'borrowed-write-module-object': ('borrowed_write_module_object', 'borrowed-write-module-object'),
               'borrowed-write-module-frontend': ('borrowed_write_module_frontend', 'borrowed-write-module-frontend'),
               'borrowed-write-module-linker': ('borrowed_write_module_linker', 'borrowed-write-module-linker'),
               'borrowed-cfg-module-object': ('borrowed_cfg_module_object', 'borrowed-cfg-module-object'),
               'borrowed-cfg-module-frontend': ('borrowed_cfg_module_frontend', 'borrowed-cfg-module-frontend'),
               'borrowed-cfg-module-linker': ('borrowed_cfg_module_linker', 'borrowed-cfg-module-linker'),
               'candidate-budget': ('candidate_budget', 'candidate-budget'),
               'agent-journal': ('agent_journal', 'agent-journal'),
               'execution-budget': ('execution_budget', 'execution-budget'),
               'retirement-state': ('retirement_state', 'retirement-state'),
               'worker-request': ('worker_request', 'worker-request'),
               'core-admission': ('core_admission', 'core-admission'),
               'composite-types': ('composite_types', 'composite-types'),
               'task-helpers': ('task_helpers', 'task-helpers'),
               'composite-function-admit': ('composite_function_admit', 'composite-function-admit'),
               'composite-function-records': ('composite_function_records', 'composite-function-records'),
               'composite-function-advanced': ('composite_function_advanced', 'composite-function-advanced'),
               'composite-function-terms': ('composite_function_terms', 'composite-function-terms'),
               'composite-function-render': ('composite_function_render', 'composite-function-render'),
               'composite-constructor-owner': ('composite_constructor_owner', 'composite-constructor-owner'),
               'composite-constructor-render': ('composite_constructor_render', 'composite-constructor-render'),
               'composite-outer-owner': ('composite_outer_owner', 'composite-outer-owner'),
               'composite-outer-render': ('composite_outer_render', 'composite-outer-render'),
               'instruction-policy': ('instruction_policy','instruction-policy'),
               'core-workspace-materialize': ('core_workspace_materialize','core-workspace-materialize'),
               'core-workspace-facts': ('core_workspace_facts','core-workspace-facts'),
               'program-shape': ('program_shape', 'program-shape'),
               'function-shape': ('function_shape', 'function-shape'),
               'capability-renaming': ('capability_renaming', 'capability-renaming'),
               'agent-slice': ('agent_slice', 'agent-slice'),
               'core-workspace-json': ('core_workspace_json', 'core-workspace-json'),
               'core-module-graph': ('core_module_graph', 'core-module-graph'),
               'preflight': ('json_preflight', 'json-preflight'),
               'decode': ('json_decode', 'json-decode'),
               'canonical': ('json_canonical', 'json-canonical'),
               'core-frontend': ('core_json_frontend', 'core-json-frontend'),
               'elf-linker': ('elf_static_linker', 'elf-linker'),
               'native-filter': ('native_filter_packer', 'native-filter'),
               'agent-snapshot': ('agent_snapshot', 'agent-snapshot'),
               'agent-snapshot-json': ('agent_snapshot_json', 'agent-snapshot-json')}


def protocol_version(candidate):
    version = '2' if candidate in ('agent-journal', 'machine-encoding', 'scalar-helper-module-object',
        'borrowed-write-module-object', 'borrowed-write-module-frontend', 'borrowed-write-module-linker') else '1'
    if candidate in ('borrowed-cfg-module-object', 'borrowed-cfg-module-frontend', 'borrowed-cfg-module-linker'):
        version = '3'
    return version


def build(output: Path, compiler: Path, cold_report: Path, *, candidate='preflight',
          keyword_qualification: Path | None = None,
          source_builder_manifest=None, source_builder_manifest_sha256=None) -> Path:
    from tools.qualify_hia_selfhost import compile_stage
    from tools.hia_selfhost_contract import PROFILE
    if candidate not in CANDIDATES:
        raise ValueError('unknown HIA JSON candidate')
    if keyword_qualification is not None and candidate != 'core-frontend':
        raise ValueError('keyword compiler selection is limited to the Core-JSON frontend')
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('native source-builder manifest and SHA256 must be selected together')
    if source_builder_manifest is not None and keyword_qualification is not None:
        raise ValueError('keyword compiler and source-builder selections are mutually exclusive')
    source_name, protocol = CANDIDATES[candidate]
    raw = cold_report.read_bytes()
    compiler_bytes = compiler.read_bytes()
    compiler_sha = sha256(compiler_bytes).hexdigest()
    keyword = None
    if keyword_qualification is None:
        sources = admit_cold_build(compiler_bytes, raw)
    else:
        from tools.hia_keyword_compiler_admission import KeywordCompilerAdmission
        keyword = KeywordCompilerAdmission(compiler, cold_report, keyword_qualification)
        sources = keyword.sources
    source_path = ROOT / ('examples/hia_bootstrap/' + source_name + '.hepta')
    if source_path.relative_to(ROOT).as_posix() not in sources:
        raise ValueError('cold qualification source identity does not match current source')
    source = source_path.read_bytes()
    if sha256(source).hexdigest() != sources[source_path.relative_to(ROOT).as_posix()]:
        raise ValueError('native candidate source changed after contract admission')
    if keyword is not None:
        keyword.check()
    native = None
    if source_builder_manifest is not None:
        from tools.hia_candidate_native_build import CandidateBuild
        native = CandidateBuild(candidate, source_builder_manifest, source_builder_manifest_sha256,
                                compiler_bytes, raw, sources)
    output.mkdir(mode=0o700)
    if native is None:
        image, receipt = compile_stage(output, protocol, compiler, source)
        image_bytes = image.read_bytes()
    else:
        image = output / (protocol + '.image.bin')
        image_bytes = native.construct(output, compiler_bytes, source)
        receipt = native.receipt

    def recheck():
        if (source_path.read_bytes() != source or compiler.read_bytes() != compiler_bytes
                or cold_report.read_bytes() != raw or current_sources() != sources
                or (native is None and image.read_bytes() != image_bytes)):
            raise ValueError('native candidate build inputs changed')
        if keyword is not None:
            keyword.check()

    if native is None:
        recheck()
    manifest = {'schema': 'hepta.hia.' + protocol + '-native.v' + protocol_version(candidate),
                'source_sha256': sha256(source).hexdigest(), 'image_path': image.name,
                'image_sha256': sha256(image_bytes).hexdigest(), 'compiler_sha256': compiler_sha}
    path = output / 'manifest.json'
    if native is None:
        path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    report = {
        'schema': 'hepta.hia.' + protocol + '-build.v1', 'status': 'NATIVE_CANDIDATE_BUILT',
        'profile': PROFILE, 'source_manifest': sources,
        'manifest': manifest, 'cold_report_sha256': sha256(raw).hexdigest(),
        'native_compile_receipt': receipt, 'production_activated': False,
        'all_input_equivalence_proved': False, 'full_json_value_decoder_implemented': False,
        'hia_json_value_arena_implemented': candidate in ('decode', 'canonical'),
        'hia_json_canonical_wire_implemented': candidate == 'canonical',
        'hia_primitive_Core_representation_frontend': candidate == 'core-frontend',
        'hia_assembly_Core_representation_frontend': candidate == 'assembly-core',
        'hia_original_source_position_records': candidate == 'assembly-core',
        'hia_primitive_Core_assembly_presentation': candidate == 'assembly-renderer',
        'hia_workspace_JSON_graph_and_Core_materialization': candidate == 'core-workspace-json',
        'foreign_object_bridge_is_python': candidate == 'decode',
        'whole_stack_rewritten_in_hia': False}
    if keyword is not None:
        from tools.hia_keyword_compiler_admission import PROFILE as KEYWORD_PROFILE, FAMILY
        report.update(profile=KEYWORD_PROFILE, compiler_family=FAMILY,
                      keyword_bundle=keyword.provenance())
    if native is None:
        (output / 'build.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    else:
        report.update(source_builder_manifest_sha256=source_builder_manifest_sha256,
                      source_builder_image_sha256=receipt['source_builder_image_sha256'],
                      python_compile_or_manifest_fallback=False)
        try:
            native.publish(output, image_bytes, report, recheck)
        except BaseException as error:
            with (output / 'failure.json').open('x') as stream:
                json.dump({'phase': 'publication', 'status': 'FAILED', 'error_type': type(error).__name__}, stream)
            raise
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--cold-report', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--candidate', choices=sorted(CANDIDATES), default='preflight')
    parser.add_argument('--source-builder-manifest', type=Path)
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    if (args.source_builder_manifest is None) != (args.source_builder_manifest_sha256 is None):
        parser.error('native source-builder manifest and SHA256 must be selected together')
    path = build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                 candidate=args.candidate, source_builder_manifest=args.source_builder_manifest,
                 source_builder_manifest_sha256=args.source_builder_manifest_sha256)
    print(json.dumps({'status': 'NATIVE_CANDIDATE_BUILT', 'manifest': str(path)}))


if __name__ == '__main__':
    main()
