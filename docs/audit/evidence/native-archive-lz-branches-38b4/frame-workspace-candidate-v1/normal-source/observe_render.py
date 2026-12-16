"""Normal author/Core data observation; no native, VM, packer or target calls."""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import os
import re
import sys
import time

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'render-source'
OUTPUT = ROOT / 'render-observation-001'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def snapshot(path):
    st = path.lstat()
    assert path.is_file() and not path.is_symlink()
    return {'pin': pin(path.read_bytes()), 'physical': {k: getattr(st, k) for k in
            ('st_dev', 'st_ino', 'st_nlink', 'st_size', 'st_mode', 'st_mtime_ns', 'st_ctime_ns')}}


def shape(document):
    rows = []
    for f in document['functions']:
        values = list(f['params'])
        edges = []
        for b in f['blocks']:
            values.extend(b['params'])
            for op in b['ops']:
                values.extend(op['out'])
            term = b['term']
            edges.extend([term] if term['op'] == 'jump' else
                         [term['then'], term['else']] if term['op'] == 'branch' else [])
        registers = [int(v['name'][1:]) for v in values if re.fullmatch(r'v[0-9]+', v['name'])]
        ops = sum(len(b['ops']) for b in f['blocks'])
        rows.append({'name': f['name'], 'blocks': len(f['blocks']), 'ops': ops,
                     'ops_and_terms': ops + len(f['blocks']),
                     'highest_numeric_ssa': max(registers, default=-1),
                     'maximum_edge_arguments': max((len(e['args']) for e in edges), default=0),
                     'calls': sum(op['op'] == 'call' for b in f['blocks'] for op in b['ops'])})
    return {'functions': len(rows), 'blocks': sum(r['blocks'] for r in rows),
            'ops': sum(r['ops'] for r in rows), 'ops_and_terms': sum(r['ops_and_terms'] for r in rows),
            'highest_numeric_ssa': max(r['highest_numeric_ssa'] for r in rows),
            'maximum_edge_arguments': max(r['maximum_edge_arguments'] for r in rows), 'rows': rows}


def main():
    begin = time.monotonic_ns()
    OUTPUT.mkdir()
    expected = json.loads((ROOT / 'RENDER_DEPENDENCIES.json').read_bytes())['files']
    paths = [SOURCE / x['path'] for x in expected]
    paths.extend([SOURCE / 'tools/hia_cold_frame_workspace.py',
                  ROOT / 'candidate/tools/generate_hia_cold_qualification_driver.py',
                  ROOT / 'source/original-policy.py.txt', ROOT / 'candidate/candidate-policy.py.txt'])
    before = {str(p.relative_to(ROOT)): snapshot(p) for p in paths}
    for x in expected:
        assert before[str((SOURCE / x['path']).relative_to(ROOT))]['pin'] == {k: x[k] for k in ('bytes', 'sha256', 'git_blob')}
    assert not any(k.startswith('HEPTA_HIA_') for k in os.environ)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(SOURCE))
    events = []

    def prohibit_process(event, args):
        if event in {'subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn'}:
            events.append(event)
            raise RuntimeError('source-only observation forbids process execution')

    sys.addaudithook(prohibit_process)
    result = {'passed': False, 'scope': 'normal author plus complete portable Core validation',
              'native_calls': 0, 'vm_calls': 0, 'external_assembler_calls': 0,
              'budget_equivalence_claimed': False, 'original_source_head': '1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0'}
    try:
        from tools import generate_hia_cold_qualification_driver as original_author
        from hepta.hia_program import verify_program
        from hepta.hia_agent_assembly import assemble_program
        from hepta import hia_default_native_pin, hia_native_helpers
        assert hia_default_native_pin.RELEASE_PIN is None and hia_native_helpers._SCOPE_OWNER is None
        spec = importlib.util.spec_from_file_location('frame_workspace_candidate_author',
            ROOT / 'candidate/tools/generate_hia_cold_qualification_driver.py')
        candidate_author = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(candidate_author)
        original_policy = original_author.policy_source()
        unchanged_default = candidate_author.policy_source()
        candidate_policy = candidate_author.policy_source(frame_workspace=True)
        assert original_policy.encode() == (ROOT / 'source/original-policy.py.txt').read_bytes()
        assert unchanged_default == original_policy
        assert candidate_policy.encode() == (ROOT / 'candidate/candidate-policy.py.txt').read_bytes()
        documents = []
        products = {}
        for name, text in [('original', original_policy), ('candidate', candidate_policy)]:
            doc = candidate_author.document(text, 'cold_qualification_driver')
            checked = verify_program(doc)
            hia = candidate_author.render_assembly(doc).encode()
            assert assemble_program(hia).canonical_bytes == checked.canonical_bytes
            author_json = (json.dumps(doc, sort_keys=True, separators=(',', ':')) + '\n').encode()
            for suffix, raw in [('hepta', hia), ('author.core.json', author_json), ('canonical.core.json', checked.canonical_bytes)]:
                (OUTPUT / (name + '.' + suffix)).write_bytes(raw)
                products[name + '.' + suffix] = pin(raw)
            documents.append(doc)
        assert products['original.hepta'] == {'bytes':376461,'git_blob':'c76d2d21e392ad024ddfd9fade4af4692414d048','sha256':'cf190d253431fac254f92354d4f3389edd0a93bab93b2bf7d6105c86b7f9b40c'}
        names = [node.name for node in ast.parse(original_policy).body]
        changed = [names[i] for i,(a,b) in enumerate(zip(documents[0]['functions'], documents[1]['functions'], strict=True)) if a != b]
        assert changed == ['copying', 'frame', 'view']
        shapes = {name: shape(doc) for name, doc in zip(('original', 'candidate'), documents, strict=True)}
        for metrics in shapes.values():
            assert metrics['functions'] <= 128 and metrics['blocks'] <= 1536 and metrics['ops_and_terms'] <= 8192
        result.update({'passed': True, 'default_policy_full_bytes_unchanged': True,
                       'original_hia_full_bytes_reproduced': True, 'whole_portable_core_and_roundtrip_passed': True,
                       'changed_core_functions': changed, 'unchanged_core_functions': 70,
                       'products': products, 'shapes': shapes})
    except BaseException as exc:
        result['error'] = type(exc).__name__ + ': ' + str(exc)
        raise
    finally:
        after = {str(p.relative_to(ROOT)): snapshot(p) for p in paths}
        result['all_explicit_source_physical_and_bytes_unchanged'] = before == after
        result['source_before'] = before
        result['source_after'] = after
        result['observed_project_python'] = sorted({str(Path(m.__file__).relative_to(SOURCE))
            for m in list(sys.modules.values()) if getattr(m, '__file__', None)
            and str(Path(m.__file__)).startswith(str(SOURCE) + '/')})
        assert set(result['observed_project_python']) <= {x['path'] for x in expected} | {'tools/hia_cold_frame_workspace.py'}
        result['forbidden_process_events'] = events
        result['python_version'] = sys.version
        result['elapsed_ns'] = time.monotonic_ns() - begin
        (OUTPUT / 'RESULT.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
        assert before == after and not events
        print(json.dumps({k:v for k,v in result.items() if k not in ('source_before','source_after','shapes','observed_project_python')}, sort_keys=True))


if __name__ == '__main__':
    main()
