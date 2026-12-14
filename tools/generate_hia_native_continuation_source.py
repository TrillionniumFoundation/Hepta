"""Seal current native authority against the complete unchanged stage-38 Git view."""
from __future__ import annotations
import argparse
import base64
import json
from pathlib import Path
import re
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import generate_hia_native_final_consumer_successor as git
from tools import hia_native_continuation_source as source


def committed_input(capture, index, name, *, template=None):
    """Capture current bytes against the selected Git endpoint, including mode."""
    source.require(name in index and index[name]['kind'] == 'blob',
                   'native input is absent from the committed source: ' + name)
    raw = capture.take(name)
    entry = index[name]
    source.require(stat.S_IMODE(capture.files[capture.root / name][1][2])
                   == int(entry['mode'], 8) & 0o777,
                   'physical mode differs from the committed native input: ' + name)
    matches = (source.lineage.git_hash('blob', raw) == entry['blob'] if template is None
               else template(raw) == template(git.blob(entry['blob'])))
    source.require(matches,
                   'physical source differs from the committed native input: ' + name)
    return raw


def generate(*, source_base=None, write=False, replace_pending=False):
    source.require(not replace_pending or write, 'replacing a pending source selection requires write mode')
    fixture_path = ROOT / source.FIXTURE
    previous = None
    if fixture_path.exists():
        raw = fixture_path.read_bytes()
        if source.PROFILE_PIN is None:
            source.require(raw == source.canonical(source.PENDING),
                           'unsealed source template changed without a reviewed profile')
        else:
            source.require(source.pin(raw) == source.PROFILE_PIN, 'existing native source profile changed')
            previous = json.loads(raw)
            if source_base is None and not replace_pending:
                source_base = previous['source_base']['head']
    current_git = git.git_index(source_base or 'HEAD')
    historical_git = git.git_index(source.BASE_HEAD)
    current_index, old_index = current_git['entries'], historical_git['entries']
    capture = source.package.Capture(ROOT)
    def original(name):
        return git.blob(old_index[name]['blob'])
    def current(name):
        return committed_input(capture, current_index, name)
    reader = committed_input(capture, current_index, source.SELF, template=source.template)
    support = {name: source.pin(current(name)) for name in source.SUPPORT}
    readers = {}
    for name, loaded in source.READER_BYTES.items():
        raw = current(name)
        source.require(raw == loaded, 'loaded native source reader differs: ' + name)
        readers[name] = source.pin(raw)
    names = source.historical_names(old_index, original)
    retained, rows, relations, absent, generated = {}, {}, {}, {}, {}
    for name in names:
        old = original(name)
        retained[name] = {**source.pin(old), 'mode': int(old_index[name]['mode'], 8) & 0o777}
        if name == source.CONTRACT:
            generated[name] = {'pin': source.pin(old), 'base64': base64.b64encode(old).decode('ascii')}
        elif name in current_index:
            raw = current(name)
            rows[name] = {**source.pin(raw), 'mode': int(current_index[name]['mode'], 8) & 0o777}
            if raw != old:
                relations[name] = git.relation(name, old, raw)
        else:
            source.require(not (ROOT / name).exists() and not (ROOT / name).is_symlink(),
                           'retired comparison input became physical')
            absent[name] = {'pin': source.pin(old), 'base64': base64.b64encode(old).decode('ascii')}
    paths, cold = source.complete_native(current(source.AUTHORITY), current(source.COLD))
    old_paths, old_cold = source.complete_native(original(source.AUTHORITY), original(source.COLD))
    source.require(len(old_paths) == 1890 and len(old_cold) == 1889,
                   'complete historical scalar-leaf authority differs')
    from tools import generate_hia_release_extension_catalog as catalog
    from tools import hia_native_release_dependencies as dependencies
    table, report = catalog.generated_table(ROOT, source_table=current(source.TABLE))
    source.require(table == current(source.TABLE) and report['stages'] >= 39,
                   'new native release catalog has not been generated and frozen')
    release = dependencies.release_dependencies(ROOT)
    source.require(set(release['required_sources']) <= set(paths),
                   'new native authority omits a complete release dependency')
    dependencies.check_source_files(ROOT, release['required_sources'])
    dependencies.check_authorities(ROOT, release['required_sources'])
    old_selection = source.leaf.relation(original)
    author_relations = {
        name: git.relation(name, source.author_predecessor(name, original(name), old_selection), current(name))
        for name in source.AUTHOR_NAMES}
    source.verify_author_relations(author_relations, current, original, old_selection)
    source.require(current(source.ORIGINAL_TEST) == original(source.ORIGINAL_TEST),
                   'complete original scalar-leaf tests changed')
    ids = source.original_ids(original(source.ORIGINAL_TEST))
    payload = source.canonical({
        'schema': source.SCHEMA + '.history', 'historical_git': historical_git,
        'source_base_git': current_git, 'names': names, 'current': rows,
        'retained': retained, 'relations': relations, 'absent': absent, 'generated': generated})
    source.require(len(payload) <= source.package.MAX_BYTES, 'complete native history exceeds its source bound')
    packed = git.compressed(payload)
    profile = {
        'schema': source.SCHEMA, 'profile': source.PROFILE,
        'reader_template': source.pin(source.template(reader)),
        'source_base': {key: current_git[key] for key in ('head', 'tree')},
        'historical_source': {key: historical_git[key] for key in ('head', 'tree')},
        'support': support,
        'readers': readers,
        'history': {'path': source.ARCHIVE, 'raw': source.pin(payload), 'compressed': source.pin(packed)},
        'native': {'authority_paths': paths, 'cold_paths': cold,
                   'inputs': {name: source.pin(current(name)) for name in cold},
                   'added': sorted(set(paths) - set(old_paths)),
                   'removed': sorted(set(old_paths) - set(paths))},
        'release': {**{name: report[name] for name in (
            'catalog_profile', 'stages', 'publications', 'registered_dags', 'extension_stages')},
                    'required_sources': sorted(release['required_sources']),
                    'ordered_publications': list(release['publications'])},
        'author_relations': author_relations,
        'original_ids': ids,
        'registration': {'source_files': list(source.leaf.workspace._source_files(
                current('tools/hia_selfhost_contract.py'))),
                         'manifest': source.package.manifest_names(current('MANIFEST.in'))},
        'generated_artifacts': {source.CONTRACT: 'FRESH_NATIVE_PRODUCER_REQUIRED_AND_COLD_NOT_TRANSFERRED'},
        'qualification': source.QUALIFICATION,
    }
    raw = source.canonical(profile)
    capture.verify()
    if write:
        if previous is not None:
            source.require(replace_pending and previous['historical_source'] == profile['historical_source']
                           and previous['original_ids'] == ids
                           and previous['qualification'] == profile['qualification'],
                           'pending replacement changed the original source domain or its qualification')
        updated, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
            ('PROFILE_PIN = ' + repr(source.pin(raw))).encode(), reader)
        source.require(count == 1, 'one complete native source fixture binding required')
        (ROOT / source.ARCHIVE).write_bytes(packed)
        fixture_path.write_bytes(raw)
        (ROOT / source.SELF).write_bytes(updated)
    else:
        source.require(fixture_path.read_bytes() == raw and (ROOT / source.ARCHIVE).read_bytes() == packed,
                       'complete native source relation regeneration differs')
    return {'profile': source.pin(raw), 'history': profile['history'],
            'source_base': profile['source_base'], 'historical_source': profile['historical_source'],
            'current_native_sources': len(paths), 'current_cold_sources': len(cold),
            'stages': profile['release']['stages'], 'publications': profile['release']['publications'],
            'added_native_paths': profile['native']['added'], 'removed_native_paths': profile['native']['removed'],
            'complete_retained_inputs': len(names), 'original_tests': len(ids),
            'qualification': source.QUALIFICATION}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-base')
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--replace-pending', action='store_true')
    args = parser.parse_args()
    print(json.dumps(generate(source_base=args.source_base, write=args.write,
                              replace_pending=args.replace_pending), sort_keys=True))
