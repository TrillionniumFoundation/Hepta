"""Read the complete original borrowed draft as data, without executing it."""
from __future__ import annotations
import base64
import copy
from hashlib import sha256
import json
from pathlib import Path
import zlib

from tools.generate_hia_borrowed_history import COMMIT, FIXTURE, SOURCES, BORROWED_ASSETS, git_id

ROOT = Path(__file__).resolve().parents[1]
COMPILER_SHA256 = 'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76'


def unpack(row):
    if type(row) is not dict or type(row['data_zlib_base64']) is not str or len(row['data_zlib_base64']) > 12 << 20:
        raise ValueError('retained borrowed source encoding differs')
    decoder = zlib.decompressobj()
    raw = decoder.decompress(base64.b64decode(row['data_zlib_base64'], validate=True), (8 << 20) + 1)
    if (not decoder.eof or decoder.unused_data or decoder.unconsumed_tail
            or type(row['bytes']) is not int or len(raw) != row['bytes'] or len(raw) > 8 << 20
            or sha256(raw).hexdigest() != row['sha256']):
        raise ValueError('retained borrowed source bytes differ')
    return raw


def read_history(root=ROOT):
    path = Path(root) / FIXTURE
    raw = path.read_bytes()
    if len(raw) > 8 << 20:
        raise ValueError('complete retained borrowed archive exceeds its bound')
    value = json.loads(raw)
    if (type(value) is not dict or set(value) != {'schema', 'commit', 'root_tree', 'git_objects',
            'sources', 'absent_generated_assets', 'classification', 'historical_tests_executed',
            'native_qualification_transferred', 'whole_native_delivery_qualified'}
            or (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode() != raw
            or value['schema'] != 'hepta.hia.borrowed-draft-history.v1' or value['commit'] != COMMIT
            or set(value['sources']) != set(SOURCES)
            or value['absent_generated_assets'] != list(BORROWED_ASSETS)
            or value['classification'] != 'COMPLETE_PROTOTYPE_SOURCE_WITHOUT_GENERATED_BORROWED_HIA_ASSETS'
            or any(value[key] is not False for key in ('historical_tests_executed',
                     'native_qualification_transferred', 'whole_native_delivery_qualified'))):
        raise ValueError('borrowed original prototype scope differs')
    objects = value['git_objects']
    decoded = {}
    for identifier, row in objects.items():
        body = unpack(row)
        if row['kind'] not in ('tree', 'commit') or git_id(row['kind'], body) != identifier:
            raise ValueError('retained borrowed Git object differs')
        decoded[identifier] = body
    if (objects[COMMIT]['kind'] != 'commit'
            or decoded[COMMIT].split(b'\n', 1)[0] != ('tree ' + value['root_tree']).encode()):
        raise ValueError('retained borrowed commit/tree relation differs')
    def resolve(name):
        identifier = value['root_tree']
        parts = name.split('/')
        for i, part in enumerate(parts):
            if objects[identifier]['kind'] != 'tree':
                raise ValueError('retained borrowed source parent is not a Git tree')
            body, pos, rows = decoded[identifier], 0, {}
            while pos < len(body):
                stop = body.index(b'\0', pos)
                mode, label = body[pos:stop].decode().split(' ', 1)
                if label in rows or len(body) - stop < 21:
                    raise ValueError('retained borrowed tree membership differs')
                rows[label] = mode, body[stop + 1:stop + 21].hex()
                pos = stop + 21
            if part not in rows:
                return None
            mode, identifier = rows[part]
            if i < len(parts) - 1 and mode != '40000':
                raise ValueError('retained borrowed source parent mode differs')
        return mode, identifier
    sources = {}
    for name, row in value['sources'].items():
        source = unpack(row)
        if (row['mode'] not in ('100644', '100755')
                or resolve(name) != (row['mode'], row['git_blob'])
                or git_id('blob', source) != row['git_blob']):
            raise ValueError('complete retained borrowed Git blob differs: ' + name)
        sources[name] = source
    if any(resolve(name) is not None for name in BORROWED_ASSETS):
        raise ValueError('retained draft asset-absence proof differs')
    if sha256(sources['examples/hia_bootstrap/selfhost.hepta']).hexdigest() != COMPILER_SHA256:
        raise ValueError('complete original borrowed compiler differs')
    if path.read_bytes() != raw:
        raise ValueError('retained borrowed archive changed during reading')
    return sources


def original_compiler_source(root=ROOT):
    """Return the complete exact v8 witness through its offline Git proof.

    The current compiler may evolve; it never substitutes for this historical
    subject, and observing this subject transfers no current qualification.
    """
    return read_history(root)['examples/hia_bootstrap/selfhost.hepta']


def original_functions(root=ROOT):
    from hepta.hia_agent_assembly import assemble_program
    source = original_compiler_source(root)
    program = assemble_program(source).as_dict()
    return {fn['name']: fn for fn in program['functions']}


def compiler_workspace(entry='f15', root=ROOT):
    functions = original_functions(root)
    if entry not in ('f15', 'f37'):
        raise ValueError('explicit retained borrowed entry required')
    modules = []
    for name, module, exported, imports in (
            ('f15', 'compiler_parent', ['f15'], [{'alias': 'f37', 'module': 'compiler_read64', 'symbol': 'f37'}]),
            ('f37', 'compiler_read64', ['f37'], [])):
        modules.append({'core': {'schema': 'hepta.hia.program.v8', 'module': module,
                                 'functions': [copy.deepcopy(functions[name])]},
                        'exports': exported, 'imports': imports})
    return {'schema': 'hepta.hia.core-workspace.v1',
            'entry': 'compiler_parent' if entry == 'f15' else 'compiler_read64', 'modules': modules}
