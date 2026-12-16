"""Render the ordinary original/candidate author as source data only.

No native executable, assembler process, installed entry or VM is invoked.
The synchronized baseline must reproduce the actual selected frozen bulk HIA.
Its one base-author difference is checked against the original base Core.
"""
from pathlib import Path
import copy
import gzip
import hashlib
import importlib.util
import json
import os
import stat
import sys
import time
import traceback
import zipfile

HERE = Path(__file__).resolve().parent
CANDIDATE_ROOT = HERE.parent
BASE = CANDIDATE_ROOT.parent
SOURCE = HERE / 'source'
OUT = HERE / 'attempt005'
BLOCKED = []


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def snapshot(path):
    st = path.lstat()
    require(stat.S_ISREG(st.st_mode), 'nonregular source data')
    raw = path.read_bytes()
    after = path.lstat()
    identity = lambda s: [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
                          s.st_size, s.st_mtime_ns, s.st_ctime_ns]
    require(identity(st) == identity(after), 'source changed during complete read')
    return {'path': str(path), **pin(raw), 'physical': identity(st)}


def save(name, raw):
    path = OUT / name
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(0o600)
    return {'path': name, **pin(raw)}


def save_json(name, value):
    return save(name, (json.dumps(value, indent=2, sort_keys=True) + '\n').encode())


def audit(event, args):
    if event in {'subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn', 'mmap.__new__'} \
            or event.startswith('socket.'):
        BLOCKED.append(event)
        raise RuntimeError('source-data renderer disallows process/network/native-map event: ' + event)


def metrics(doc):
    functions = doc['functions']
    blocks = [block for function in functions for block in function['blocks']]
    operations = [op for block in blocks for op in block['ops']]
    result = {'functions': len(functions), 'blocks': len(blocks), 'operations': len(operations),
              'operations_with_terminators': len(operations) + len(blocks),
              'max_block_parameters': max(len(block['params']) for block in blocks),
              'calls': sum(op['op'] == 'call' for op in operations)}
    require(result['functions'] <= 128 and result['blocks'] <= 1536 and result['operations'] <= 8192,
            'unchanged native compilation capacity exceeded')
    return result


def source_functions(raw):
    import re
    matches = list(re.finditer(rb'^fn (f[0-9]+)\b', raw, re.M))
    return {m.group(1).decode(): raw[m.start():matches[i + 1].start() if i + 1 < len(matches) else len(raw)]
            for i, m in enumerate(matches)}


def main():
    started = time.monotonic_ns()
    os.umask(0o077)
    OUT.mkdir(mode=0o700)
    report = {'schema': 'hepta.scalar-edge-normal-source-render.v1', 'success': False,
              'source_head': '27cf72205df9af0c740f13c1f54acc078ee2b0df',
              'native_product_executed': False, 'installed_entry_executed': False,
              'native_capacity_limits': {'functions': 128, 'blocks': 1536, 'operations': 8192},
              'candidate_integrated': False, 'whole_cold_qualified': False, 'outputs': []}
    files = []
    before = None
    try:
        require(not any(key.startswith('HEPTA_HIA_') for key in os.environ), 'unexpected live native selector')
        require(not (SOURCE / 'hepta/_data').exists(), 'source-only profile unexpectedly contains installed data')
        source_map = {row['path']: row for row in json.loads(gzip.decompress(
            (BASE / 'fullcold-original-001/readback/members/observation/SOURCE_BEFORE.json.gz').read_bytes()))}
        paths = sorted(SOURCE.rglob('*.py'))
        require(len(paths) == 114, 'fixed original source closure changed')
        for path in paths:
            rel = path.relative_to(SOURCE).as_posix()
            actual = pin(path.read_bytes())
            require(all(actual[k] == source_map[rel][k] for k in actual), 'source closure differs from fixed 27cf: ' + rel)
        candidate = CANDIDATE_ROOT / 'candidate-v3/generate_hia_core_admission.py'
        require(pin(candidate.read_bytes())['git_blob'] == '2a986eaaef271833d0eead4263a9ceaf6cd6a7c3', 'candidate author differs')
        cursor_baseline = CANDIDATE_ROOT / 'cursor-baseline-v3/generate_hia_core_admission.py'
        require(pin(cursor_baseline.read_bytes())['git_blob'] == 'a76171190defc08532ca329261abbb6b4c2e730e',
                'current selected cursor author differs')
        bulk_candidate = CANDIDATE_ROOT / 'candidate/generate_hia_seed_front_bulk.py'
        require(pin(bulk_candidate.read_bytes())['git_blob'] == 'bd71df0b1a9f0bc88385727d67d2cc0e59c41cfc',
                'exact-pattern bulk author candidate differs')
        files = [*paths, candidate, cursor_baseline, bulk_candidate, Path(__file__).resolve()]
        before = [snapshot(path) for path in files]
        report['input_before'] = save_json('INPUTS_BEFORE.json', before)
        require((SOURCE / 'hepta/hia_default_native_pin.py').read_text().endswith('RELEASE_PIN = None\n'),
                'original portable source selector differs')
        archive = BASE / 'fullcold-original-001/original.zip'
        archive_before = snapshot(archive)
        require(archive_before['git_blob'] == '6631cc4da0904e04cd77ce8a73224497bac43091', 'original cold ZIP identity differs')
        baseline = {}
        with zipfile.ZipFile(archive) as z:
            for profile, rel in [('base', 'examples/hia_bootstrap/core_admission.hepta'),
                                 ('bulk', 'examples/hia_bootstrap/seed_front_bulk/core_admission.hepta')]:
                raw = z.read('chain/cold/source/' + rel)
                actual = pin(raw)
                require(all(actual[k] == source_map[rel][k] for k in actual), 'original HIA full bytes differ from source map')
                baseline[profile] = raw
        require(snapshot(archive) == archive_before, 'original ZIP changed during source read')
        report['original_cold_archive'] = {k: archive_before[k] for k in ('bytes', 'sha256', 'git_blob')}
        sys.dont_write_bytecode = True
        sys.addaudithook(audit)
        sys.path.insert(0, str(SOURCE))
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from tools import generate_hia_core_admission as original_source
        from tools import generate_hia_seed_front_bulk as original_bulk
        from tools.hia_seed_front_hot import rewrite
        require(Path(original_source.__file__).resolve() == SOURCE / 'tools/generate_hia_core_admission.py', 'wrong original author imported')
        baseline_spec = importlib.util.spec_from_file_location('current_selected_cursor_author', cursor_baseline)
        original = importlib.util.module_from_spec(baseline_spec)
        baseline_spec.loader.exec_module(original)
        spec = importlib.util.spec_from_file_location('scalar_edge_candidate_author', candidate)
        new = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(new)
        bulk_spec = importlib.util.spec_from_file_location('current_unrolled_bulk_author', bulk_candidate)
        bulk = importlib.util.module_from_spec(bulk_spec)
        bulk_spec.loader.exec_module(bulk)
        old_patterns = original_bulk.replacements()
        patterns = bulk.replacements()
        require(len(patterns) == len(old_patterns) + 2
                and all(patterns[key] == value for key, value in old_patterns.items()),
                'existing complete bulk patterns or replacement bodies changed')
        added_patterns = {key: value for key, value in patterns.items() if key not in old_patterns}
        require(all(any(value == prior for prior in old_patterns.values()) for value in added_patterns.values()),
                'new exact source patterns do not select existing original replacements')
        report['bulk_author_successor'] = {'original': pin(Path(original_bulk.__file__).read_bytes()),
                                         'candidate': pin(bulk_candidate.read_bytes()),
                                         'original_patterns': len(old_patterns), 'exact_added_patterns': len(added_patterns),
                                         'all_old_patterns_and_replacement_bodies_equal': True,
                                         'all_new_patterns_select_existing_replacements': True,
                                         'existing_hot_pins_unchanged': True}
        documents, texts, transforms = {}, {}, {}
        for label, author in [('original', original), ('candidate', new)]:
            doc = author.document()
            raw = render_assembly(doc).encode()
            core = assemble_program(raw).canonical_bytes
            normalized = json.loads(core)
            require(normalized['schema'] == 'hepta.hia.program.v9', 'normal Core schema differs')
            if label == 'original':
                prior_base = json.loads(assemble_program(baseline['base']).canonical_bytes)
                require(len(prior_base['functions']) == len(normalized['functions']), 'cursor source sync changed function inventory')
                base_changes = [a['name'] for a, b in zip(prior_base['functions'], normalized['functions']) if a != b]
                require(base_changes == ['f70'], 'cursor author sync changed unrelated base function')
                restored_base = copy.deepcopy(normalized)
                restored_base['functions'][70] = copy.deepcopy(prior_base['functions'][70])
                require(restored_base == prior_base, 'complete base Core inverse differs outside f70')
                report['cursor_source_sync'] = {'author': pin(cursor_baseline.read_bytes()), 'only_base_change': base_changes,
                                              'complete_base_core_inverse_exact': True,
                                              'original_base_is_unchanged_frozen_input': pin(baseline['base'])}
            texts[label + '-base'] = raw
            documents[label + '-base'] = normalized
            report['outputs'].append({'label': label + '-base', 'hia': save(label + '-base.hepta', raw),
                                      'core': save(label + '-base.core.json', core), 'metrics': metrics(normalized)})
            selected = copy.deepcopy(normalized)
            changes = []
            for index, fn in enumerate(selected['functions']):
                found = patterns.get(bulk.fingerprint(fn))
                if found is None:
                    continue
                name, replacement = found
                replacement = copy.deepcopy(replacement)
                replacement['name'] = fn['name']
                replacement['effects'] = fn['effects']
                selected['functions'][index] = replacement
                changes.append({'function': fn['name'], 'transformation': name,
                                'original_sha256': hashlib.sha256(bulk.fingerprint(fn).encode()).hexdigest(),
                                'replacement_sha256': hashlib.sha256(bulk.fingerprint(replacement).encode()).hexdigest()})
            changes.extend(rewrite(selected, 'core_admission.hepta'))
            require(changes, 'ordinary selected bulk profile unexpectedly empty')
            selected['schema'] = 'hepta.hia.program.v9'
            fast = render_assembly(selected).encode()
            fast_core = assemble_program(fast).canonical_bytes
            fast_hia_saved = save(label + '-bulk.hepta', fast)
            fast_core_saved = save(label + '-bulk.core.json', fast_core)
            if label == 'original':
                require(fast == baseline['bulk'], 'original selected bulk profile does not reproduce exact frozen HIA')
            texts[label + '-bulk'] = fast
            documents[label + '-bulk'] = json.loads(fast_core)
            transforms[label] = changes
            report['outputs'].append({'label': label + '-bulk', 'hia': fast_hia_saved,
                                      'core': fast_core_saved, 'metrics': metrics(documents[label + '-bulk'])})
        relation = []
        for profile in ('base', 'bulk'):
            old, current = documents['original-' + profile], documents['candidate-' + profile]
            require(len(old['functions']) == len(current['functions']), 'function inventory changed')
            changed = [a['name'] for a, b in zip(old['functions'], current['functions']) if a != b]
            require(len(changed) == 1, 'complete normal Core changes leave the transfer function')
            before_hia, after_hia = source_functions(texts['original-' + profile]), source_functions(texts['candidate-' + profile])
            require(before_hia.keys() == after_hia.keys(), 'complete HIA function inventory changed')
            require([name for name in before_hia if before_hia[name] != after_hia[name]] == changed,
                    'unrelated HIA function bytes changed')
            restored = copy.deepcopy(current)
            for index, fn in enumerate(old['functions']):
                if fn['name'] in changed:
                    for key in ('params', 'returns', 'effects'):
                        require(fn[key] == current['functions'][index][key], 'transfer interface changed')
                    restored['functions'][index] = fn
            require(restored == old, 'complete original Core inverse differs')
            relation.append({'profile': profile, 'functions': len(old['functions']), 'changed': changed,
                             'all_other_hia_function_bytes_equal': True, 'full_core_inverse_exact': True})
        require(transforms['original'] == transforms['candidate'], 'ordinary bulk/hot author selection or helper rewrite changed')
        report['existing_bulk_transformations'] = transforms['original']
        report['normal_core_relations'] = relation
        report['original_base_hia_exactly_reproduced'] = False
        report['base_cursor_sync_is_explicit'] = True
        report['original_bulk_hia_exactly_reproduced'] = True
        report['complete_portable_core_admission_passed'] = True
        report['success'] = True
    except BaseException as exc:
        report['error'] = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
    finally:
        after = [snapshot(path) for path in files]
        report['input_after'] = save_json('INPUTS_AFTER.json', after)
        report['source_physical_and_bytes_unchanged'] = before is not None and before == after
        report['blocked_execution_events'] = BLOCKED
        report['success'] = report['success'] and report['source_physical_and_bytes_unchanged'] and not BLOCKED
        report['wall_ns'] = time.monotonic_ns() - started
        result = save_json('RESULT.json', report)
        print(json.dumps({'success': report['success'], 'wall_ns': report['wall_ns'], 'result': result,
                          'outputs': [{k: v for k, v in row.items() if k in ('label', 'hia', 'metrics')} for row in report['outputs']],
                          'error': report.get('error')}, sort_keys=True))
    if not report['success']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
