"""Move the publication loader's request admission into its HIA policy owner.

This successor retains all three complete publication-admission predecessors.
Only the original 147-byte loader admission region changes in the machine
carrier. Operating-system actions, identity checks and state transitions keep
their original bytes and offsets. This does not qualify the whole bridge.
"""
from __future__ import annotations

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_program import verify_program
from tools import generate_hia_publication_env_admission as previous
from tools.generate_hia_core_register_bindings import wrappers

ROOT = Path(__file__).resolve().parents[1]
SOURCE, PACKER, ADAPTER = previous.SOURCE, previous.PACKER, previous.ADAPTER
NATIVE_PATHS = (SOURCE, PACKER, ADAPTER)
FIXTURE = 'tests/fixtures/hia_publication_loader_admission_predecessor.json.gz'
MAGIC = b'HIAPLA01'
START, END, REFUSAL = 0x2026, 0x20b9, 0x2392
BASE = {
    SOURCE: (53968, 'ac4512bbeb001edf4d13e90e359b626937a4cb51456a4a7287d4eaf0b3662733'),
    PACKER: (352155, '11ef804e405612b1f058c705f795c558ffa6e337844447f5a5e56c85ac155aa1'),
    ADAPTER: (48135, 'aa0af09a6a6d0839a259a3ac4110b4aff40bc2ed30f285d712001021f4ce63ae'),
}

POLICY = '''def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) == 16:
        if f13(w, 0) == META_MAGIC:
            return publication_loader_admission(s, o, w)
    return f0_before_publication_loader_admission(s, o, w)

def publication_loader_admission(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 128 or length(o) != 0 or length(w) != 16:
        return 0
    if f13(w, 0) != META_MAGIC or f13(w, 8) != 0:
        return 0
    if publication_word(s, 0) != REQUEST_MAGIC:
        return 0
    operation = publication_word(s, 8)
    if operation > 4:
        return 0
    at = 16
    while at < 128:
        permitted = 0
        if operation == 0 and at <= 32:
            permitted = 1
        if operation == 3 and at >= 24 and at <= 40:
            permitted = 1
        if permitted == 0 and publication_word(s, at) != 0:
            return 0
        at = at + 8
    if operation == 0:
        if publication_word(s, 16) == 0:
            return 0
        if publication_word(s, 24) > 2147483647 or publication_word(s, 32) > 2147483647:
            return 0
    return 1
'''


def checked(path, raw):
    if type(raw) is not bytes or (len(raw), sha256(raw).hexdigest()) != BASE[path]:
        raise ValueError('complete publication loader predecessor differs: ' + path)
    return raw


def fixture(root=ROOT):
    item = json.loads(gzip.decompress((Path(root) / FIXTURE).read_bytes()))
    if set(item) != {'schema', 'sources'} or item['schema'] != 'hepta.hia.publication-loader-admission-predecessor.v1':
        raise ValueError('publication loader predecessor schema differs')
    if set(item['sources']) != set(NATIVE_PATHS):
        raise ValueError('complete publication loader predecessor domain differs')
    return {name: checked(name, raw.encode('ascii')) for name, raw in item['sources'].items()}


def wrap(base, policy, name):
    text = base.decode('ascii')
    if text.count('fn f0(') != 1 or '"function":"f0"' in text:
        raise ValueError('original publication loader entry differs')
    header, body = text.split('\n', 1)
    body = body.replace('fn f0(', 'fn f0_before_publication_loader_admission(', 1)
    additions = wrappers(header + '\n' + body, policy, name)
    return (header + '\n' + additions + body).encode('ascii')


def source_transform(base):
    checked(SOURCE, base)
    policy = POLICY.replace('META_MAGIC', str(int.from_bytes(MAGIC, 'little')))
    policy = policy.replace('REQUEST_MAGIC', str(int.from_bytes(b'HIANLCF2', 'little')))
    return wrap(base, policy, 'publication_loader_admission')


def loader_transport():
    return f'''# The caller has already admitted disjoint bounded memory views.
 movabs rax,{int.from_bytes(MAGIC, 'little')}
 mov [rsp],rax
 mov QWORD PTR [rsp+8],0
 mov rdi,r12
 mov rsi,r15
 mov rdx,r13
 xor ecx,ecx
 mov r8,rsp
 mov r9d,16
# Reuse the existing typed-policy owner binding without adding a call hole.
 lea rax,[rip+.Lpublication_base+{previous.OWNER_HOLE + 4}]
 movsxd r10,DWORD PTR [rip+.Lpublication_base+{previous.OWNER_HOLE}]
 add rax,r10
 call rax
 cmp eax,1
 jne .Lpublication_base+{REFUSAL}
 jmp .Lpublication_base+{END}
 .org {END},0x90
'''


def adapter_transform(base):
    checked(ADAPTER, base)
    original, _ = previous.assembled_text(base)
    left, right = previous.SPANS[0][1], previous.SPANS[1][0]
    if not left < START < END < right:
        raise ValueError('loader span is not in its complete retained carrier group')
    before = previous.bytes_lines(original[left:right])
    after = (previous.bytes_lines(original[left:START]) + loader_transport()
             + previous.bytes_lines(original[END:right]))
    text = base.decode('ascii')
    if text.count(before) != 1:
        raise ValueError('complete retained publication carrier group differs')
    result = text.replace(before, after, 1).encode('ascii')
    current, _ = previous.assembled_text(result)
    if current[:START] != original[:START] or current[END:] != original[END:]:
        raise ValueError('publication loader successor changes retained carrier bytes')
    return result, original, current


def packer_transform(base, carrier):
    checked(PACKER, base)
    code_end = END
    while code_end > START and carrier[code_end - 1] == 0x90:
        code_end -= 1
    patch = ['def publication_loader_patch(o:mutbuf) -> u64:']
    if code_end < END:
        patch.append(f'    fill_range(o, {64 + code_end}, {END - code_end}, 144)')
    for at in range(START, code_end, 8):
        word = carrier[at:min(at + 8, code_end)]
        patch.append(f'    f28(o, {64 + at}, {int.from_bytes(word, "little")}, {len(word)})')
    patch.append('    return 0')
    policy = '''def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    result = publication_loader_pack_status(f0_before_publication_loader_admission(s, o, w))
    if result == 4294967295 or result == 4294967294:
        return result
    publication_loader_patch(o)
    return result

def publication_loader_pack_status(status:u64) -> u64:
    return status

''' + '\n'.join(patch) + '\n'
    return wrap(base, policy, 'publication_loader_carrier_binding')


def check_program(raw):
    if len(raw) > 1 << 20:
        raise ValueError('original publication source byte limit exceeded')
    doc = _parse_assembly_document(raw)
    verify_program(doc)
    counts = (len(doc['functions']), sum(len(f['blocks']) for f in doc['functions']),
              sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
              max(len(f['blocks']) for f in doc['functions']))
    if any(value > bound for value, bound in zip(counts, (128, 1536, 8192, 256), strict=True)):
        raise ValueError('original publication compiler bounds exceeded: ' + repr(counts))
    return dict(zip(('functions', 'blocks', 'operations', 'maximum_function_blocks'), counts, strict=True))


def transformed(root=ROOT):
    old = fixture(root)
    adapter, before, after = adapter_transform(old[ADAPTER])
    result = {SOURCE: source_transform(old[SOURCE]), ADAPTER: adapter,
              PACKER: packer_transform(old[PACKER], after)}
    for path, raw in result.items():
        if path.endswith('.hepta'):
            check_program(raw)
    return old, result


def generated(root=ROOT):
    old, result = transformed(root)
    for path, raw in result.items():
        actual = (Path(root) / path).read_bytes()
        if actual not in (old[path], raw):
            raise ValueError('unrelated complete publication loader endpoint: ' + path)
    return result


def predecessor(path, raw, root=ROOT):
    old, result = transformed(root)
    if path not in old:
        raise ValueError('publication loader source outside complete predecessor domain')
    if raw == old[path]:
        return raw
    if result[path] != raw:
        raise ValueError('unrelated publication loader successor: ' + path)
    return old[path]


def retained_reader(read, root=ROOT):
    old, new = transformed(root)
    for path in NATIVE_PATHS:
        if read(path) != new[path]:
            raise ValueError('current complete publication loader endpoint differs: ' + path)
    return lambda path: old[path] if path in old else read(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    rows = []
    for name, raw in generated().items():
        path = ROOT / name
        changed = path.read_bytes() != raw
        if args.check and changed:
            raise ValueError('current publication loader endpoint differs: ' + name)
        if not args.check and changed:
            path.write_bytes(raw)
            path.chmod(0o644)
        rows.append({'path': name, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'changed': changed})
    print(json.dumps({'outputs': rows, 'native_paths_added': [], 'native_paths_deleted': [],
                      'native_limits_changed': False, 'complete_predecessor_inverse': True,
                      'remaining_bridge_policy_closed': False, 'whole_cold_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
