"""Explicit diagnostic syscall-adapter layer. Original nine HIA images remain opaque."""
import hashlib,json,struct
ORIGINAL=(18406,"ddfd54db9dd14f63447a2c568670b13a49294037903c6253a05a64971a27b25e")
CANDIDATE=(20978,"16ab224da4f1a6cc3e6cb686a2006779408402f9c6c167e06b3fbf61b28393a6")
FRAME_MAGIC=b"HIASTG01"
FRAME_BYTES=832
STAGES=("source_preflight","syntax","core_admission","canonicalization","presentation_and_hashing","diagnostic_formatter")
ORIGINAL_SECTIONS=json.loads(r'''[{"bytes":117264,"sha256":"57309e4de86aed7b3674e44bf86b32d89604a7d49ec5103d6e3d3ca59ba581dd"},{"bytes":285141,"sha256":"4439789672dfb6fb4b8f24ad02fb87094f1591a357b51e02b54d19fe53d72226"},{"bytes":59902,"sha256":"fd58a1f007243405c64eae716098b4fbd17594e51d5e8bca48ebc12c037f0f45"},{"bytes":280946,"sha256":"e954d0cbb5eb9f750a5a352022c416e32a080c8389d7b0208991ee9228550426"},{"bytes":17776,"sha256":"5c859cd8818710caff470d97f3b4f343a2469ea5c837557268b819707100115d"},{"bytes":10696,"sha256":"8092c7f402a25f61cacdd743a6c7e0c895098136d2d32353edb401a8b7a82f82"},{"bytes":155749,"sha256":"9a1d88e4003ae004855bc6e3de1ab884e028282cfd1aa79cb424df20e9cb8735"},{"bytes":177947,"sha256":"e04cd428153415f9e1761ff9c595a9ba302c891ee78883c935f426db4fa12fe6"},{"bytes":62579,"sha256":"cf3afb9c699bc59d43ad94977dc9b7154d4972f79e477fcc69b3a699ef5fa94d"}]''')
EDITS=json.loads(r'''[{"label":"separate_private_page","before":".equ TOTAL_N,135286784\n","after":".equ PROFILE_AT,135286784\n.equ PROFILE_N,4096\n.equ TOTAL_N,135290880\n"},{"label":"preserve_initial_argv_and_stack_alignment","before":"_start:\n mov r15,rsp\n","after":"_start:\n mov r15,rsp\n lea rsp,[rsp-16]\n mov QWORD PTR [rsp],0\n"},{"label":"initialize_private_page","before":" mov r12,rax\n lea rbp,[r12+SCRATCH_AT]\n","after":" mov r12,rax\n lea rbp,[r12+SCRATCH_AT]\n pushfq\n push rax\n push rdx\n lea rax,[r12+PROFILE_AT]\n mov [rsp+24],rax\n movabs rdx,0x3130475453414948\n mov [rax],rdx\n mov QWORD PTR [rax+8],1\n mov QWORD PTR [rax+16],832\n mov QWORD PTR [rax+48],12\n pop rdx\n pop rax\n popfq\n"},{"label":"source_preflight","before":" mov rax,[r15]\n add rax,r15\n call rax\n test rax,rax\n jz source_preflight_passed\n","after":" mov rax,[r15]\n add rax,r15\n push 0\n call diag_profile_snapshot\n lea rsp,[rsp+8]\n call rax\n push 1\n call diag_profile_snapshot\n lea rsp,[rsp+8]\n test rax,rax\n jz source_preflight_passed\n"},{"label":"syntax","before":" .byte 0xe8\nsyntax_call_hole: .long 0\n","after":" push 2\n call diag_profile_snapshot\n lea rsp,[rsp+8]\n .byte 0xe8\nsyntax_call_hole: .long 0\n push 3\n call diag_profile_snapshot\n lea rsp,[rsp+8]\n"},{"label":"core_admission","before":" .byte 0xe8\ncore_call_hole: .long 0\n","after":" push 4\n call diag_profile_snapshot\n lea rsp,[rsp+8]\n .byte 0xe8\ncore_call_hole: .long 0\n push 5\n call diag_profile_snapshot\n lea rsp,[rsp+8]\n"},{"label":"canonicalization","before":" .byte 0xe8\ncanonical_call_hole: .long 0\n","after":" push 6\n call diag_profile_snapshot\n lea rsp,[rsp+8]\n .byte 0xe8\ncanonical_call_hole: .long 0\n push 7\n call diag_profile_snapshot\n lea rsp,[rsp+8]\n"},{"label":"presentation_and_hashing","before":" mov rax,[r15]\n add rax,r15\n call rax\n mov r13,rax\n","after":" mov rax,[r15]\n add rax,r15\n push 8\n call diag_profile_snapshot\n lea rsp,[rsp+8]\n call rax\n push 9\n call diag_profile_snapshot\n lea rsp,[rsp+8]\n mov r13,rax\n"},{"label":"diagnostic_formatter","before":" mov rax,[r15+16]\n add rax,r15\n call rax\n test rax,rax\n","after":" mov rax,[r15+16]\n add rax,r15\n push 10\n call diag_profile_snapshot\n lea rsp,[rsp+8]\n call rax\n push 11\n call diag_profile_snapshot\n lea rsp,[rsp+8]\n test rax,rax\n"},{"label":"original_exit_with_separate_fixed_stderr_frame","before":"exit_process:\n mov eax,60\n syscall\n ud2\n","after":"exit_process:\n push rdi\n mov rsi,[rsp+8]\n test rsi,rsi\n jz diag_exit_original\n mov [rsi+32],rdi\n mov edx,832\ndiag_write_frame:\n mov eax,1\n mov edi,2\n syscall\n cmp rax,-4\n je diag_write_frame\n test rax,rax\n jle diag_exit_original\n cmp rax,rdx\n ja diag_exit_original\n add rsi,rax\n sub rdx,rax\n jnz diag_write_frame\ndiag_exit_original:\n pop rdi\n mov eax,60\n syscall\n ud2\n"},{"label":"register_and_flags_preserving_probe","before":".section .note.GNU-stack,\"\",@progbits\n","after":"# Private diagnostic probes only. No original HIA section is changed.\n# Caller reserves 16 bytes once; its first qword is this private page pointer.\n# At this entry: [rsp]=return, [rsp+8]=snapshot ordinal, [rsp+16]=page.\ndiag_profile_snapshot:\n pushfq\n push rax\n push rcx\n push rdx\n push rbx\n push rbp\n push rsi\n push rdi\n push r8\n push r9\n push r10\n push r11\n push r12\n push r13\n push r14\n push r15\n mov r15,[rsp+144]\n mov rbx,[rsp+136]\n cmp rbx,12\n jae diag_probe_failure\n bt QWORD PTR [r15+24],rbx\n jc diag_probe_failure\n mov r14,rbx\n shl r14,6\n lea r14,[r15+r14+64]\n xor edi,edi\n lea rsi,[r15+2048]\n mov eax,98\n syscall\n test rax,rax\n jnz diag_probe_failure\n mov edi,1\n lea rsi,[r15+2192]\n mov eax,228\n syscall\n test rax,rax\n jnz diag_probe_failure\n mov rax,[r15+2192]\n mov [r14],rax\n mov rax,[r15+2200]\n mov [r14+8],rax\n mov rax,[r15+2048]\n mov [r14+16],rax\n mov rax,[r15+2056]\n mov [r14+24],rax\n mov rax,[r15+2064]\n mov [r14+32],rax\n mov rax,[r15+2072]\n mov [r14+40],rax\n mov rax,[rsp+112]\n mov [r14+48],rax\n mov [r14+56],rbx\n bts QWORD PTR [r15+24],rbx\n jmp diag_probe_restore\ndiag_probe_failure:\n mov QWORD PTR [r15+40],1\ndiag_probe_restore:\n pop r15\n pop r14\n pop r13\n pop r12\n pop r11\n pop r10\n pop r9\n pop r8\n pop rdi\n pop rsi\n pop rbp\n pop rbx\n pop rdx\n pop rcx\n pop rax\n popfq\n ret\n\n.section .note.GNU-stack,\"\",@progbits\n"}]''')
def need(value,message):
    if not value:raise ValueError(message)
def pin(raw):return len(raw),hashlib.sha256(raw).hexdigest()
def source(original):
    need(type(original) is bytes and pin(original)==ORIGINAL,"exact original D93 wrapper source required")
    text=original.decode("ascii")
    for row in EDITS:
        need(text.count(row["before"])==1,"one original source anchor: "+row["label"])
        text=text.replace(row["before"],row["after"])
    result=text.encode("ascii")
    need(pin(result)==CANDIDATE,"entire explicit diagnostic source identity")
    inverse=text
    for row in reversed(EDITS):
        need(inverse.count(row["after"])==1,"one diagnostic inverse anchor: "+row["label"])
        inverse=inverse.replace(row["after"],row["before"])
    need(inverse.encode("ascii")==original,"all original wrapper bytes retained by exact inverse")
    return result
def decode_frame(stderr,original_stderr,exit_code,argv):
    """Read a separate fixed diagnostic frame, never grant original native qualification."""
    need(type(stderr) is bytes and type(original_stderr) is bytes,"complete raw stderr required")
    need(len(stderr)==len(original_stderr)+FRAME_BYTES and stderr[:len(original_stderr)]==original_stderr,
         "complete original stderr prefix plus exactly one private diagnostic frame")
    raw=stderr[len(original_stderr):]
    need(raw[:8]==FRAME_MAGIC,"explicit diagnostic frame magic")
    h=struct.unpack_from("<8Q",raw)
    need(h[1:3]==(1,FRAME_BYTES) and h[4]==exit_code and h[5]==0 and h[6:]==(12,0)
         and 0<h[3]<1<<12,"complete diagnostic header and original exit status")
    need(argv in ((b"child",),(b"child",b"--agent-compact")),"only original selected argv domain")
    mask=h[3];records=[];samples={}
    for i in range(12):
        row=struct.unpack_from("<8Q",raw,64+i*64)
        if not mask&(1<<i):
            need(row==(0,)*8,"unvisited diagnostic record must retain zero private bytes")
            continue
        need(row[7]==i and row[1]<1_000_000_000 and row[3]<1_000_000 and row[5]<1_000_000,
             "raw Linux clock/rusage field bounds and original record ordinal")
        samples[i]=row
        records.append({"ordinal":i,"clock_seconds":str(row[0]),"clock_nanoseconds":str(row[1]),
                        "user_seconds":str(row[2]),"user_microseconds":str(row[3]),
                        "system_seconds":str(row[4]),"system_microseconds":str(row[5]),
                        "original_rax":str(row[6])})
    need(0 in samples and 1 in samples,"source preflight complete pair")
    expected={0,1}
    preflight=samples[1][6]
    if preflight==0:
        expected.update((2,3));need(3 in samples,"actual syntax pair")
        syntax=samples[3][6]
        if 0<syntax<=16_777_216:
            expected.update((4,5));need(5 in samples,"actual Core pair")
            if samples[5][6]==0:expected.update((6,7))
        expected.update((8,9));need(9 in samples,"actual presentation pair")
        status=samples[9][6]
    else:
        need(preflight==1,"selected original preflight result")
        status=1
    if status==1 and argv==(b"child",):expected.update((10,11))
    need(set(samples)==expected,"exact original wrapper branch path and visited timing pairs")
    stages=[];last=None
    for i,name in enumerate(STAGES):
        if 2*i not in samples:continue
        a,b=samples[2*i],samples[2*i+1]
        clock=lambda r:r[0]*1_000_000_000+r[1]
        user=lambda r:r[2]*1_000_000+r[3]
        system=lambda r:r[4]*1_000_000+r[5]
        need(clock(b)>=clock(a) and user(b)>=user(a) and system(b)>=system(a)
             and (last is None or clock(a)>=last),"monotonic actual ordered phase intervals")
        last=clock(b)
        stages.append({"name":name,"wall_nanoseconds":str(clock(b)-clock(a)),
                       "user_nanoseconds":str((user(b)-user(a))*1000),
                       "system_nanoseconds":str((system(b)-system(a))*1000),
                       "cpu_nanoseconds":str((user(b)+system(b)-user(a)-system(a))*1000),
                       "actual_return_u64":str(b[6])})
    return {"schema":"hepta.qualification-assembly-diagnostic-frame.v1",
       "native_qualification":False,"original_stderr_prefix_equal":True,"original_exit_equal":True,
       "diagnostic_frame":{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()},
       "raw_records":records,"stages":stages,
       "cpu_scope":"RUSAGE_SELF syscall snapshots around each original native call; includes diagnostic boundary overhead",
       "wall_scope":"CLOCK_MONOTONIC syscall snapshots around each original native call; not exclusive callee wall time",
       "no_original_gate_or_performance_adoption_claim":True}
