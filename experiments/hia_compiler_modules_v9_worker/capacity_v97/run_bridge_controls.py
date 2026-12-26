"""Bounded adversarial ABI and HIA-packer controls for one explicit installation.

The five machine stubs are observer fixtures, not HIA compiler output. They test
the actual HIA-packed 99-byte bridge (only its relative target is relocated).
The two packer cases execute the retained HIA image with fresh owned buffers.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from hepta import hia_module_compiler_v9_capacity_v97_producer as policy
from experiments.hia_compiler_modules_v9_worker.capacity_v97.build import dependencies, reconcile_owned
from experiments.hia_compiler_modules_v5_install.generate_bridge import MAGIC, template
from tools.hia_selfhost_process_owner import run_owned

OBSERVER = r"""#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
extern int observe(void *, const uint8_t *, uint64_t, uint8_t *, uint64_t,
                   uint8_t *, uint64_t, uint64_t *);
int main(int argc, char **argv) {
    struct rlimit cpu={1,1}, core={0,0}, space={64u<<20,64u<<20};
    if(setrlimit(RLIMIT_CPU,&cpu) || setrlimit(RLIMIT_CORE,&core) ||
       setrlimit(RLIMIT_AS,&space)) return 90;
    if(argc!=2) return 91;
    FILE *f=fopen(argv[1],"rb"); if(!f) return 92;
    if(fseek(f,0,SEEK_END)) return 93;
    long count=ftell(f); if(count<=0 || count>4096 || fseek(f,0,SEEK_SET)) return 94;
    void *code=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(code==MAP_FAILED) return 95;
    if(fread(code,1,(size_t)count,f)!=(size_t)count || fclose(f)) return 96;
    if(mprotect(code,4096,PROT_READ|PROT_EXEC)) return 97;
    uint8_t source[16], output[16], work[16], saved_source[16], expected_output[16], expected_work[16];
    memset(source,0xa7,16); memset(output,0xb6,16); memset(work,0xc5,16);
    source[4]=11; output[4]=13; work[4]=17;
    memcpy(saved_source,source,16); memcpy(expected_output,output,16); memcpy(expected_work,work,16);
    expected_output[4]=174; expected_work[4]=87;
    uint64_t result=UINT64_C(0x7777777777777777);
    int status=observe(code,source+4,2,output+4,3,work+4,5,&result);
    if(status || result!=174 || memcmp(source,saved_source,16) ||
       memcmp(output,expected_output,16) || memcmp(work,expected_work,16)) return 98;
    if(munmap(code,4096)) return 99;
    puts("six arguments, stack alignment, six saved registers, full result and buffers passed");
    return 0;
}
"""
OBSERVER_ASM = r""".text
.globl observe
.type observe,@function
observe:
    push %rbx
    push %rbp
    push %r12
    push %r13
    push %r14
    push %r15
    sub $40,%rsp
    mov %rdi,0(%rsp)
    mov 104(%rsp),%rax
    mov %rax,8(%rsp)
    mov 96(%rsp),%r10
    mov %rsi,%rdi
    mov %rdx,%rsi
    mov %rcx,%rdx
    mov %r8,%rcx
    mov %r9,%r8
    mov %r10,%r9
    mov $0x11223344,%ebx
    mov $0x22334455,%ebp
    mov $0x33445566,%r12d
    mov $0x44556677,%r13d
    mov $0x55667711,%r14d
    mov $0x66771122,%r15d
    call *0(%rsp)
    mov 8(%rsp),%r10
    mov %rax,(%r10)
    cmp $0x11223344,%rbx
    jne 1f
    cmp $0x22334455,%rbp
    jne 1f
    cmp $0x33445566,%r12
    jne 1f
    cmp $0x44556677,%r13
    jne 1f
    cmp $0x55667711,%r14
    jne 1f
    cmp $0x66771122,%r15
    jne 1f
    xor %eax,%eax
    jmp 2f
1:  mov $1,%eax
2:  add $40,%rsp
    pop %r15
    pop %r14
    pop %r13
    pop %r12
    pop %rbp
    pop %rbx
    ret
.size observe,.-observe
.section .note.GNU-stack,"",@progbits
"""
GOOD_STUB = r"""
    mov %rsp,%rax
    and $15,%eax
    cmp $8,%eax
    jne 1f
    cmpq $2,8(%rdi)
    jne 1f
    cmpq $3,24(%rdi)
    jne 1f
    cmpq $5,40(%rdi)
    jne 1f
    mov 0(%rdi),%r8
    mov 16(%rdi),%r9
    mov 32(%rdi),%r10
    cmpb $11,(%r8)
    jne 1f
    cmpb $13,(%r9)
    jne 1f
    cmpb $17,(%r10)
    jne 1f
    movq $174,(%rsi)
    movb $174,(%r9)
    movb $87,(%r10)
    xor %eax,%eax
    ret
1:  mov $1,%eax
    ret
"""
STUBS = {
    'correct_slots_and_sysv': GOOD_STUB,
    'c_status_low_nonzero': 'mov $1,%eax\nret\n',
    'c_status_high32_nonzero': 'movabs $0x100000000,%rax\nret\n',
    'partial_low32_result': 'movl $174,(%rsi)\nxor %eax,%eax\nret\n',
    'full_result_high32_nonzero': 'movabs $0x1000000ae,%rax\nmov %rax,(%rsi)\nxor %eax,%eax\nret\n',
}


def digest(raw):
    return sha256(raw).hexdigest()


def write_json(path, value):
    with path.open('xb') as stream:
        stream.write(policy.canonical(value))


def completed(owner, code):
    return (type(owner.get('returncode')) is int and owner['returncode'] == code
            and owner['timed_out'] is False and owner['exit_observed_before_deadline'] is True
            and owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True
            and owner['cleanup']['leader_reaped'] is True and owner['cleanup']['errors'] == []
            and owner['cleanup']['remaining_direct_children'] == [])


def packer_child(manifest, pin, output):
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError('isolated child required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    selected = policy.ModuleV9CapacityV97Selection(manifest, pin)
    _, _, OwnedCompiler, NativeImage = dependencies(output)
    code = (manifest.parent / 'bridge-packer.image.bin').read_bytes()
    image = (manifest.parent / 'compiled.linked').read_bytes()[:-256]
    packer = OwnedCompiler(output, NativeImage(code, digest(code)), code)
    rows = []
    cases = [
        ('short_output_before_write', struct.pack('<4Q', MAGIC, len(image), policy.ENTRY_OFFSET, 0) + image,
         len(template()[0]) + len(image) - 1, 0xfffffffe),
        ('invalid_entry_before_write', struct.pack('<4Q', MAGIC, len(image), 16, 0) + image,
         policy.LIMIT, 0xffffffff),
    ]
    for name, frame, capacity, expected in cases:
        (output / (name + '.frame')).write_bytes(frame)
        row, out, work = packer.invoke(name, frame, b'\xa5' * capacity, bytes(policy.LIMIT))
        if row['core_u32'] != expected or out != b'\xa5' * capacity or work != bytes(policy.LIMIT):
            raise AssertionError(name)
        rows.append(row)
    selected.check()
    write_json(output / 'packer-observations.json', {
        'status': 'HIA_PACKER_REJECTIONS_PRESERVE_COMPLETE_PREIMAGES',
        'observations': rows, 'native_hia_packer_calls': len(rows), 'manifest_sha256': pin})
    print('two HIA packer rejection controls passed', flush=True)


def qualify(manifest, pin, output):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    selected = policy.ModuleV9CapacityV97Selection(manifest, pin)
    report = {'schema': 'hepta.audit.current-v9-capacity-v97-module-classic-bridge-controls.v1', 'status': 'PENDING',
        'manifest_sha256': pin, 'source_sha256': digest(Path(__file__).read_bytes()),
        'machine_stubs_are_observer_fixtures': True, 'all_input_refinement_proved': False,
        'native_hia_packer_calls': 0, 'native_stub_calls': 0, 'cases': {}, 'compiler_commands': []}
    try:
        cc, objcopy = shutil.which('cc'), shutil.which('objcopy')
        if not cc or not objcopy:
            raise RuntimeError('independent ABI observer toolchain unavailable')
        def compile_step(command):
            result = subprocess.run(command, capture_output=True, timeout=20)
            row = {'argv': command, 'returncode': result.returncode,
                   'stdout_hex': result.stdout.hex(), 'stderr_hex': result.stderr.hex()}
            report['compiler_commands'].append(row)
            if result.returncode:
                raise RuntimeError('observer assembly failed')
        (output / 'observer.c').write_text(OBSERVER)
        (output / 'observer.S').write_text(OBSERVER_ASM)
        executable = output / 'observer'
        compile_step([cc, '-std=c11', '-Wall', '-Wextra', '-Werror', '-O0',
            str(output / 'observer.c'), str(output / 'observer.S'),
            '-Wl,-z,noexecstack', '-o', str(executable)])
        prefix, holes = template()
        actual = (manifest.parent / 'adapted-compiler.image.bin').read_bytes()[:len(prefix)]
        patched = bytearray(actual)
        struct.pack_into('<i', patched, holes['call_displacement'],
                         len(prefix) - holes['call_displacement'] - 4)
        host_template = bytearray(prefix)
        struct.pack_into('<i', host_template, holes['call_displacement'],
                         len(prefix) - holes['call_displacement'] - 4)
        if bytes(patched) != bytes(host_template):
            raise AssertionError('actual HIA-packed bridge differs beyond the relocated test call')
        report['original_packed_prefix_sha256'] = digest(actual)
        report['relocated_observer_prefix_sha256'] = digest(patched)
        for name, assembly in STUBS.items():
            source, obj, binary = (output / (name + suffix) for suffix in ('.S', '.o', '.stub'))
            source.write_text('.text\n.globl fixture\nfixture:\n' + assembly + '\n.section .note.GNU-stack,"",@progbits\n')
            compile_step([cc, '-c', str(source), '-o', str(obj)])
            compile_step([objcopy, '-O', 'binary', '-j', '.text', str(obj), str(binary)])
            stub = binary.read_bytes()
            if not 0 < len(stub) < 256:
                raise AssertionError('fixture stub bounds')
            image = output / (name + '.image')
            image.write_bytes(bytes(patched) + stub)
            owner = run_owned([str(executable), str(image)], cwd=output, env={'PATH': os.defpath},
                stdout_path=output / (name + '.stdout'), stderr_path=output / (name + '.stderr'),
                receipt_path=output / (name + '.owner.json'), qualification_seconds=3)
            expected = 0 if name == 'correct_slots_and_sysv' else -4
            report['native_stub_calls'] += 1
            report['cases'][name] = {'expected_returncode': expected, 'owner': owner,
                'image_sha256': digest(image.read_bytes()), 'stub_sha256': digest(stub)}
            if not completed(owner, expected):
                raise AssertionError(name + ': return or cleanup differed')
            stdout, stderr = (output / (name + '.stdout')).read_bytes(), (output / (name + '.stderr')).read_bytes()
            if stderr or (expected != 0 and stdout):
                raise AssertionError(name + ': unexpected output')
            if expected == 0 and stdout != b'six arguments, stack alignment, six saved registers, full result and buffers passed\n':
                raise AssertionError('positive complete ABI result absent')
        native = output / 'native-packer'
        native.mkdir(mode=0o700)
        owner = run_owned([sys.executable, '-I', '-B', str(Path(__file__).resolve()),
            '--packer-child', '--manifest', str(manifest), '--manifest-sha256', pin, '--output', str(native)],
            cwd=output, env={'PATH': os.defpath, 'TMPDIR': str(output)},
            stdout_path=native / 'child.stdout', stderr_path=native / 'child.stderr',
            receipt_path=native / 'owner.json', qualification_seconds=20)
        report['packer_owner'] = owner
        if not completed(owner, 0):
            raise AssertionError('HIA packer control child failed')
        observed = json.loads((native / 'packer-observations.json').read_bytes())
        reconcile_owned(native, observed['observations'])
        report['native_hia_packer_calls'] = observed['native_hia_packer_calls']
        report['packer_observations_sha256'] = digest((native / 'packer-observations.json').read_bytes())
        selected.check()
        report['status'] = 'CAPACITY_V97_NATIVE_BRIDGE_AND_HIA_PACKER_CONTROLS_PASS'
    except BaseException as exc:
        report['status'] = 'FAIL'
        report['error'] = {'type': type(exc).__name__, 'message': str(exc)}
        raise
    finally:
        write_json(output / 'bridge-controls.json', report)
        print(json.dumps({'status': report['status'], 'stub_calls': report['native_stub_calls'],
                          'hia_packer_calls': report['native_hia_packer_calls']}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--packer-child', action='store_true')
    args = parser.parse_args()
    (packer_child if args.packer_child else qualify)(args.manifest.resolve(), args.manifest_sha256,
                                                   args.output.resolve())
