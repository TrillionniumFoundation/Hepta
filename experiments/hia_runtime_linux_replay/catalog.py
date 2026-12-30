"""Closed list of original files, reference records and observable roles."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import json

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parent
IDS = (328, 529, 535, 536, 537, 539, 540, 615, 623)
LITERALS = {328, 623}
NEW = {529, 535}
LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
SOURCE = 'd547257cbf30a0320fb557f81177295ff2636edac62df4e50a08b5a7a517856b'
PRIOR = '9c16c664dbde5dea208dcde253f6c1a65985db65735f019389c7e68a57ac12c2'
AFTER = '368a88107f92e2b9220e6f6495bbf663b1a58fc458801d77298c2fd60b78c9fb'
FIXTURES = 'f3824a4f1a68396ac1f63c6f8673afb0fa46237199152d7b6afa6affc4d19684'
REFERENCES = {
    'packing': ('hia_arm64_portable_inputs/receipts.jsonl',
                'af32067c5cc443b0c93b7d73b4a8fdfaac18d0f6fc6cdabfe65938817e146f56'),
    'projection': ('hia_portable_projection/result.json',
                   'f1e0a0cfa32e169e0c6152568be4821b469637cffef7c92fda704e0864751fdb'),
    'prefixes': ('hia_portable_projection/prefixes.json',
                 '6fa5a24c83b9c3fa32f90a0346a8999d7c41dcaa322b5789380fef2eddccf3eb'),
    'chain': ('hia_portable_message_chain/chain.json',
              'af12a1079b937034b39aadc8a19a0e6aa83bed69626a93b7826a611e171f463a'),
    'empty': ('hia_empty_schema/result.json',
              'aeecaeb9a9fbc773f6753ed409fda2fe0f2cc5919270cd375fee598c8b5b078e')
}


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def pin(path, expected):
    data = path.read_bytes()
    need(digest(data) == expected, ('identity', str(path)))
    return data


def lines(data):
    return list(map(json.loads, data.splitlines()))


def load_refs(runtime):
    items = {}
    for key, (path, stamp) in REFERENCES.items():
        data = pin(runtime/'experiments'/path, stamp)
        if key != 'packing':
            items[key] = json.loads(data)
    items['fixtures'] = json.loads(pin(HERE/'fixtures.json', FIXTURES))
    return SimpleNamespace(**items)


def stage(runtime, destination):
    # Additional experiments in the later Runtime tree are not part of the
    # 791-file inventory. Expose exactly that set to the unchanged replay.
    load_refs(runtime)
    records = lines(pin(EXP/'hia_runtime_corpus/sources.jsonl', SOURCE))
    need(len(records) == len({r[0] for r in records}) == 791, 'paths')
    destination.mkdir(mode=0o700)
    count = 0
    for relative, stamp, _ in records:
        src = runtime/relative
        need(src.is_file() and not src.is_symlink() and src.resolve().is_relative_to(runtime), relative)
        raw = pin(src, stamp)
        dst = destination/relative
        dst.parent.mkdir(parents=True, exist_ok=True)
        with dst.open('xb') as stream:
            stream.write(raw)
        dst.chmod(0o400)
        count += len(raw)
    need(count == 121163662, 'source size')
    print('Pinned 791 original HIA files and 5 portable reference files')


def inventory(ledger):
    rows = lines(pin(ledger, LEDGER))
    prior = lines(pin(EXP/'hia_runtime_memory_packing/remaining.jsonl', PRIOR))
    pending = {r['index']: r['path'] for r in prior}
    need(len(rows) == 791 and len(pending) == len(prior) == 336, 'ledger')
    need(set(IDS) & pending.keys() == NEW | LITERALS | {615}, 'prior classification')
    for i in IDS:
        r = rows[i]
        need(not r['elf'] and r['route'] == 'plain', ('original', i))
        if i in pending:
            need(pending[i] == r['path'], ('prior', i))
        if i in NEW:
            need(sum(s['source'] == r['source'] for s in rows) == 1, ('duplicate', i))
    return rows


def role(kind):
    if kind in ('direct', 'project'):
        return 'positive'
    if kind in ('message', 'request', 'parser', 'transition'):
        return 'dependency'
    if kind == 'reject':
        return 'reject'
    need(kind in ('literal', 'empty-object', 'repeat', 'resize', 'capacity', 'diagnostic'), kind)
    return 'control'


def references(refs):
    cases = {}
    for r in refs.projection['calls'] + refs.chain['calls']:
        cases[r['index'], r['label']] = r
    # Original empty-schema receipts have packet digests without wire sizes.
    sizes = (26, 26, 26, 35, 51, 39, 39, 30, 36, 36, 34, 36, 39, 45, 42, 33,
             31, 31, 31, 548, 548, 26, 26, 26, 26, 27, 27, 27, 32, 30, 26)
    for r, size in zip(refs.empty['records'], sizes, strict=True):
        kind = 'reject' if r['status'] is None else 'empty-object'
        cases[615, r['label']] = dict(r, role=kind, result=r['expected'], size=[size, r['cap'], r['work']])
    for item in refs.prefixes:
        for r in item['cases']:
            data = {'byte': b'X', 'braces': b'{}', 'both': b'X'}.get(r['label'], b'')
            need(len(data) == r['size'], 'input length')
            kind = 'literal' if r['result'] == item['size'] else 'reject'
            cases[item['index'], r['label']] = dict(r, role=kind, packet=digest(data),
                size=[len(data), r['capacity'], 4096], state=digest(bytes([60])*4096))
    need(len(cases) == 146 and {i for i, _ in cases} == set(IDS), 'reference set')
    return cases


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('runtime', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    stage(args.runtime.resolve(strict=True), args.destination)
