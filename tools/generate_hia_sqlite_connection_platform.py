"""Derive the independently framed v6 SQLite mechanical ABI.

Only v6 adds explicit create-new private database and HIA-requested capacity
growth. The v5 source remains byte-for-byte unchanged. This layer never parses
SQL, selects a transaction, interprets a row, or publishes a SQLite pointer.
"""
from hashlib import sha256
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'tools/hia_sqlite_platform.S'
BASE_SHA256 = '2e3930b828bc00bf09fb383b185dd458592faee17b34a2e04cb4b82c6425eb0c'
OUTPUT = 'tools/hia_sqlite_connection_platform.S'

GROW = r'''
/* A growth request is not a completed effect. Preserve the exact input packet,
 * sequence and workspace; re-enter that same invocation after mmap/mremap. */
connection_grow:
 cmp QWORD PTR [r15+ACTIVE_DRIVER],0
 jne fatal_protocol
 mov rbx,[r15+OUTPTR]
 mov rax,0x3247435153414948
 cmp [rbx],rax
 jne fatal_protocol
 cmp QWORD PTR [rbx+8],1
 jne fatal_protocol
 cmp QWORD PTR [rbx+48],0
 jne fatal_protocol
 cmp QWORD PTR [rbx+56],0
 jne fatal_protocol
 mov rax,[r15+WORKCAP]
 cmp [rbx+32],rax
 jne fatal_protocol
 mov r12,[rbx+16]
 cmp r12,rax
 jb fatal_protocol
 mov rax,[r15+OUTCAP]
 cmp [rbx+40],rax
 jne fatal_protocol
 mov r13,[rbx+24]
 cmp r13,rax
 jb fatal_protocol
 cmp r12,[r15+WORKCAP]
 ja connection_grow_needed
 cmp r13,[r15+OUTCAP]
 jbe fatal_protocol
connection_grow_needed:
 mov edi,5
 mov rsi,rbx
 mov edx,64
 call trace_record
 mov rsi,r12
 lea rdi,[r15+WORKPTR]
 call reserve_buffer
 test rax,rax
 js fatal_memory
 mov rsi,r13
 lea rdi,[r15+OUTPTR]
 call reserve_buffer
 test rax,rax
 js fatal_memory
 jmp driver_call_ready

'''
CREATE = r'''
/* The HIA owner asks for creation only after observing ENOENT beneath its
 * admitted private parent. This capability creates one new regular file; it
 * never opens an existing file and never grants SQLite a public descriptor. */
do_connection_create:
 call require_no_resource
 cmp QWORD PTR [rbx+56],0
 jne fatal_protocol
 cmp QWORD PTR [rbx+64],0
 jne fatal_protocol
 cmp QWORD PTR [rbx+72],0
 jne fatal_protocol
 mov rcx,[rbx+128]
 test rcx,rcx
 jz fatal_protocol
 add rcx,136
 jc fatal_memory
 cmp rcx,[r15+OUTCAP]
 jae fatal_protocol
 mov BYTE PTR [rbx+rcx],0
 mov edi,-100
 lea rsi,[rbx+136]
 mov edx,0xa00c1
 mov r10d,0600
 mov eax,257
 syscall
 test rax,rax
 js connection_create_result
 mov r12,rax
 mov rdi,r12
 mov esi,0600
 mov eax,91
 syscall
 mov r13,rax
 mov rdi,r12
 mov eax,3
 syscall
 test r13,r13
 jns connection_create_result
 mov rax,r13
connection_create_result:
 mov rdi,rax
 xor esi,esi
 call event_header
 jmp event_ready

'''


def derive(raw):
    if sha256(raw).hexdigest() != BASE_SHA256:
        raise ValueError('v5 mechanical whole source changed')
    text = raw.decode()
    def replace(before, after):
        nonlocal text
        if text.count(before) != 1:
            raise ValueError('mechanical derivation is not unique: '+before[:60])
        text = text.replace(before, after)
    for key, old, new in (
        ('REQUEST_MAGIC', b'HIASQRQ1', b'HIASQCQ2'),
        ('EVENT_MAGIC', b'HIASQEV1', b'HIASQCE2'),
        ('EFFECT_MAGIC', b'HIASQFX1', b'HIASQCF2')):
        replace(f'.equ {key},0x{int.from_bytes(old,"little"):x}',
                f'.equ {key},0x{int.from_bytes(new,"little"):x}')
    replace(' mov rax,0x314b4f5153414948\n',
            f' mov rax,0x{int.from_bytes(b"HIASQCK2","little"):x}\n')
    replace('native_driver_return:\n cmp eax,0xfffffffc\n',
            'native_driver_return:\n cmp eax,0xfffffffc\n je connection_grow\n cmp eax,0xfffffffc\n')
    replace(' cmp eax,32\n je do_agent_binary64\n jmp fatal_protocol\n',
            ' cmp eax,32\n je do_agent_binary64\n cmp eax,33\n je do_connection_create\n jmp fatal_protocol\n')
    replace(' cmp QWORD PTR [rbx+8],32\n', ' cmp QWORD PTR [rbx+8],33\n')
    replace('respond:\n', GROW + 'respond:\n')
    replace('do_open:\n', CREATE + 'do_open:\n')
    return text.encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    before = (ROOT / BASE).read_bytes()
    own = Path(__file__).read_bytes()
    result = derive(before)
    if (ROOT / BASE).read_bytes() != before or Path(__file__).read_bytes() != own:
        raise ValueError('platform author input changed')
    path = ROOT / OUTPUT
    if args.check:
        if path.read_bytes() != result:
            raise ValueError('SQLite connection mechanical source differs')
    else:
        path.write_bytes(result)
        path.chmod(0o644)
    print(json.dumps({'status':'SOURCE_AUTHORED', 'native_qualified':False,
        'base':{'path':BASE, 'bytes':len(before), 'sha256':sha256(before).hexdigest()},
        'output':{'path':OUTPUT, 'bytes':len(result), 'sha256':sha256(result).hexdigest()}}, sort_keys=True))


if __name__ == '__main__':
    main()
