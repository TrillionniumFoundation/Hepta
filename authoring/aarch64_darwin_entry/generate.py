"""Author an explicitly separate raw-entry Mach-O envelope in native HIA.

The existing borrowed-buffer CLI profile remains unchanged. This profile
places already defined position-independent entry bytes at LC_MAIN and keeps
the complete original Mach-O layout, page hashing and one-MiB admission code.
The entry owns its runtime resource and syscall policy.
"""
from pathlib import Path
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import render_assembly


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def generate():
    path = ROOT / 'authoring/aarch64_darwin_executable/generate.py'
    raw = path.read_bytes()
    spec = importlib.util.spec_from_file_location('retained_darwin_native_envelope', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    tree = ast.parse(raw)
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'source_program')
    original = ast.get_source_segment(raw.decode(), node)
    derived = original
    changes = []

    def change(before, after):
        nonlocal derived
        assert derived.count(before) == 1
        derived = derived.replace(before, after, 1)
        changes.append({'before': before, 'after': after, 'count': 1})

    change('template,assembly,cli_relation=cli_template()',
           'template=b"";assembly="";cli_relation={"profile":4,"scope":"Raw LC_MAIN entry owns runtime resource and syscall policy; no automatic borrowed-buffer CLI is inserted."}')
    change('read_word(s, 24) != 3', 'read_word(s, 24) != 4')
    inverse = derived
    for item in reversed(changes):
        assert inverse.count(item['after']) == 1
        inverse = inverse.replace(item['after'], item['before'], 1)
    assert inverse == original
    namespace = dict(module.__dict__)
    exec(compile(derived, str(Path(__file__)) + ':complete-native-entry-envelope', 'exec'), namespace)
    source, relation = namespace['source_program']()
    value = module.document(source)
    value['module'] = 'darwin_macho_entry_executable'
    assembly = render_assembly(value).encode()
    counts = {'functions': len(value['functions']),
              'blocks': sum(len(f['blocks']) for f in value['functions']),
              'operations': sum(len(b['ops']) for f in value['functions'] for b in f['blocks'])}
    assert counts['functions'] <= 128 and counts['blocks'] <= 1536 and counts['operations'] <= 8192
    assert len(assembly) <= 1048576
    relation.update(original_author=pin(raw), original_complete_function=original,
                    derived_complete_function=derived, complete_function_changes=changes,
                    complete_original_function_inverse_exact=True,
                    original_header_and_sha256_source_unchanged=True,
                    original_three_profile_cli_unchanged=True,
                    raw_entry_runtime_resources_owned_by_entry=True)
    report = {'schema': 'hepta.hia.darwin-raw-entry-native-envelope-author.v1',
              'profile': 4, 'source': pin(assembly), 'authored_source': source,
              'counts': counts, 'relation': relation,
              'wire_magic': 'HMACH1M1', 'wire_header_bytes': 32,
              'original_bounds': {'input_image_bytes': 1048576, 'output_image_bytes': 1048576,
                                  'workspace_bytes': 1048576, 'functions': 128,
                                  'blocks': 1536, 'operations': 8192},
              'native_qualified': False, 'cold_owner_qualified': False,
              'installation_qualified': False, 'whole_native_delivery_qualified': False}
    return assembly, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    assembly, report = generate()
    with args.output.open('xb') as stream:
        stream.write(assembly)
    with args.report.open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps({'source': report['source'], 'counts': report['counts'],
                      'profile': 4, 'native_qualified': False}, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
