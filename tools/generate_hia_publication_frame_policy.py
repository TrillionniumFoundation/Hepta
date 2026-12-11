"""Move complete publication bind-frame and result policy into native HIA.

The two public frame functions retain their entry offsets and mechanical
memory/identity ordering. Complete predecessors remain independently reversible.
The fusion packer's original business functions are unchanged; its twelve
constant serializers emit the final carrier directly within the original limits.
"""
from __future__ import annotations
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import struct
from tools import generate_hia_publication_env_admission as first
from tools import generate_hia_publication_loader_admission as previous
from tools.generate_hia_core_register_bindings import wrappers, function

ROOT = Path(__file__).resolve().parents[1]
SOURCE, PACKER, ADAPTER = first.SOURCE, first.PACKER, first.ADAPTER
NATIVE_PATHS = (SOURCE, PACKER, ADAPTER)
FIXTURE = 'tests/fixtures/hia_publication_frame_policy_predecessor.json.gz'
MAGIC = b'HIAPFR01'
FUNCTION_SPANS = ((0x1d5a, 0x1f23), (0x3757, 0x395c))
ADDRESS_HOLES = (0x38ca, 0x38d6)
BASE = {
    SOURCE: (60562, 'e38dc5d05f2b43900c3010a2793ea7a9256b712863a4eeea175d4f0548696218'),
    PACKER: (354890, '6d5ab5b516257b3389491391e8b11f180e7ed7e95707392ddcf63127a5be4030'),
    ADAPTER: (48118, '28236a85d98a4f1bf0671d465a0254d42e2fd1ddbf1a369763adf91dda1f053f'),
}
POLICY = '''def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) == 16 or length(w) == 48:
        if f13(w, 0) == META_MAGIC:
            return publication_frame_policy(s, o, w)
    return f0_before_publication_frame_policy(s, o, w)

def publication_frame_policy(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) == 16:
        if length(o) != 0:
            return 0
        phase = f13(w, 8)
        if phase == 1 or phase == 2:
            return publication_frame_command(s, phase)
        if phase == 3:
            return publication_frame_result(s)
        return 0
    if length(w) != 48 or length(s) != 2048 or length(o) != 256:
        return 0
    phase = f13(w, 8)
    if phase != 4 and phase != 5:
        return 0
    return publication_bind_frame(s, o, w)

def publication_frame_command(s:readbuf, version:u64) -> u32:
    if length(s) != 16:
        return 0
    if publication_word(s, 8) != 0:
        return 0
    magic = publication_word(s, 0)
    if magic == COMMAND1_MAGIC:
        return 1
    if version == 2 and magic == COMMAND2_MAGIC:
        return 2
    return 0

def publication_frame_result(s:readbuf) -> u32:
    if length(s) != 128:
        return 4294967291
    if publication_word(s, 0) != RESULT_MAGIC or publication_word(s, 8) != 0:
        return 4294967291
    if publication_word(s, 88) != 1 or publication_word(s, 96) != 1:
        return 4294967291
    return 0

def publication_bind_frame(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    fill_range(o, 0, 256, 0)
    if f13(w, 8) == 4:
        f14(o, 0, BIND2_MAGIC)
    else:
        f14(o, 0, BIND3_MAGIC)
    f14(o, 8, f13(w, 16))
    f14(o, 16, publication_word(s, 40))
    f14(o, 24, publication_word(s, 48))
    f14(o, 32, publication_word(s, 56))
    f14(o, 40, publication_word(s, 664))
    if f13(w, 8) == 5:
        f14(o, 48, publication_word(s, 24))
        f14(o, 56, f13(w, 24))
        f14(o, 64, f13(w, 32))
        f14(o, 72, f13(w, 40))
    return 1
'''
MAGICS = {'META_MAGIC':MAGIC, 'COMMAND1_MAGIC':b'HIAGPBO1',
          'COMMAND2_MAGIC':b'HIAGPBO2', 'RESULT_MAGIC':b'HIAGPBR1',
          'BIND2_MAGIC':b'HIAGPBI2', 'BIND3_MAGIC':b'HIAGPBI3'}

def checked(path, raw):
    if type(raw) is not bytes or (len(raw), sha256(raw).hexdigest()) != BASE[path]:
        raise ValueError('complete publication frame predecessor differs: '+path)
    return raw

def fixture(root=ROOT):
    item = json.loads(gzip.decompress((Path(root)/FIXTURE).read_bytes()))
    if set(item) != {'schema','sources'} or item['schema'] != 'hepta.hia.publication-frame-policy-predecessor.v1':
        raise ValueError('publication frame predecessor schema differs')
    if set(item['sources']) != set(NATIVE_PATHS):
        raise ValueError('publication frame predecessor domain differs')
    return {p:checked(p, raw.encode('ascii')) for p,raw in item['sources'].items()}

def source_transform(raw):
    text = checked(SOURCE, raw).decode('ascii')
    if text.count('fn f0(') != 1 or '"function":"f0"' in text:
        raise ValueError('publication frame predecessor entry differs')
    header, body = text.split('\n',1)
    body = body.replace('fn f0(', 'fn f0_before_publication_frame_policy(',1)
    policy = POLICY
    for name, value in MAGICS.items():
        policy = policy.replace(name, str(int.from_bytes(value,'little')))
    addition = wrappers(header+'\n'+body, policy, 'publication_frame_policy')
    return (header+'\n'+addition+body).encode('ascii')

def main_function(version):
    child = 0x1710 if version == 1 else 0x2d08
    return f'''# Public frame version {version}; preserve the original ABI and check order.
.Lframe_main_{version}:
 push rbx
 push r12
 push r13
 push r14
 sub rsp,0x108
 mov r12,rdx
 mov r13,rcx
 mov r14,r8
 test rdi,rdi
 je .Lframe_reject_{version}
 cmp rsi,16
 jne .Lframe_reject_{version}
 mov r10d,{version}
 call .Lframe_policy_call
 test eax,eax
 je .Lframe_reject_{version}
 lea ebx,[rax-1]
 call .Lframe_identity
 test eax,eax
 jne .Lframe_reject_{version}
 mov r10d,{version}
 call .Lframe_make
 cmp eax,1
 jne .Lframe_reject_{version}
 mov rdi,rsp
 mov esi,128
 lea rdx,[rsp+128]
 mov ecx,128
 mov r8,r12
 mov r9,r13
 call .Lpublication_base+{child}
 test eax,eax
 jne .Lframe_done_{version}
 lea rdi,[rsp+128]
 mov esi,128
 mov r10d,3
 call .Lframe_policy_call
 jmp .Lframe_done_{version}
.Lframe_reject_{version}:
 mov eax,0xfffffffd
.Lframe_done_{version}:
 add rsp,0x108
 pop r14
 pop r13
 pop r12
 pop rbx
 ret
'''

IDENTITY = '''# The original ordered mechanical bounds and owner identity checks.
.Lframe_identity:
 test r12,r12
 je .Lframe_identity_bad
 test r12,7
 jne .Lframe_identity_bad
 cmp r13,0x20000000
 jne .Lframe_identity_bad
 test r14,r14
 je .Lframe_identity_bad
 cmp r9,2048
 jne .Lframe_identity_bad
 mov rax,r12
 add rax,r13
 jc .Lframe_identity_bad
 mov rcx,r14
 add rcx,r9
 jc .Lframe_identity_bad
 cmp r12,rcx
 jae .Lframe_identity_disjoint
 cmp r14,rax
 jb .Lframe_identity_bad
.Lframe_identity_disjoint:
 movabs rax,0x31574f4c47414948
 cmp [r14],rax
 jne .Lframe_identity_bad
 cmp [r14+16],r14
 jne .Lframe_identity_bad
 cmp QWORD PTR [r14+24],0
 je .Lframe_identity_bad
 cmp QWORD PTR [r14+80],1
 jne .Lframe_identity_bad
 mov eax,39
 syscall
 cmp rax,[r14+8]
 jne .Lframe_identity_bad
 lea rax,[r14+512]
 cmp [r14+48],rax
 jne .Lframe_identity_bad
 cmp QWORD PTR [r14+56],256
 jne .Lframe_identity_bad
 xor eax,eax
 ret
.Lframe_identity_bad:
 mov eax,1
 ret
'''

def policy_target():
    return f''' lea rax,[rip+.Lpublication_base+{first.OWNER_HOLE+4}]
 movsxd r11,DWORD PTR [rip+.Lpublication_base+{first.OWNER_HOLE}]
 add rax,r11
 call rax
'''

def policy_call():
    return f'''# 16-byte metadata. Preserve the original owner-length argument.
.Lframe_policy_call:
 push r9
 sub rsp,16
 movabs rax,{int.from_bytes(MAGIC,'little')}
 mov [rsp],rax
 mov [rsp+8],r10
 mov rdx,rsp
 xor ecx,ecx
 mov r8,rsp
 mov r9d,16
{policy_target()} add rsp,16
 pop r9
 ret
'''

def frame_make():
    return f'''# The full 256-byte local frame is serialized by HIA.
.Lframe_make:
 sub rsp,56
 movabs rax,{int.from_bytes(MAGIC,'little')}
 mov [rsp],rax
 add r10d,3
 mov [rsp+8],r10
 mov [rsp+16],r14
 lea rax,[rip+.Lpublication_base+{ADDRESS_HOLES[0]+4}]
 movsxd r11,DWORD PTR [rip+.Lpublication_base+{ADDRESS_HOLES[0]}]
 add rax,r11
 mov [rsp+24],rax
 lea rax,[rip+.Lpublication_base+{ADDRESS_HOLES[1]+4}]
 movsxd r11,DWORD PTR [rip+.Lpublication_base+{ADDRESS_HOLES[1]}]
 add rax,r11
 mov [rsp+32],rax
 mov [rsp+40],rbx
 mov rdi,r14
 mov esi,2048
 lea rdx,[rsp+64]
 mov ecx,256
 mov r8,rsp
 mov r9d,48
{policy_target()} add rsp,56
 ret
'''

def adapter_transform(raw):
    checked(ADAPTER, raw)
    old, _ = first.assembled_text(raw)
    a, b = FUNCTION_SPANS
    pieces = ['.intel_syntax noprefix\n.section .text\n',
              '.globl hia_generation_runtime_publication_env_root_bridge\n',
              '.type hia_generation_runtime_publication_env_root_bridge,@function\n',
              'hia_generation_runtime_publication_env_root_bridge:\n.Lpublication_base:\n',
              first.bytes_lines(old[:1217]),
              '.globl hia_generation_runtime_publication_value_output_view\n',
              'hia_generation_runtime_publication_value_output_view:\n mov ecx,8320\n',
              first.bytes_lines(old[1222:a[0]]), main_function(1), IDENTITY, policy_call(),
              f' .org {a[1]},0x90\n', first.bytes_lines(old[a[1]:b[0]]),
              main_function(2), frame_make(), f' .org {ADDRESS_HOLES[0]},0x90\n .long 0\n',
              f' .org {ADDRESS_HOLES[1]},0x90\n .long 0\n',
              f' .org {b[1]},0x90\n', first.bytes_lines(old[b[1]:]),
              '.size hia_generation_runtime_publication_env_root_bridge, .-hia_generation_runtime_publication_env_root_bridge\n',
              '.section .note.GNU-stack,"",@progbits\n']
    result = ''.join(pieces).encode('ascii')
    new, obj = first.assembled_text(result)
    cursor = 0
    for start, end in FUNCTION_SPANS:
        if new[cursor:start] != old[cursor:start]:
            raise ValueError('publication bytes outside frame functions changed')
        cursor = end
    if new[cursor:] != old[cursor:]:
        raise ValueError('publication carrier tail changed')
    for hole in ADDRESS_HOLES:
        if old[hole:hole+4] != bytes(4) or new[hole:hole+4] != bytes(4):
            raise ValueError('original publication address hole changed')
    return result, old, new, obj

def literal_functions(prefix):
    """Twelve private HIA serializers; each preserves its output/base ABI.

    Adjacent stores reuse the previous address and shared constants. Literal
    values are never instructions in the author: HIA stores the exact bytes.
    """
    words = [(at,prefix[at:at+8]) for at in range(0,len(prefix),8)]
    width = (len(words)+11)//12
    generated = []
    for index in range(12):
        chunk = words[index*width:(index+1)*width]
        lines = [f'fn f{index+5}(v0:mutbuf,v1:u64) -> (u32) effects(read,write,trap) entry(b0)',
                 'block b0(v0:mutbuf,v1:u64)']
        next_value, constants = 2, {}
        def emit(kind, expression):
            nonlocal next_value
            value = 'v'+str(next_value); next_value += 1
            lines.append('  '+value+':'+kind+' = '+expression)
            return value
        def constant(value):
            if value not in constants:
                constants[value] = emit('u64','const() {"value":'+str(value)+'}')
            return constants[value]
        position = None
        for at, word in chunk:
            if position is None:
                position = 'v1' if at == 0 else emit('u64','int.add.wrap(v1,'+constant(at)+')')
            else:
                position = emit('u64','int.add.wrap('+position+','+constant(8)+')')
            value = constant(int.from_bytes(word,'little'))
            if len(word) == 8:
                emit('u32','call(v0,'+position+','+value+') {"function":"f17"}')
            else:
                size = constant(len(word))
                emit('u64','call(v0,'+position+','+value+','+size+') {"function":"f28"}')
        zero = constant(0)
        result = emit('u32','int.cast('+zero+') {"mode":"wrap"}')
        lines.extend(('  ret('+result+')','end'))
        generated.append('\n'.join(lines))
    return generated

def packer_transform(predecessor, carrier, root=ROOT):
    checked(PACKER, predecessor)
    original = first.fixture(root)
    raw = original[PACKER]
    # The complete earlier business packer remains pinned, including all call-hole bindings.
    prefix = first.original_prefix(raw, first.original_text(original[ADAPTER]))[:64] + carrier
    text = raw.decode('ascii')
    for index, replacement in enumerate(literal_functions(prefix),5):
        old = function(text,'f'+str(index)).group()
        text = text.replace(old,replacement,1)
    return text.encode('ascii'), prefix

def transform(root=ROOT):
    old = fixture(root)
    adapter, before, after, _ = adapter_transform(old[ADAPTER])
    packer, prefix = packer_transform(old[PACKER],after,root)
    result = {SOURCE:source_transform(old[SOURCE]), ADAPTER:adapter, PACKER:packer}
    for path in (SOURCE,PACKER):
        previous.check_program(result[path])
    return old, result

def generated(root=ROOT):
    old, result = transform(root)
    for path, raw in result.items():
        if (Path(root)/path).read_bytes() not in (old[path],raw):
            raise ValueError('unrelated complete publication frame endpoint: '+path)
    return result

def predecessor(path, raw, root=ROOT):
    old, current = transform(root)
    if path not in old or type(raw) is not bytes or raw not in (old[path],current[path]):
        raise ValueError('unrelated complete publication frame source')
    return old[path]

def retained_reader(read, root=ROOT):
    old, current = transform(root)
    for path in NATIVE_PATHS:
        if read(path) != current[path]:
            raise ValueError('current complete publication frame endpoint differs: '+path)
    def previous_source(path):
        if path not in old:
            return read(path)
        return old[path]
    return previous_source

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    rows = []
    for name, raw in generated().items():
        path = ROOT/name
        changed = path.read_bytes() != raw
        if args.check and changed:
            raise ValueError('current frame policy endpoint differs: '+name)
        if changed:
            path.write_bytes(raw); path.chmod(0o644)
        rows.append({'path':name,'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'changed':changed})
    print(json.dumps({'outputs':rows,'native_limits_changed':False,
                      'frame_policy_migrated':True,'whole_publication_semantics_qualified':False},sort_keys=True))

if __name__ == '__main__':
    main()
