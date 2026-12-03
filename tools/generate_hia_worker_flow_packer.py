"""Author the HIA ELF packer for the source-visible Worker syscall adapter."""

from pathlib import Path
import re
from tempfile import TemporaryDirectory

from hepta.hia_agent_assembly import render_assembly
from tools.build_hia_agent_batch_commit import adapter_layout
from tools.generate_hia_artifact_publication import document as author_policy
from tools.generate_hia_native_filter import bind_adapter, document, elf_header, source_program

FLOW = 'tools/hia_worker_flow_syscalls.S'
PORTS = 'tools/hia_worker_descriptor_ports.S'
PEERS = 'tools/hia_worker_peer_ports.S'
PACKER = 'examples/hia_bootstrap/worker_describe_flow_packer.hepta'
POLICY = 'examples/hia_bootstrap/worker_describe_flow.hepta'
READ_PACKER = 'examples/hia_bootstrap/worker_read_flow_packer.hepta'
READ_POLICY = 'examples/hia_bootstrap/worker_read_flow.hepta'
COST_PACKER = 'examples/hia_bootstrap/worker_cost_flow_packer.hepta'
COST_POLICY = 'examples/hia_bootstrap/worker_cost_flow.hepta'
READ_STORE_PACKER = 'examples/hia_bootstrap/worker_read_store_flow_packer.hepta'
READ_STORE_POLICY = 'examples/hia_bootstrap/worker_read_store_flow.hepta'
READ_EXTERNAL_PACKER = 'examples/hia_bootstrap/worker_read_external_flow_packer.hepta'
READ_EXTERNAL_POLICY = 'examples/hia_bootstrap/worker_read_external_flow.hepta'
INPUT_PACKER = 'examples/hia_bootstrap/worker_input_flow_packer.hepta'
INPUT_POLICY = 'examples/hia_bootstrap/worker_input_flow.hepta'
ARTIFACT_PACKER = 'examples/hia_bootstrap/worker_artifact_flow_packer.hepta'
ARTIFACT_POLICY = 'examples/hia_bootstrap/worker_artifact_flow.hepta'
DISCOVERY_PACKER = 'examples/hia_bootstrap/worker_discovery_flow_packer.hepta'
DISCOVERY_POLICY = 'examples/hia_bootstrap/worker_discovery_flow.hepta'
CONTEXT_PACKER = 'examples/hia_bootstrap/worker_context_flow_packer.hepta'
CONTEXT_POLICY = 'examples/hia_bootstrap/worker_context_flow.hepta'
INSPECTION_PACKER = 'examples/hia_bootstrap/worker_inspection_flow_packer.hepta'
INSPECTION_POLICY = 'examples/hia_bootstrap/worker_inspection_flow.hepta'
CANDIDATE_PACKER = 'examples/hia_bootstrap/worker_candidate_flow_packer.hepta'
CANDIDATE_POLICY = 'examples/hia_bootstrap/worker_candidate_flow.hepta'
ROLLBACK_PACKER = 'examples/hia_bootstrap/worker_rollback_flow_packer.hepta'
ROLLBACK_POLICY = 'examples/hia_bootstrap/worker_rollback_flow.hepta'
BOOTSTRAP_PACKER = 'examples/hia_bootstrap/worker_bootstrap_flow_packer.hepta'
BOOTSTRAP_POLICY = 'examples/hia_bootstrap/worker_bootstrap_flow.hepta'
LAUNCHER = 'tools/hia_worker_launcher_ports.S'
LAUNCHER_POLICY = 'examples/hia_bootstrap/worker_launcher_flow.hepta'
LAUNCHER_PACKER = 'examples/hia_bootstrap/worker_launcher_flow_packer.hepta'
LAUNCHER_KIND = 'native-launcher'
RUN_KIND = 'evaluate-run'
RUN_POLICY = 'examples/hia_bootstrap/worker_evaluate_run_flow.hepta'
RUN_PACKER = 'examples/hia_bootstrap/worker_evaluate_run_flow_packer.hepta'
RUN_STREAM = 'tools/hia_worker_evaluate_run_stream.S'
UNKEYED_KIND = 'evaluate-unkeyed'
CLOSEOUT_KIND = 'evaluate-closeout'
DOCUMENT_KIND = 'evaluate-document'
RUN_INPUT_KIND = 'evaluate-run-input'
RUN_INPUT_POLICY = 'examples/hia_bootstrap/worker_evaluate_run_input_flow.hepta'
CLAIM_KIND = 'evaluate-claim'
CLAIM_POLICY = 'examples/hia_bootstrap/worker_evaluate_claim_flow.hepta'
FULL_KIND = 'evaluate-full'
FULL_LAUNCHER_KIND = 'evaluate-full-launcher'
FULL_LAUNCHER_POLICY = 'examples/hia_bootstrap/worker_evaluate_full_launcher.hepta'
INTAKE_KIND = 'evaluate-intake'
INTAKE_LAUNCHER_KIND = 'evaluate-intake-launcher'
INTAKE_LAUNCHER_POLICY = 'examples/hia_bootstrap/worker_evaluate_intake_launcher.hepta'
INTAKE_POLICY = 'examples/hia_bootstrap/worker_evaluate_intake_flow.hepta'
INTAKE_PACKER = 'examples/hia_bootstrap/worker_evaluate_intake_flow_packer.hepta'
REPLAY_KIND = 'evaluate-replay'
REPLAY_LAUNCHER_KIND = 'evaluate-replay-launcher'
REPLAY_LAUNCHER_POLICY = 'examples/hia_bootstrap/worker_evaluate_replay_launcher.hepta'
LAUNCHER_KINDS = (LAUNCHER_KIND, REPLAY_LAUNCHER_KIND, INTAKE_LAUNCHER_KIND, FULL_LAUNCHER_KIND)
REPLAY_POLICY = 'examples/hia_bootstrap/worker_evaluate_replay_flow.hepta'
REPLAY_PACKER = 'examples/hia_bootstrap/worker_evaluate_replay_flow_packer.hepta'
EMIT_KIND = 'emit'
EMIT_PACK_LIMIT = 2 << 20
EMIT_POLICY = 'examples/hia_bootstrap/worker_emit_flow.hepta'
EMIT_PRODUCT = 'examples/hia_bootstrap/worker_emit_product_flow.hepta'
EMIT_PROOF = 'examples/hia_bootstrap/worker_emit_proof_flow.hepta'
EMIT_PACKER = 'examples/hia_bootstrap/worker_emit_flow_packer.hepta'
ADOPT_KIND = 'adopt'
ADOPT_POLICY = 'examples/hia_bootstrap/worker_adopt_flow.hepta'
ADOPT_PRODUCT = 'examples/hia_bootstrap/worker_adopt_custody.hepta'
ADOPT_PROOF = 'examples/hia_bootstrap/worker_adopt_proof.hepta'
ADOPT_PACKER = 'examples/hia_bootstrap/worker_adopt_flow_packer.hepta'
PROOF_KIND = 'evaluate-proof'
PROOF_POLICY = 'examples/hia_bootstrap/worker_evaluate_proof_flow.hepta'
PROOF_CUSTODY = 'examples/hia_bootstrap/worker_evaluate_proof_custody.hepta'
PROOF_PACKER = 'examples/hia_bootstrap/worker_evaluate_proof_flow_packer.hepta'
PROOF_REPLAY = 'examples/hia_bootstrap/worker_evaluate_proof_replay.hepta'
VERIFY_KIND = 'verify'
VERIFY_POLICY = 'examples/hia_bootstrap/worker_verify_flow.hepta'
VERIFY_PRODUCT = 'examples/hia_bootstrap/worker_verify_publication_flow.hepta'
VERIFY_PROOF = 'examples/hia_bootstrap/worker_verify_finite_flow.hepta'
VERIFY_PACKER = 'examples/hia_bootstrap/worker_verify_flow_packer.hepta'
SECTIONS = {
    EMIT_KIND: (EMIT_PRODUCT, EMIT_PROOF),
    ADOPT_KIND: (ADOPT_PRODUCT, ADOPT_PROOF),
    PROOF_KIND: (PROOF_CUSTODY, PROOF_REPLAY),
    VERIFY_KIND: (VERIFY_PRODUCT, VERIFY_PROOF),
}
PROGRAMS = {
    'describe': (POLICY, PACKER), 'read': (READ_POLICY, READ_PACKER),
    'cost': (COST_POLICY, COST_PACKER), 'read-store': (READ_STORE_POLICY, READ_STORE_PACKER),
    'read-external': (READ_EXTERNAL_POLICY, READ_EXTERNAL_PACKER),
    'input': (INPUT_POLICY, INPUT_PACKER),
    'artifact': (ARTIFACT_POLICY, ARTIFACT_PACKER),
    REPLAY_KIND: (REPLAY_POLICY, REPLAY_PACKER),
    INTAKE_KIND: (INTAKE_POLICY, INTAKE_PACKER),
    RUN_KIND: (RUN_POLICY, RUN_PACKER),
    UNKEYED_KIND: ('examples/hia_bootstrap/worker_evaluate_unkeyed_flow.hepta',
                   'examples/hia_bootstrap/worker_evaluate_unkeyed_flow_packer.hepta'),
    CLOSEOUT_KIND: ('examples/hia_bootstrap/worker_evaluate_closeout_flow.hepta',
                   'examples/hia_bootstrap/worker_evaluate_closeout_flow_packer.hepta'),
    DOCUMENT_KIND: ('examples/hia_bootstrap/worker_evaluate_document_flow.hepta',
                    'examples/hia_bootstrap/worker_evaluate_document_flow_packer.hepta'),
    CLAIM_KIND: (CLAIM_POLICY, INTAKE_PACKER),
    RUN_INPUT_KIND: (RUN_INPUT_POLICY, INTAKE_PACKER),
    'discovery': (DISCOVERY_POLICY, DISCOVERY_PACKER),
    'context': (CONTEXT_POLICY, CONTEXT_PACKER),
    'inspection': (INSPECTION_POLICY, INSPECTION_PACKER),
    'candidate': (CANDIDATE_POLICY, CANDIDATE_PACKER),
    'rollback': (ROLLBACK_POLICY, ROLLBACK_PACKER),
    EMIT_KIND: (EMIT_POLICY, EMIT_PACKER),
    ADOPT_KIND: (ADOPT_POLICY, ADOPT_PACKER),
    PROOF_KIND: (PROOF_POLICY, PROOF_PACKER),
    VERIFY_KIND: (VERIFY_POLICY, VERIFY_PACKER),
    'discovery-bootstrap': (BOOTSTRAP_POLICY, BOOTSTRAP_PACKER),
    LAUNCHER_KIND: (LAUNCHER_POLICY, LAUNCHER_PACKER),
    REPLAY_LAUNCHER_KIND: (REPLAY_LAUNCHER_POLICY, LAUNCHER_PACKER),
    INTAKE_LAUNCHER_KIND: (INTAKE_LAUNCHER_POLICY, LAUNCHER_PACKER),
    FULL_LAUNCHER_KIND: (FULL_LAUNCHER_POLICY, LAUNCHER_PACKER),
}
PEER_KINDS = ('cost', 'read-store', 'read-external', 'input', 'artifact', 'discovery', 'context',
              'inspection', 'candidate', 'rollback', *SECTIONS, 'discovery-bootstrap', INTAKE_KIND, CLAIM_KIND, RUN_INPUT_KIND, RUN_KIND, DOCUMENT_KIND, CLOSEOUT_KIND, UNKEYED_KIND, REPLAY_KIND, *LAUNCHER_KINDS)
MAGIC = int.from_bytes(b'HIADPK01', 'little')


def bootstrap_root_transport(flow):
    """Add the HIA-selected root-creation port to this one adapter variant."""
    replacements = (
        (b' cmp rax, 17\n je .Lboot_check\n .endif',
         b' cmp rax, 17\n je .Lboot_check\n cmp rax, 28\n je .Lboot_create_root\n .endif'),
        (b'.Lboot_open_root:\n mov eax, 257\n syscall\n cmp rax, -4\n je .Lboot_open_root\n cmp rax, 3',
         b'.Lboot_open_root:\n mov eax, 257\n syscall\n cmp rax, -4\n je .Lboot_open_root\n cmp rax, -2\n je .Lboot_root_missing\n cmp rax, 3'),
    )
    for original, replacement in replacements:
        if flow.count(original) != 1:
            raise ValueError('unexpected Discovery root transport layout')
        flow = flow.replace(original, replacement)
    return flow + ROOT_CREATE_TRANSPORT


ROOT_CREATE_TRANSPORT = r'''
.text
/* This action is selected only after the HIA startup policy observes ENOENT.
 * Create one leaf relative to a held parent, sync it and the parent, and
 * report the actual errno. HIA must then repeat the original root admission. */
.Lboot_root_missing:
 mov QWORD PTR [rbp+OBS+24], 2
 jmp .Lnext

.Lboot_create_root:
 mov rsi, [r15+16]
 lea r12, [rbp+SCRATCH]
 xor ecx, ecx
 xor r13d, r13d
 cmp BYTE PTR [rsi], 47
 jne .Lrefused
.Lboot_create_copy:
 cmp rcx, 4096
 jae .Lrefused
 mov al, [rsi+rcx]
 mov [r12+rcx], al
 test al, al
 jz .Lboot_create_copied
 cmp al, 47
 jne .Lboot_create_next
 test rcx, rcx
 jz .Lboot_create_next
 call .Lboot_create_component
 mov r13, rcx
.Lboot_create_next:
 inc rcx
 jmp .Lboot_create_copy
.Lboot_create_copied:
 call .Lboot_create_component
 mov BYTE PTR [r12+r13], 0
 lea r14, [r12+r13+1]
 mov rsi, r12
 test r13, r13
 jnz .Lboot_create_parent
 lea rsi, [rip+.Lboot_create_slash]
.Lboot_create_parent:
 mov edi, -100
 mov edx, 720896                /* CLOEXEC | NOFOLLOW | DIRECTORY */
 xor r10d, r10d
.Lboot_create_parent_open:
 mov eax, 257
 syscall
 cmp rax, -4
 je .Lboot_create_parent_open
 cmp rax, 3
 jge .Lboot_create_parent_ready
 test rax, rax
 jns .Lrefused
 jmp .Lboot_create_observe
.Lboot_create_parent_ready:
 mov r12, rax
 mov r13, r14
 mov edi, r12d
 mov rsi, r13
 mov edx, 448                   /* 0700; never change an existing inode */
.Lboot_create_mkdir:
 mov eax, 258
 syscall
 cmp rax, -4
 je .Lboot_create_mkdir
 test rax, rax
 jnz .Lboot_create_close_parent
 mov edi, r12d
 mov rsi, r13
 mov edx, 720896
 xor r10d, r10d
.Lboot_create_child_open:
 mov eax, 257
 syscall
 cmp rax, -4
 je .Lboot_create_child_open
 cmp rax, 3
 jge .Lboot_create_child_ready
 test rax, rax
 jns .Lrefused
 jmp .Lboot_create_close_parent
.Lboot_create_child_ready:
 mov r14, rax
 mov edi, r14d
.Lboot_create_sync_child:
 mov eax, 74                    /* fsync the new directory */
 syscall
 cmp rax, -4
 je .Lboot_create_sync_child
 test rax, rax
 jnz .Lboot_create_close_child
 mov edi, r12d
.Lboot_create_sync_parent:
 mov eax, 74                    /* make the new name durable in its parent */
 syscall
 cmp rax, -4
 je .Lboot_create_sync_parent
.Lboot_create_close_child:
 mov rbx, rax
 mov edi, r14d
 mov eax, 3
 syscall
 test rax, rax
 jnz .Lrefused
 mov rax, rbx
.Lboot_create_close_parent:
 mov rbx, rax
 mov edi, r12d
 mov eax, 3
 syscall
 test rax, rax
 jnz .Lrefused
 mov rax, rbx
.Lboot_create_observe:
 test rax, rax
 jg .Lrefused
 neg rax
 mov [rbp+OBS+24], rax
 jmp .Lnext

.Lboot_create_component:
 mov rdx, rcx
 sub rdx, r13
 dec rdx
 jle .Lrefused
 cmp rdx, 1
 jne .Lboot_create_dotdot
 cmp BYTE PTR [r12+r13+1], 46
 je .Lrefused
 ret
.Lboot_create_dotdot:
 cmp rdx, 2
 jne .Lboot_create_component_ready
 cmp WORD PTR [r12+r13+1], 11822  /* '..' */
 je .Lrefused
.Lboot_create_component_ready:
 ret

.Lboot_create_slash: .asciz "/"
'''.encode('ascii')


def adapter_source(flow, ports, *, kind='describe', peers=b'', launcher=b''):
    if kind == 'discovery-bootstrap':
        flow = bootstrap_root_transport(flow)
    # Local references let the existing flat-template builder prove that
    # every syscall adapter relocation is already resolved. The sole HIA
    # application call deliberately remains a zero rel32 hole.
    if kind == RUN_KIND:
        from tools.generate_hia_worker_evaluate_run_flow import ROLES
        replacements = (
            (b'.equ ROLE_COUNT, 31', f'.equ ROLE_COUNT, {len(ROLES)}'.encode()),
            (b'.equ WORK_BYTES, 4096', b'.equ WORK_BYTES, 12288'),
            (b'.equ PEER_COUNT, 2', b'.equ PEER_COUNT, 3'),
            (b'--worker-context', b'--worker-evaluate-run'),
            (b'native HIA Context Worker transport', b'native HIA Evaluate run Worker transport'),
            (b'.Lreceive_peer:', b'.Lreceive_peer:\n cmp QWORD PTR [rbp+COMMAND+184],2\n je .Lrun_receive_sealed'),
            (b' cmp QWORD PTR [rbp+PEER+32], 0', b' cmp QWORD PTR [rbp+PEER+64],0\n jne .Lrefused\n cmp QWORD PTR [rbp+PEER+32], 0'),
        )
        for original, selected in replacements:
            if flow.count(original) != 1:
                raise ValueError('unexpected Evaluate three-peer transport layout')
            flow = flow.replace(original, selected)
        flow += b'\n' + Path(RUN_STREAM).read_bytes()
        kind = 'context'
    if kind in (DOCUMENT_KIND, CLOSEOUT_KIND, UNKEYED_KIND):
        if kind == UNKEYED_KIND:
            from tools.generate_hia_worker_evaluate_unkeyed_flow import ROLES
            work, flag, label = 4096, b'--worker-evaluate-unkeyed', b'unkeyed'
        elif kind == CLOSEOUT_KIND:
            from tools.generate_hia_worker_evaluate_closeout_flow import ROLES
            work, flag, label = 16384, b'--worker-evaluate-closeout', b'closeout'
        else:
            from tools.generate_hia_worker_evaluate_document_flow import ROLES
            work, flag, label = 12288, b'--worker-evaluate-document', b'document'
        for original, replacement in (
            (b'.equ ROLE_COUNT, 31', f'.equ ROLE_COUNT, {len(ROLES)}'.encode()),
            (b'.equ WORK_BYTES, 4096', f'.equ WORK_BYTES, {work}'.encode()),
            (b'--worker-context', flag),
            (b'native HIA Context Worker transport', b'native HIA Evaluate ' + label + b' Worker transport'),
        ):
            if flow.count(original) != 1:
                raise ValueError('unexpected Context descriptor transport layout')
            flow = flow.replace(original, replacement)
        kind = 'context'
    if kind == PROOF_KIND:
        replacements = ((b'.equ ROLE_COUNT, 73', b'.equ ROLE_COUNT, 74'),
                        (b'--worker-adopt', b'--worker-evaluate-proof'),
                        (b'HIA Adopt Worker transport', b'HIA Evaluate proof Worker transport'))
        for previous, new in replacements:
            if flow.count(previous) != 1:
                raise ValueError('unexpected Adopt descriptor transport layout')
            flow = flow.replace(previous, new)
        kind = ADOPT_KIND
    if kind in (CLAIM_KIND, RUN_INPUT_KIND):
        kind = INTAKE_KIND
    if kind in (REPLAY_LAUNCHER_KIND, INTAKE_LAUNCHER_KIND, FULL_LAUNCHER_KIND):
        kind = LAUNCHER_KIND
    if kind in (REPLAY_KIND, INTAKE_KIND):
        if kind == REPLAY_KIND:
            from tools.generate_hia_worker_evaluate_replay_flow import ROLES
            label = b'Evaluate replay'
            previous_name, previous_count = b'Artifact', 23
        else:
            from tools.generate_hia_worker_evaluate_intake_flow import ROLES
            label = b'Evaluate intake'
            previous_name, previous_count = b'Context', 31
        for original, selected in (
            (f'.equ ROLE_COUNT, {previous_count}'.encode(), f'.equ ROLE_COUNT, {len(ROLES)}'.encode()),
            (b'--worker-' + previous_name.lower(), ('--worker-' + kind).encode()),
            (b'native HIA ' + previous_name + b' Worker transport', b'native HIA ' + label + b' Worker transport'),
        ):
            if flow.count(original) != 1:
                raise ValueError('unexpected descriptor transport layout')
            flow = flow.replace(original, selected)
    if launcher:
        flow += b'\n' + launcher
    flow = flow.replace(b'call hia_worker_', b'call .Lhia_worker_')
    if peers:
        ports += b'\n.text\n' + peers
    ports = ports.replace(b'call hia_worker_', b'call .Lhia_worker_')
    ports = re.sub(br'(?m)^\.section \.note\.GNU-stack[^\n]*$', b'.text', ports)
    ports = re.sub(br'^(hia_worker_[a-z_]+):$', br'\1:\n.L\1:', ports, flags=re.MULTILINE)
    ports = ports.replace(b'.section .rodata', b'.text')
    variant = {
        'describe': b'', 'read': b'.equ WORKER_READ, 1\n', 'cost': b'.equ WORKER_COST, 1\n',
        'read-store': b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n',
        'read-external': (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n'
                          b'.equ WORKER_EXTERNAL_READ, 1\n'),
        'input': b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n.equ WORKER_INPUT, 1\n',
        INTAKE_KIND: b'.equ WORKER_CONTEXT, 1\n.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n.equ WORKER_ARTIFACT, 1\n',
        REPLAY_KIND: b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n.equ WORKER_ARTIFACT, 1\n',
        'artifact': (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n'
                     b'.equ WORKER_ARTIFACT, 1\n'),
        'discovery': (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n'
                      b'.equ WORKER_INPUT, 1\n.equ WORKER_DISCOVERY, 1\n'),
        'context': (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n'
                    b'.equ WORKER_ARTIFACT, 1\n.equ WORKER_CONTEXT, 1\n'),
        'inspection': (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n'
                       b'.equ WORKER_ARTIFACT, 1\n.equ WORKER_CONTEXT, 1\n.equ WORKER_INSPECTION, 1\n'),
        'candidate': (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n.equ WORKER_ARTIFACT, 1\n'
                      b'.equ WORKER_CONTEXT, 1\n.equ WORKER_INSPECTION, 1\n.equ WORKER_CANDIDATE, 1\n'),
        'rollback': (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n.equ WORKER_ARTIFACT, 1\n'
                     b'.equ WORKER_CONTEXT, 1\n.equ WORKER_INSPECTION, 1\n.equ WORKER_ROLLBACK, 1\n'),
        EMIT_KIND: (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n'
                    b'.equ WORKER_ARTIFACT, 1\n.equ WORKER_CONTEXT, 1\n'
                    b'.equ WORKER_INSPECTION, 1\n.equ WORKER_EMIT, 1\n'),
        ADOPT_KIND: (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n'
                     b'.equ WORKER_ARTIFACT, 1\n.equ WORKER_CONTEXT, 1\n'
                     b'.equ WORKER_INSPECTION, 1\n.equ WORKER_EMIT, 1\n.equ WORKER_ADOPT, 1\n'),
        VERIFY_KIND: (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n'
                      b'.equ WORKER_ARTIFACT, 1\n.equ WORKER_CONTEXT, 1\n'
                      b'.equ WORKER_INSPECTION, 1\n.equ WORKER_EMIT, 1\n.equ WORKER_VERIFY, 1\n'),
        'discovery-bootstrap': (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n'
                                b'.equ WORKER_ARTIFACT, 1\n.equ WORKER_BOOTSTRAP, 1\n'),
        LAUNCHER_KIND: (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n'
                        b'.equ WORKER_ARTIFACT, 1\n.equ WORKER_LAUNCHER, 1\n'),
    }[kind]
    return variant + flow + b'\n' + ports


def partitioned_packer(module, prefix, holes, *, extra_image=False, separate_sections=False):
    # Keep the constant adapter writes within the cold compiler's ordinary
    # block budget. The bytes and relocation are still emitted solely by HIA.
    source = source_program(magic=MAGIC, image_template=(prefix, holes), formatter=extra_image,
                            separate_sections=separate_sections,
                            pack_limit=EMIT_PACK_LIMIT if separate_sections else 1 << 20)
    start = source.index('    write(o, 0,')
    end = source.index('    write(o, 96, size, 8)', start)
    writes = source[start:end].splitlines(keepends=True)
    calls = []
    bodies = []
    for index, first in enumerate(range(0, len(writes), 96)):
        name = f'emit_adapter_{index}'
        calls.append(f'    {name}(o)\n')
        bodies.extend((f'\ndef {name}(o:mutbuf) -> u64:\n',
                       ''.join(writes[first:first + 96]), '    return 0\n'))
    return author_policy(source[:start] + ''.join(calls) + source[end:] + ''.join(bodies), module)


def source_packer(flow, ports, packer_path, *, kind, peers, launcher=b''):
    source = adapter_source(flow, ports, kind=kind, peers=peers, launcher=launcher)
    symbols = {'policy': 'worker_policy_hole'}
    if kind == LAUNCHER_KIND:
        symbols['authority'] = 'worker_authority_hole'
    if kind in SECTIONS:
        symbols.update(product='worker_emit_product_hole', proof='worker_emit_proof_hole')
    with TemporaryDirectory(prefix='hia-worker-flow-adapter-') as temporary:
        stub, locations, _ = adapter_layout(Path(temporary), 'worker_flow.S', source, symbols)
    holes = tuple(locations[name] for name in symbols)
    header = elf_header()
    module = Path(packer_path).stem
    template = header + stub, tuple(len(header) + hole for hole in holes)
    if kind in ('input', 'artifact', 'discovery', 'context', 'inspection', 'candidate', 'rollback', *SECTIONS,
                'discovery-bootstrap', DOCUMENT_KIND, CLOSEOUT_KIND, UNKEYED_KIND, RUN_KIND, INTAKE_KIND, REPLAY_KIND, LAUNCHER_KIND):
        packer = partitioned_packer(module, *template, extra_image=kind == LAUNCHER_KIND,
                                    separate_sections=kind in SECTIONS)
    else:
        packer = document(magic=MAGIC, module=module, image_template=template)
    return bind_adapter(packer, source, stub, holes)


if __name__ == '__main__':
    sources = Path(FLOW).read_bytes(), Path(PORTS).read_bytes()
    for kind, (_, path) in PROGRAMS.items():
        if kind in (CLAIM_KIND, RUN_INPUT_KIND, REPLAY_LAUNCHER_KIND, INTAKE_LAUNCHER_KIND, FULL_LAUNCHER_KIND):
            continue  # Both launchers use the same platform packer.
        peers = Path(PEERS).read_bytes() if kind in PEER_KINDS else b''
        launcher = Path(LAUNCHER).read_bytes() if kind == LAUNCHER_KIND else b''
        packer = source_packer(*sources, path, kind=kind, peers=peers, launcher=launcher)
        Path(path).write_text(render_assembly(packer), encoding='utf-8')
