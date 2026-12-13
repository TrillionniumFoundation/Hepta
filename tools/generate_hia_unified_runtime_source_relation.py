"""Author the exact unified native source registration and byte relations.

Development-only. This command never writes the native support contract and
does not execute a compiler, load an image or confer any qualification.
"""
from __future__ import annotations
import argparse
import ast
import difflib
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = '6e7111358cf738a4cbae58d1a1c5573b5b7303e8'
BASE_TREE = '58c9f77acd5c7644b1fb70bd02dbcbd2e4e69476'
SELF = 'tools/hia_unified_runtime_source_successor.py'
PROFILE = 'tests/fixtures/hia_unified_runtime_source_successor_v1.json'
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
COLD = 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json'
REGISTRATIONS = ('MANIFEST.in', 'tools/hia_selfhost_contract.py')
LEDGER = 'examples/hia_bootstrap/installed_release_ledger.hepta'
CHANGED = ["examples/hia_bootstrap/mcp_service_session.hepta","examples/hia_bootstrap/mcp_http_session_policy.hepta","tools/generate_hia_mcp_service_session.py","tools/bind_hia_installed_worker_provider.py"]
ADDITIONS = ["docs/HIA_INSTALLED_RELEASE_LEDGER.md","docs/HIA_INSTALLED_RELEASE_LEDGER_HELPER_V1.md","docs/HIA_UNIFIED_NATIVE_RUNTIME_1889.md","docs/HIA_WORKER_RELEASE_SUBJECT_V1.md","examples/hia_bootstrap/installed_release_ledger.hepta","hepta/hia_installed_release_helper_ops.py","hepta/hia_installed_release_journal.py","hepta/hia_installed_release_ledger_native.py","hepta/hia_installed_release_ledger_protocol.py","tests/fixtures/hia_unified_runtime_source_successor_v1.json","tests/test_hia_unified_runtime_native_profile.py","tests/test_hia_worker_release_subject.py","tools/build_hia_installed_release_ledger_candidate.py","tools/build_hia_mcp_service_session_candidate.py","tools/generate_hia_installed_release_ledger.py","tools/generate_hia_unified_runtime_source_relation.py","tools/hia_installed_release_ledger_helper.py","tools/hia_unified_runtime_native_profile.py","tools/hia_unified_runtime_source_successor.py","tools/hia_worker_release_subject.py","tools/qualify_hia_installed_release_ledger.py","tools/qualify_hia_installed_release_ledger_helper.py","tools/qualify_hia_mcp_whole_wire_admission.py"]
CONTRIBUTION_ROWS = [["c50bb173fc085b4591b9135aaa7b5134aebf1f61","docs/HIA_INSTALLED_RELEASE_LEDGER.md",7375,"b11f586e91a7f8b644b711b93d1294b399698000ee48a62f1455c7ac20af4500"],["c50bb173fc085b4591b9135aaa7b5134aebf1f61","examples/hia_bootstrap/installed_release_ledger.hepta",70936,"699fc626434ab5420a938e6565a05e8c71f2add1697e2c970908b331b48eb46d"],["c50bb173fc085b4591b9135aaa7b5134aebf1f61","hepta/hia_installed_release_ledger_native.py",3198,"641f44b2855332a0d2c45fb3cef121c873e5d1cb26dd3506d6386469e965b086"],["c50bb173fc085b4591b9135aaa7b5134aebf1f61","hepta/hia_installed_release_ledger_protocol.py",3215,"1ba7eb15105513f571f5922b939c9a1cd244d820d34db4cbcbba61f5d334e2d4"],["c50bb173fc085b4591b9135aaa7b5134aebf1f61","tools/build_hia_installed_release_ledger_candidate.py",3015,"bb9f23e621f01dfcd77398682fcd9ba32b6fbebc69b5295ea8cff4c62e185f02"],["c50bb173fc085b4591b9135aaa7b5134aebf1f61","tools/generate_hia_installed_release_ledger.py",12363,"3f65be8400e079b05d7a5fa727e618aa781100ec048b4fec6304ac2957880718"],["c50bb173fc085b4591b9135aaa7b5134aebf1f61","tools/qualify_hia_installed_release_ledger.py",24942,"97bbad73794ecbfa6cc1cc3654977da7366aef09c235a8c8bd4dbab694cc87bd"],["ce8a38df1f242d2edd655f60a881c7651f010faf","tools/hia_installed_release_ledger_helper.py",13274,"002304ea9b1175c209bba5efcb90594563da84f7615d6aaece7976443bb5583b"],["ce8a38df1f242d2edd655f60a881c7651f010faf","hepta/hia_installed_release_helper_ops.py",5839,"db94c7bbe3cf85f68b9262755644b13a5ad6927f9633fedc123cc6f06281ecdd"],["ce8a38df1f242d2edd655f60a881c7651f010faf","hepta/hia_installed_release_journal.py",19272,"461f2e2708d67fd5d9ff84d50b8a0bb1217a4b555e220d5a38fef92d2a098401"],["ce8a38df1f242d2edd655f60a881c7651f010faf","tools/qualify_hia_installed_release_ledger_helper.py",16616,"4c75bd847e3b62563d430bad6a3342217bb4ef2fb93c8017675d23ae34a701c3"],["ce8a38df1f242d2edd655f60a881c7651f010faf","docs/HIA_INSTALLED_RELEASE_LEDGER_HELPER_V1.md",8419,"0a12d26d6a057bf57e5157eeea55324879bd6fef7cb65e8752bbf5aa5fc59ccd"],["33c3a026adbe7e2c163dce1897e73e898da5aade","docs/HIA_WORKER_RELEASE_SUBJECT_V1.md",8004,"cf2229a4dbb3dbfd61b2cf04d30c405cffe9bec368e2c1c5d98eac075a82caf1"],["33c3a026adbe7e2c163dce1897e73e898da5aade","tests/test_hia_worker_release_subject.py",12073,"5d7fa8c64d8df7ec0a92f055a13491986a50f3d072cfc9ffb6ed1a47e258ad77"],["33c3a026adbe7e2c163dce1897e73e898da5aade","tools/hia_worker_release_subject.py",23811,"7421919e2a4871bc57730504b85ad299d33b9e7a715817c20be53f7fa86d77f9"],["33c3a026adbe7e2c163dce1897e73e898da5aade","tools/bind_hia_installed_worker_provider.py",10099,"cb0b3f436ff662ac57b6092cb8d61bfbd2a409f6daca0b9ece8c089750e4f679"],["4af1a0814eb171ef727da438334d8d85398ec84d","tools/generate_hia_mcp_service_session.py",16529,"4af750078b5f16b74a5c315d714d84f6ced3d10230bb4426f2cf1c0599793152"],["4af1a0814eb171ef727da438334d8d85398ec84d","examples/hia_bootstrap/mcp_service_session.hepta",292078,"a31ca829a21549674b1af25c12a77bfa2bb1470b564f5ff46a14152deae469af"],["4af1a0814eb171ef727da438334d8d85398ec84d","examples/hia_bootstrap/mcp_http_session_policy.hepta",319433,"71e7511a57a920a4458293139ae5d0aff0c1403b10f22a92c44a851eba6d6aa6"],["4af1a0814eb171ef727da438334d8d85398ec84d","tools/qualify_hia_mcp_whole_wire_admission.py",24507,"e3edb3c43add01c32090285112b7b41d6aebdeb817f8abbbf4713c5887f9a34d"],["4af1a0814eb171ef727da438334d8d85398ec84d","tools/build_hia_mcp_service_session_candidate.py",16199,"1c00d42005b5694deded4a4c9d19036b08111499a63e5d8735c5e406668dc4cd"]]
QUALIFICATION = {
    'physical_capture_rewritten': False,
    'historical_qualification_transferred': False,
    'native_execution_qualified': False,
    'cold_qualified': False,
    'installed_worker_qualified': False,
    'whole_native_delivery_qualified': False,
}


def require(value, message):
    if not value:
        raise ValueError('unified source registration author: ' + message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args], timeout=30)


def base(path):
    return git('show', BASE + ':' + path)


def literal(raw, name):
    values = [node.value for node in ast.parse(raw).body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == name
                      for target in node.targets)]
    require(len(values) == 1, 'one complete original declaration required: ' + name)
    return ast.literal_eval(values[0])


def declaration(raw, name, value):
    expression = name.encode() + b' = ' + repr(value).encode()
    current, count = re.subn(rb'(?m)^' + re.escape(name.encode()) + rb' = [^\n]+$',
                             lambda match: expression, raw)
    require(count == 1, 'one complete current declaration required: ' + name)
    return current


def byte_relation(path, before, after):
    old, new = before.splitlines(keepends=True), after.splitlines(keepends=True)
    old_offsets, new_offsets = [0], [0]
    for line in old:
        old_offsets.append(old_offsets[-1] + len(line))
    for line in new:
        new_offsets.append(new_offsets[-1] + len(line))
    edits = []
    for operation, a, b, c, d in difflib.SequenceMatcher(
            None, old, new, autojunk=False).get_opcodes():
        if operation != 'equal':
            edits.append({'old_offset': old_offsets[a], 'new_offset': new_offsets[c],
                          'old_hex': b''.join(old[a:b]).hex(),
                          'new_hex': b''.join(new[c:d]).hex()})
    return {'path': path, 'before': pin(before), 'after': pin(after), 'edits': edits}


def outputs():
    require(git('rev-parse', BASE + '^{tree}').decode().strip() == BASE_TREE,
            'the fixed A9 baseline tree is unavailable or differs')
    names = set(git('ls-tree', '-rz', '--name-only', BASE).decode().split('\0')[:-1])
    require(len(names) == 11002 and not set(ADDITIONS).intersection(names)
            and set(CHANGED) <= names and len(ADDITIONS) == len(set(ADDITIONS)) == 23,
            'fixed complete baseline or additive support domain differs')
    written = {}
    for path, key, count in ((AUTHORITY, 'paths', 1888), (COLD, 'files', 1887)):
        before = base(path)
        value = json.loads(before)
        require(len(value[key]) == count and LEDGER not in value[key],
                'the retained native inventory differs')
        value[key] = sorted([*value[key], LEDGER])
        written[path] = canonical(value)
        require((ROOT / path).read_bytes() in (before, written[path]),
                'native catalog contains an undeclared edit: ' + path)
    for path, anchor, additions in (
        ('MANIFEST.in', 'include tools/hia_enum_workspace_source_successor.py\n',
         ''.join('include ' + name + '\n' for name in ADDITIONS)),
        ('tools/hia_selfhost_contract.py',
         "    'tools/hia_enum_workspace_source_successor.py',\n",
         ''.join("    " + repr(name) + ",\n" for name in ADDITIONS)),
    ):
        original = base(path)
        a, b = anchor.encode(), additions.encode()
        require(original.count(a) == 1 and b not in original,
                'complete source-registration anchor differs')
        written[path] = original.replace(a, a + b, 1)
        require((ROOT / path).read_bytes() in (original, written[path]),
                'source registration contains an undeclared edit: ' + path)
    def current(path):
        return written.get(path, (ROOT / path).read_bytes())
    contributions = {}
    for commit, path, size, digest in CONTRIBUTION_ROWS:
        require(pin(current(path)) == {'bytes': size, 'sha256': digest},
                'complete fixed contribution differs: ' + path)
        contributions[path] = {'source_commit': commit, 'bytes': size, 'sha256': digest}
    prior = base('tools/hia_enum_workspace_source_successor.py')
    parents = {path: dict(zip(('bytes', 'sha256'), pair))
               for path, pair in literal(prior, 'PARENTS').items()}
    for path in ('tools/hia_enum_workspace_source_successor.py',
                 'tools/hia_enum_workspace_native_profile.py'):
        parents[path] = pin(base(path))
    require(all(pin(current(path)) == expected for path, expected in parents.items()),
            'one complete retained reader was modified')
    constructor = base('tools/hia_current_constructor_release_binding.py')
    constructor_names = tuple(literal(constructor, 'REGISTRATION_NAMES'))
    registration_rows = literal(constructor, 'REGISTRATION_RELATIONS')
    combined_rows = literal(constructor, 'ENUM_REGISTRATION_RELATIONS')
    constructor_relations = {}
    constructor_endpoints = {}
    for path in REGISTRATIONS:
        row, full = registration_rows[path], combined_rows[path]
        after = base(path)
        require(pin(after) == full['combined'], 'complete combined A9 endpoint differs')
        anchor, additions = row['anchor'].encode(), row['additions'].encode()
        require(after.count(anchor + additions) == after.count(additions) == 1,
                'complete constructor registration block differs')
        before = after.replace(anchor + additions, anchor, 1)
        require(pin(before) == full['enum_only'], 'complete acc84 endpoint differs')
        constructor_relations[path] = byte_relation(path, before, after)
        constructor_endpoints[path] = {'before': pin(before), 'after': pin(after)}
    paths = (AUTHORITY, COLD, *REGISTRATIONS, *CHANGED)
    relations = {path: byte_relation(path, base(path), current(path)) for path in paths}
    reader = (ROOT / SELF).read_bytes()
    for name, value in (
        ('PROFILE_PIN', None), ('SUPPORT_SOURCES', tuple(ADDITIONS)),
        ('PARENTS', parents), ('BASE_ENDPOINTS', {path: pin(base(path)) for path in paths}),
        ('CONSTRUCTOR_REGISTRATION_NAMES', constructor_names),
        ('CONSTRUCTOR_REGISTRATION_ENDPOINTS', constructor_endpoints),
        ('CONTRIBUTIONS', contributions),
    ):
        reader = declaration(reader, name, value)
    ast.parse(reader)
    support = {path: pin(current(path)) for path in ADDITIONS if path not in (SELF, PROFILE)}
    relation = {
        'schema': 'hepta.hia.unified-runtime-source-successor.v1',
        'scope': 'ONE_NATIVE_LEDGER_AND_TWO_WIRE_BODIES_WITH_COMPLETE_1888_SOURCE_INVERSE',
        'source_base': {'head': BASE, 'tree': BASE_TREE},
        'native_addition': LEDGER,
        'native_changes': CHANGED[:2],
        'source_relations': relations,
        'constructor_registration_relations': constructor_relations,
        'support': support, 'parents': parents, 'contributions': contributions,
        'reader_template': pin(reader), 'qualification': QUALIFICATION,
    }
    written[PROFILE] = canonical(relation)
    written[SELF] = declaration(reader, 'PROFILE_PIN', pin(written[PROFILE]))
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--write', action='store_true')
    action.add_argument('--check', action='store_true')
    arguments = parser.parse_args()
    generated = outputs()
    for path, raw in generated.items():
        target = ROOT / path
        if arguments.check:
            require(target.is_file() and target.read_bytes() == raw
                    and stat.S_IMODE(target.stat().st_mode) == 0o644
                    and target.stat().st_nlink == 1,
                    'normally authored source or canonical mode differs: ' + path)
        else:
            if not target.exists() or target.read_bytes() != raw:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            target.chmod(0o644)
    print(json.dumps({'schema': 'hepta.hia.unified-runtime-source-registration-author.v1',
                      'check': arguments.check,
                      'files': {path: pin(raw) for path, raw in generated.items()},
                      'native_execution_qualified': False, 'cold_qualified': False,
                      'native_contract_written': False}, sort_keys=True))


if __name__ == '__main__':
    main()
