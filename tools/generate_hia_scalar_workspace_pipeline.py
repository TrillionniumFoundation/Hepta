"""Author a five-owner native typed-module workspace product packer.

HIA emits the carrier from typed x86-64 operations, resolves every label and
repairs the five actual image calls. The old assembly is an independent oracle;
neither authoring this program nor executing it invokes an assembler. The
original three-buffer ABI, zero scratch workspace and limits remain unchanged.
"""
from __future__ import annotations
import argparse
import ast
from pathlib import Path
import struct
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_core_workspace_json_cli import WORKSPACE_BYTES
# Retained projector ABI, explicit rather than importing its historical author.
CONFIG = WORKSPACE_BYTES
STATE_BYTES = WORKSPACE_BYTES + 4096
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = 'tools/hia_scalar_workspace_pipeline.S'
PACKER = 'examples/hia_bootstrap/scalar_workspace_pipeline_packer.hepta'
MAGIC = int.from_bytes(b'HIATWP01', 'little')
ROLES = ('workspace', 'admission', 'projector', 'module', 'linker')
SOURCES = ('core_workspace_json.hepta', 'core_admission.hepta',
           'scalar_workspace_projector.hepta', 'scalar_module_object.hepta', 'elf_static_linker.hepta')
IMAGE_LIMIT = 1 << 20
BUNDLE_LIMIT = 5 * IMAGE_LIMIT + 4096
WIRE_LIMIT = 8 << 20
JSON_BYTES = 16 << 20
META = WIRE_LIMIT + 16
JSON_OFFSET = WIRE_LIMIT + 4096
FRAMES_OFFSET = JSON_OFFSET + JSON_BYTES
OBJECT_OFFSET = FRAMES_OFFSET + JSON_BYTES
LINK_OFFSET = OBJECT_OFFSET + IMAGE_LIMIT
FINAL_OFFSET = LINK_OFFSET + WIRE_LIMIT
WORK_OFFSET = FINAL_OFFSET + WIRE_LIMIT
CORE_STATE, CORE_ARENA = 64 << 20, 32 << 20
CORE_BYTES = CORE_STATE + CORE_ARENA
LINKER_STATE = 16 << 20
MAPPING_BYTES = WORK_OFFSET + max(CORE_BYTES, STATE_BYTES)


# Semantic label identities; byte positions are computed in HIA.
LABELS = ('_start', 'entry_length', 'entry_ready', 'read_input', 'resolve_workspace', 'workspace_hole', 'admission_hole', 'projector_hole', 'next_module', 'module_hole', 'link_modules', 'linker_hole', 'write_output', 'success', 'invalid', 'space', 'io', 'usage', 'exit')
BAD = 0xffffffff

# Phase 2 measures; phase 0 owns label custody; phase 1 encodes and resolves.
# These typed operations are not a captured machine-code instruction stream.
SOURCE = r'''
def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 64 or length(s) > BUNDLE_LIMIT or uint(s, 0) != MAGIC or uint(s, 8) != 5 or uint(s, 56) != 0:
        return 4294967295
    total = 64
    i = 0
    while i < 5:
        size = uint(s, 16 + i * 8)
        if size == 0 or size > 1048576:
            return 4294967295
        total = total + size
        i = i + 1
    if total != length(s):
        return 4294967295
    prefix = carrier(o, 2)
    if prefix == BAD:
        return 4294967295
    size = total - 64 + prefix
    if size > BUNDLE_LIMIT or length(o) < size:
        return 4294967294
    i = 0
    while i < 176:
        store(o, i, 0)
        i = i + 1
    if carrier(o, 0) != prefix:
        return 4294967295
    i = 0
    while i < LABEL_COUNT:
        label = get(o, i * 8)
        if label < 176 or label >= prefix:
            return 4294967295
        i = i + 1
    if carrier(o, 1) != prefix:
        return 4294967295
    offset = prefix
    hole = get(o, 40)
    write(o, hole, offset - hole - 4, 4)
    offset = offset + uint(s, 16)
    hole = get(o, 48)
    write(o, hole, offset - hole - 4, 4)
    offset = offset + uint(s, 24)
    hole = get(o, 56)
    write(o, hole, offset - hole - 4, 4)
    offset = offset + uint(s, 32)
    hole = get(o, 72)
    write(o, hole, offset - hole - 4, 4)
    offset = offset + uint(s, 40)
    hole = get(o, 88)
    write(o, hole, offset - hole - 4, 4)
    offset = offset + uint(s, 48)
    elf_header(o, size)
    i = 64
    while i < length(s):
        store(o, prefix + i - 64, byte(s, i))
        i = i + 1
    return size

def carrier(o:mutbuf, phase:u64) -> u64:
    at = 176
    # _start
    at = mark(o, phase, at, 0)
    # cmpq $2, (%rsp)
    at = instruction(o, phase, at, 11, 64, 0, 4, 16, 0, 2)
    # jne usage
    at = branch(o, phase, at, 5, 17)
    # movq 16(%rsp), %r15
    at = instruction(o, phase, at, 3, 64, 15, 4, 16, 16, 0)
    # xorl %r14d, %r14d
    at = instruction(o, phase, at, 8, 32, 14, 14, 16, 0, 0)
    # entry_length
    at = mark(o, phase, at, 1)
    # cmpq $128, %r14
    at = instruction(o, phase, at, 18, 64, 14, 0, 16, 0, 128)
    # ja usage
    at = branch(o, phase, at, 7, 17)
    # cmpb $0, (%r15,%r14)
    at = instruction(o, phase, at, 11, 8, 0, 15, 14, 0, 0)
    # je entry_ready
    at = branch(o, phase, at, 4, 2)
    # incq %r14
    at = instruction(o, phase, at, 13, 64, 14, 0, 16, 0, 0)
    # jmp entry_length
    at = branch(o, phase, at, 16, 1)
    # entry_ready
    at = mark(o, phase, at, 2)
    # testq %r14, %r14
    at = instruction(o, phase, at, 10, 64, 14, 14, 16, 0, 0)
    # jz usage
    at = branch(o, phase, at, 4, 17)
    # xorl %edi, %edi
    at = instruction(o, phase, at, 8, 32, 7, 7, 16, 0, 0)
    # movl $MAPPING_BYTES, %esi
    at = instruction(o, phase, at, 2, 32, 6, 0, 16, 0, (MAPPING_BYTES))
    # movl $3, %edx
    at = instruction(o, phase, at, 2, 32, 2, 0, 16, 0, 3)
    # movl $0x22, %r10d
    at = instruction(o, phase, at, 2, 32, 10, 0, 16, 0, 34)
    # movq $-1, %r8
    at = instruction(o, phase, at, 2, 64, 8, 0, 16, 0, 18446744073709551615)
    # xorl %r9d, %r9d
    at = instruction(o, phase, at, 8, 32, 9, 9, 16, 0, 0)
    # movl $9, %eax
    at = instruction(o, phase, at, 2, 32, 0, 0, 16, 0, 9)
    # syscall
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 0)
    # cmpq $-4095, %rax
    at = instruction(o, phase, at, 18, 64, 0, 0, 16, 0, 18446744073709547521)
    # jae io
    at = branch(o, phase, at, 3, 16)
    # movq %rax, %r12
    at = instruction(o, phase, at, 1, 64, 12, 0, 16, 0, 0)
    # movq %r14, META+8(%r12)
    at = instruction(o, phase, at, 4, 64, 14, 12, 16, (META+8), 0)
    # xorl %r13d, %r13d
    at = instruction(o, phase, at, 8, 32, 13, 13, 16, 0, 0)
    # read_input
    at = mark(o, phase, at, 3)
    # xorl %eax, %eax
    at = instruction(o, phase, at, 8, 32, 0, 0, 16, 0, 0)
    # xorl %edi, %edi
    at = instruction(o, phase, at, 8, 32, 7, 7, 16, 0, 0)
    # leaq (%r12,%r13), %rsi
    at = instruction(o, phase, at, 5, 64, 6, 12, 13, 0, 0)
    # movl $WIRE_LIMIT+1, %edx
    at = instruction(o, phase, at, 2, 32, 2, 0, 16, 0, (WIRE_LIMIT+1))
    # subq %r13, %rdx
    at = instruction(o, phase, at, 7, 64, 2, 13, 16, 0, 0)
    # syscall
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 0)
    # cmpq $-4, %rax
    at = instruction(o, phase, at, 18, 64, 0, 0, 16, 0, 18446744073709551612)
    # je read_input
    at = branch(o, phase, at, 4, 3)
    # testq %rax, %rax
    at = instruction(o, phase, at, 10, 64, 0, 0, 16, 0, 0)
    # js io
    at = branch(o, phase, at, 8, 16)
    # jz resolve_workspace
    at = branch(o, phase, at, 4, 4)
    # addq %rax, %r13
    at = instruction(o, phase, at, 6, 64, 13, 0, 16, 0, 0)
    # cmpq $WIRE_LIMIT, %r13
    at = instruction(o, phase, at, 18, 64, 13, 0, 16, 0, (WIRE_LIMIT))
    # ja space
    at = branch(o, phase, at, 7, 15)
    # jmp read_input
    at = branch(o, phase, at, 16, 3)
    # resolve_workspace
    at = mark(o, phase, at, 4)
    # movq %r13, META(%r12)
    at = instruction(o, phase, at, 4, 64, 13, 12, 16, (META), 0)
    # movq %r12, %rdi
    at = instruction(o, phase, at, 1, 64, 7, 12, 16, 0, 0)
    # movq %r13, %rsi
    at = instruction(o, phase, at, 1, 64, 6, 13, 16, 0, 0)
    # leaq JSON_OFFSET(%r12), %rdx
    at = instruction(o, phase, at, 5, 64, 2, 12, 16, (JSON_OFFSET), 0)
    # movl $JSON_BYTES, %ecx
    at = instruction(o, phase, at, 2, 32, 1, 0, 16, 0, (JSON_BYTES))
    # leaq WORK_OFFSET(%r12), %r8
    at = instruction(o, phase, at, 5, 64, 8, 12, 16, (WORK_OFFSET), 0)
    # movl $WORKSPACE_BYTES, %r9d
    at = instruction(o, phase, at, 2, 32, 9, 0, 16, 0, (WORKSPACE_BYTES))
    # workspace_hole
    at = external_call(o, phase, at, 5)
    # cmpl $0xfffffffe, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, 4294967294)
    # je space
    at = branch(o, phase, at, 4, 15)
    # cmpl $0xffffffee, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, 4294967278)
    # je space
    at = branch(o, phase, at, 4, 15)
    # testl %eax, %eax
    at = instruction(o, phase, at, 10, 32, 0, 0, 16, 0, 0)
    # jz invalid
    at = branch(o, phase, at, 4, 14)
    # cmpl $WIRE_LIMIT, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, (WIRE_LIMIT))
    # ja invalid
    at = branch(o, phase, at, 7, 14)
    # movl %eax, %r13d
    at = instruction(o, phase, at, 1, 32, 13, 0, 16, 0, 0)
    # leaq WORK_OFFSET(%r12), %rdi
    at = instruction(o, phase, at, 5, 64, 7, 12, 16, (WORK_OFFSET), 0)
    # xorl %eax, %eax
    at = instruction(o, phase, at, 8, 32, 0, 0, 16, 0, 0)
    # movl $CORE_BYTES, %ecx
    at = instruction(o, phase, at, 2, 32, 1, 0, 16, 0, (CORE_BYTES))
    # cld
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 1)
    # rep stosb
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 2)
    # leaq JSON_OFFSET(%r12), %rdi
    at = instruction(o, phase, at, 5, 64, 7, 12, 16, (JSON_OFFSET), 0)
    # movq %r13, %rsi
    at = instruction(o, phase, at, 1, 64, 6, 13, 16, 0, 0)
    # leaq WORK_OFFSET(%r12), %rdx
    at = instruction(o, phase, at, 5, 64, 2, 12, 16, (WORK_OFFSET), 0)
    # movl $CORE_STATE, %ecx
    at = instruction(o, phase, at, 2, 32, 1, 0, 16, 0, (CORE_STATE))
    # leaq WORK_OFFSET+CORE_STATE(%r12), %r8
    at = instruction(o, phase, at, 5, 64, 8, 12, 16, (WORK_OFFSET+CORE_STATE), 0)
    # movl $CORE_ARENA, %r9d
    at = instruction(o, phase, at, 2, 32, 9, 0, 16, 0, (CORE_ARENA))
    # admission_hole
    at = external_call(o, phase, at, 6)
    # cmpl $0xfffffffe, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, 4294967294)
    # je space
    at = branch(o, phase, at, 4, 15)
    # testl %eax, %eax
    at = instruction(o, phase, at, 10, 32, 0, 0, 16, 0, 0)
    # jnz invalid
    at = branch(o, phase, at, 5, 14)
    # leaq WORK_OFFSET(%r12), %rdi
    at = instruction(o, phase, at, 5, 64, 7, 12, 16, (WORK_OFFSET), 0)
    # xorl %eax, %eax
    at = instruction(o, phase, at, 8, 32, 0, 0, 16, 0, 0)
    # movl $PROJECTOR_BYTES, %ecx
    at = instruction(o, phase, at, 2, 32, 1, 0, 16, 0, (PROJECTOR_BYTES))
    # rep stosb
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 2)
    # movq META+8(%r12), %rcx
    at = instruction(o, phase, at, 3, 64, 1, 12, 16, (META+8), 0)
    # movq %rcx, WORK_OFFSET+PROJECTOR_CONFIG(%r12)
    at = instruction(o, phase, at, 4, 64, 1, 12, 16, (WORK_OFFSET+PROJECTOR_CONFIG), 0)
    # movq %r15, %rsi
    at = instruction(o, phase, at, 1, 64, 6, 15, 16, 0, 0)
    # leaq WORK_OFFSET+PROJECTOR_CONFIG+8(%r12), %rdi
    at = instruction(o, phase, at, 5, 64, 7, 12, 16, (WORK_OFFSET+PROJECTOR_CONFIG+8), 0)
    # rep movsb
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 3)
    # movq %r12, %rdi
    at = instruction(o, phase, at, 1, 64, 7, 12, 16, 0, 0)
    # movq META(%r12), %rsi
    at = instruction(o, phase, at, 3, 64, 6, 12, 16, (META), 0)
    # leaq FRAMES_OFFSET(%r12), %rdx
    at = instruction(o, phase, at, 5, 64, 2, 12, 16, (FRAMES_OFFSET), 0)
    # movl $JSON_BYTES, %ecx
    at = instruction(o, phase, at, 2, 32, 1, 0, 16, 0, (JSON_BYTES))
    # leaq WORK_OFFSET(%r12), %r8
    at = instruction(o, phase, at, 5, 64, 8, 12, 16, (WORK_OFFSET), 0)
    # movl $PROJECTOR_BYTES, %r9d
    at = instruction(o, phase, at, 2, 32, 9, 0, 16, 0, (PROJECTOR_BYTES))
    # projector_hole
    at = external_call(o, phase, at, 7)
    # cmpl $0xfffffffe, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, 4294967294)
    # je space
    at = branch(o, phase, at, 4, 15)
    # cmpl $0xffffffee, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, 4294967278)
    # je space
    at = branch(o, phase, at, 4, 15)
    # cmpl $32, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, 32)
    # jb invalid
    at = branch(o, phase, at, 2, 14)
    # cmpl $WIRE_LIMIT, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, (WIRE_LIMIT))
    # ja invalid
    at = branch(o, phase, at, 7, 14)
    # movq %rax, META+16(%r12)
    at = instruction(o, phase, at, 4, 64, 0, 12, 16, (META+16), 0)
    # leaq FRAMES_OFFSET(%r12), %rbx
    at = instruction(o, phase, at, 5, 64, 3, 12, 16, (FRAMES_OFFSET), 0)
    # movabsq $0x3130535754414948, %rax
    at = instruction(o, phase, at, 2, 64, 0, 0, 16, 0, 3544424541281405256)
    # cmpq %rax, (%rbx)
    at = instruction(o, phase, at, 20, 64, 0, 3, 16, 0, 0)
    # jne invalid
    at = branch(o, phase, at, 5, 14)
    # movq 8(%rbx), %rax
    at = instruction(o, phase, at, 3, 64, 0, 3, 16, 8, 0)
    # testq %rax, %rax
    at = instruction(o, phase, at, 10, 64, 0, 0, 16, 0, 0)
    # jz invalid
    at = branch(o, phase, at, 4, 14)
    # cmpq $64, %rax
    at = instruction(o, phase, at, 18, 64, 0, 0, 16, 0, 64)
    # ja invalid
    at = branch(o, phase, at, 7, 14)
    # movq %rax, META+32(%r12)
    at = instruction(o, phase, at, 4, 64, 0, 12, 16, (META+32), 0)
    # movq 16(%rbx), %rcx
    at = instruction(o, phase, at, 3, 64, 1, 3, 16, 16, 0)
    # cmpq META+8(%r12), %rcx
    at = instruction(o, phase, at, 19, 64, 1, 12, 16, (META+8), 0)
    # jne invalid
    at = branch(o, phase, at, 5, 14)
    # addq $32, %rcx
    at = instruction(o, phase, at, 16, 64, 1, 0, 16, 0, 32)
    # cmpq META+16(%r12), %rcx
    at = instruction(o, phase, at, 19, 64, 1, 12, 16, (META+16), 0)
    # ja invalid
    at = branch(o, phase, at, 7, 14)
    # cmpq $0, 24(%rbx)
    at = instruction(o, phase, at, 11, 64, 0, 3, 16, 24, 0)
    # jne invalid
    at = branch(o, phase, at, 5, 14)
    # movq %rcx, META+24(%r12)
    at = instruction(o, phase, at, 4, 64, 1, 12, 16, (META+24), 0)
    # movq %rcx, META+48(%r12)
    at = instruction(o, phase, at, 4, 64, 1, 12, 16, (META+48), 0)
    # movq %rbx, %rsi
    at = instruction(o, phase, at, 1, 64, 6, 3, 16, 0, 0)
    # leaq LINK_OFFSET(%r12), %rdi
    at = instruction(o, phase, at, 5, 64, 7, 12, 16, (LINK_OFFSET), 0)
    # rep movsb
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 3)
    # movabsq $0x31304b4e4c414948, %rax
    at = instruction(o, phase, at, 2, 64, 0, 0, 16, 0, 3544415706399459656)
    # movq %rax, LINK_OFFSET(%r12)
    at = instruction(o, phase, at, 4, 64, 0, 12, 16, (LINK_OFFSET), 0)
    # movq $0, META+40(%r12)
    at = instruction(o, phase, at, 12, 64, 0, 12, 16, (META+40), 0)
    # next_module
    at = mark(o, phase, at, 8)
    # movq META+40(%r12), %rax
    at = instruction(o, phase, at, 3, 64, 0, 12, 16, (META+40), 0)
    # cmpq META+32(%r12), %rax
    at = instruction(o, phase, at, 19, 64, 0, 12, 16, (META+32), 0)
    # je link_modules
    at = branch(o, phase, at, 4, 10)
    # movq META+24(%r12), %r13
    at = instruction(o, phase, at, 3, 64, 13, 12, 16, (META+24), 0)
    # movq META+16(%r12), %rax
    at = instruction(o, phase, at, 3, 64, 0, 12, 16, (META+16), 0)
    # subq %r13, %rax
    at = instruction(o, phase, at, 7, 64, 0, 13, 16, 0, 0)
    # jc invalid
    at = branch(o, phase, at, 2, 14)
    # cmpq $8, %rax
    at = instruction(o, phase, at, 18, 64, 0, 0, 16, 0, 8)
    # jb invalid
    at = branch(o, phase, at, 2, 14)
    # leaq FRAMES_OFFSET(%r12,%r13), %rbx
    at = instruction(o, phase, at, 5, 64, 3, 12, 13, (FRAMES_OFFSET), 0)
    # movq (%rbx), %r14
    at = instruction(o, phase, at, 3, 64, 14, 3, 16, 0, 0)
    # cmpq $64, %r14
    at = instruction(o, phase, at, 18, 64, 14, 0, 16, 0, 64)
    # jb invalid
    at = branch(o, phase, at, 2, 14)
    # cmpq $IMAGE_LIMIT, %r14
    at = instruction(o, phase, at, 18, 64, 14, 0, 16, 0, (IMAGE_LIMIT))
    # ja invalid
    at = branch(o, phase, at, 7, 14)
    # subq $8, %rax
    at = instruction(o, phase, at, 17, 64, 0, 0, 16, 0, 8)
    # cmpq %rax, %r14
    at = instruction(o, phase, at, 9, 64, 14, 0, 16, 0, 0)
    # ja invalid
    at = branch(o, phase, at, 7, 14)
    # leaq 8(%r13,%r14), %rax
    at = instruction(o, phase, at, 5, 64, 0, 13, 14, 8, 0)
    # movq %rax, META+56(%r12)
    at = instruction(o, phase, at, 4, 64, 0, 12, 16, (META+56), 0)
    # leaq WORK_OFFSET(%r12), %rdi
    at = instruction(o, phase, at, 5, 64, 7, 12, 16, (WORK_OFFSET), 0)
    # xorl %eax, %eax
    at = instruction(o, phase, at, 8, 32, 0, 0, 16, 0, 0)
    # movl $IMAGE_LIMIT, %ecx
    at = instruction(o, phase, at, 2, 32, 1, 0, 16, 0, (IMAGE_LIMIT))
    # rep stosb
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 2)
    # leaq 8(%rbx), %rdi
    at = instruction(o, phase, at, 5, 64, 7, 3, 16, 8, 0)
    # movq %r14, %rsi
    at = instruction(o, phase, at, 1, 64, 6, 14, 16, 0, 0)
    # leaq OBJECT_OFFSET(%r12), %rdx
    at = instruction(o, phase, at, 5, 64, 2, 12, 16, (OBJECT_OFFSET), 0)
    # movl $IMAGE_LIMIT, %ecx
    at = instruction(o, phase, at, 2, 32, 1, 0, 16, 0, (IMAGE_LIMIT))
    # leaq WORK_OFFSET(%r12), %r8
    at = instruction(o, phase, at, 5, 64, 8, 12, 16, (WORK_OFFSET), 0)
    # movl $IMAGE_LIMIT, %r9d
    at = instruction(o, phase, at, 2, 32, 9, 0, 16, 0, (IMAGE_LIMIT))
    # module_hole
    at = external_call(o, phase, at, 9)
    # cmpl $0xfffffffe, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, 4294967294)
    # je space
    at = branch(o, phase, at, 4, 15)
    # cmpl $64, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, 64)
    # jb invalid
    at = branch(o, phase, at, 2, 14)
    # cmpl $IMAGE_LIMIT, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, (IMAGE_LIMIT))
    # ja invalid
    at = branch(o, phase, at, 7, 14)
    # movl %eax, %r14d
    at = instruction(o, phase, at, 1, 32, 14, 0, 16, 0, 0)
    # movq META+48(%r12), %r13
    at = instruction(o, phase, at, 3, 64, 13, 12, 16, (META+48), 0)
    # leaq 8(%r13,%r14), %rax
    at = instruction(o, phase, at, 5, 64, 0, 13, 14, 8, 0)
    # cmpq $WIRE_LIMIT, %rax
    at = instruction(o, phase, at, 18, 64, 0, 0, 16, 0, (WIRE_LIMIT))
    # ja space
    at = branch(o, phase, at, 7, 15)
    # movq %rax, META+48(%r12)
    at = instruction(o, phase, at, 4, 64, 0, 12, 16, (META+48), 0)
    # leaq LINK_OFFSET(%r12,%r13), %rdi
    at = instruction(o, phase, at, 5, 64, 7, 12, 13, (LINK_OFFSET), 0)
    # movq %r14, (%rdi)
    at = instruction(o, phase, at, 4, 64, 14, 7, 16, 0, 0)
    # addq $8, %rdi
    at = instruction(o, phase, at, 16, 64, 7, 0, 16, 0, 8)
    # leaq OBJECT_OFFSET(%r12), %rsi
    at = instruction(o, phase, at, 5, 64, 6, 12, 16, (OBJECT_OFFSET), 0)
    # movq %r14, %rcx
    at = instruction(o, phase, at, 1, 64, 1, 14, 16, 0, 0)
    # rep movsb
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 3)
    # movq META+56(%r12), %rax
    at = instruction(o, phase, at, 3, 64, 0, 12, 16, (META+56), 0)
    # movq %rax, META+24(%r12)
    at = instruction(o, phase, at, 4, 64, 0, 12, 16, (META+24), 0)
    # incq META+40(%r12)
    at = instruction(o, phase, at, 14, 64, 0, 12, 16, (META+40), 0)
    # jmp next_module
    at = branch(o, phase, at, 16, 8)
    # link_modules
    at = mark(o, phase, at, 10)
    # movq META+24(%r12), %rax
    at = instruction(o, phase, at, 3, 64, 0, 12, 16, (META+24), 0)
    # cmpq META+16(%r12), %rax
    at = instruction(o, phase, at, 19, 64, 0, 12, 16, (META+16), 0)
    # jne invalid
    at = branch(o, phase, at, 5, 14)
    # leaq WORK_OFFSET(%r12), %rdi
    at = instruction(o, phase, at, 5, 64, 7, 12, 16, (WORK_OFFSET), 0)
    # xorl %eax, %eax
    at = instruction(o, phase, at, 8, 32, 0, 0, 16, 0, 0)
    # movl $LINKER_STATE, %ecx
    at = instruction(o, phase, at, 2, 32, 1, 0, 16, 0, (LINKER_STATE))
    # rep stosb
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 2)
    # leaq LINK_OFFSET(%r12), %rdi
    at = instruction(o, phase, at, 5, 64, 7, 12, 16, (LINK_OFFSET), 0)
    # movq META+48(%r12), %rsi
    at = instruction(o, phase, at, 3, 64, 6, 12, 16, (META+48), 0)
    # leaq FINAL_OFFSET(%r12), %rdx
    at = instruction(o, phase, at, 5, 64, 2, 12, 16, (FINAL_OFFSET), 0)
    # movl $WIRE_LIMIT, %ecx
    at = instruction(o, phase, at, 2, 32, 1, 0, 16, 0, (WIRE_LIMIT))
    # leaq WORK_OFFSET(%r12), %r8
    at = instruction(o, phase, at, 5, 64, 8, 12, 16, (WORK_OFFSET), 0)
    # movl $LINKER_STATE, %r9d
    at = instruction(o, phase, at, 2, 32, 9, 0, 16, 0, (LINKER_STATE))
    # linker_hole
    at = external_call(o, phase, at, 11)
    # cmpl $0xfffffffe, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, 4294967294)
    # je space
    at = branch(o, phase, at, 4, 15)
    # cmpl $64, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, 64)
    # jb invalid
    at = branch(o, phase, at, 2, 14)
    # cmpl $WIRE_LIMIT, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, (WIRE_LIMIT))
    # ja invalid
    at = branch(o, phase, at, 7, 14)
    # movl %eax, %r14d
    at = instruction(o, phase, at, 1, 32, 14, 0, 16, 0, 0)
    # leaq FINAL_OFFSET(%r12), %r13
    at = instruction(o, phase, at, 5, 64, 13, 12, 16, (FINAL_OFFSET), 0)
    # write_output
    at = mark(o, phase, at, 12)
    # testq %r14, %r14
    at = instruction(o, phase, at, 10, 64, 14, 14, 16, 0, 0)
    # jz success
    at = branch(o, phase, at, 4, 13)
    # movl $1, %eax
    at = instruction(o, phase, at, 2, 32, 0, 0, 16, 0, 1)
    # movl $1, %edi
    at = instruction(o, phase, at, 2, 32, 7, 0, 16, 0, 1)
    # movq %r13, %rsi
    at = instruction(o, phase, at, 1, 64, 6, 13, 16, 0, 0)
    # movq %r14, %rdx
    at = instruction(o, phase, at, 1, 64, 2, 14, 16, 0, 0)
    # syscall
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 0)
    # cmpq $-4, %rax
    at = instruction(o, phase, at, 18, 64, 0, 0, 16, 0, 18446744073709551612)
    # je write_output
    at = branch(o, phase, at, 4, 12)
    # testq %rax, %rax
    at = instruction(o, phase, at, 10, 64, 0, 0, 16, 0, 0)
    # jle io
    at = branch(o, phase, at, 14, 16)
    # addq %rax, %r13
    at = instruction(o, phase, at, 6, 64, 13, 0, 16, 0, 0)
    # subq %rax, %r14
    at = instruction(o, phase, at, 7, 64, 14, 0, 16, 0, 0)
    # jmp write_output
    at = branch(o, phase, at, 16, 12)
    # success
    at = mark(o, phase, at, 13)
    # xorl %edi, %edi
    at = instruction(o, phase, at, 8, 32, 7, 7, 16, 0, 0)
    # jmp exit
    at = branch(o, phase, at, 16, 18)
    # invalid
    at = mark(o, phase, at, 14)
    # movl $2, %edi
    at = instruction(o, phase, at, 2, 32, 7, 0, 16, 0, 2)
    # jmp exit
    at = branch(o, phase, at, 16, 18)
    # space
    at = mark(o, phase, at, 15)
    # movl $3, %edi
    at = instruction(o, phase, at, 2, 32, 7, 0, 16, 0, 3)
    # jmp exit
    at = branch(o, phase, at, 16, 18)
    # io
    at = mark(o, phase, at, 16)
    # movl $4, %edi
    at = instruction(o, phase, at, 2, 32, 7, 0, 16, 0, 4)
    # jmp exit
    at = branch(o, phase, at, 16, 18)
    # usage
    at = mark(o, phase, at, 17)
    # movl $64, %edi
    at = instruction(o, phase, at, 2, 32, 7, 0, 16, 0, 64)
    # exit
    at = mark(o, phase, at, 18)
    # movl $60, %eax
    at = instruction(o, phase, at, 2, 32, 0, 0, 16, 0, 60)
    # syscall
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 0)
    # ud2
    at = instruction(o, phase, at, 15, 0, 0, 0, 16, 0, 4)
    return at

def instruction(o:mutbuf, phase:u64, at:u64, command:u64, width:u64, r:u64, base:u64, index:u64, displacement:u64, value:u64) -> u64:
    if phase > 2 or at < 176 or at > 4096 or command == 0 or command > 20 or r > 15 or base > 15 or index > 16 or index == 4:
        return BAD
    if command == 15:
        if width != 0 or r != 0 or base != 0 or index != 16 or displacement != 0 or value > 4:
            return BAD
        if value == 0:
            return emit(o, phase, at, 1295, 2)
        if value == 1:
            return emit(o, phase, at, 252, 1)
        if value == 2:
            return emit(o, phase, at, 43763, 2)
        if value == 3:
            return emit(o, phase, at, 42227, 2)
        return emit(o, phase, at, 2831, 2)
    if width != 32 and width != 64 and (width != 8 or command != 11):
        return BAD
    if command == 1 or (command >= 6 and command <= 10):
        if index != 16 or displacement != 0 or value != 0:
            return BAD
        opcode = 137
        if command == 6:
            opcode = 1
        if command == 7:
            opcode = 41
        if command == 8:
            opcode = 49
        if command == 9:
            opcode = 57
        if command == 10:
            opcode = 133
        at = rex(o, phase, at, width, base, r, 16)
        at = emit(o, phase, at, opcode, 1)
        return emit(o, phase, at, 192 | ((base & 7) << 3) | (r & 7), 1)
    if command == 2:
        if base != 0 or index != 16 or displacement != 0 or (width == 32 and value > 4294967295):
            return BAD
        if width == 32:
            at = rex(o, phase, at, 32, 0, r, 16)
            at = emit(o, phase, at, 184 + (r & 7), 1)
            return emit(o, phase, at, value, 4)
        at = rex(o, phase, at, 64, 0, r, 16)
        if signed32(value) == 1:
            at = emit(o, phase, at, 199, 1)
            at = emit(o, phase, at, 192 | (r & 7), 1)
            return emit(o, phase, at, value, 4)
        at = emit(o, phase, at, 184 + (r & 7), 1)
        return emit(o, phase, at, value, 8)
    if command >= 16 and command <= 18:
        if base != 0 or index != 16 or displacement != 0 or (width == 32 and value > 4294967295) or (width == 64 and signed32(value) == 0):
            return BAD
        group = 0
        if command == 17:
            group = 5
        if command == 18:
            group = 7
        short = signed8(value, width)
        at = rex(o, phase, at, width, 0, r, 16)
        if r == 0 and short == 0:
            at = emit(o, phase, at, 5 + (group << 3), 1)
            return emit(o, phase, at, value, 4)
        at = emit(o, phase, at, choose(short == 1, 131, 129), 1)
        at = emit(o, phase, at, 192 | (group << 3) | (r & 7), 1)
        return emit(o, phase, at, value, choose(short == 1, 1, 4))
    if command == 13:
        if width != 64 or base != 0 or index != 16 or displacement != 0 or value != 0:
            return BAD
        at = rex(o, phase, at, 64, 0, r, 16)
        at = emit(o, phase, at, 255, 1)
        return emit(o, phase, at, 192 | (r & 7), 1)
    if signed32(displacement) == 0:
        return BAD
    if command == 11 or command == 12 or command == 14:
        if r != 0 or (width != 64 and command != 11) or (width == 32 and value > 4294967295) or (width == 8 and value > 255) or (width == 64 and signed32(value) == 0):
            return BAD
        if command == 14 and value != 0:
            return BAD
        group = choose(command == 11, 7, 0)
        at = rex(o, phase, at, width, group, base, index)
        short = signed8(value, width)
        opcode = choose(short == 1, 131, 129)
        if width == 8:
            opcode = 128
        if command == 12:
            opcode = 199
        if command == 14:
            opcode = 255
        at = emit(o, phase, at, opcode, 1)
        at = memory(o, phase, at, group, base, index, displacement)
        if command == 14:
            return at
        count = choose(short == 1 or width == 8, 1, 4)
        if command == 12:
            count = 4
        return emit(o, phase, at, value, count)
    if value != 0 or width != 64 or (command != 3 and command != 4 and command != 5 and command != 19 and command != 20):
        return BAD
    opcode = 139
    if command == 4:
        opcode = 137
    if command == 5:
        opcode = 141
    if command == 19:
        opcode = 59
    if command == 20:
        opcode = 57
    at = rex(o, phase, at, width, r, base, index)
    at = emit(o, phase, at, opcode, 1)
    return memory(o, phase, at, r, base, index, displacement)

def rex(o:mutbuf, phase:u64, at:u64, width:u64, r:u64, base:u64, index:u64) -> u64:
    value = 64
    if width == 64:
        value = value | 8
    if r >= 8:
        value = value | 4
    if index != 16 and index >= 8:
        value = value | 2
    if base >= 8:
        value = value | 1
    if value != 64:
        at = emit(o, phase, at, value, 1)
    return at

def memory(o:mutbuf, phase:u64, at:u64, r:u64, base:u64, index:u64, displacement:u64) -> u64:
    mode = 0
    count = 0
    if displacement != 0 or (base & 7) == 5:
        mode = 128
        count = 4
        if signed8(displacement, 64) == 1:
            mode = 64
            count = 1
    rm = base & 7
    sib = choose(index != 16 or rm == 4, 1, 0)
    if sib == 1:
        rm = 4
    at = emit(o, phase, at, mode | ((r & 7) << 3) | rm, 1)
    if sib == 1:
        selected = choose(index == 16, 4, index & 7)
        at = emit(o, phase, at, (selected << 3) | (base & 7), 1)
    if count != 0:
        at = emit(o, phase, at, displacement, count)
    return at

def signed32(value:u64) -> u64:
    return choose(value <= 2147483647 or value >= 18446744071562067968, 1, 0)

def signed8(value:u64, width:u64) -> u64:
    if width == 8:
        return choose(value <= 255, 1, 0)
    if width == 32:
        return choose(value <= 127 or (value >= 4294967168 and value <= 4294967295), 1, 0)
    return choose(value <= 127 or value >= 18446744073709551488, 1, 0)

def mark(o:mutbuf, phase:u64, at:u64, label:u64) -> u64:
    if phase > 2 or at < 176 or at > 4096 or label >= LABEL_COUNT:
        return BAD
    if phase == 2:
        return at
    if length(o) < 176:
        return BAD
    current = get(o, label * 8)
    if phase == 0:
        if current != 0:
            return BAD
        write(o, label * 8, at, 8)
    else:
        if current != at:
            return BAD
    return at

def branch(o:mutbuf, phase:u64, at:u64, condition:u64, label:u64) -> u64:
    if phase > 2 or at < 176 or at > 4096 or condition > 16 or label >= LABEL_COUNT:
        return BAD
    count = choose(condition == 16, 5, 6)
    displacement = 0
    if phase == 1:
        if length(o) < 176:
            return BAD
        target = get(o, label * 8)
        if target < 176 or target >= 4096:
            return BAD
        displacement = target - at - count
        if signed32(displacement) == 0:
            return BAD
    if condition == 16:
        at = emit(o, phase, at, 233, 1)
    else:
        at = emit(o, phase, at, 15 | ((128 + condition) << 8), 2)
    return emit(o, phase, at, displacement, 4)

def external_call(o:mutbuf, phase:u64, at:u64, label:u64) -> u64:
    if at < 176 or at > 4091 or (label != 5 and label != 6 and label != 7 and label != 9 and label != 11):
        return BAD
    selected = mark(o, phase, at + 1, label)
    if selected == BAD:
        return BAD
    at = emit(o, phase, at, 232, 1)
    return emit(o, phase, at, 0, 4)

def emit(o:mutbuf, phase:u64, at:u64, value:u64, count:u64) -> u64:
    if phase > 2 or at < 176 or at > 4096 or count == 0 or count > 8 or count > 4096 - at:
        return BAD
    if phase == 1:
        if length(o) < at + count:
            return BAD
        write(o, at, value, count)
    return at + count

def get(o:mutbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(o, at + i) << (i * 8))
        i = i + 1
    return value

def uint(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def write(o:mutbuf, at:u64, value:u64, size:u64) -> u64:
    i = 0
    while i < size:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0

def elf_header(o:mutbuf, size:u64) -> u64:
    i = 0
    while i < 176:
        store(o, i, 0)
        i = i + 1
    write(o, 0, 282584257676671, 8)
    write(o, 16, 2, 2)
    write(o, 18, 62, 2)
    write(o, 20, 1, 4)
    write(o, 24, 4194480, 8)
    write(o, 32, 64, 8)
    write(o, 52, 64, 2)
    write(o, 54, 56, 2)
    write(o, 56, 2, 2)
    write(o, 64, 1, 4)
    write(o, 68, 5, 4)
    write(o, 80, 4194304, 8)
    write(o, 88, 4194304, 8)
    write(o, 96, size, 8)
    write(o, 104, size, 8)
    write(o, 112, 4096, 8)
    write(o, 120, 1685382481, 4)
    write(o, 124, 6, 4)
    write(o, 168, 16, 8)
    return 0
'''


def source_program():
    constants = {name: globals()[name] for name in (
        'BAD', 'MAGIC', 'BUNDLE_LIMIT', 'MAPPING_BYTES', 'META', 'WIRE_LIMIT',
        'JSON_OFFSET', 'JSON_BYTES', 'WORK_OFFSET', 'WORKSPACE_BYTES',
        'CORE_BYTES', 'CORE_STATE', 'CORE_ARENA', 'FRAMES_OFFSET',
        'OBJECT_OFFSET', 'LINK_OFFSET', 'FINAL_OFFSET', 'IMAGE_LIMIT',
        'LINKER_STATE')}
    constants.update(PROJECTOR_BYTES=STATE_BYTES, PROJECTOR_CONFIG=CONFIG,
                     LABEL_COUNT=len(LABELS))
    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node
    return ast.unparse(ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE)))) + '\n'


def template(*, root=ROOT):
    """Execute the actual HIA encoder for the retained development return API.

    The output is produced by HIA operations and its real label table. This
    reader neither assembles the .S oracle nor materializes a saved code blob.
    """
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    path = Path(root) / PACKER
    captured = path.read_bytes()
    if captured != render_assembly(document()).encode():
        raise ValueError('actual HIA carrier encoder source differs')
    checked = assemble_program(captured)
    names = {node.name: 'f' + str(i) for i, node in enumerate(ast.parse(source_program()).body)}
    functions = {fn['name']: fn for fn in checked.as_dict()['functions']}
    machine = _Machine(checked, 50000000, 64 << 20, None, 256)
    owner = _Owner(-1, bytearray(4096))
    view = _View(owner, True)
    def invoke(name, *arguments):
        return machine.invoke(functions[names[name]], [view, *arguments])[0]
    size = invoke('carrier', 2)
    if not 176 < size <= 4096 or invoke('carrier', 0) != size:
        raise ValueError('HIA carrier label layout differs')
    holes = {name: struct.unpack_from('<Q', owner.data, LABELS.index(name + '_hole') * 8)[0]
             for name in ROLES}
    if invoke('carrier', 1) != size:
        raise ValueError('HIA carrier encoding differs from its measured layout')
    invoke('elf_header', 0)
    raw = bytes(owner.data[:size])
    if any(raw[at - 1:at + 4] != b'\xe8' + bytes(4) for at in holes.values()):
        raise ValueError('HIA carrier did not retain the five rel32 call sites')
    if path.read_bytes() != captured:
        raise ValueError('HIA carrier source changed during interpretation')
    return raw, holes


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'scalar_workspace_pipeline_packer', 'functions': functions})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = render_assembly(document()).encode()
    target = ROOT / PACKER
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit('scalar workspace pipeline packer source differs')
    else:
        target.write_bytes(raw)
    print(PACKER, len(raw))


if __name__ == '__main__':
    main()
