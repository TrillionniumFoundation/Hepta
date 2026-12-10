"""Move the first complete prepare request admission into its existing HIA owner.

All 48 original HIA functions survive byte for byte, with only the old entry
renamed behind an explicit private 16-byte admission frame. The original 8830
byte plumbing retains every byte outside its complete first admission interval,
including all original ABI checks, syscall continuations, entries and patch holes.
This source component does not qualify the separate later compiler admission or
the complete generation release.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_program import verify_program
from tools.generate_hia_core_register_bindings import wrappers, function
from tools.generate_hia_relocatable_templates import assemble

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'examples/hia_bootstrap/generation_lease_owner_public_prepare.hepta'
PLUMBING = 'tools/hia_generation_public_prepare_plumbing.S'
MAGIC = b'HIAPAD01'
BEGIN, END = 0x136, 0x3bb
POLICY_CALL, POLICY_DISPLACEMENT, POLICY_RETURN = 0x4cc, 0x4cd, 0x4d1
BAD, RETURN = 0x6c6, 0x6cb
SIZE = 8830
BASE_SHA = {
 SOURCE: 'dd789894782962f006841e385b3e194e3420c88e75aba38bf25153ff96b0e0b6',
 PLUMBING: '68e6d4cd918cf7e9dc1b4abee833260091bae67d3b24eda3083a4a8e5f0aeb77'}
ORIGINAL_GUARD = bytes.fromhex("4c8b9424980000004d85d20f84600100004983fa020f84220200004981ff000100000f82680500004881fd000800000f825b05000048b84849414d56474632493904240f8547050000498b4424084883f8020f87380500004885c0742d4981ff000100000f8526050000b91000000049833c0c000f851605000083c10881f90001000072eae9fb0100004881fd000810000f82f904000049837c2410000f85ed04000049837c2418000f84e104000049f7442420070000000f85d204000049837c2440000f84c604000049837c2458000f85ba040000498b4424284885c00f84ac040000483d000080000f87a0040000498b4c24304881f9500100000f828e0400004881f9101400000f87810400004801c80f8278040000498b4c24384885c90f846a0400004881f9ff0f00000f875d0400004801c80f82540400004805000100000f82480400004c39f80f853f040000b96000000049833c0c000f852f04000083c10881f90001000072eae9140100004981ff000100000f851204000048b84849414d56474232493904240f85fe03000049837c2408000f84f203000049837c2410000f84e603000049f7442410070000000f85d703000049817c2418000100000f85c803000049837c2420000f84bc03000049817c2428ffffff7f0f87ad030000b93000000049833c0c000f849d03000083c10883f95072ed49817c2450ffffff7f0f8786030000b95800000049833c0c000f847603000083c10881f98800000072ea49833c0c000f856003000083c10881f90001000072eaeb484981ff800000000f854603000048b84849414d56474531493904240f853203000049837c2408010f8726030000b91000000049833c0c000f851603000083c10881f98000000072ea")
POLICY = "def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n    if length(w) == 16:\n        if f43(w, 0) != MAGIC_WORD:\n            return 4294967293\n        return prepare_admission(s, o, f43(w, 8))\n    return f0_before_admission(s, o, w)\n\ndef prepare_admission(s:readbuf, o:mutbuf, mode:u64) -> u32:\n    if length(o) < 128:\n        return 4294967293\n    if mode == 0:\n        if length(s) != 256:\n            return 4294967293\n        if f44(s, 0) != BIND_WORD:\n            return 4294967293\n        if f44(s, 8) == 0 or f44(s, 16) == 0 or (f44(s, 16) & 7) != 0:\n            return 4294967293\n        if f44(s, 24) != 256 or f44(s, 32) == 0 or f44(s, 40) > 2147483647:\n            return 4294967293\n        at = 48\n        while at < 80:\n            if f44(s, at) == 0:\n                return 4294967293\n            at = at + 8\n        if f44(s, 80) > 2147483647:\n            return 4294967293\n        at = 88\n        while at < 136:\n            if f44(s, at) == 0:\n                return 4294967293\n            at = at + 8\n        if prepare_reserved_zero(s, 136, 256) == 0:\n            return 4294967293\n        return 0\n    if mode == 2:\n        if length(s) != 128:\n            return 4294967293\n        if f44(s, 0) != END_WORD or f44(s, 8) > 1:\n            return 4294967293\n        if prepare_reserved_zero(s, 16, 128) == 0:\n            return 4294967293\n        return 0\n    if mode != 1:\n        return 4294967293\n    if length(s) < 256 or length(o) < 2048:\n        return 4294967293\n    if f44(s, 0) != PREPARE_WORD or f44(s, 8) > 2:\n        return 4294967293\n    if f44(s, 8) != 0:\n        if length(s) != 256 or prepare_reserved_zero(s, 16, 256) == 0:\n            return 4294967293\n        return 0\n    if length(o) < 1050624:\n        return 4294967293\n    if f44(s, 16) != 0 or f44(s, 24) == 0 or (f44(s, 32) & 7) != 0:\n        return 4294967293\n    if f44(s, 64) == 0 or f44(s, 88) != 0:\n        return 4294967293\n    core_size = f44(s, 40)\n    abi_size = f44(s, 48)\n    path_size = f44(s, 56)\n    if core_size == 0 or core_size > 8388608 or abi_size < 336 or abi_size > 5136:\n        return 4294967293\n    if path_size == 0 or path_size > 4095:\n        return 4294967293\n    if core_size + abi_size + path_size + 256 != length(s):\n        return 4294967293\n    if prepare_reserved_zero(s, 96, 256) == 0:\n        return 4294967293\n    return 0\n\ndef prepare_reserved_zero(s:readbuf, at:u64, end:u64) -> u64:\n    while at < end:\n        if f44(s, at) != 0:\n            return 0\n        at = at + 8\n    return 1\n"
TRANSPORT = ".intel_syntax noprefix\n.text\n.org 0x136,0x90\nadmission_transport:\n movabs rax,MAGIC_WORD\n mov [rsp],rax\n mov rax,[rsp+0x98]\n mov [rsp+8],rax\n mov rdi,r12\n mov rsi,r15\n mov rdx,r13\n mov rcx,rbp\n mov r8,rsp\n mov r9d,16\n movsxd rax,DWORD PTR [rip+retained_policy_displacement]\n lea r11,[rip+retained_policy_return]\n add rax,r11\n call rax\n test eax,eax\n jnz admission_refused\n jmp admission_accepted\n.org 0x3bb,0x90\nadmission_accepted:\n.org 0x4cd,0x90\nretained_policy_displacement:\n .long 0\nretained_policy_return:\n.org 0x6c6,0x90\nadmission_refused:\n .byte 0\n.section .note.GNU-stack,\"\",@progbits\n"
PREFIX = ('.intel_syntax noprefix\n.text\n.global hia_generation_public_prepare_plumbing\n'
          'hia_generation_public_prepare_plumbing:\n')
SUFFIX = '.section .note.GNU-stack,"",@progbits\n'

def need(condition, message):
    if not condition:
        raise ValueError(message)

def checked_base(raw, name):
    need(type(raw) is bytes and sha256(raw).hexdigest() == BASE_SHA[name],
         'complete prepare predecessor differs: ' + name)
    return raw

def policy():
    values = {'MAGIC_WORD': MAGIC, 'BIND_WORD': b'HIAMVGB2',
              'PREPARE_WORD': b'HIAMVGF2', 'END_WORD': b'HIAMVGE1'}
    result = POLICY
    for name, raw in values.items():
        result = result.replace(name, str(int.from_bytes(raw, 'little')))
    return result

def source_transform(base):
    checked_base(base, SOURCE)
    text = base.decode('ascii')
    need(text.count('fn f0(') == 1 and '"function":"f0"' not in text,
         'complete original prepare entry inventory differs')
    header, body = text.split('\n', 1)
    body = body.replace('fn f0(', 'fn f0_before_admission(', 1)
    generated = wrappers(header + '\n' + body, policy(), 'prepare_admission_policy')
    result = (header + '\n' + generated + body).encode('ascii')
    document = _parse_assembly_document(result)
    verify_program(document)
    need(document['schema'] == 'hepta.hia.program.v8', 'original prepare source schema changed')
    functions = document['functions']
    need(len(functions) <= 128 and sum(len(f['blocks']) for f in functions) <= 1536
         and sum(len(b['ops']) for f in functions for b in f['blocks']) <= 8192
         and max(len(f['blocks']) for f in functions) <= 256 and len(result) <= 1 << 20,
         'original prepare compiler limits exceeded')
    return result

def source_predecessor(raw):
    if sha256(raw).hexdigest() == BASE_SHA[SOURCE]:
        return raw
    text = raw.decode('ascii')
    at = text.find('\nfn f0_before_admission(')
    need(at >= 0, 'complete original prepare entry is missing')
    header = text.split('\n', 1)[0]
    base = (header + text[at:].replace('\nfn f0_before_admission(', '\nfn f0(', 1)).encode('ascii')
    checked_base(base, SOURCE)
    need(source_transform(base) == raw, 'complete HIA prepare admission successor differs')
    return base

def render_plumbing(blob):
    need(type(blob) is bytes and len(blob) == SIZE, 'complete prepare plumbing byte domain differs')
    lines = ['.byte ' + ','.join('0x' + format(b, '02x') for b in blob[at:at + 16])
             for at in range(0, len(blob), 16)]
    return (PREFIX + '\n'.join(lines) + '\n' + SUFFIX).encode('ascii')

def plumbing_bytes(raw):
    text = raw.decode('ascii')
    need(text.startswith(PREFIX) and text.endswith(SUFFIX),
         'complete prepare plumbing declarations differ')
    lines = text[len(PREFIX):-len(SUFFIX)].splitlines()
    need(all(re.fullmatch(r'\.byte 0x[0-9a-f]{2}(?:,0x[0-9a-f]{2})*', line)
             for line in lines), 'prepare plumbing contains another assembly directive')
    blob = bytes(int(value, 16) for line in lines for value in line[6:].split(','))
    need(render_plumbing(blob) == raw, 'complete prepare plumbing text is not canonical')
    return blob

def transport():
    text = TRANSPORT.replace('MAGIC_WORD', str(int.from_bytes(MAGIC, 'little'))).encode('ascii')
    with TemporaryDirectory(prefix='hia-prepare-admission-transport-') as tmp:
        root = Path(tmp)
        obj = assemble(root, PLUMBING, text)
        source = root / 'admission-transport.o'
        output = root / 'admission-transport.bin'
        source.write_bytes(obj)
        subprocess.run(['/usr/bin/objcopy', '-O', 'binary', '-j', '.text',
                        str(source), str(output)], check=True, capture_output=True)
        raw = output.read_bytes()
    need(len(raw) == BAD + 1 and raw[POLICY_DISPLACEMENT:POLICY_RETURN] == b'\0' * 4,
         'fixed prepare transport coordinates changed')
    result = raw[BEGIN:END]
    need(len(result) == len(ORIGINAL_GUARD) == END - BEGIN,
         'complete original admission span differs')
    return result

def plumbing_transform(base):
    checked_base(base, PLUMBING)
    blob = plumbing_bytes(base)
    need(blob[BEGIN:END] == ORIGINAL_GUARD
         and blob[POLICY_CALL:POLICY_RETURN] == b'\xe8\0\0\0\0',
         'original prepare guard or existing HIA patch slot differs')
    current = blob[:BEGIN] + transport() + blob[END:]
    need(current[:BEGIN] == blob[:BEGIN] and current[END:] == blob[END:],
         'an original ABI boundary, continuation, entry or patch hole changed')
    return render_plumbing(current)

def plumbing_predecessor(raw):
    if sha256(raw).hexdigest() == BASE_SHA[PLUMBING]:
        return raw
    blob = plumbing_bytes(raw)
    need(blob[BEGIN:END] == transport(), 'complete fixed prepare transport differs')
    base = checked_base(render_plumbing(blob[:BEGIN] + ORIGINAL_GUARD + blob[END:]), PLUMBING)
    need(plumbing_transform(base) == raw, 'complete prepare plumbing roundtrip differs')
    return base

def generated(root=ROOT):
    root = Path(root)
    source = source_predecessor((root / SOURCE).read_bytes())
    plumbing = plumbing_predecessor((root / PLUMBING).read_bytes())
    result = {SOURCE: source_transform(source), PLUMBING: plumbing_transform(plumbing)}
    need(source_predecessor(result[SOURCE]) == source
         and plumbing_predecessor(result[PLUMBING]) == plumbing,
         'complete prepare source inverses differ')
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = generated(args.root)
    for name, raw in result.items():
        path = args.root / name
        if args.write and path.read_bytes() != raw:
            path.write_bytes(raw)
        need(path.read_bytes() == raw, 'prepare admission source is stale: ' + name)
    print('HIA_PREPARE_ADMISSION_SOURCE_PASS', len(result), flush=True)

if __name__ == '__main__':
    main()
