"""Exercise the existing selection owners and composed consumers without changing defaults."""
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from matrix import builder, inputs, need, pin, read
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_scalar_module_object_native import ModuleImageSelection
from tests.test_hia_core_json_frontend_native import small_program, wire
from tests.test_hia_elf_linker import frame
from tools import build_hia_elf_linker as linker

DIRECT = {
    'agent-journal': ('hia_agent_journal_native', 'installed_agent_journal'),
    'agent-slice': ('hia_agent_slice_native', 'installed_agent_slice'),
    'agent-snapshot': ('hia_agent_snapshot_native', 'installed_snapshot'),
    'agent-snapshot-json': ('hia_agent_snapshot_json_native', 'installed_snapshot_json'),
    'arm64-encoding': ('hia_arm64_encoding_native', 'installed_arm64_encoding'),
    'arm64-object-container': ('hia_arm64_object_container_native', 'installed_arm64_object_container'),
    'arm64-scalar-lowering': ('hia_arm64_scalar_lowering_native', 'installed_arm64_scalar_lowering'),
    'arm64-scalar-packet': ('hia_arm64_scalar_packet_native', 'installed_arm64_scalar_packet'),
    'assembly-core': ('hia_assembly_core_native', 'installed_frontend'),
    'assembly-renderer': ('hia_assembly_renderer_native', 'installed_renderer'),
    'canonical': ('hia_json_canonical_native', 'installed_canonicalizer'),
    'capability-renaming': ('hia_capability_renaming_native', 'installed_capability_renaming'),
    'composite-types': ('hia_composite_types_native', 'installed_composite_types'),
    'core-admission': ('hia_core_admission_native', 'installed_core_admission'),
    'core-frontend': ('hia_core_json_frontend_native', 'installed_frontend'),
    'core-module-graph': ('hia_core_module_graph_native', 'installed_module_graph'),
    'core-workspace-facts': ('hia_core_workspace_facts_native', 'installed_workspace_facts'),
    'core-workspace-json': ('hia_core_workspace_json_native', 'installed_workspace_json'),
    'core-workspace-materialize': ('hia_core_workspace_materialize_native', 'installed_materializer'),
    'decode': ('hia_json_decode_native', 'installed_decoder'),
    'function-shape': ('hia_function_shape_native', 'installed_function_shape'),
    'instruction-policy': ('hia_instruction_policy_native', 'installed_instruction_policy'),
    'machine-encoding': ('hia_machine_encoding_native', 'installed_machine_encoding'),
    'machine-plan': ('hia_machine_plan_native', 'installed_machine_plan'),
    'preflight': ('hia_json_preflight_native', 'installed_preflight'),
    'program-shape': ('hia_program_shape_native', 'installed_program_shape'),
    'retirement-state': ('hia_retirement_state_native', 'installed_retirement_state'),
    'task-helpers': ('hia_task_helpers_native', 'installed_task_helpers'),
    'worker-request': ('hia_worker_request_native', 'installed_worker_request'),
}

def main(work):
    compiler, cold, options = inputs(work)
    base = work / 'selected'
    dest = work / 'consumer'
    dest.mkdir(mode=0o700)
    owners = {}
    products = {}

    def admit(key, owner, native):
        need(key not in owners and native.image_sha256 == read(base / key / 'manifest.json')['image_sha256'],
             'different loaded image ' + key)
        owners[key] = owner
        products[key] = native

    for key, (module, entry) in DIRECT.items():
        method = getattr(import_module('hepta.' + module), entry)
        admit(key, entry, method(str(base / key / 'manifest.json')))
    for prefix in ('candidate', 'execution'):
        key = prefix + '-budget'
        module = import_module('hepta.hia_' + prefix + '_budget_native')
        method = getattr(module, 'selected_' + prefix + '_budget')
        with patch.dict(os.environ, {module.SELECTOR: str(base / key / 'manifest.json')}):
            loaded = method()
            admit(key, method.__name__, loaded[0] if prefix == 'candidate' else loaded)
    for key, role in (('scalar-helper-module-frontend', 'helper-module-frontend'),
                      ('scalar-helper-module-object', 'helper-object'), ('scalar-module-object', 'object'),
                      ('elf-linker', 'linker')):
        path = base / key / 'manifest.json'
        selection = ModuleImageSelection(role, str(path), pin(path))
        selection.check()
        admit(key, 'ModuleImageSelection', selection.native)
    for suffix, group, prefix in (('module', 'Borrowed', 'borrowed'), ('cfg', 'BorrowedCfg', 'borrowed-cfg'),
                                  ('write', 'BorrowedWrite', 'borrowed-write')):
        module = import_module('hepta.hia_borrowed_' + suffix + '_native')
        loader = getattr(module, group + 'ImageSelection')
        for role in ('frontend', 'object', 'linker'):
            key = prefix + '-module-' + role
            path = base / key / 'manifest.json'
            selection = loader(key if role == 'frontend' else prefix + '-' + role, str(path), pin(path))
            selection.check()
            admit(key, loader.__name__, selection.native)
    limit = {'max_nodes': 128, 'max_depth': 32}
    data = b'{"z":true,"a":[1,"\\u00e9",null]}'
    need(products['preflight'].status(data, **limit) == 0
         and products['decode'].decode(data, **limit) == json.loads(data)
         and products['canonical'].canonicalize(data, **limit) == b'{"a":[1,"\xc3\xa9",null],"z":true}'
         and products['core-frontend'].render(wire(small_program()), **limit) == render_assembly(small_program()).encode(),
         'selected positive JSON behavior')
    bad = b'{"x":1,"\\u0078":2}'
    need(products['preflight'].status(bad, **limit) == 4, 'duplicate key accepted')
    for role, operation in (('canonical', 'canonicalize'), ('decode', 'decode'), ('core-frontend', 'render')):
        try:
            getattr(products[role], operation)(bad, **limit)
        except ValueError:
            continue
        raise ValueError('unexpected acceptance ' + role)

    actual = builder.build
    selected = []

    def selected_build(*args, candidate):
        with patch('tools.qualify_hia_selfhost.compile_stage', side_effect=AssertionError('host compilation')):
            path = actual(*args, candidate=candidate, **options)
        expected = base / candidate / 'manifest.json'
        need(path.read_bytes() == expected.read_bytes()
             and read(path.parent / 'build.json')['source_builder_manifest_sha256']
             == options['source_builder_manifest_sha256'], 'unselected component ' + candidate)
        selected.append(candidate)
        return path

    bundles = {}
    with patch.object(builder, 'build', selected_build), patch.object(linker, 'build_application', selected_build):
        for name in ('functions', 'constructor', 'outer'):
            module = import_module('tools.build_hia_composite_' + name)
            old = len(selected)
            path = module.build(dest / name, compiler, cold)
            load = 'installed_composite_' + name
            loaded = getattr(import_module('hepta.hia_composite_' + name + '_native'), load)(str(path))
            need(loaded is not None, 'no composite bundle loaded')
            bundles[name] = pin(path)
            for key in selected[old:]:
                need(key not in owners, 'repeated role')
                owners[key] = load
        executable = linker.build(dest / 'linker', compiler, cold)
    owners['native-filter'] = 'build_hia_elf_linker'
    need(len(selected) == len(set(selected)) == 11 and set(owners) == set(builder.CANDIDATES),
         'missing consumer')
    obj = dest / 'entry.o'
    subprocess.run(['cc', '-c', '-fno-pic', '-fno-asynchronous-unwind-tables', '-fno-stack-protector',
                    '-x', 'c', '-', '-o', str(obj)], input=b'unsigned long long entry(void){return 37;}\n',
                   timeout=10, check=True, capture_output=True)
    def execute(path, data):
        return subprocess.run([str(path)], input=data, timeout=5, capture_output=True, env={'PATH': ''})

    linked = execute(executable, frame([obj.read_bytes()]))
    need(linked.returncode == 0 and linked.stdout.startswith(b'\x7fELF') and not linked.stderr, 'link failure')
    program = dest / 'linked'
    program.write_bytes(linked.stdout)
    program.chmod(0o700)
    actual = execute(program, b'')
    bad = execute(executable, b'bad')
    need((actual.returncode, actual.stdout, actual.stderr) == (37, b'', b'')
         and (bad.returncode, bad.stdout, bad.stderr) == (2, b'', b''), 'ELF behavior')
    print(json.dumps({'status': 'PASS', 'schema': 'hepta.hia.native-candidate-consumers.v1',
                      'admissions_or_build_consumers': owners, 'composed_build_calls': selected,
                      'loaded_directly': len(products), 'bundle_manifest_sha256': bundles,
                      'elf_linker_sha256': pin(executable), 'linked_program_exit': actual.returncode,
                      'malformed_link_exit': bad.returncode, 'json_positive': 4, 'json_negative': 4,
                      'consumer_fixtures_supply_explicit_selection': True, 'default_changed': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
