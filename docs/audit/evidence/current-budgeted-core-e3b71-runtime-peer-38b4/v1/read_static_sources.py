"""Pure stdlib source-custody/excerpt reader. Never imports the reviewed project."""
from pathlib import Path
import ast
import hashlib
import json
import re
import stat

HERE = Path(__file__).resolve().parent
SOURCE = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-budgeted-core-002/source')
EXPECTED = json.loads((HERE / 'PINNED_INPUTS.json').read_bytes())
EXACT_PRIOR = json.loads((HERE / 'EXACT_PRIOR_PHYSICAL.json').read_bytes())


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def physical(st):
    return [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def write(name, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()
    path = HERE / name
    with path.open('xb') as stream:
        stream.write(raw)
    if path.read_bytes() != raw:
        raise ValueError('review output readback differs')
    return {'path': str(path), **pin(raw)}


def literal(raw, name):
    text = raw.decode()
    found = [n.value.value for n in ast.parse(text).body
             if isinstance(n, ast.Assign) and len(n.targets) == 1
             and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name
             and isinstance(n.value, ast.Constant) and type(n.value.value) is str]
    if len(found) != 1:
        raise ValueError('literal is not unique: ' + name)
    return found[0]


def definition(text, name):
    starts = [m.start() for m in re.finditer(r'(?m)^def ' + re.escape(name) + r'\(', text)]
    if len(starts) != 1:
        raise ValueError('source definition is not unique: ' + name)
    end = text.find('\ndef ', starts[0])
    return text[starts[0]:end if end >= 0 else len(text)].strip() + '\n'


def main():
    data, rows = {}, []
    earlier = {x['path']: x for x in EXPECTED['prior_dependency_physical']}
    for row in EXPECTED['files']:
        path = SOURCE / row['path']
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode):
            raise ValueError('review input is not a regular file')
        raw = path.read_bytes()
        after = path.lstat()
        got = pin(raw)
        if (physical(before) != physical(after) or got['bytes'] != row['bytes']
                or got['git_blob'] != row['git_blob']
                or format(stat.S_IMODE(before.st_mode) | stat.S_IFREG, 'o') != row['mode']):
            raise ValueError('review input identity differs: ' + row['path'])
        old = earlier.get(row['path'])
        if old and ([str(v) for v in physical(after)] != EXACT_PRIOR[row['path']]
                    or got['sha256'] != old['sha256']):
            raise ValueError('earlier dependency snapshot changed: ' + row['path'])
        data[row['path']] = raw
        rows.append({'path': row['path'], 'mode': row['mode'], **got,
                     'physical_before': physical(before), 'physical_after': physical(after),
                     'earlier_dependency_snapshot_unchanged': old is not None})
    for old in EXPECTED['prior_primary_bytes']:
        if pin(data[old['path']]) != {k: old[k] for k in ('bytes', 'sha256', 'git_blob')}:
            raise ValueError('earlier primary bytes changed')

    support = literal(data['tools/hia_scalar_module_support.py'], 'SUPPORT')
    current = literal(data['tools/generate_hia_selfhost.py'], 'SOURCE')
    loop = literal(data['tools/generate_hia_current_budgeted_loop_object.py'], 'FUNCTION')
    scalar = literal(data['tools/generate_hia_scalar_module_object.py'], 'SOURCE')
    excerpts = []
    for path, const, text, names in (
        ('tools/hia_scalar_module_support.py', 'SUPPORT', support,
         ('read_value_name', 'define', 'load_var', 'store_var', 'normalize')),
        ('tools/generate_hia_selfhost.py', 'SOURCE initial literal', current,
         ('frame', 'function_start', 'copy_argument', 'bulk_range_guard', 'select_scalar')),
        ('tools/generate_hia_current_budgeted_loop_object.py', 'FUNCTION', loop, ('cfg_edge', 'cfg_block')),
        ('tools/generate_hia_scalar_module_object.py', 'SOURCE', scalar, ('module_instruction', 'relocation')),
    ):
        for name in names:
            text_fn = definition(text, name)
            excerpts.append({'source_path': path, 'literal': const, 'name': name,
                             'text': text_fn, **pin(text_fn.encode())})
    word = data['hepta/hia_current_budgeted_word_contract.py'].decode()
    for name in ('frame_bytes', 'enter_budget'):
        text_fn = definition(word, name)
        excerpts.append({'source_path': 'hepta/hia_current_budgeted_word_contract.py',
                         'literal': None, 'name': name, 'text': text_fn, **pin(text_fn.encode())})

    hia = data['examples/hia_bootstrap/selfhost.hepta'].decode()
    frame_examples = []
    for name in ('f15', 'f37'):
        match = re.search(r'(?m)^fn ' + name + r'\(', hia)
        if match is None:
            raise ValueError('expected source function absent')
        end = hia.find('\nfn ', match.start())
        function_text = hia[match.start():end if end >= 0 else len(hia)]
        names = sorted(set(re.findall(r'\b(v[0-9]+):(?:u64|usize|u32|u8|bool|readbuf|mutbuf)\b', function_text)))
        count = len(names)
        frame_examples.append({'function': name, 'distinct_declared_ssa_names': names,
            'count': count, 'dense_interner_max_index': count - 1,
            'emitter_frame_bytes_from_max_index': (count + 1) * 16 + 640,
            'existing_host_model_frame_bytes_from_count': (count + 2) * 16 + 640,
            'difference_bytes': 16, 'basis': 'source/literal algebra only; no produced image decoded or run'})

    outputs = [write('SOURCE_INVENTORY.json', {'source_commit': EXPECTED['source_commit'],
                    'remote_tree_recomputed': EXPECTED['tree'], 'files': rows,
                    'primary_byte_pins_unchanged': True, 'project_imports': 0,
                    'target_executions': 0, 'subprocesses_created_by_this_reader': 0}),
               write('EXACT_EXCERPTS.json', {'excerpts': excerpts, 'frame_examples': frame_examples,
                    'note': 'Retained scalar/loop fragments are before their explicit Core-owner patches; the report describes those patches separately.'})]
    print(json.dumps({'status': 'PURE_SOURCE_CUSTODY_AND_EXCERPTS_SAVED', 'input_files': len(rows),
                      'frame_examples': frame_examples, 'outputs': outputs}, ensure_ascii=False))


if __name__ == '__main__':
    main()
