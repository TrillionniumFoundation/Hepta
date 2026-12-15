"""Author one explicit data relation; never replace retained fixtures or run HIA."""
from pathlib import Path
from hashlib import sha1, sha256
import base64
import difflib
import json
import sys
import zlib

BASE = Path(__file__).resolve().parent
ROOT = BASE / 'source'
sys.path.insert(0, str(ROOT))
from tools.hia_frozen_component_sources import history_inverse


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def relation(old, new):
    """Complete disjoint line splices, each checked by the unchanged inverse."""
    if old == new:
        return {'identity': pin(old)}
    old_lines, new_lines = old.splitlines(keepends=True), new.splitlines(keepends=True)
    offsets = []
    for lines in (old_lines, new_lines):
        values = [0]
        for line in lines:
            values.append(values[-1] + len(line))
        offsets.append(values)
    hunks = []
    for tag, a, b, c, d in difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False).get_opcodes():
        if tag != 'equal':
            hunks.append({'old_offset': offsets[0][a], 'new_offset': offsets[1][c],
                'old_hex': old[offsets[0][a]:offsets[0][b]].hex(),
                'new_hex': new[offsets[1][c]:offsets[1][d]].hex()})
    record = {'old_bytes': len(old), 'new_bytes': len(new),
        'old_sha256': sha256(old).hexdigest(), 'new_sha256': sha256(new).hexdigest(),
        'hunks': hunks}
    assert history_inverse(new, record, {k: pin(old)[k] for k in ('bytes', 'sha256')}) == old
    raw = (json.dumps(record, sort_keys=True, separators=(',', ':')) + '\n').encode()
    assert len(raw) <= 4 << 20
    packed = zlib.compress(raw, level=9)
    assert zlib.decompress(packed) == raw
    return {'record': pin(raw), 'zlib_base64': base64.b64encode(packed).decode()}


old_fixture_path = 'tests/fixtures/hia_cli_discovery_aarch64_source_successor.json'
old_fixture = json.loads((ROOT / old_fixture_path).read_bytes())
paths = (*old_fixture['files'], 'tests/hia_distribution_fixture.py', 'hepta/hia_cli_native.py')
assert len(paths) == 9 and len(set(paths)) == 9
records = {}
for name in paths:
    original, previous, current = [(BASE / where / name).read_bytes()
                                    for where in ('retained', 'native', 'source')]
    if name in old_fixture['files']:
        assert pin(original)['git_blob'] == old_fixture['files'][name]['old_git_blob']
    records[name] = {'current': pin(current), 'native_predecessor': pin(previous),
        'original': pin(original), 'to_native_predecessor': relation(previous, current),
        'to_original': relation(original, current)}

word_name = 'tools/generate_hia_cli_discovery_json.py'
portable = (BASE / 'retained/portable_intermediate.py').read_bytes()
ast_fixture = json.loads((ROOT / 'tests/fixtures/hia_cli_discovery_ast_identity_successor.json').read_bytes())
assert pin(portable)['git_blob'] == ast_fixture['current_git_blob']
step = ast_fixture['to_predecessor']
word = history_inverse(portable, step, {'bytes': step['old_bytes'], 'sha256': step['old_sha256']})
assert pin(word)['git_blob'] == ast_fixture['predecessor_git_blob']
(BASE / 'retained/word_intermediate.py').write_bytes(word)
author = (ROOT / word_name).read_bytes()
intermediates = {name: {'predecessor': pin(raw), 'relation': relation(raw, author)}
                 for name, raw in [('generic_word', word), ('portable_ast', portable)]}

generation = json.loads((BASE.parent / 'discovery-v2-originals/generation-004/GENERATION.json').read_bytes())
expected_path = BASE.parent / 'discovery-v2-originals/standalone-001/expected.json'
standalone_capabilities = json.loads(expected_path.read_bytes())
from tools import generate_hia_cli_discovery_json as generator
capabilities = generator.capabilities_from_source((ROOT / 'hepta/cli.py').read_text())
standalone_sources = generator.identities(standalone=True)
assert standalone_sources[:-1] == generation['sources']
assert standalone_sources[-1]['path'] == 'tools/generate_hia_agent_stdio.py'
for row in generation['sources']:
    assert pin((ROOT / row['path']).read_bytes()) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
assert len(generation['sources']) == 19
old_domain_paths = ['tools/hia_cli_discovery_source_history.py', old_fixture_path,
    'tests/fixtures/hia_cli_discovery_generic_word_successor.json',
    'tests/fixtures/hia_cli_discovery_ast_identity_successor.json',
    'tests/fixtures/hia_cli_discovery_optional_helper_successor.json',
    'tools/hia_frozen_component_sources.py']
fixture = {'schema': 'hepta.hia.cli-discovery-build-profiles-source-successor.v1',
    'scope': 'CURRENT_BUILD_PROFILES_U64_WITH_COMPLETE_RETAINED_CLI_CONTROLS',
    'source_basis': {'native_commit': '307db4c5cc79d931f86914a502f2dde0895095b8',
                     'main_commit': '9821f0f6e07612eab26e564580aa465ecda02eb0',
                     'validated_discovery_evidence_commit': 'd5b3d534c9b8c0c0472cad903fbd1f2266b1f0c4'},
    'original_domain': {p: pin((ROOT / p).read_bytes()) for p in old_domain_paths},
    'files': records, 'author_intermediates': intermediates,
    'generation_sources': generation['sources'],
    'standalone_generation_sources': standalone_sources,
    'current_generation': {k: generation[k] for k in ('source_sha256', 'source_bytes', 'counts', 'table_sha256')},
    'current_capabilities': capabilities,
    'standalone_capabilities': standalone_capabilities,
    'cold_qualification_transferred': False, 'whole_native_delivery_qualified': False}
out = ROOT / 'tests/fixtures/hia_cli_discovery_build_profiles_successor.json'
data = (json.dumps(fixture, indent=2, sort_keys=True) + '\n').encode()
with out.open('wb') as stream:
    stream.write(data)
assert out.read_bytes() == data
report = {'fixture': pin(data), 'paths': list(records),
    'original_domain': fixture['original_domain'], 'author_intermediates': {k: v['predecessor'] for k, v in intermediates.items()},
    'current_generation': fixture['current_generation'], 'native_product_executed': False,
    'retained_fixtures_unchanged': True}
(BASE / 'observations/FIXTURE_AUTHORING.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps(report, indent=2, sort_keys=True))
