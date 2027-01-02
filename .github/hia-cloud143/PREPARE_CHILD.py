import time
STARTED = time.monotonic()
from COMMON import *
import sys
import traceback

OUT = ROOT / 'prepare'
REPORT = {'schema': 'hepta.audit.cloud143-normal-source-preparation.v1',
          'status': 'FAIL', 'budget_seconds': 180,
          'profile': 'github-ubuntu24-x64-python31410-private-venv.v1',
          'native_execution_qualified': False, 'formal_qualified': False,
          'release_qualified': False, 'source_ref_moved': False,
          'historical_h4021_status': 'UNKNOWN', 'commands': [], 'closure_failures': []}
BEFORE = {}
HELD = {}
MAPPED = None


def remaining():
    value = 180 - (time.monotonic() - STARTED)
    if value <= 0:
        raise TimeoutError('original 180 second cloud preparation deadline')
    return value


def git(label, *args):
    return run_recorded([GIT, '-C', SOURCE, *args], output=OUT, label=label,
                        remaining=remaining, records=REPORT['commands'])


try:
    require(CONFIG['github']['repository'] == 'TrillionniumFoundation/Hepta',
            'GitHub repository differs')
    require(CONFIG['github']['event_name'] == 'push'
            and CONFIG['github']['ref'] == 'refs/heads/' + INPUT['branch'],
            'dedicated new push source differs')
    require(INPUT['prepare_seconds'] == 180 and INPUT['maintenance_seconds'] == 1800
            and INPUT['cleanup_seconds'] == 3 and INPUT['whole_seconds'] == 2040,
            'original budgets differ')
    REPORT['python'] = preload_tool_modules()
    BEFORE = capture_domains()
    REPORT['before'] = save_domains(OUT, 'BEFORE', BEFORE)
    HELD = held_inputs()
    save(OUT / 'INPUTS_BEFORE.json', HELD)
    MAPPED = mapping_snapshot(OUT, 'BEFORE')
    require((SOURCE / '.git').is_dir() and not (SOURCE / '.git').is_symlink(),
            'ordinary independent Git directory required')
    for relative in ('objects/info/alternates', 'info/grafts'):
        require(not (SOURCE / '.git' / relative).exists(),
                'Git sharing or replacement source: ' + relative)
    require(git('01-worktree', 'rev-parse', '--show-toplevel').decode().strip() == str(SOURCE),
            'ordinary source root differs')
    require(git('02-bare', 'rev-parse', '--is-bare-repository') == b'false\n',
            'normal source is bare')
    actual_head = git('03-head', 'rev-parse', 'HEAD').decode().strip()
    require(actual_head == CONFIG['github']['sha'], 'actual HEAD differs from GitHub SHA')
    raw = git('04-raw-commit', 'cat-file', 'commit', actual_head)
    require(hashlib.sha1(b'commit ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            == actual_head, 'actual raw commit object differs')
    with (OUT / 'RAW_COMMIT.bin').open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    header = raw.split(b'\n\n', 1)[0].decode().splitlines()
    parents = [line[7:] for line in header if line.startswith('parent ')]
    tree_headers = [line[5:] for line in header if line.startswith('tree ')]
    require(parents == INPUT['expected_parents'] == [INPUT['source_parent'], INPUT['main_parent']] and len(tree_headers) == 1,
            'new seed must have its exact ordered f937 and main parents')
    actual_tree = git('05-tree', 'rev-parse', 'HEAD^{tree}').decode().strip()
    require(tree_headers == [actual_tree], 'raw commit tree differs')
    parent_tree = git('06-parent-tree', 'rev-parse', INPUT['source_parent'] + '^{tree}').decode().strip()
    require(parent_tree == INPUT['source_parent_tree'], 'f937 parent tree differs')
    main_tree = git('06b-main-tree', 'rev-parse', INPUT['main_parent'] + '^{tree}').decode().strip()
    require(main_tree == INPUT['main_parent_tree'], 'reviewed main parent tree differs')
    parent_originals = []
    for label, commit, expected_tree in (
            ('06c-f937-raw', INPUT['source_parent'], INPUT['source_parent_tree']),
            ('06d-main-raw', INPUT['main_parent'], INPUT['main_parent_tree'])):
        parent_raw = git(label, 'cat-file', 'commit', commit)
        require(hashlib.sha1(b'commit ' + str(len(parent_raw)).encode() + b'\0' + parent_raw).hexdigest() == commit,
                'actual parent raw commit differs: ' + label)
        parent_trees = [line[5:] for line in parent_raw.split(b'\n\n', 1)[0].decode().splitlines()
                        if line.startswith('tree ')]
        require(parent_trees == [expected_tree], 'actual parent raw tree differs: ' + label)
        parent_originals.append({'commit': commit, 'tree': expected_tree,
                                 'raw_commit': pin(OUT / (label + '.stdout'))})
    require(git('07-replace', 'replace', '-l') == b'', 'replacement refs are forbidden')
    require(git('08-clean', 'status', '--porcelain=v1', '--untracked-files=all') == b'',
            'seed checkout is not clean')
    git('09-fsck', 'fsck', '--full', '--strict')
    git('10-git-version', '--version')
    shallow = git('11-shallow', 'rev-parse', '--is-shallow-repository').decode().strip()
    require(shallow in ('true', 'false'), 'invalid normal Git shallow state')
    shallow_path = SOURCE / '.git/shallow'
    shallow_original = {'exists': shallow_path.exists()}
    require(shallow_original['exists'] == (shallow == 'true'), 'shallow marker and Git state differ')
    if shallow_original['exists']:
        shallow_row = next(row for row in BEFORE['source'] if row['path'] == '.git/shallow')
        shallow_raw = read_generated_after(shallow_path, shallow_row)
        with (OUT / 'SHALLOW.original').open('xb') as stream:
            stream.write(shallow_raw); stream.flush(); os.fsync(stream.fileno())
        require((OUT / 'SHALLOW.original').read_bytes() == shallow_raw, 'complete shallow original differs')
        shallow_original.update(source=pin(shallow_path), original=pin(OUT / 'SHALLOW.original'))
    rows = source_rows(BEFORE['source'])
    project = project_rows(rows)
    computed, trees = tree_for(rows)
    require(computed == actual_tree, 'full actual ordinary source does not match its Git tree')
    index_raw = git('12-index', 'ls-files', '--stage', '-z')
    index = []
    for record in index_raw.split(b'\0'):
        if not record:
            continue
        prefix, path = record.split(b'\t', 1)
        mode, blob, stage = prefix.decode().split()
        require(stage == '0' and mode in ('100644', '100755'), 'unsupported index entry')
        index.append({'path': path.decode(), 'mode': mode, 'git_blob': blob})
    require(sorted(index, key=lambda r: r['path'])
            == [{k: row[k] for k in ('path', 'mode', 'git_blob')} for row in rows],
            'full index and actual file bytes differ')
    save(OUT / 'NORMAL_SOURCE_ROWS.json', rows)
    save(OUT / 'NORMAL_SOURCE_TREES.json', trees)
    save(OUT / 'REVIEWED_PROJECT_ROWS.json', project)
    REPORT.update(head=actual_head, tree=actual_tree, parents=parents,
                  source_files=len(rows), source_bytes=sum(r['bytes'] for r in rows),
                  reviewed_project_tree=INPUT['project_pre_author_tree'],
                  actual_shallow=shallow, shallow_original=shallow_original,
                  raw_commit=pin(OUT / 'RAW_COMMIT.bin'), parent_originals=parent_originals)
    remaining()
    REPORT['status'] = 'PASS'
except BaseException as error:
    REPORT.update(error=repr(error), traceback=traceback.format_exc())
    traceback.print_exc()
finally:
    if BEFORE:
        try:
            after = capture_domains()
            REPORT['after'] = save_domains(OUT, 'AFTER', after)
            for name in BEFORE:
                if after[name] != BEFORE[name]:
                    REPORT['closure_failures'].append(name + ' changed during preparation')
        except BaseException as error:
            REPORT['closure_failures'].append('final domains: ' + repr(error))
    if MAPPED is not None:
        try:
            if mapping_snapshot(OUT, 'AFTER') != MAPPED:
                REPORT['closure_failures'].append('Python file mappings changed')
        except BaseException as error:
            REPORT['closure_failures'].append('final mappings: ' + repr(error))
    close_held(HELD, REPORT['closure_failures'])
    try:
        save(OUT / 'INPUTS_AFTER.json', {name: pin(name) for name in HELD})
    except BaseException as error:
        REPORT['closure_failures'].append('held final observation: ' + repr(error))

raise SystemExit(finish_report(OUT, REPORT, STARTED, 180))
