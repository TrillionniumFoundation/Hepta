from pathlib import Path
from hashlib import sha1, sha256
import ast, copy, json, os, re, stat, sys, time, traceback, zlib

def require(value, message):
    if not value:
        raise ValueError(message)

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size,
            s.st_mtime_ns, s.st_ctime_ns, s.st_uid, s.st_gid)

def tick():
    require(time.monotonic() <= deadline, 'original component preparation budget exceeded')

def safe(name):
    return (type(name) is str and name and not name.startswith('/') and
            all(x not in ('', '.', '..', '.git', '__pycache__') for x in name.split('/')))

def read(path, expected=None, maximum=64 << 20):
    path = Path(path)
    for parent in (path.parent, *path.parent.parents):
        require(stat.S_ISDIR(parent.lstat().st_mode), 'non-directory input parent: ' + str(parent))
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == os.getuid()
            and 0 <= before.st_size <= maximum, 'non-owned regular input: ' + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        opened = os.fstat(fd)
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(maximum + 1)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    require(stamp(before) == stamp(opened) == stamp(after) == stamp(path.lstat()) and
            len(raw) == before.st_size, 'input changed during complete read: ' + str(path))
    if expected is not None:
        require(pin(raw) == expected, 'complete bytes differ: ' + str(path))
    return raw, stamp(before)

def write(path, raw, mode=0o600):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(mode)
    observed, physical = read(path)
    require(observed == raw and stat.S_IMODE(physical[2]) == mode, 'new write differs')
    return {'path': str(path), **pin(raw), 'mode': mode}

def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

def physical_names(root):
    names = []
    for here, dirs, files in os.walk(root, followlinks=False):
        here = Path(here)
        if here == root and '.git' in dirs:
            dirs.remove('.git')
        for name in dirs:
            s = (here / name).lstat()
            require(stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid(), 'source directory differs')
        for name in files:
            relative = (here / name).relative_to(root).as_posix()
            require(safe(relative), 'source member domain differs')
            names.append(relative)
    require(len(names) == len(set(names)) <= 10000, 'source member cardinality differs')
    return sorted(names)

def observe_tree(root):
    rows, physical = [], {}
    names = physical_names(root)
    for name in names:
        tick(); raw, held_stat = read(root / name)
        mode = stat.S_IMODE(held_stat[2])
        require(mode in (0o644, 0o755), 'source mode domain')
        rows.append({'path': name, **pin(raw), 'mode': mode,
                     'git_mode': '100755' if mode == 0o755 else '100644',
                     'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()})
        physical[name] = held_stat
    require(physical_names(root) == names, 'terminal source enumeration drift')
    return rows, physical

def tree(rows):
    root = {}
    for name, row in rows.items():
        require(type(name) is str and not name.startswith('/') and
                all(p not in ('', '.', '..') for p in name.split('/')), 'Git path domain differs')
        d = root
        parts = name.split('/')
        for part in parts[:-1]:
            d = d.setdefault(part, {})
            require(type(d) is dict, 'Git path overlaps a file')
        require(parts[-1] not in d and row['git_mode'] in ('100644', '100755') and
                re.fullmatch('[0-9a-f]{40}', row['git_blob']), 'duplicate or invalid Git leaf')
        d[parts[-1]] = (row['git_mode'], row['git_blob'])
    def descend(d):
        pieces = []
        for name, item in sorted(d.items(), key=lambda kv: (kv[0] + ('/' if isinstance(kv[1], dict) else '')).encode()):
            mode, blob = ('40000', descend(item)) if isinstance(item, dict) else item
            pieces.append(mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(blob))
        raw = b''.join(pieces)
        return sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return descend(root)

def git_small_seal(root):
    git = root / '.git'
    names = ['HEAD', 'config', 'index', 'shallow', 'refs/heads/development']
    require(not (git / 'objects/info/alternates').exists() and not (git / 'objects/info/http-alternates').exists(),
            'private Git objects must have no alternates')
    require(not list((git / 'objects').rglob('*.promisor')), 'private Git objects must be complete without promisor packs')
    return {name: {'pin': pin(raw), 'physical': list(physical)}
            for name in names for raw, physical in [read(git / name)]}

def verify_git_snapshot(rows):
    require(type(rows) is list and len(rows) == len({r['oid'] for r in rows}) <= 12000, 'complete private Git object snapshot domain differs')
    physical = sorted((SOURCE / '.git/objects').glob('[0-9a-f][0-9a-f]/*'))
    require({p.parent.name + p.name for p in physical} == {r['oid'] for r in rows}, 'complete private Git object domain changed')
    for row in rows:
        tick(); path = SOURCE / '.git/objects' / row['oid'][:2] / row['oid'][2:]
        compressed, stamp_now = read(path, row['storage'])
        require(list(stamp_now) == row['physical'] and stat.S_IMODE(stamp_now[2]) == 0o400, 'complete private object physical identity changed')
        packet = zlib.decompress(compressed); header, body = packet.split(b'\0', 1)
        require(header == row['kind'].encode() + b' ' + str(len(body)).encode() and pin(body) == row['body'] and
                sha1(packet).hexdigest() == row['oid'], 'complete private Git object content changed')

STEM = '/home/qian-qi/hia-audit-96e358051fdd-backend-coordinator-native-source-author-v2'
SOURCE = Path(STEM + '-prepared/source')
ORIGINAL = Path(STEM + '-native-author')
PROBE = '/home/qian-qi/hia-audit-96e358051fdd-backend-worker-protocol-dag-capacity-v1'
CANDIDATE = Path(PROBE + '.GENERATOR.py')
OUT = Path(PROBE + '-observation')
GENERATOR = 'tools/generate_hia_worker_install_owner.py'
GENERATOR_PIN = {'bytes': 57611, 'sha256': '9970e210bfca67ebaf879921ed5f5dbc2dc422393b2ec124ac9084e9c73118dc'}
CANDIDATE_PIN = {'bytes': 57592, 'sha256': 'cd5da9ceef6e9d16336d155e429ef623b8949910168a68248e26d7b3ed1e9be7'}
START = time.monotonic()
deadline = START + 300


def counts(raw):
    lines = raw.decode().splitlines()
    require(lines[0].startswith('hia-asm.v1 hepta.hia.program.v8 '), 'canonical generated assembly required')
    functions = sum(line.startswith('fn ') for line in lines)
    blocks = sum(line.startswith('block ') for line in lines)
    assignments = sum(line.startswith('  ') and ' = ' in line for line in lines)
    terminators = sum(line.startswith('  ') and ' = ' not in line for line in lines)
    require(terminators == blocks, 'complete generated block termination differs')
    return {**pin(raw), 'functions': functions, 'blocks': blocks,
            'assignment_instructions': assignments, 'terminators': terminators,
            'limits': {'functions': 128, 'blocks': 1536, 'assignment_instructions': 8192},
            'within_original_limits': functions <= 128 and blocks <= 1536 and assignments <= 8192}


def functions(source):
    nodes = ast.parse(source).body
    require(all(isinstance(node, ast.FunctionDef) for node in nodes), 'complete scalar source function domain differs')
    result = {node.name: node for node in nodes}
    require(len(result) == len(nodes), 'duplicate source function')
    return result


def header_inverse(previous, selected):
    before, after = functions(previous), functions(selected)
    require(before.keys() == after.keys(), 'scalar function domain changed')
    dump = lambda node: ast.dump(node, include_attributes=False)
    changed = [name for name in before if dump(before[name]) != dump(after[name])]
    require(changed == ['artifact_header'], 'unrelated scalar function changed')
    old = ast.get_source_segment(previous, before['artifact_header'])
    require(sha256(old.encode()).hexdigest() == '2007c40558a935df0ea89ccc850549ecee2beff497fb5e9fead9b8d28c13ac9b',
            'complete original fixed header source differs')
    restored = copy.deepcopy(after['artifact_header'])
    body, pending, used, read_count, guards = [], {}, {}, 0, 0
    for statement in restored.body:
        if isinstance(statement, ast.Assign):
            require(len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name)
                    and statement.targets[0].id == 'artifact_field_' + str(read_count),
                    'fixed header local read inventory differs')
            value = statement.value
            require(isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
                    and value.func.id in ('get', 'getn') and not value.keywords
                    and len(value.args) == (2 if value.func.id == 'get' else 3)
                    and isinstance(value.args[0], ast.Name) and value.args[0].id == 'w'
                    and all(isinstance(v, ast.Constant) and type(v.value) is int for v in value.args[1:]),
                    'header hoisted operation is not a fixed total read')
            address = value.args[1].value
            width = 8 if value.func.id == 'get' else value.args[2].value
            require(width in (4, 8) and 49176 <= address <= 49504 - width,
                    'header read escaped its original complete workspace field span')
            pending[statement.targets[0].id] = value
            read_count += 1
            continue
        if isinstance(statement, ast.If):
            require(pending and not statement.orelse and isinstance(statement.test, ast.BoolOp),
                    'header read group or original guard differs')
            used = {name: 0 for name in pending}
            class Restore(ast.NodeTransformer):
                def visit_Name(self, node):
                    if node.id in pending:
                        used[node.id] += 1
                        return copy.deepcopy(pending[node.id])
                    return node
            statement.test = Restore().visit(statement.test)
            require(all(count == 1 for count in used.values()), 'header field reference multiplicity changed')
            pending = {}
            guards += 1
        else:
            require(isinstance(statement, ast.Return) and not pending,
                    'header rewrite introduced another statement')
        body.append(statement)
    restored.body = body
    require(read_count == 25 and guards == 8 and dump(restored) == dump(before['artifact_header']),
            'complete fixed header AST inverse differs')
    return {'changed_functions': changed, 'fixed_total_workspace_reads': read_count,
            'guards': guards, 'whole_function_AST_inverse_verified': True,
            'other_function_ASTs_identical': True, 'workspace_write_operations_added': 0}


def main():
    require(len(sys.argv) == 2 and re.fullmatch('[0-9a-f]{64}', sys.argv[1]), 'exact self digest argument required')
    own_raw, own_physical = read(Path(__file__))
    require(sha256(own_raw).hexdigest() == sys.argv[1], 'complete probe self bytes differ')
    OUT.mkdir(mode=0o700, exist_ok=False)
    held = {str(Path(__file__)): (own_raw, own_physical)}
    result = {'schema': 'hepta.audit.worker-protocol-dag-capacity-candidate.v1',
              'budget_seconds': 300, 'source_writes': 0, 'subprocesses': 0,
              'native_executions': 0, 'native_compiler_acceptance': False,
              'original_author_passed': False, 'original_job_id': '1a25c7ec81d-e37d-246c1',
              'original_request_digest': '7aebb83fd46e7c84ada6368b8e945f40d79ab0f8a91db03548652ff47e46a5e7',
              'cold_qualified': False, 'native_delivery_qualified': False,
              'worker_qualified': False, 'errors': [], 'protocols': {}}
    source_sealed = False

    def held_read(path, expected):
        raw, physical = read(path, expected)
        held[str(path)] = (raw, physical)
        return raw

    try:
        raw = held_read(ORIGINAL / 'RESULT.json', {'bytes': 19065, 'sha256': '0d02559fe6693e7878a56751c01a3718801d45ec4ee270816098d0e7bcf4ef64'})
        original_result = json.loads(raw)
        require(original_result['passed'] is False and original_result['body_completed'] is True
                and original_result['errors'] == [{'source_terminal_error': 'ValueError: original scalar or recipe capacity exceeded'}],
                'original failed result changed')
        frozen = json.loads(held_read(ORIGINAL / 'SOURCE-after.json',
            {'bytes': 4760219, 'sha256': 'e0ca3b7035fd29980b248a020fc03c95862b248c026998c5473613b552237a26'}))
        before, before_physical = observe_tree(SOURCE)
        current = {row['path']: row for row in before}
        require(before == frozen['files'] and {n: list(v) for n, v in before_physical.items()} == frozen['physical']
                and len(current) == 9445 and tree(current) == frozen['tree'] == 'cc1229bb49752c737343ed1910e0299656cbaaca',
                'complete actual post-author source differs')
        result['source_before'] = write(OUT / 'SOURCE-before.json', encoded(frozen))
        prep = json.loads(held_read(Path(STEM + '-prepared/RESULT.json'),
            {'bytes': 20351, 'sha256': '78bd8b9af9c91597d66f2b93d1fda0ffafce89af73a2caedca3166e03135f648'}))
        git_before = git_small_seal(SOURCE)
        require(prep['passed'] is True and git_before == prep['git_small_seal'], 'original private Git small files changed')
        row = prep['objects_manifest']
        objects = json.loads(held_read(Path(row['path']), {k: row[k] for k in ('bytes', 'sha256')}))
        verify_git_snapshot(objects['files'])
        for row in prep['original_roots']['roots']:
            held_read(Path(row['path']), {k: row[k] for k in ('bytes', 'sha256')})
            require(list(held[row['path']][1]) == row['physical'], 'original root physical identity changed')
        root_receipt = Path(STEM + '-prepared/original-roots/original-roots.json')
        held_read(root_receipt, prep['original_roots']['receipt']['pin'])
        require(list(held[str(root_receipt)][1]) == prep['original_roots']['receipt']['physical'],
                'original root receipt physical identity changed')
        source_sealed = True
        before_generator = held_read(SOURCE / GENERATOR, GENERATOR_PIN)
        candidate = held_read(CANDIDATE, CANDIDATE_PIN)
        old = b"    if stage and protocol=='03':\n        source=compact_artifact_header(source)\n"
        new = b"    if stage:\n        source=compact_artifact_header(source)\n"
        require(before_generator.count(old) == 1 and before_generator.count(new) == 0
                and before_generator.replace(old, new) == candidate and candidate.replace(new, old) == before_generator,
                'candidate is not the exact one-condition inverse')
        original_tree, selected_tree = ast.parse(before_generator), ast.parse(candidate)
        first = {node.name: node for node in original_tree.body if isinstance(node, ast.FunctionDef)}
        second = {node.name: node for node in selected_tree.body if isinstance(node, ast.FunctionDef)}
        require(first.keys() == second.keys() and len(first) == 10
                and [name for name in first if ast.dump(first[name], include_attributes=False)
                     != ast.dump(second[name], include_attributes=False)] == ['policy_source'],
                'unrelated complete generator function changed')
        def refuse_subprocess(event, args):
            if event in ('subprocess.Popen', 'os.posix_spawn', 'os.fork', 'os.forkpty', 'os.exec', 'os.system'):
                raise ValueError('candidate source author must not spawn or execute a process')
        sys.addaudithook(refuse_subprocess)
        sys.path.insert(0, str(SOURCE))
        from tools import generate_hia_worker_install_owner as original
        from tools.generate_hia_artifact_publication import document
        from tools.hia_worker_protocols import canonical_module, protocol
        from hepta.hia_agent_assembly import render_assembly
        require(Path(original.__file__).resolve() == SOURCE / GENERATOR
                and read(Path(original.__file__), GENERATOR_PIN)[0] == before_generator,
                'executing original generator is not the captured physical source')
        original_globals = dict(vars(original))
        base_globals = dict(vars(original.base))
        magic_before = copy.deepcopy(original.base.MAGICS)
        scope = dict(vars(original))
        selected_function = ast.Module(body=[second['policy_source']], type_ignores=[])
        exec(compile(ast.fix_missing_locations(selected_function), str(CANDIDATE), 'exec'), scope)
        selected = scope['policy_source']
        for number in ('01', '02', '03'):
            tick()
            selected_protocol = protocol(number)
            name = selected_protocol.install_stem + '_dag'
            path = 'examples/hia_bootstrap/' + name + '.hepta'
            old_source = original.policy_source(stage=True, protocol=number)
            new_source = selected(stage=True, protocol=number)
            old_raw = render_assembly(document(old_source, canonical_module(number, name))).encode()
            new_raw = render_assembly(document(new_source, canonical_module(number, name))).encode()
            actual, _ = read(SOURCE / path, {k: current[path][k] for k in ('bytes', 'sha256')})
            require(old_raw == actual, 'original generated DAG differs from complete actual author output: ' + number)
            if number == '03':
                require(old_source == new_source and old_raw == new_raw, 'default complete protocol DAG changed')
                relation = {'complete_default_source_and_assembly_identical': True}
            else:
                relation = header_inverse(old_source, new_source)
                require(counts(old_raw)['blocks'] == 1539 and not counts(old_raw)['within_original_limits'],
                        'original failing capacity was not reproduced')
            require(counts(new_raw)['within_original_limits'], 'candidate still exceeds original scalar limits')
            owner_old = original.policy_source(protocol=number)
            owner_new = selected(protocol=number)
            require(owner_old == owner_new, 'unrelated owner policy source changed')
            owner_name = selected_protocol.install_stem + '_owner'
            owner_raw = render_assembly(document(owner_new, canonical_module(number, owner_name))).encode()
            owner_actual, _ = read(SOURCE / ('examples/hia_bootstrap/' + owner_name + '.hepta'))
            require(owner_raw == owner_actual and counts(owner_raw)['within_original_limits'],
                    'complete original owner assembly changed')
            result['protocols'][number] = {
                'path': path, 'original': counts(old_raw), 'candidate': counts(new_raw),
                'source_relation': relation, 'owner_complete_source_and_assembly_identical': True,
                'owner': counts(owner_raw),
                'previous_source': write(OUT / ('sources/' + number + '.before.hia'), old_source.encode()),
                'candidate_source': write(OUT / ('sources/' + number + '.candidate.hia'), new_source.encode()),
                'candidate_assembly': write(OUT / path, new_raw)}
        require(vars(original) == original_globals and vars(original.base) == base_globals
                and original.base.MAGICS == magic_before, 'original generator global bindings were not restored')
        result['original_generator_globals_unchanged'] = True
        result['candidate_generation_completed'] = True
    except BaseException as error:
        result['errors'].append({'error': type(error).__name__ + ': ' + str(error), 'traceback': traceback.format_exc()})
    finally:
        try:
            if source_sealed:
                after, physical = observe_tree(SOURCE)
                require(after == before and physical == before_physical, 'complete physical source changed during candidate generation')
                require(git_small_seal(SOURCE) == git_before, 'private Git small files changed')
                verify_git_snapshot(objects['files'])
                result['source_after'] = write(OUT / 'SOURCE-after.json', encoded({'files': after, 'physical': physical, 'tree': tree(current)}))
                result['source_git_and_original_roots_unchanged'] = True
            for name, (raw, physical) in held.items():
                actual, final_physical = read(Path(name), pin(raw))
                require(actual == raw and physical == final_physical, 'held input changed during candidate observation: ' + name)
            result['inputs_unchanged'] = True
        except BaseException as error:
            result['errors'].append({'terminal_error': type(error).__name__ + ': ' + str(error), 'traceback': traceback.format_exc()})
        result['elapsed_seconds'] = time.monotonic() - START
        result['passed'] = bool(result.get('candidate_generation_completed') and result.get('source_git_and_original_roots_unchanged')
            and result.get('inputs_unchanged') and not result['errors'] and result['elapsed_seconds'] <= 300)
        write(OUT / 'RESULT.json', encoded(result))
        print(json.dumps(result, sort_keys=True), flush=True)
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
