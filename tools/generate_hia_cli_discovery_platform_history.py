"""Build exact CLI source relations from the two Git commits and retained blobs.

The retained directory must contain all eight complete files. Each file must be
accepted by every unchanged predecessor relation before any fixture is emitted.
No network access or product qualification is performed by this author.
"""
from __future__ import annotations
import argparse
import base64
from difflib import SequenceMatcher
import json
from pathlib import Path
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_cli_discovery_platform_history as history


def relation(before, after):
    record = {'before': history.pin(before), 'after': history.pin(after),
              'before_git_blob': history.blob(before), 'after_git_blob': history.blob(after),
              'relation': None, 'relation_zlib_base64': None}
    if before == after:
        return record
    old, new = before.splitlines(keepends=True), after.splitlines(keepends=True)
    offsets = []
    for lines in (old, new):
        values = [0]
        for line in lines:
            values.append(values[-1] + len(line))
        offsets.append(values)
    hunks = []
    for tag, a, b, c, d in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag != 'equal':
            hunks.append({'old_offset': offsets[0][a], 'new_offset': offsets[1][c],
                          'old_hex': b''.join(old[a:b]).hex(), 'new_hex': b''.join(new[c:d]).hex()})
    value = {'old_bytes': len(before), 'old_sha256': record['before']['sha256'],
             'new_bytes': len(after), 'new_sha256': record['after']['sha256'], 'hunks': hunks}
    raw = history.canonical(value)
    record.update(relation=history.pin(raw),
                  relation_zlib_base64=base64.b64encode(zlib.compress(raw, 9)).decode())
    history.require(history.inverse(after, record) == before, 'authored complete inverse differs')
    return record


def git_source(commit, name):
    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT),
        'show', commit + ':' + name], env={'PATH': '/usr/bin:/bin', 'LANG': 'C',
        'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1'}, timeout=30)


def git_proof(commit):
    raw = subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT),
        'cat-file', 'commit', commit], timeout=30)
    root = raw.split(b'\n', 1)[0].split()[1].decode()
    proof = {'commit_base64': base64.b64encode(raw).decode(), 'trees': {}}
    for name in sorted(set(history.PATHS) | set(history.IMMUTABLE)):
        identity = root
        for part in name.split('/')[:-1]:
            if identity not in proof['trees']:
                data = subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT),
                    'cat-file', 'tree', identity], timeout=30)
                proof['trees'][identity] = {**history.pin(data),
                    'zlib_base64': base64.b64encode(zlib.compress(data, 9)).decode()}
            data = zlib.decompress(base64.b64decode(proof['trees'][identity]['zlib_base64']))
            at = 0
            while at < len(data):
                space, zero = data.index(b' ', at), data.index(b'\0', at)
                if data[space+1:zero].decode() == part:
                    identity = data[zero+1:zero+21].hex()
                    break
                at = zero + 21
            else:
                raise ValueError('committed Git directory is absent: ' + name)
        if identity not in proof['trees']:
            data = subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT),
                'cat-file', 'tree', identity], timeout=30)
            proof['trees'][identity] = {**history.pin(data),
                'zlib_base64': base64.b64encode(zlib.compress(data, 9)).decode()}
    history.git_inputs(proof, commit)
    return proof


def generation(retained_root, *, base=None, proofs=None):
    retained_root = Path(retained_root).resolve(strict=True)
    retained = {name: history.previous.read(retained_root / name)[0] for name in history.PATHS}
    immutable = {name: history.previous.read(ROOT / name)[0] for name in history.IMMUTABLE}
    # This checks all old byte pins, Git blob identities, and each intermediate
    # plus composed predecessor before accepting any newly authored relation.
    history.original_inputs(retained, immutable)
    current = {name: history.previous.read(ROOT / name)[0] for name in history.PATHS}
    base = ({name: git_source(history.BASE_COMMIT, name) for name in history.PATHS}
            if base is None else base)
    proofs = ({'base': git_proof(history.BASE_COMMIT), 'product': git_proof(history.PRODUCT_COMMIT)}
              if proofs is None else proofs)
    base_git = history.git_inputs(proofs['base'], history.BASE_COMMIT)
    product_git = history.git_inputs(proofs['product'], history.PRODUCT_COMMIT)
    for name, raw in current.items():
        history.require(history.blob(raw) == product_git[name]
                        and history.blob(base[name]) == base_git[name],
                        'source differs from the declared complete Git objects: ' + name)
    files = {name: {'to_base': relation(base[name], current[name]),
                    'to_retained': relation(retained[name], current[name])}
             for name in history.PATHS}
    provenance = {}
    for name, raw in retained.items():
        source = 'https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs/' + history.blob(raw)
        provenance[name] = {'git_blob': history.blob(raw), 'authority': source}
    value = {'schema': 'hepta.hia.cli-discovery-platform-history.v1',
             'base_commit': history.BASE_COMMIT, 'product_commit': history.PRODUCT_COMMIT,
             'reader_template': history.pin(history.reader_template((ROOT / history.SELF).read_bytes())),
             'qualification': history.QUALIFICATION,
             'immutable': {name: history.pin(raw) for name, raw in immutable.items()},
             'files': files, 'retained_provenance': provenance, 'git': proofs}
    return history.canonical(value)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--retained-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=ROOT / history.FIXTURE)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    if args.check:
        held = history.PlatformHistory(ROOT)
        raw = generation(args.retained_root, base=held.base, proofs=held.fixture['git'])
        held.verify()
        history.require(args.output.read_bytes() == raw, 'platform history fixture does not regenerate')
    else:
        raw = generation(args.retained_root)
        args.output.write_bytes(raw)
    print(json.dumps({'fixture': str(args.output), **history.pin(raw),
                      'qualification': history.QUALIFICATION}, sort_keys=True))


if __name__ == '__main__':
    main()
