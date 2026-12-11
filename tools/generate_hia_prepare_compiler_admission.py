"""Move the prepare compiler's wire admission into its retained HIA adapter.

All five bridge entries retain their ABI, pointer ranges, identity checks,
locking, and syscall continuations. Only the second wire-admission interval is
replaced. Full inverses describe sources; they transfer no prior qualification.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_program import verify_program
from tools.generate_hia_core_register_bindings import wrappers
from tools.generate_hia_relocatable_templates import assemble
from tools import generate_hia_prepare_admission as first

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = 'examples/hia_bootstrap/generation_public_compile_adapter.hepta'
PACKER = 'examples/hia_bootstrap/generation_lease_owner_public_generation_packer.hepta'
PLUMBING = first.PLUMBING
BRIDGE = 'tools/hia_generation_public_compile_bridge.S'
NATIVE_PATHS = (ADAPTER, PACKER, PLUMBING, BRIDGE)
MAGIC = b'HIAPCD01'
BEGIN, END = 0x7f0, 0xa4e
BRIDGE_BASE, SAVED = 0x6f0, 0xa7c
POLICY_DISPLACEMENT, POLICY_RETURN = 0xb03, 0xb07
BAD = 0xd0d
BASE_SHA = {'examples/hia_bootstrap/generation_public_compile_adapter.hepta': 'de852ef682b4482f626542bd1156ac45bd2003f10fd0d5b8baa61c63f0c82404', 'examples/hia_bootstrap/generation_lease_owner_public_generation_packer.hepta': '457d42f96279f14857ff7a2d398e6adf4beef3660dcacc9ae08acce014fe2d71', 'tools/hia_generation_public_prepare_plumbing.S': '5348c5b1080dec51eb404a43ae7a6af4dd1bf526cfda800804de21676cda6e35', 'tools/hia_generation_public_compile_bridge.S': '73b32c047ac636d3d39f4860199c9ff4dd702f8141fc140202541c496edebcb6'}
ORIGINAL_GUARD = bytes.fromhex('4183fa000f84ad0000004183fa010f84f30000004183fa020f84ea0100004183fa0374344883fe200f85ef04000048b84849414c4c4d30314839070f85dc040000488b4708480b4710480b47180f85ca040000e9060200004883fe400f82bb04000048b84849414c4c5630314839070f85a804000048837f08020f879d04000048837f10010f87920400004889f04883e840483b47180f8581040000488b4720480b4728480b4730480b47380f856b040000e9a70100004881fe000100000f85590400004881f9800000000f824c04000048b848494147504342314839070f853904000041bb880000004a833c1f000f85280400004983c3084981fb0001000072e8e9850100004881fe000100000f82090400004881f9000200000f82fc03000048b84849414d564243314839070f85e903000048837f08010f87de0300000f84960000004881f9000210000f82cb03000048837f10000f85c003000048837f58000f85b5030000488b47284885c00f84a8030000483d000080000f879c0300004c8b5f304981fb101400000f878b0300004c01d80f82820300004c8b5f384d85db0f84750300004981fbff0f00000f87680300004c01d80f825f0300004805000100000f82530300004839f00f854a03000041bb60000000eb134881fe000100000f853503000041bb100000004a833c1f000f85240300004983c3084981fb0001000072e8eb564881fe800000000f85080300004881f9800000000f82fb02000048b84849414d564345314839070f85e802000048837f08010f87dd02000041bb100000004a833c1f000f85cc0200004983c3084981fb8000000072e8')
ORIGINAL_ADMISSION = ' cmp r10d,0\n je .Gpc_bind_wire\n cmp r10d,1\n je .Gpc_compile_wire\n cmp r10d,2\n je .Gpc_exception_wire\n cmp r10d,3\n je .Gpc_engine_wire\n cmp rsi,32\n jne .Gpc_reject\n movabs rax,0x31304d4c4c414948\n cmp [rdi],rax\n jne .Gpc_reject\n mov rax,[rdi+8]\n or rax,[rdi+16]\n or rax,[rdi+24]\n jnz .Gpc_reject\n jmp .Gpc_identity\n.Gpc_engine_wire:\n cmp rsi,64\n jb .Gpc_reject\n movabs rax,0x3130564c4c414948\n cmp [rdi],rax\n jne .Gpc_reject\n cmp QWORD PTR [rdi+8],2\n ja .Gpc_reject\n cmp QWORD PTR [rdi+16],1\n ja .Gpc_reject\n mov rax,rsi\n sub rax,64\n cmp rax,[rdi+24]\n jne .Gpc_reject\n mov rax,[rdi+32]\n or rax,[rdi+40]\n or rax,[rdi+48]\n or rax,[rdi+56]\n jnz .Gpc_reject\n jmp .Gpc_identity\n.Gpc_bind_wire:\n cmp rsi,256\n jne .Gpc_reject\n cmp rcx,128\n jb .Gpc_reject\n movabs rax,0x3142435047414948\n cmp [rdi],rax\n jne .Gpc_reject\n mov r11d,136\n.Gpc_bind_reserved:\n cmp QWORD PTR [rdi+r11],0\n jne .Gpc_reject\n add r11,8\n cmp r11,256\n jb .Gpc_bind_reserved\n jmp .Gpc_save\n.Gpc_compile_wire:\n cmp rsi,256\n jb .Gpc_reject\n cmp rcx,512\n jb .Gpc_reject\n movabs rax,0x314342564d414948\n cmp [rdi],rax\n jne .Gpc_reject\n cmp QWORD PTR [rdi+8],1\n ja .Gpc_reject\n je .Gpc_retire_wire\n cmp rcx,1049088\n jb .Gpc_reject\n cmp QWORD PTR [rdi+16],0\n jne .Gpc_reject\n cmp QWORD PTR [rdi+88],0\n jne .Gpc_reject\n mov rax,[rdi+40]\n test rax,rax\n jz .Gpc_reject\n cmp rax,8388608\n ja .Gpc_reject\n mov r11,[rdi+48]\n cmp r11,5136\n ja .Gpc_reject\n add rax,r11\n jc .Gpc_reject\n mov r11,[rdi+56]\n test r11,r11\n jz .Gpc_reject\n cmp r11,4095\n ja .Gpc_reject\n add rax,r11\n jc .Gpc_reject\n add rax,256\n jc .Gpc_reject\n cmp rax,rsi\n jne .Gpc_reject\n mov r11d,96\n jmp .Gpc_compile_reserved\n.Gpc_retire_wire:\n cmp rsi,256\n jne .Gpc_reject\n mov r11d,16\n.Gpc_compile_reserved:\n cmp QWORD PTR [rdi+r11],0\n jne .Gpc_reject\n add r11,8\n cmp r11,256\n jb .Gpc_compile_reserved\n jmp .Gpc_identity\n.Gpc_exception_wire:\n cmp rsi,128\n jne .Gpc_reject\n cmp rcx,128\n jb .Gpc_reject\n movabs rax,0x314543564d414948\n cmp [rdi],rax\n jne .Gpc_reject\n cmp QWORD PTR [rdi+8],1\n ja .Gpc_reject\n mov r11d,16\n.Gpc_exception_reserved:\n cmp QWORD PTR [rdi+r11],0\n jne .Gpc_reject\n add r11,8\n cmp r11,128\n jb .Gpc_exception_reserved\n'

POLICY = '''def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) == 16:
        if f42(w, 0) != ADMISSION_MAGIC:
            return 4294967293
        return prepare_compiler_admission(s, o, f42(w, 8))
    return f0_before_compiler_admission(s, o, w)

def prepare_compiler_admission(s:readbuf, o:mutbuf, mode:u64) -> u32:
    if length(o) < 64:
        return 4294967293
    if mode == 0:
        if length(s) != 256 or length(o) < 128:
            return 4294967293
        if f44(s, 0) != BIND_MAGIC:
            return 4294967293
        if prepare_compiler_reserved_zero(s, 136, 256) == 0:
            return 4294967293
        return 0
    if mode == 2:
        if length(s) != 128 or length(o) < 128:
            return 4294967293
        if f44(s, 0) != EXCEPTION_MAGIC or f44(s, 8) > 1:
            return 4294967293
        if prepare_compiler_reserved_zero(s, 16, 128) == 0:
            return 4294967293
        return 0
    if mode == 3:
        if length(s) < 64:
            return 4294967293
        if f44(s, 0) != ENGINE_MAGIC or f44(s, 8) > 2 or f44(s, 16) > 1:
            return 4294967293
        if f44(s, 24) != length(s) - 64:
            return 4294967293
        if prepare_compiler_reserved_zero(s, 32, 64) == 0:
            return 4294967293
        return 0
    if mode == 4:
        if length(s) != 32:
            return 4294967293
        if f44(s, 0) != METADATA_MAGIC:
            return 4294967293
        if prepare_compiler_reserved_zero(s, 8, 32) == 0:
            return 4294967293
        return 0
    if mode != 1:
        return 4294967293
    if length(s) < 256 or length(o) < 512:
        return 4294967293
    if f44(s, 0) != COMPILE_MAGIC or f44(s, 8) > 1:
        return 4294967293
    if f44(s, 8) == 1:
        if length(s) != 256 or prepare_compiler_reserved_zero(s, 16, 256) == 0:
            return 4294967293
        return 0
    if length(o) < 1049088 or f44(s, 16) != 0 or f44(s, 88) != 0:
        return 4294967293
    core_size = f44(s, 40)
    abi_size = f44(s, 48)
    path_size = f44(s, 56)
    if core_size == 0 or core_size > 8388608 or abi_size > 5136:
        return 4294967293
    if path_size == 0 or path_size > 4095:
        return 4294967293
    if core_size + abi_size + path_size + 256 != length(s):
        return 4294967293
    if prepare_compiler_reserved_zero(s, 96, 256) == 0:
        return 4294967293
    return 0

def prepare_compiler_reserved_zero(s:readbuf, at:u64, end:u64) -> u64:
    while at < end:
        if f44(s, at) != 0:
            return 0
        at = at + 8
    return 1
'''

TRANSPORT_BODY = ''' push rdi
 push rsi
 push rdx
 push rcx
 push r8
 push r9
 push r10
 sub rsp,16
 movabs rax,ADMISSION_MAGIC
 mov [rsp],rax
 mov [rsp+8],r10
 mov r8,rsp
 mov r9d,16
 movsxd rax,DWORD PTR [rip+POLICY_HOLE]
 lea r11,[rip+POLICY_HOLE+4]
 add rax,r11
 call rax
 mov r11d,eax
 add rsp,16
 pop r10
 pop r9
 pop r8
 pop rcx
 pop rdx
 pop rsi
 pop rdi
 test r11d,r11d
 jnz REJECT_LABEL
 test r10d,r10d
 jz SAVED_LABEL
 jmp IDENTITY_LABEL
'''

def need(condition, message):
    if not condition:
        raise ValueError(message)

def checked_base(raw, path):
    need(type(raw) is bytes and sha256(raw).hexdigest() == BASE_SHA[path],
         'complete prepare compiler predecessor differs: ' + path)
    return raw

def policy():
    result = POLICY
    for key, value in {'ADMISSION_MAGIC': MAGIC, 'BIND_MAGIC': b'HIAGPCB1',
            'EXCEPTION_MAGIC': b'HIAMVCE1', 'ENGINE_MAGIC': b'HIALLV01',
            'METADATA_MAGIC': b'HIALLM01', 'COMPILE_MAGIC': b'HIAMVBC1'}.items():
        result = result.replace(key, str(int.from_bytes(value, 'little')))
    return result

def transport_body(hole, reject, saved, identity):
    result = TRANSPORT_BODY.replace('ADMISSION_MAGIC', str(int.from_bytes(MAGIC, 'little')))
    for key, value in {'POLICY_HOLE': hole, 'REJECT_LABEL': reject,
                       'SAVED_LABEL': saved, 'IDENTITY_LABEL': identity}.items():
        result = result.replace(key, value)
    return result

def text_bytes(source):
    """Read the assembler's .text output; never execute the assembled object."""
    with TemporaryDirectory(prefix='hia-prepare-compiler-source-') as tmp:
        root = Path(tmp)
        obj = assemble(root, BRIDGE, source)
        source_path, output = root / 'bridge.o', root / 'bridge.bin'
        source_path.write_bytes(obj)
        subprocess.run(['/usr/bin/objcopy', '-O', 'binary', '-j', '.text',
                        str(source_path), str(output)], check=True, capture_output=True)
        return output.read_bytes()

def transport():
    source = '.intel_syntax noprefix\n.text\n.org ' + str(BEGIN) + ',0x90\n'
    source += transport_body('policy_hole', 'refused', 'saved', 'identity')
    source += ('.org ' + str(END) + ',0x90\nidentity:\n'
               '.org ' + str(SAVED) + ',0x90\nsaved:\n'
               '.org ' + str(POLICY_DISPLACEMENT) + ',0x90\npolicy_hole: .long 0\n'
               '.org ' + str(BAD) + ',0x90\nrefused: .byte 0\n'
               '.section .note.GNU-stack,"",@progbits\n')
    raw = text_bytes(source.encode('ascii'))
    need(len(raw) == BAD + 1 and raw[POLICY_DISPLACEMENT:POLICY_RETURN] == bytes(4),
         'retained compiler policy call coordinates differ')
    result = raw[BEGIN:END]
    need(len(result) == len(ORIGINAL_GUARD) == 606,
         'complete second admission interval differs')
    return result

def check_program(raw):
    program = _parse_assembly_document(raw)
    verify_program(program)
    functions = program['functions']
    stats = {'functions': len(functions), 'blocks': sum(len(f['blocks']) for f in functions),
             'operations': sum(len(b['ops']) for f in functions for b in f['blocks']),
             'max_function_blocks': max(len(f['blocks']) for f in functions)}
    need(program['schema'] == 'hepta.hia.program.v8' and len(raw) <= 1 << 20
         and all(stats[key] <= limit for key, limit in (
             ('functions', 128), ('blocks', 1536), ('operations', 8192),
             ('max_function_blocks', 256))), 'original HIA compiler limits exceeded')
    return stats

def wrap(base, path, old_name, body):
    checked_base(base, path)
    header, text = base.decode('ascii').split('\n', 1)
    need(text.count('fn f0(') == 1 and '"function":"f0"' not in text,
         'complete original entry inventory differs: ' + path)
    text = text.replace('fn f0(', 'fn ' + old_name + '(', 1)
    extra = wrappers(header + '\n' + text, body, 'prepare_compiler_admission')
    result = (header + '\n' + extra + text).encode('ascii')
    check_program(result)
    return result

def adapter_transform(base):
    return wrap(base, ADAPTER, 'f0_before_compiler_admission', policy())

def packer_policy():
    raw = transport()
    result = '''def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    result = f0_before_compiler_admission_pack(s, o, w)
    status = prepare_packer_status(result)
    if status == 4294967295 or status == 4294967294:
        return result
    start = 64
    if f19(s, 248, 8) == 1:
        start = 0
    prepare_pack_compiler_transport(o, start + 2032)
    return result

def prepare_pack_compiler_transport(o:mutbuf, at:u64) -> u64:
'''
    for offset in range(0, len(raw), 8):
        word = raw[offset:offset + 8]
        result += ('    f20(o, at + ' + str(offset) + ', '
                   + str(int.from_bytes(word, 'little')) + ', ' + str(len(word)) + ')\n')
    return result + '    return 0\n'

def packer_transform(base):
    return wrap(base, PACKER, 'f0_before_compiler_admission_pack', packer_policy())

def plumbing_transform(base):
    checked_base(base, PLUMBING)
    blob = first.plumbing_bytes(base)
    need(blob[BEGIN:END] == ORIGINAL_GUARD
         and blob[POLICY_DISPLACEMENT - 1:POLICY_RETURN] == b'\xe8\0\0\0\0',
         'original compiler guard or retained HIA call slot differs')
    return first.render_plumbing(blob[:BEGIN] + transport() + blob[END:])

def bridge_transform(base):
    checked_base(base, BRIDGE)
    text = base.decode('ascii')
    need(text.count(ORIGINAL_ADMISSION) == 1, 'original compiler admission text differs')
    # A local expression resolves inside the object. Referencing the exported
    # symbol directly would leave PC-relative relocations in objcopy's .text.
    replacement = transport_body('.Gpc_policy+19',
                                 '.Gpc_reject', '.Gpc_save', '.Gpc_identity')
    replacement += '.org .Gpc_base+' + str(END - BRIDGE_BASE) + ',0x90\n'
    return text.replace(ORIGINAL_ADMISSION, replacement, 1).encode('ascii')

TRANSFORMS = {ADAPTER: adapter_transform, PACKER: packer_transform,
              PLUMBING: plumbing_transform, BRIDGE: bridge_transform}

def predecessor(path, raw):
    need(path in NATIVE_PATHS, 'source is outside the compiler admission relationship')
    if sha256(raw).hexdigest() == BASE_SHA[path]:
        return raw
    if path in (ADAPTER, PACKER):
        name = 'f0_before_compiler_admission' + ('_pack' if path == PACKER else '')
        text = raw.decode('ascii'); start = text.find('\nfn ' + name + '(')
        need(start >= 0, 'complete retained compiler source entry is missing')
        header = text.split('\n', 1)[0]
        base = (header + text[start:].replace('\nfn ' + name + '(', '\nfn f0(', 1)).encode('ascii')
    elif path == PLUMBING:
        blob = first.plumbing_bytes(raw)
        need(blob[BEGIN:END] == transport(), 'complete compiler admission transport differs')
        base = first.render_plumbing(blob[:BEGIN] + ORIGINAL_GUARD + blob[END:])
    else:
        text = raw.decode('ascii')
        begin = text.find('.Gpc_ow_ok:\n add rsp,8\n'); end = text.find('.Gpc_identity:\n')
        need(begin >= 0 and end > begin, 'compiler bridge admission delimiters differ')
        begin += len('.Gpc_ow_ok:\n add rsp,8\n')
        base = (text[:begin] + ORIGINAL_ADMISSION + text[end:]).encode('ascii')
    checked_base(base, path)
    need(TRANSFORMS[path](base) == raw, 'complete compiler source inverse or replay differs: ' + path)
    return base

def retained_reader(read):
    def previous(path):
        raw = read(path)
        return predecessor(path, raw) if path in NATIVE_PATHS else raw
    return previous

def generated(root=ROOT):
    root = Path(root)
    before = {path: predecessor(path, (root / path).read_bytes()) for path in NATIVE_PATHS}
    result = {path: TRANSFORMS[path](before[path]) for path in NATIVE_PATHS}
    need(all(predecessor(path, raw) == before[path] for path, raw in result.items()),
         'complete four-source compiler admission inverses differ')
    old_bridge, new_bridge = text_bytes(before[BRIDGE]), text_bytes(result[BRIDGE])
    old_plumbing, new_plumbing = first.plumbing_bytes(before[PLUMBING]), first.plumbing_bytes(result[PLUMBING])
    need(len(old_bridge) == len(new_bridge)
         and old_plumbing[BRIDGE_BASE:BRIDGE_BASE + len(old_bridge)] == old_bridge
         and new_plumbing[BRIDGE_BASE:BRIDGE_BASE + len(new_bridge)] == new_bridge,
         'standalone and combined compiler bridge bytes differ')
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    for name, raw in generated(args.root).items():
        path = args.root / name
        if args.write and path.read_bytes() != raw:
            path.write_bytes(raw)
        need(path.read_bytes() == raw, 'compiler admission source is stale: ' + name)
        print(name, len(raw), sha256(raw).hexdigest(), flush=True)

if __name__ == '__main__':
    main()
