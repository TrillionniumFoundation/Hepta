"""Prepare an explicit experimental compiler selector; no project import or native call."""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import stat

G = Path('/tmp/hia-generic-budgeted-core-001')
OUT = G / 'inline-ordinary-v1'
SOURCE = OUT / 'source'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def write(path, raw, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(mode)


def main():
    OUT.mkdir(mode=0o700)
    SOURCE.mkdir(mode=0o700)
    config = json.loads((G / 'inline-native-v1/observation/INPUTS.json').read_bytes())
    for relative, expected in config['source_files'].items():
        path = Path(config['source_root']) / relative
        raw = path.read_bytes()
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256', 'git_blob')}
        assert stat.S_IMODE(path.stat().st_mode) == expected['mode']
        write(SOURCE / relative, raw, expected['mode'])
    original = (G / 'ordinary-planning-v2/hia_generic_budgeted_capacity_experiment.py').read_text()
    successor = original
    replacements = []

    def replace(before, after):
        nonlocal successor
        assert successor.count(before) == 1, (before, successor.count(before))
        successor = successor.replace(before, after, 1)
        replacements.append({'before': before, 'after': after})

    replace('"""Explicit finite capacity-witness slot component using the retained native carrier.\n\n'
            'Only the actual whole-program 8262-operation construction schema is accepted.\n'
            'This selector grants neither normal component production nor cold qualification.\n'
            'The retained carrier allocates three disjoint buffers and retains all bytes.\n'
            'The OS entry remains a trap; the described f0 slot wrapper is the sole API.\n'
            'The input of this witness is one complete eight-byte u64 seed, not HIA text.\n"""',
            '"""Explicit experimental slot compiler built from the complete 8724-operation source.\n\n'
            'Only the actual isolated inline-compiler construction schema is accepted.\n'
            'This selector grants neither normal component production nor cold qualification.\n'
            'The retained carrier allocates three disjoint buffers and retains all bytes.\n'
            'The OS entry remains a trap; the described f0 slot wrapper is the sole API.\n'
            'Ordinary observations use complete valid 8183/8187-operation HIA inputs.\n'
            'The produced monolithic input parser retains its separate 8192-operation limit.\n"""')
    replace("PROFILE = 'hia.audit-generic-budgeted-capacity.v1-linux-x86_64'",
            "PROFILE = 'hia.audit-generic-inline-compiler.v1-linux-x86_64'")
    replace("SCHEMA = 'hepta.hia.audit-generic-budgeted-capacity-selection.v1'",
            "SCHEMA = 'hepta.hia.audit-generic-inline-compiler-selection.v1'")
    replace("SOURCE = _source_resource_path('examples/hia_capacity/generic_budgeted_8262.hepta')",
            "SOURCE = _source_resource_path('examples/hia_bootstrap/selfhost_private_header_inline.hepta')")
    replace("PARTITION = _source_resource_path('examples/hia_capacity/generic_budgeted_8262.partition.json')",
            "PARTITION = _source_resource_path('examples/hia_bootstrap/selfhost_private_header_inline.partition.json')")
    replace("'capacity witness f0 full interface differs'", "'inline compiler f0 full interface differs'")
    replace("report.get('schema') == 'hepta.audit.generic-budgeted-capacity-build.v1'",
            "report.get('schema') == 'hepta.audit.generic-inline-compiler-build.v1'")
    replace("report.get('observation_domain') == 'explicit-whole-program-8262-operation-witness'",
            "report.get('observation_domain') == 'explicit-whole-program-8724-operation-inline-compiler'")
    replace("and len(requests['actual_signatures']) == 65", "and len(requests['actual_signatures']) == 128")
    replace("'selected witness must retain all 65 functions and the sole f0 root'",
            "'selected compiler must retain all 128 functions and the sole f0 root'")
    # This selected source and its full requests are already re-created above.
    # The added shape is an explicit closed experimental domain, not a wider cap.
    replace("    signature = _full_signature(requests)\n    _validate_original_build(raws, _pin(partition_source), _pin(source))",
            "    modules = requests['module_requests']\n"
            "    _require([len(m['json_input']['core']['functions']) for m in modules] == [64, 64]\n"
            "             and [len(m['json_input']['imports']) for m in modules] == [52, 0]\n"
            "             and [sum(len(b['ops']) for f in m['json_input']['core']['functions'] for b in f['blocks'])\n"
            "                  for m in modules] == [4917, 3807],\n"
            "             'complete inline compiler partition or per-module shape differs')\n"
            "    signature = _full_signature(requests)\n    _validate_original_build(raws, _pin(partition_source), _pin(source))")
    inverse = successor
    for row in reversed(replacements):
        assert inverse.count(row['after']) == 1
        inverse = inverse.replace(row['after'], row['before'], 1)
    assert inverse == original
    def classes(source):
        return {node.name: ast.get_source_segment(source, node)
                for node in ast.parse(source).body if isinstance(node, ast.ClassDef)}
    assert classes(original) == classes(successor)
    relative = 'hepta/hia_generic_inline_compiler_experiment.py'
    write(SOURCE / relative, successor.encode())
    write(OUT / 'SELECTOR.diff', ''.join(difflib.unified_diff(original.splitlines(True), successor.splitlines(True),
          fromfile='retained_capacity_selector', tofile=relative)).encode())
    write(OUT / 'SELECTOR_REPLACEMENTS.json', wire(replacements))
    old_cli = (G / 'ordinary-semantic-v1/source/tools/prepare_hia_generic_budgeted_capacity_experiment.py').read_text()
    new_cli = old_cli.replace('generic-capacity audit build', 'generic-inline-compiler audit build').replace(
        'hepta.hia_generic_budgeted_capacity_experiment', 'hepta.hia_generic_inline_compiler_experiment')
    assert new_cli.replace('generic-inline-compiler audit build', 'generic-capacity audit build').replace(
        'hepta.hia_generic_inline_compiler_experiment', 'hepta.hia_generic_budgeted_capacity_experiment') == old_cli
    write(SOURCE / 'tools/prepare_hia_generic_inline_compiler_experiment.py', new_cli.encode())
    write(OUT / 'CLI.diff', ''.join(difflib.unified_diff(old_cli.splitlines(True), new_cli.splitlines(True),
          fromfile='retained_capacity_cli', tofile='tools/prepare_hia_generic_inline_compiler_experiment.py')).encode())
    files = {path.relative_to(SOURCE).as_posix(): {**pin(path.read_bytes()), 'mode': stat.S_IMODE(path.stat().st_mode)}
             for path in sorted(SOURCE.rglob('*')) if path.is_file()}
    assert len(files) == 172
    assert {key: files[key] for key in config['source_files']} == config['source_files']
    additions = {key: value for key, value in files.items() if key not in config['source_files']}
    write(OUT / 'SOURCE_FILES.json', wire(files))
    write(OUT / 'SOURCE_ADDITIONS.json', wire(additions))
    review = {'schema': 'hepta.audit.generic-inline-compiler-selection-source.v1',
              'status': 'COMPLETE_SOURCE_INVERSE_PASS', 'source_files': len(files),
              'retained_170_source_files_unchanged': True, 'source_parent': config['source_candidate'],
              'complete_old_selector_inverse': True, 'entire_classes_unchanged': sorted(classes(original)),
              'new_source_files': additions, 'project_imports': 0, 'new_native_calls': 0,
              'default_or_normal_profiles_modified': False, 'monolithic_8724_self_input_qualified': False}
    write(OUT / 'SOURCE_STATIC.json', wire(review))
    print(json.dumps(review, sort_keys=True))


if __name__ == '__main__':
    main()
