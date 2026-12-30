"""Reconstruct the one-line HIA compatibility variant without touching the reference."""
from argparse import ArgumentParser
from difflib import unified_diff
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ROOT = 'hia/qualification/multi_read_body/v1/codec_reserved_native_build'
OLD = 'reference/previous_body.hepta'
FIXED = 'native/multi_read_body.hepta'
OLD_SHA = '20917dc37a0d62eb3bd4ad8e180c3a4476a161c3f7bc745442c097565801d9b3'
FIXED_SHA = 'e42dac45a0a3d37f9727981c8c939c278e0499d3c3c6d25f68db0cdcbdc1337c'
RAW_SHA = '3256010579b26d5a15fad0deb1e0ff516554b681f76d60ceffe4cbf7001afef7'
CORE_SHA = 'b3f98e2471a21efe78e42b61a0473b224d15b905888b6b29a50de8b62255f260'
FLAT_SHA = 'ef5a715717ba077d1aaf17460b4d8be73b76a392988ce10889f708d3a7f51f2f'
CODEC = 'f58ab824ecb47545f19cd1d0daded9e41fca5457110693677d84e393e3098f23'
BEFORE = b'  v33:u64 = call(v9,v32) {"function":"f25"}'
AFTER = b'  v33:u64 = const() {"value":0}'
PINS = {
    'PROVENANCE.json': 'd26496163199278dece2745968f6ca035ace56a226a4d8100de2dc42e8a488bd',
    'authoring/author_multi_read_body.py': '4601fa8591c3e00a0bc1c571dc2cc980baab91f0c7d45cd655e06332a7718204',
    'authoring/multi_read_body.pseudo': 'c16539801cb53800b944a4d146fdfabe602b551c8443bac9cc6d2780d1889b1d',
    'native/multi_read_body.pseudo': '1878220d6b53115557a77455810ff394de80199085f3630c1be2588c32c46269',
    'NATIVE_ABI.md': 'f694d8f1a1ba71aa9f6ea2fb947394cb1ccb790011b71ffda87539cea9c09cfc',
}


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(blob):
    return sha256(blob).hexdigest()


def read(path, pin):
    blob = path.read_bytes()
    need(digest(blob) == pin, path.name)
    return blob


def apply(original):
    need(digest(original) == OLD_SHA and original.count(BEFORE) == 1, 'old body')
    raw = original.replace(BEFORE, AFTER)
    need(digest(raw) == RAW_SHA, 'compatibility body')
    changed = [n+1 for n, (u, v) in
               enumerate(zip(original.splitlines(), raw.splitlines(), strict=True)) if u != v]
    need(changed == [2757], 'single line')
    return raw


def patch(original, raw):
    name = ROOT+'/'+OLD
    return ''.join(unified_diff(original.decode().splitlines(True),
                                raw.decode().splitlines(True), 'a/'+name, 'b/'+name)).encode()


def variant(runtime):
    source = runtime/ROOT
    old = read(source/OLD, OLD_SHA)
    new = apply(old)
    need((HERE/'reserved-zero.patch').read_bytes() == patch(old, new), 'patch file')
    fixed = read(source/FIXED, FIXED_SHA)
    for name in ('native', 'reference'):
        read(source/name/'binary_codec.hepta', CODEC)
    return old, new, fixed


def author(root):
    # Inspect pinned source and provenance as data. Never import or run the author.
    pinned = {name: read(root/name, stamp).decode() for name, stamp in PINS.items()}
    source = pinned['authoring/multi_read_body.pseudo']
    expanded = pinned['native/multi_read_body.pseudo']
    generator = pinned['authoring/author_multi_read_body.py']
    provenance = json.loads(pinned['PROVENANCE.json'])
    for text, packet in ((source, 'PACKET'), (expanded, '(get(w,304)+66048)')):
        body = text.split('def result_flow(', 1)[1].split('if phase==71:', 1)[0]
        need(f'put(w,{packet}+16,0)' in body and f'copy_within(w,{packet}+24,' in body, packet)
    need('assert changed==[names["result_flow"]]' in generator and
         'reserved_word_offset=16,reserved_word_value=0' in generator, 'author')
    need(provenance['files'][OLD]['sha256'] == OLD_SHA and
         provenance['files']['reference/binary_codec.hepta']['sha256'] == CODEC, 'history')
    need('reserved zero' in provenance['codec_reserved_header_correction']['reason'], 'reason')
    return dict(checked=PINS, historical_author=provenance['codec_reserved_header_correction']['previous_author'],
                generator_corrected=True, generator_executed=False, offset=16, word=0)


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--runtime', type=Path, required=True)
    cli.add_argument('--author-root', type=Path)
    cli.add_argument('--output', type=Path)
    args = cli.parse_args()
    old, new, fixed = variant(args.runtime)
    report = dict(before=digest(old), after=digest(new), official=digest(fixed),
                  patch=digest(patch(old, new)), changed_line=2757)
    if args.author_root:
        report['author'] = author(args.author_root)
    if args.output:
        with args.output.open('xb') as f:
            f.write(new)
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
