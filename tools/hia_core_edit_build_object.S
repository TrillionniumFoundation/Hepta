.intel_syntax noprefix
.text
.global _start
.type _start,@function
.equ CORE_N,67108864
.equ SOURCE_N,41943040
.equ RAW_N,8388608
.equ EVT_N,34880
.equ EVT_MAP,36864
.equ CODE_N,16777280
.equ ART_N,67108864
.equ WRITE_W,33554432
.equ C,67092480
.equ NOMINAL_HASH,1800
.equ NOMINAL_PRESENT,1832
.equ LOWERED_CORE,1840
.equ LOWERED_EXTENT,1848
.equ SHARED_MODE,1856
.equ SHARED_ARTIFACT,1864
.equ SHARED_EXTENT,1872
.equ SHARED_FRAME,1880
.equ SHARED_FRAME_EXTENT,1888
.equ SHARED_EXPORT_WORK,1896
.equ SHARED_SYMBOLS,1904
.equ SHARED_SYMBOL_EXTENT,1912
.equ SHARED_HASH_INPUT,1920
.equ SHARED_HASH_CHUNK,1928
.equ SHARED_DIGEST,1936
.equ REPORT_CAPACITY,1968
.equ SHARED_LINK_WORK_BYTES,1048576
.equ SHARED_FRAME_BYTES,266240
.equ SHARED_EXPORT_WORK_BYTES,1639448
.equ SHARED_SYMBOL_BYTES,1574976
.equ SHARED_SYMBOL_HEAD,2112
.equ SHARED_REPORT_BYTES,1048576
.equ HASH_CHUNK_BYTES,8388608
.equ HASH_INPUT_BYTES,HASH_CHUNK_BYTES+1
.equ HASH_STATE_BYTES,1184
.equ HASH_STATE,2048
.equ REPORT_SCRATCH,3328
.equ IMAGE_LIMIT,8<<20
.equ PROVER_FD,3440
.equ PROOF_INPUT,3448
.equ PROOF_OUTPUT,3456
.equ PROOF_STATUS,3464
.equ PROOF_PARENT,3472
.equ PROOF_REPORT,3480
.equ PROOF_SIZE,3488
.equ SHARED_LINK_ID,3496
.equ PROOF_LIMIT,2097152
.equ VERIFIED_LINK_LIMIT,90112
.equ VERIFIED_OBJECT_LIMIT,73728
.equ PLAN_FD,3520
.equ SOURCE_EXTENT,3528
.equ PLAN_PREFIX,3536
.equ PLAN_STAT,3680
.equ PLAN_EXTENT,3824
.equ PLAN_REPORT_CAPACITY,3832
.equ LAYOUT_N,8388608
.equ PLAN_BYTES,LAYOUT_N
.equ PLAN_HEADER,80
.equ PLAN_NORMALIZED_HEADER,144
.equ PLAN_PREFIX_BYTES,3840
# A 48-byte proof request must not overwrite the live optional plan state.
.equ PROOF_REQUEST,3856
.equ VERIFIED_TARGET_ISA,3920
.equ SIMD_SUBJECT_PTR,3928
.equ SIMD_SUBJECT_BYTES,3936
.equ SIMD_WORK_PTR,3944
.equ SIMD_REPORT_CONTEXT,3952
.equ SIMD_SHAPE,3960
.equ SIMD_REPORT_BYTES,65536
.equ SIMD_CPU_COUNT,4224
.equ SIMD_ELAPSED_NS,4232
.equ SIMD_SCALAR_REASON,4240
.equ SIMD_PROBE_DIGEST,4248
.equ SIMD_CPU_ROWS,4352
.equ SIMD_AFFINITY_WIDTH,4280
.equ SIMD_AFFINITY_MASK,45568
.equ BUILD_STARTED,4064
.equ CHECKED_SELECTION,3968
.equ CHECKED_SCALAR_REFUSAL,3976
.equ REGISTER_SELECTED,3984
.equ REGISTER_OBJECT_INFO,3992
.equ REGISTER_PROFILE,4000
.equ REGISTER_HOT_BYTES,4008
.equ DRIVER_ERROR_BUF,4016
# These slots are free once the successful build report reaches publication.
.equ PUBLICATION_ENTRY_STATUS,DRIVER_ERROR_BUF
.equ PUBLICATION_LINK_STATUS,REGISTER_OBJECT_INFO
_start:
 # The static linker calls this entry. The adapter itself never returns.
 add rsp,8
 lea r14,[rip+build_backend_start]
 mov esi,4096
 call allocate
 mov rbp,rax
 mov edi,1                         # CLOCK_MONOTONIC
 lea rsi,[rbp+BUILD_STARTED]
 mov eax,228
 syscall
 test eax,eax
 jne io_failure
 mov QWORD PTR [rbp+REPORT_CAPACITY],262144
 cmp QWORD PTR [rsp],1
 je inspect_shared_args
 cmp QWORD PTR [rsp],2
 jb usage
 mov rsi,[rsp+8]
 lea rdi,[rip+verified_build_mode]
 mov ecx,18
 cld
 repe cmpsb
 jne ordinary_build_mode
 # Record the verified target before consuming the attached prover descriptor.
 movzx eax,BYTE PTR [rsi]
 test al,al
 jz verified_target_ready
 sub eax,'1'
 cmp eax,2
 ja usage
 cmp BYTE PTR [rsi+1],0
 jne usage
 inc eax
verified_target_ready:
 mov [rbp+VERIFIED_TARGET_ISA],rax
 mov rax,[rsp]
 sub rax,3
 cmp rax,1
 ja usage
 mov rsi,[rsp+rax*8+24]
 call read_pinned_descriptor
 mov [rbp+PROVER_FD],rax
 dec QWORD PTR [rsp]
 mov QWORD PTR [rbp+SHARED_MODE],2
 jmp build_args
ordinary_build_mode:
 mov rsi,[rsp+8]
 lea rdi,[rip+shared_build_mode]
 mov ecx,17
 cld
 repe cmpsb
 jne build_args
 mov QWORD PTR [rbp+SHARED_MODE],1
build_args:
 cmp QWORD PTR [rsp],4
 jne build_paths
 cmp QWORD PTR [rbp+SHARED_MODE],2
 je usage
 mov rsi,[rsp+16]
 lea rdi,[rip+plan_build_mode]
 mov ecx,17
 cld
 repe cmpsb
 jne usage
 mov rsi,[rsp+24]
 call read_pinned_descriptor
 mov [rbp+PLAN_FD],rax
 mov rax,[rsp+32]
 mov [rsp+16],rax
 mov QWORD PTR [rsp],2
build_paths:
 mov rax,[rsp]
 sub rax,2
 cmp rax,1
 ja usage
 mov r15,[rsp+16]
 test rax,rax
 jz output_arg_ready
 mov r15,[rsp+24]
output_arg_ready:
 cmp QWORD PTR [rsp],3
 jne input_arg_saved
 mov rax,[rsp+16]
 mov [rbp+120],rax
input_arg_saved:
 mov esi,270336
 call allocate
 mov [rbp+360],rax
 mov rdi,r15
 mov ecx,131072
 call c_length
 mov [rbp+376],rax
 mov rbx,[rbp+360]
 mov [rbx+8],rax
 xor eax,eax
 cmp QWORD PTR [rbp+120],0
 je input_length_captured
 mov rdi,[rbp+120]
 call c_length
 inc QWORD PTR [rbx+40]
input_length_captured:
 mov [rbx+16],rax
 movabs rax,3544411325348268360
 mov [rbx],rax
 mov rcx,[rbx+8]
 mov rsi,r15
 lea rdi,[rbx+48]
 cld
 rep movsb
 mov rsi,[rbp+120]
 mov rcx,[rbx+16]
 rep movsb
 mov esi,4096
 push 79
 pop rax
 syscall
 mov [rbx+24],rax
 xor ecx,ecx
 test rax,rax
 js cwd_count_captured
 jz io_failure
 lea rcx,[rax-1]
cwd_count_captured:
 mov [rbx+32],rcx
 add rcx,[rbx+8]
 add rcx,[rbx+16]
 add rcx,48
 mov [rbp+376],rcx
 lea r15,[rbp+256]
 mov rdi,rbx
 mov esi,270336
 call protect_readonly
 mov esi,262144
 call allocate
 mov [r15+40],rax
 mov esi,1048576
 call allocate
 mov [r15+112],rax
 mov rdi,[r15+104]
 mov rsi,[r15+120]
 mov rdx,[r15+40]
 mov ecx,262144
 mov r8,rax
 mov r9d,1048576
 call build_frontend_start
 test rax,rax
 jz io_failure
 cmp rax,4095
 ja native_status
 mov [r15+48],rax
 mov rdi,[r15+40]
 mov esi,262144
 call protect_readonly
 cmp QWORD PTR [rbp+120],0
 je source_admitted
 mov rdi,[r15+104]
 mov esi,270336
 call protect_writable
open_source:
 push -100
 pop rdi
 mov rsi,[r15+40]
 add rsi,4096
 mov edx,657408
 xor r10d,r10d
 mov eax,257
 syscall
 cmp rax,-4
 je open_source
 test rax,rax
 js source_read_failed
 mov [rbp+112],rax
 mov rbx,[r15+104]
 mov [rbx+8],rax
 xor eax,eax
 mov [rbx+24],rax
 movabs rax,3544406927603747144
 mov [rbx],rax
stat_source:
 mov rdi,[rbp+112]
 lea rsi,[rbx+32]
 push 5
 pop rax
 syscall
 cmp rax,-4
 je stat_source
 mov [rbx+16],rax
 mov rdi,rbx
 mov esi,270336
 call protect_readonly
 mov esi,176
 mov rdx,[r15+112]
 push 8
 pop rcx
 lea r8,[rdx+8]
 push 8
 pop r9
 call build_frontend_start
 test rax,rax
 jnz source_stat_refused
source_admitted:
 mov rdi,[r15+104]
 mov esi,270336
 call release
 mov rdi,[r15+112]
 mov esi,1048576
 call release
 lea rdi,[rbp+1360]
 push 63
 pop rax
 syscall
 test rax,rax
 jnz source_read_failed
 lea rdi,[rbp+1360]
 push 65
 pop rcx
 call c_length
 mov [r15+56],rax
 lea rdi,[rbp+1620]
 push 65
 pop rcx
 call c_length
 mov [r15+64],rax
 mov esi,SOURCE_N
 cmp QWORD PTR [rbp+PLAN_FD],0
 je allocate_source
 add esi,PLAN_BYTES
allocate_source:
 mov [rbp+SOURCE_EXTENT],rsi
 call allocate
 mov r12,rax
 mov [rbp],rax
 cmp QWORD PTR [rbp+PLAN_FD],0
 je allocate_core
 call capture_build_plan
allocate_core:
 mov esi,CORE_N
 call allocate
 mov r13,rax
 mov [rbp+8],rax
 mov esi,EVT_MAP
 call allocate
 mov [rbp+16],rax
read_input:
 mov rdi,[rbp+112]
 mov rax,[rbp+88]
 lea rsi,[r12+rax]
 mov edx,RAW_N+1
 sub rdx,rax
 xor eax,eax
 syscall
 cmp rax,-4
 je read_input
 test rax,rax
 js source_read_failed
 jz input_complete
 add [rbp+88],rax
 cmp QWORD PTR [rbp+88],RAW_N
 ja source_size_changed
 jmp read_input
input_complete:
 cmp QWORD PTR [rbp+120],0
 je source_closed
 mov rdi,[rbp+112]
 push 3
 pop rax
 syscall
 test rax,rax
 jnz source_read_failed
source_closed:
 mov rdi,r12
 mov rsi,[rbp+88]
 call explicit_source_for_core
 mov [rbp+88],rax
 mov rdi,r12
 mov esi,RAW_N
 call protect_readonly
check_core:
 mov rdi,r12
 mov rsi,[rbp+88]
 mov rdx,r13
 mov ecx,CORE_N
 lea r8,[r12+RAW_N]
 mov r9d,33554432
 call build_core_start
 mov [rbp+1112],rax
 cmp eax,0xfffffffb
 jne core_verified
 cmp QWORD PTR [rbp+NOMINAL_PRESENT],0
 je lower_nominal
core_verified:
 test rax,rax
 jz core_acceptance_ready
 cmp QWORD PTR [rbp+SHARED_MODE],2
 jne core_acceptance_ready
 call try_core_driver_error
core_acceptance_ready:
 call require_native_zero
 cmp QWORD PTR [rbp+SHARED_MODE],2
 jne scalar_build_plan
 call try_verified_register
 test rax,rax
 jnz publish_artifact
 call try_verified_simd
 test rax,rax
 jnz publish_artifact
 call try_checked_driver_error
scalar_build_plan:
 movabs rax,0x3330515645414948    # HIAEVQ03
 cmp [rbp+PLAN_PREFIX],rax
 jne protect_core_arena
 lea rdx,[rbp+PLAN_PREFIX+80]
 mov rsi,[rbp+PLAN_EXTENT]
 call realize_register_plan
 lea rdi,[r12+SOURCE_N]
 mov esi,PLAN_BYTES
 call protect_readonly
protect_core_arena:
 mov rdi,r12
 mov esi,SOURCE_N
 call protect_readonly
 call frontend_arguments
 call build_frontend_start
 mov [rbp+1120],rax
 call require_native_zero
 call frontend_arguments
 call build_frontend_start
 mov [rbp+1128],rax
 call require_native_zero
 movabs rax,3616483217365879112
 mov [rbp+768],rax
 mov QWORD PTR [rbp+776],1
codegen_loop:
 call frontend_arguments
 mov rsi,[rbp+SOURCE_EXTENT]
 call build_codegen_start
 mov [rbp+1136],rax
 call require_native_zero
 mov rdi,[rbp+16]
 mov esi,EVT_MAP
 call protect_readonly
 mov rbx,[rbp+16]
 movabs rax,3544425636246407496
 cmp [rbx],rax
 jne io_failure
 mov rax,[rbx+8]
 cmp rax,128
 ja io_failure
 mov [rbp+112],rax
 mov [rbp+104],rax
 imul rax,272
 add rax,64
 cmp [rbx+16],rax
 jne io_failure
 mov rax,[rbx+40]
 mov [rbp+120],rax
 cmp QWORD PTR [rbx+48],1
 je codegen_complete
 cmp QWORD PTR [rbx+48],0
 jne io_failure
 lea rax,[rbx+64]
 mov [rbp+96],rax
next_event:
 cmp QWORD PTR [rbp+104],0
 je capture_batch
 mov rbx,[rbp+96]
 cmp QWORD PTR [rbx],1
 je numeric_event
 cmp QWORD PTR [rbx],2
 jne event_io_failure
 lea rdi,[rbx+8]
 push 64
 pop rsi
 mov rax,[rbx+16]
 test rax,rax
 jz initialize_code
 cmp QWORD PTR [rbp+24],0
 je event_io_failure
 cmp rax,4
 je named_event
 cmp rax,5
 je named_event
 jmp invoke_state
named_event:
 mov rax,[rbx+24]
 test rax,rax
 jz event_io_failure
 cmp rax,192
 ja event_io_failure
 add rsi,rax
 jmp invoke_state
event_io_failure:
 jmp io_failure
initialize_code:
 cmp QWORD PTR [rbp+24],0
 jne io_failure
 lea rdi,[rbx+8]
 push 64
 pop rsi
 lea rdx,[rbp+512]
 push 8
 pop rcx
 lea r8,[rbp+600]
 push 8
 pop r9
 call r14
 mov edx,0xffffff00
 cmp rax,rdx
 jae native_status
 test rax,rax
 jz io_failure
 mov [rbp+32],rax
 mov rsi,rax
 call allocate
 mov [rbp+40],rax
 mov esi,CODE_N
 call allocate
 mov [rbp+24],rax
 lea rdi,[rbx+8]
 push 64
 pop rsi
invoke_state:
 call byte_state
 jmp event_complete
numeric_event:
 cmp QWORD PTR [rbp+24],0
 je io_failure
 lea rdi,[rbx+8]
 # Forward the complete HIAX6403 packet, including HIA's encoding policy.
 push 72
 pop rsi
 lea rdx,[rbp+512]
 push 80
 pop rcx
 lea r8,[rbp+600]
 push 8
 pop r9
 call r14
 call require_native_zero
 mov rcx,[rbp+512]
 cmp rcx,63
 ja io_failure
 lea rax,[rcx+8]
 cmp [rbp+600],rax
 jne io_failure
 mov [rbp+784],rcx
 lea rsi,[rbp+520]
 lea rdi,[rbp+832]
 rep movsb
 lea rdi,[rbp+768]
 mov rsi,[rbp+784]
 add rsi,64
 call byte_state
 event_complete:
 add QWORD PTR [rbp+96],272
 dec QWORD PTR [rbp+104]
 jmp next_event
capture_batch:
 mov rbx,[rbp+24]
 test rbx,rbx
 jz io_failure
 movabs rax,3616465607999965512
 cmp [rbx],rax
 jne io_failure
 mov rax,[rbx+8]
 cmp rax,16777216
 ja io_failure
 mov [r13+C+48],rax
 mov rax,[rbp+120]
 mov [r13+C+184],rax
 mov rax,[rbp+112]
 mov [r13+C+200],rax
 mov QWORD PTR [r13+C+208],0
 mov rax,[rbx+40]
 mov [r13+C+216],rax
 mov rdi,[rbp+16]
 mov esi,EVT_MAP
 call protect_writable
 jmp codegen_loop
codegen_complete:
 cmp QWORD PTR [rbp+112],0
 jne io_failure
 mov rbx,[rbp+24]
 test rbx,rbx
 jz io_failure
 cmp QWORD PTR [rbx+40],1
 jne io_failure
 mov rdi,rbx
 mov esi,CODE_N
 call protect_readonly
 mov rdi,[rbp+40]
 mov rsi,[rbp+32]
 call protect_readonly
 mov rdi,r13
 mov esi,CORE_N
 call protect_readonly
 mov esi,20480
 call allocate
 mov [r15-120],rax
 mov rdi,r12
 mov esi,SOURCE_N
 mov rdx,rax
 mov ecx,20480
 mov r8,r13
 mov r9d,CORE_N
 call build_frontend_start
 test rax,rax
 jz io_failure
 cmp rax,18496
 ja native_status
 cmp rax,64
 jb io_failure
 mov [r15-112],rax
 mov rdi,[r15-120]
 cmp [rdi+24],rax
 jne io_failure
 cmp QWORD PTR [rdi+32],0
 jne io_failure
 mov esi,20480
 call protect_readonly
 mov rbx,[rbp+24]
 mov rax,[rbx+8]
 mov [r15+72],rax
 mov rax,[rbx+40]
 mov [r15+88],rax
 mov esi,262144
 call allocate
 mov [r15-72],rax
 mov rdi,r12
 mov esi,SOURCE_N
 mov rdx,rax
 mov ecx,262144
 mov r8,r13
 mov r9d,CORE_N
 call build_frontend_start
 test rax,rax
 jz io_failure
 cmp rax,200703
 ja native_status
 mov [r15-64],rax
 mov rdi,[r15-72]
 mov esi,262144
 call protect_readonly
 mov esi,8388608
 call allocate
 mov [r15-56],rax
 mov esi,33554432
 call allocate
 mov [r15-40],rax
 mov QWORD PTR [rax+48],262144
 mov QWORD PTR [rax+56],64
 mov rdi,r12
 mov rsi,[rbp+88]
 mov rdx,[r15-56]
 mov ecx,8388608
 mov r8,rax
 mov r9d,33554432
 call build_frontend_start
 test rax,rax
 jz io_failure
 cmp rax,8388608
 ja native_status
 mov [r15-48],rax
 mov rdi,[r15-56]
 mov esi,8388608
 call protect_readonly
 mov rdi,[r15-40]
 mov esi,33554432
 call release
 cmp QWORD PTR [rbp+SHARED_MODE],2
 je release_core_work
 mov rdi,r12
 mov rsi,[rbp+SOURCE_EXTENT]
 call release
release_core_work:
 mov rdi,r13
 mov esi,CORE_N
 call release
 mov rdi,[rbp+16]
 mov esi,EVT_MAP
 call release
 mov esi,ART_N
 call allocate
 mov [rbp+64],rax
 mov rdi,[rbp+24]
 mov esi,CODE_N
 mov rdx,rax
 mov ecx,ART_N
 mov r8,[rbp+40]
 mov r9,[rbp+32]
 call r14
 test rax,rax
 jz io_failure
 cmp rax,ART_N
 ja native_status
 mov [rbp+72],rax
 mov rdi,[rbp+64]
 mov esi,ART_N
 call protect_readonly
 mov rdi,[rbp+40]
 mov rsi,[rbp+32]
 call release
 mov esi,ART_N
 call allocate
 mov [rbp+48],rax
 mov esi,WRITE_W
 call allocate
 mov [rbp+80],rax
 mov rdi,[rbp+64]
 mov rsi,[rbp+72]
 mov rdx,[rbp+48]
 mov ecx,ART_N
 mov r8,rax
 mov r9d,WRITE_W
 call r14
 test rax,rax
 jz io_failure
 cmp rax,ART_N
 ja native_status
 mov [rbp+56],rax
 mov rdi,[rbp+48]
 movabs rax,282584257676671
 cmp [rdi],rax
 jne io_failure
 mov esi,ART_N
 call protect_readonly
 mov rdi,[rbp+64]
 mov esi,ART_N
 call release
 mov rdi,[rbp+80]
 mov esi,WRITE_W
 call release
 mov rax,[r15-112]
 add rax,[rbp+56]
 jc io_failure
 cmp rax,67127360
 ja io_failure
 mov [r15-96],rax
 mov esi,67129344
 call allocate
 mov [r15-104],rax
 mov rdi,rax
 mov rsi,[r15-120]
 mov rcx,[r15-112]
 cld
 rep movsb
 mov rax,[rbp+56]
 mov rbx,[r15-104]
 mov [rbx+32],rax
 mov rsi,[rbp+48]
 mov rcx,rax
 rep movsb
 mov rdi,[r15-104]
 mov esi,67129344
 call protect_readonly
 mov esi,32768
 call allocate
 mov [r15-88],rax
 mov esi,4096
 call allocate
 mov [r15-80],rax
 mov rdi,[r15-104]
 mov rsi,[r15-96]
 mov rdx,[r15-88]
 mov ecx,32768
 mov r8,rax
 mov r9d,4096
 call r14
 test rax,rax
 jz io_failure
 cmp rax,32768
 ja native_status
 mov [rbp+1152],rax
 mov rdi,[r15-88]
 mov esi,32768
 call protect_readonly
 mov rdi,[r15-120]
 mov esi,20480
 call release
 mov rdi,[r15-104]
 mov esi,67129344
 call release
 mov rdi,[r15-88]
 mov esi,32768
 call release
 mov rax,[r15-80]
 mov rax,[rax+8]
 mov [rbp+1104],rax
 mov rdi,[r15-80]
 mov esi,4096
 call release
 # HIA owns the entire four-role hash operation.
 mov esi,4096
 call allocate
 mov [r15-32],rax
 mov esi,4096
 call allocate
 mov [r15-24],rax
 # The linker materializes its writable segment as zero-filled bytes.
 # Use the full ELF file extent without hashing mutated constructor state.
 mov rax,QWORD PTR ds:0x400080
 add rax,QWORD PTR ds:0x400098
 cmp rax,IMAGE_LIMIT
 ja io_failure
 mov [r15+80],rax
 lea r12,[rbp+1152]
 movabs rax,3544416750009403720
 mov [r12-128],rax
 mov QWORD PTR [r12-120],1
 mov rax,[r15-48]
 mov [r12-112],rax
 mov rax,[r15+72]
 mov [r12-104],rax
 mov rax,[rbp+56]
 mov [r12-96],rax
 mov rax,[r15+80]
 mov [r12-88],rax
 mov rax,[r15-64]
 mov [r12-80],rax
 mov [r12+16],rax
 mov rax,[r15+48]
 mov [r12-72],rax
 mov rax,[r15+56]
 mov [r12-64],rax
 mov rax,[r15+64]
 mov [r12-56],rax
 # Actual results already captured in the hash header; no synthetic statuses.
 mov rax,[rbp+56]
 mov [r12-8],rax
 mov rax,[r15+88]
 mov [r12+8],rax
 mov rsi,[r15-48]
 add rsi,[r15+72]
 add rsi,[rbp+56]
 add rsi,[r15+80]
 add rsi,192
 jc io_failure
 cmp rsi,RAW_N+ART_N+(16<<20)+IMAGE_LIMIT+192
 ja io_failure
 mov [r15+112],rsi
 call allocate
 mov [r15+104],rax
 mov rdi,rax
 lea rsi,[r12-128]
 push 24
 pop rcx
 cld
 rep movsq
 mov rsi,[r15-56]
 mov rcx,[r15-48]
 rep movsb
 mov rsi,[rbp+24]
 add rsi,64
 mov rcx,[r15+72]
 rep movsb
 mov rsi,[rbp+48]
 mov rcx,[rbp+56]
 rep movsb
 mov esi,0x400000
 mov rcx,QWORD PTR ds:0x400080
 rep movsb
 xor eax,eax
 mov rcx,QWORD PTR ds:0x400098
 rep stosb
 mov rdi,[r15+104]
 mov rsi,[r15+112]
 call protect_readonly
 mov rdx,[r15-24]
 mov ecx,320
 mov r8,[r15-32]
 mov r9d,1184
 call build_frontend_start
 cmp rax,320
 jne native_status
 cmp QWORD PTR [rbp+NOMINAL_PRESENT],0
 je freeze_hashes
 mov rdi,[r15-24]
 mov QWORD PTR [rdi+152],1
 add rdi,288
 lea rsi,[rbp+NOMINAL_HASH]
 push 4
 pop rcx
 cld
 rep movsq
freeze_hashes:
 mov rdi,[r15-24]
 mov esi,4096
 call protect_readonly
 mov rdi,[r15+104]
 mov rsi,[r15+112]
 call release
hashes_complete:
 mov esi,262144
 call allocate
 mov [r15+8],rax
 mov rdi,rax
 mov rsi,[r15-24]
 push 40
 pop rcx
 cld
 rep movsq
 mov rsi,[r15-72]
 mov rcx,[r15-64]
 rep movsb
 mov rsi,[r15+40]
 mov rcx,[r15+48]
 rep movsb
 lea rsi,[rbp+1360]
 mov rcx,[r15+56]
 rep movsb
 lea rsi,[rbp+1620]
 mov rcx,[r15+64]
 rep movsb
 sub rdi,[r15+8]
 cmp rdi,262144
 ja io_failure
 mov [r15+16],rdi
 mov rdi,[r15+8]
 mov esi,262144
 call protect_readonly
 mov rdi,[r15-72]
 mov esi,262144
 call release
 mov rdi,[r15-56]
 mov esi,8388608
 call release
 mov rdi,[rbp+24]
 mov esi,16777280
 call release
 mov rdi,[r15-32]
 mov esi,4096
 call release
 mov rdi,[r15-24]
 mov esi,4096
 call release
 mov esi,262144
 call allocate
 mov [r15+24],rax
 mov esi,32768
 call allocate
 mov [r15+96],rax
 mov rdi,[r15+8]
 mov rsi,[r15+16]
 mov rdx,[r15+24]
 mov ecx,262144
 mov r8,rax
 mov r9d,32768
 call build_codegen_start
 test rax,rax
 jz io_failure
 cmp rax,262144
 ja native_status
 mov [r15+32],rax
 mov rdi,[r15+24]
 mov esi,262144
 call protect_readonly
 mov rdi,[r15+8]
 mov esi,262144
 call release
 mov rdi,[r15+96]
 mov esi,32768
 call release
 cmp QWORD PTR [rbp+SHARED_MODE],0
 je attach_plan_identity
 call link_shared_artifact
attach_plan_identity:
 cmp QWORD PTR [rbp+PLAN_FD],0
 je publish_artifact
 call bind_plan_report
publish_artifact:
 mov QWORD PTR [rbp+PUBLICATION_ENTRY_STATUS],0
 mov QWORD PTR [rbp+PUBLICATION_LINK_STATUS],0
 # Native HIA owns filesystem state and all exact-byte/identity decisions.
 mov esi,1048576
 call allocate
 mov r12,rax
 mov esi,98304
 call allocate
 mov r13,rax
 movabs rax,3544406931680610632
 mov [r13],rax
 mov rax,[r15+48]
 mov [r13+40],rax
 mov rcx,rax
 inc rcx
 mov rax,[rbp+56]
 mov [r13+48],rax
 mov rax,[rbp+48]
 mov [rbp+96],rax
 mov rax,[rbp+56]
 mov [rbp+128],rax
 mov [rbp+104],r12
 mov QWORD PTR [rbp+136],1048576
 mov [rbp+112],r13
 mov QWORD PTR [rbp+144],98304
 mov rsi,[r15+40]
 lea rdi,[r12+4096]
 cld
 rep movsb
 mov rdi,[r15+40]
 mov esi,262144
 call release
publication_loop:
 mov rdi,[rbp+48]
 mov rsi,[rbp+56]
 mov rdx,r12
 mov ecx,1048576
 mov r8,r13
 mov r9d,98304
 call r14
 cmp rax,96
 jne native_status
 mov rdi,r12
 mov esi,1048576
 call protect_readonly
 movabs rax,3544409130703866184
 cmp [r12],rax
 jne io_failure
 cmp QWORD PTR [r12+16],2
 je publication_complete
 cmp QWORD PTR [r12+16],1
 jne io_failure
 mov rbx,[r12+32]
 cmp rbx,63
 ja io_failure
 sub rsp,64
 mov rax,[r12+24]
 mov [rsp+48],rax
 lea rsi,[r12+40]
 mov rdi,rsp
 push 6
 pop rcx
 cld
 rep movsq
 xor edx,edx
translate_argument:
 test bl,1
 jz argument_ready
 mov rax,[rsp+rdx*8]
 mov rcx,rax
 shr rcx,48
 cmp rcx,1
 jb io_failure
 cmp rcx,3
 ja io_failure
 shl rax,16
 shr rax,16
 cmp rax,[rbp+rcx*8+120]
 jae io_failure
 add rax,[rbp+rcx*8+88]
 mov [rsp+rdx*8],rax
argument_ready:
 shr rbx,1
 inc edx
 cmp edx,6
 jb translate_argument
 cmp QWORD PTR [rsp+48],265      # linkat is the single no-replace publication.
 jne perform_publication_syscall
 cmp QWORD PTR [rbp+SHARED_MODE],2
 jne perform_publication_syscall
 sub rsp,144
observe_publication_entry:
 mov edi,-100
 mov rsi,[rsp+144+24]
 mov rdx,rsp
 mov r10d,256                   # AT_SYMLINK_NOFOLLOW includes dangling entries.
 mov eax,262
 syscall
 cmp rax,-4
 je observe_publication_entry
 add rsp,144
 mov [rbp+PUBLICATION_ENTRY_STATUS],rax
 test rax,rax
 jnz perform_publication_syscall
 mov rax,-17                    # Return EEXIST to the HIA owner for cleanup.
 jmp record_publication_link
perform_publication_syscall:
 mov rax,[rsp+48]
 mov rdi,[rsp]
 mov rsi,[rsp+8]
 mov rdx,[rsp+16]
 mov r10,[rsp+24]
 mov r8,[rsp+32]
 mov r9,[rsp+40]
 syscall
 cmp QWORD PTR [rsp+48],265
 jne publication_syscall_finished
 cmp QWORD PTR [rbp+SHARED_MODE],2
 jne publication_syscall_finished
record_publication_link:
 mov [rbp+PUBLICATION_LINK_STATUS],rax
publication_syscall_finished:
 add rsp,64
 mov [r13+32],rax
 mov rax,[r12+8]
 mov [r13+24],rax
 mov rdi,r12
 mov esi,1048576
 call protect_writable
 jmp publication_loop
publication_complete:
 mov rdi,[r12+24]
 test rdi,rdi
 jz publication_succeeded
 cmp edi,4
 jne exit
 cmp QWORD PTR [rbp+PUBLICATION_LINK_STATUS],0
 jns exit
 # The filesystem owner has finished cleanup. Render the recorded failure now.
 sub rsp,24
 movabs rax,0x3144425550414948    # HIAPUBD1
 mov [rsp],rax
 mov rax,[rbp+PUBLICATION_ENTRY_STATUS]
 mov [rsp+8],rax
 mov rax,[rbp+PUBLICATION_LINK_STATUS]
 mov [rsp+16],rax
 mov esi,4096
 call allocate
 mov rbx,rax
 mov rdi,r12
 mov esi,96
 mov rdx,rbx
 mov ecx,4096
 mov r8,rsp
 mov r9d,24
 lea rax,[rip+build_scalar_subject_start]
 call call_verified_component
 cmp rax,64
 jb io_failure
 cmp rax,4096
 ja io_failure
 mov rsi,rbx
 mov rdx,rax
 jmp write_source_diagnostic
publication_succeeded:
 mov rdi,r12
 mov esi,1048576
 call release
 mov rdi,r13
 mov esi,98304
 call release
 mov rsi,[r15+24]
 mov rdx,[r15+32]
 call write_owned
 mov rdi,[rbp+48]
 mov esi,ART_N
 call release
 mov rdi,[r15+24]
 mov rsi,[rbp+REPORT_CAPACITY]
 call release
 mov rdi,rbp
 mov esi,4096
 call release
 xor edi,edi
 jmp exit

inspect_shared_args:
 mov rsi,[rsp+8]
 lea rdi,[rip+inspect_shared_mode]
 mov ecx,25
 cld
 repe cmpsb
 jne usage
 # Sealed stdin: u64 expected-export request length, HIASEN01 request,
 # then the actual linked bytes. The two HIA readers own all ABI decisions.
 xor edi,edi
 mov esi,1034
 mov eax,72
 syscall
 test rax,rax
 js invalid
 and eax,15
 cmp eax,15
 jne invalid
 xor edi,edi
 lea rsi,[rbp+PLAN_STAT]
 mov eax,5
 syscall
 test rax,rax
 jne io_failure
 mov rsi,[rbp+PLAN_STAT+48]
 cmp rsi,82
 jb invalid
 cmp rsi,ART_N+65938
 ja capacity
 xor edi,edi
 mov edx,1
 mov r10d,2
 xor r8d,r8d
 xor r9d,r9d
 mov eax,9
 syscall
 cmp rax,-4095
 jae io_failure
 mov rcx,[rax]
 cmp rcx,10
 jb invalid
 cmp rcx,65930
 ja invalid
 sub rsi,8
 sub rsi,rcx
 jc invalid
 cmp rsi,64
 jb invalid
 cmp rsi,ART_N
 ja capacity
 lea rdx,[rax+8]
 movabs rax,0x31304e4553414948  # HIASEN01
 cmp [rdx],rax
 jne invalid
 mov [rbp+SHARED_FRAME],rdx
 mov [rbp+SHARED_FRAME_EXTENT],rcx
 add rdx,rcx
 mov [rbp+SHARED_ARTIFACT],rdx
 mov [rbp+SHARED_EXTENT],rsi
 call observe_shared_inventory
 mov [rbp+REPORT_SCRATCH],r12
 lea rsi,[rbp+REPORT_SCRATCH]
 mov edx,8
 call write_owned
 xor edi,edi
 jmp exit
inspect_shared_mode: .asciz "hia-inspect-owned-shared"

link_shared_artifact:
 # Keep the direct object immutable; do not publish until the independent
 # inventory confirms that the linked ELF exposes exactly its admitted exports.
 sub rsp,8
 cmp QWORD PTR [rbp+SHARED_MODE],2
 jne ordinary_output_selected
 mov edi,3
 call check_verified_output_path
ordinary_output_selected:
 mov esi,ART_N
 call allocate
 mov [rbp+SHARED_ARTIFACT],rax
 mov esi,SHARED_LINK_WORK_BYTES
 call allocate
 mov rdi,[rbp+48]
 mov rsi,[rbp+56]
 mov rdx,[rbp+SHARED_ARTIFACT]
 mov ecx,ART_N
 mov r8,rax
 mov r9d,SHARED_LINK_WORK_BYTES
 mov [rbp+SHARED_EXPORT_WORK],rax
 lea rax,[rip+build_shared_linker_identity_start]
 mov [rbp+SHARED_LINK_ID],rax
 cmp QWORD PTR [rbp+SHARED_MODE],2
 jne ordinary_link
 cmp rsi,VERIFIED_OBJECT_LIMIT
 ja invalid
 mov ecx,VERIFIED_LINK_LIMIT
 mov r9d,512
 call build_verified_linker_start
 mov edx,0xffffffff
 cmp rax,rdx
 je try_ordinary_link
 cmp rax,VERIFIED_LINK_LIMIT
 ja native_status
 lea rdx,[rip+build_verified_linker_identity_start]
 mov [rbp+SHARED_LINK_ID],rdx
 jmp shared_linked
try_ordinary_link:
 # The ordinary emitter receives the same zeroed buffers as the direct path.
 mov rdi,[rbp+SHARED_ARTIFACT]
 mov esi,ART_N
 call release
 mov rdi,[rbp+SHARED_EXPORT_WORK]
 mov esi,SHARED_LINK_WORK_BYTES
 call release
 mov esi,ART_N
 call allocate
 mov [rbp+SHARED_ARTIFACT],rax
 mov esi,SHARED_LINK_WORK_BYTES
 call allocate
 mov [rbp+SHARED_EXPORT_WORK],rax
 mov rdi,[rbp+48]
 mov rsi,[rbp+56]
 mov rdx,[rbp+SHARED_ARTIFACT]
 mov ecx,ART_N
 mov r8,[rbp+SHARED_EXPORT_WORK]
 mov r9d,SHARED_LINK_WORK_BYTES
ordinary_link:
 call build_shared_linker_start
shared_linked:
 cmp rax,64
 jb io_failure
 cmp rax,ART_N
 ja native_status
 mov [rbp+SHARED_EXTENT],rax
 mov rdi,[rbp+SHARED_ARTIFACT]
 mov esi,ART_N
 call protect_readonly
 mov rdi,[rbp+SHARED_EXPORT_WORK]
 mov esi,SHARED_LINK_WORK_BYTES
 call release
 mov esi,SHARED_FRAME_BYTES
 call allocate
 mov [rbp+SHARED_FRAME],rax
 movabs rdx,0x3130584553414948  # HIASEX01
 mov [rax],rdx
 mov rcx,[r15+32]
 lea rdx,[rcx+88]
 mov [rbp+SHARED_FRAME_EXTENT],rdx
 lea rdi,[rax+88]
 mov rsi,[r15+24]
 cld
 rep movsb
 mov rdi,[rbp+SHARED_FRAME]
 mov esi,SHARED_FRAME_BYTES
 call protect_readonly
 call observe_shared_inventory
 mov rdi,[rbp+SHARED_FRAME]
 mov esi,SHARED_FRAME_BYTES
 call protect_writable
 mov rbx,[rbp+SHARED_FRAME]
 movabs rax,0x3130524253414948  # HIASBR01
 mov [rbx],rax
 mov rax,[rbp+SHARED_EXTENT]
 mov [rbx+8],rax
 mov [rbx+16],r12
 mov r12,[rbp+SHARED_ARTIFACT]
 mov r13,[rbp+SHARED_EXTENT]
 call hash_bytes
 lea rsi,[rbp+SHARED_DIGEST]
 lea rdi,[rbx+24]
 mov ecx,4
 cld
 rep movsq
 mov rsi,[rbp+SHARED_LINK_ID]
 mov ecx,4
 rep movsq
 cmp QWORD PTR [rbp+SHARED_MODE],2
 jne shared_report_ready
 call prove_shared_artifact
shared_report_ready:
 mov rdi,[rbp+SHARED_FRAME]
 mov esi,SHARED_FRAME_BYTES
 call protect_readonly
 mov rdi,[r15+24]
 mov esi,262144
 call release
 mov esi,SHARED_REPORT_BYTES
 call allocate
 mov [r15+24],rax
 mov QWORD PTR [rbp+REPORT_CAPACITY],SHARED_REPORT_BYTES
 mov rdi,[rbp+SHARED_FRAME]
 mov rsi,[rbp+SHARED_FRAME_EXTENT]
 mov rdx,rax
 mov ecx,SHARED_REPORT_BYTES
 lea r8,[rbp+REPORT_SCRATCH]
 mov r9d,96
 call build_shared_report_start
 test rax,rax
 jz io_failure
 cmp rax,SHARED_REPORT_BYTES
 ja native_status
 mov [r15+32],rax
 mov rdi,[r15+24]
 mov esi,SHARED_REPORT_BYTES
 call protect_readonly
 mov rdi,[rbp+SHARED_FRAME]
 mov esi,SHARED_FRAME_BYTES
 call release
 mov rdi,[rbp+48]
 mov esi,ART_N
 call release
 mov rax,[rbp+SHARED_ARTIFACT]
 mov [rbp+48],rax
 mov rax,[rbp+SHARED_EXTENT]
 mov [rbp+56],rax
 add rsp,8
 ret

observe_shared_inventory:
 sub rsp,8
 mov esi,SHARED_EXPORT_WORK_BYTES
 call allocate
 mov [rbp+SHARED_EXPORT_WORK],rax
 mov rdi,[rbp+SHARED_FRAME]
 mov rsi,[rbp+SHARED_FRAME_EXTENT]
 mov rdx,rax
 mov ecx,SHARED_EXPORT_WORK_BYTES
 lea r8,[rbp+REPORT_SCRATCH]
 mov r9d,96
 call build_shared_report_start
 cmp rax,SHARED_EXPORT_WORK_BYTES
 jne native_status
 mov esi,SHARED_SYMBOL_BYTES
 call allocate
 mov [rbp+SHARED_SYMBOLS],rax
 mov rdi,[rbp+SHARED_ARTIFACT]
 mov rsi,[rbp+SHARED_EXTENT]
 mov rdx,rax
 mov ecx,SHARED_SYMBOL_BYTES
 mov r8,[rbp+SHARED_EXPORT_WORK]
 mov r9d,SHARED_EXPORT_WORK_BYTES
 call build_shared_inventory_start
 cmp rax,SHARED_SYMBOL_HEAD
 jb io_failure
 cmp rax,SHARED_SYMBOL_BYTES
 ja native_status
 mov [rbp+SHARED_SYMBOL_EXTENT],rax
 mov rdi,[rbp+SHARED_EXPORT_WORK]
 mov esi,SHARED_EXPORT_WORK_BYTES
 call release
 mov rdi,[rbp+SHARED_SYMBOLS]
 mov esi,SHARED_SYMBOL_BYTES
 call protect_readonly
 mov rdi,[rbp+SHARED_ARTIFACT]
 mov rsi,[rbp+SHARED_EXTENT]
 lea rdx,[rbp+REPORT_SCRATCH]
 xor ecx,ecx
 mov r8,[rbp+SHARED_SYMBOLS]
 mov r9,[rbp+SHARED_SYMBOL_EXTENT]
 call build_shared_report_start
 dec rax
 cmp rax,2047
 ja invalid
 mov r12,rax
 mov rdi,[rbp+SHARED_SYMBOLS]
 mov esi,SHARED_SYMBOL_BYTES
 call release
 add rsp,8
 ret

hash_bytes:
 # This adapter moves bounded chunks only. The HIA stream image owns SHA-256.
 sub rsp,8
 mov esi,HASH_INPUT_BYTES
 call allocate
 mov [rbp+SHARED_HASH_INPUT],rax
 mov esi,1
 call shared_hash_transition
 call require_native_zero
shared_hash_chunk:
 mov rdi,[rbp+SHARED_HASH_INPUT]
 mov BYTE PTR [rdi],1
 inc rdi
 mov ecx,HASH_CHUNK_BYTES
 cmp r13,rcx
 cmovb rcx,r13
 mov [rbp+SHARED_HASH_CHUNK],rcx
 mov rsi,r12
 cld
 rep movsb
 mov rsi,[rbp+SHARED_HASH_CHUNK]
 inc rsi
 call shared_hash_transition
 call require_native_zero
 mov rax,[rbp+SHARED_HASH_CHUNK]
 add r12,rax
 sub r13,rax
 jnz shared_hash_chunk
 mov rdi,[rbp+SHARED_HASH_INPUT]
 mov BYTE PTR [rdi],2
 mov esi,1
 call shared_hash_transition
 cmp rax,32
 jne io_failure
 mov rdi,[rbp+SHARED_HASH_INPUT]
 mov esi,HASH_INPUT_BYTES
 call release
 add rsp,8
 ret

shared_hash_transition:
 mov rdi,[rbp+SHARED_HASH_INPUT]
 lea rdx,[rbp+SHARED_DIGEST]
 mov ecx,32
 lea r8,[rbp+HASH_STATE]
 mov r9d,HASH_STATE_BYTES
 jmp build_shared_hash_start

# Move only the bounded sealed plan authorization and layout. HIA validates
# layout ordinals in the emitter and binds the authorization to its report.
capture_build_plan:
 mov rdi,[rbp+PLAN_FD]
 mov esi,1034
 mov eax,72
 syscall
 cmp rax,15
 jne invalid
 mov rdi,[rbp+PLAN_FD]
 lea rsi,[rbp+PLAN_STAT]
 mov eax,5
 syscall
 test rax,rax
 jne io_failure
 cmp QWORD PTR [rbp+PLAN_STAT+48],PLAN_HEADER+2
 jb invalid
 lea rdi,[rbp+PLAN_PREFIX]
 mov esi,PLAN_HEADER
 xor edx,edx
 call read_build_plan_bytes
 movabs rax,0x3130515645414948    # HIAEVQ01
 cmp rax,[rbp+PLAN_PREFIX]
 je basic_build_plan
 movabs rax,0x3230515645414948    # HIAEVQ02
 cmp rax,[rbp+PLAN_PREFIX]
 je normalized_build_plan
 movabs rax,0x3330515645414948    # HIAEVQ03, followed by exact canonical Plan JSON
 cmp rax,[rbp+PLAN_PREFIX]
 jne invalid
 cmp QWORD PTR [rbp+PLAN_STAT+48],PLAN_NORMALIZED_HEADER+2
 jb invalid
 jmp extended_build_plan
normalized_build_plan:
 cmp QWORD PTR [rbp+PLAN_STAT+48],PLAN_NORMALIZED_HEADER+40
 jb invalid
extended_build_plan:
 lea rdi,[rbp+PLAN_PREFIX+PLAN_HEADER]
 mov esi,PLAN_NORMALIZED_HEADER-PLAN_HEADER
 mov edx,PLAN_HEADER
 call read_build_plan_bytes
 mov edx,PLAN_NORMALIZED_HEADER
 jmp plan_header_loaded
basic_build_plan:
 cmp QWORD PTR [rbp+PLAN_STAT+48],PLAN_HEADER+40
 jb invalid
 mov edx,PLAN_HEADER
plan_header_loaded:
 cmp QWORD PTR [rbp+PLAN_PREFIX+8],0
 jne invalid
 mov [rbp+PLAN_PREFIX_BYTES],rdx
 mov rax,[rbp+PLAN_STAT+48]
 sub rax,rdx
 cmp rax,PLAN_BYTES
 ja capacity
 mov [rbp+PLAN_EXTENT],rax
 lea rdi,[r12+SOURCE_N]
 mov rsi,rax
 call read_build_plan_bytes
 movabs rax,0x3330515645414948
 cmp [rbp+PLAN_PREFIX],rax
 je build_plan_captured
 lea rdi,[r12+SOURCE_N]
 mov rax,[rbp+PLAN_EXTENT]
 cmp [rdi+16],rax
 jne invalid
 mov esi,PLAN_BYTES
 jmp protect_readonly
build_plan_captured:
 ret

.set HIA_NOMINAL_REGISTERS,1
.include "hia_core_edit_register_relay.inc"

read_build_plan_bytes:
 mov r10,rdx
 mov rdx,rsi
 mov rsi,rdi
 mov rdi,[rbp+PLAN_FD]
read_build_plan_part:
 mov eax,17
 syscall
 cmp rax,-4
 je read_build_plan_part
 test rax,rax
 jle io_failure
 add rsi,rax
 add r10,rax
 sub rdx,rax
 jnz read_build_plan_part
 ret

bind_plan_report:
 sub rsp,8
 mov rsi,[r15+32]
 add rsi,[rbp+PLAN_PREFIX_BYTES]
 mov [rbp+PLAN_EXTENT],rsi
 call allocate
 mov rbx,rax
 mov rdi,rax
 lea rsi,[rbp+PLAN_PREFIX]
 mov rcx,[rbp+PLAN_PREFIX_BYTES]
 cld
 rep movsb
 mov rsi,[r15+24]
 mov rcx,[r15+32]
 rep movsb
 mov rdi,rbx
 mov rsi,[rbp+PLAN_EXTENT]
 call protect_readonly
 mov rsi,[rbp+REPORT_CAPACITY]
 add rsi,4096
 mov [rbp+PLAN_REPORT_CAPACITY],rsi
 call allocate
 mov rdx,rax
 mov [rbp+PLAN_PREFIX],rax
 mov rdi,rbx
 mov rsi,[rbp+PLAN_EXTENT]
 mov rcx,[rbp+PLAN_REPORT_CAPACITY]
 lea r8,[rbp+REPORT_SCRATCH]
 mov r9d,96
 call build_shared_report_start
 test rax,rax
 jz io_failure
 cmp rax,[rbp+PLAN_REPORT_CAPACITY]
 ja native_status
 mov [r15+32],rax
 mov rdi,[rbp+PLAN_PREFIX]
 mov rsi,[rbp+PLAN_REPORT_CAPACITY]
 call protect_readonly
 mov rdi,[r15+24]
 mov rsi,[rbp+REPORT_CAPACITY]
 call release
 mov rdi,rbx
 mov rsi,[rbp+PLAN_EXTENT]
 call release
 mov rax,[rbp+PLAN_PREFIX]
 mov [r15+24],rax
 mov rax,[rbp+PLAN_REPORT_CAPACITY]
 mov [rbp+REPORT_CAPACITY],rax
 add rsp,8
 ret

read_pinned_descriptor:
 # The adapter supplies a bounded argv view to the HIA descriptor parser.
 mov rdi,rsi
 mov ecx,9
 call c_length
 cmp eax,8
 jne usage
 sub rsp,24
 movabs rax,0x3130304446414948    # HIAFD001
 mov [rsp],rax
 mov rax,[rdi]
 mov [rsp+8],rax
 mov rdi,rsp
 mov esi,16
 lea rdx,[rsp+16]
 xor ecx,ecx
 mov r8,rdx
 xor r9d,r9d
 call build_shared_report_start
 add rsp,24
 cmp eax,0x7fffffff
 ja usage
 ret

prove_shared_artifact:
 # No caller-supplied executable may authorize publication. HIA hashes the
 # exact, sealed descriptor and compares it with this build's attached image.
 sub rsp,8
 mov edi,[rbp+PROVER_FD]
 call require_sealed
 mov eax,8
 xor esi,esi
 mov edx,2
 syscall
 cmp rax,[rip+build_prover_identity_start]
 jne io_failure
 mov rsi,rax
 xor edi,edi
 mov edx,1
 mov r10d,2
 mov r8d,[rbp+PROVER_FD]
 xor r9d,r9d
 mov eax,9
 syscall
 cmp rax,-4095
 jae io_failure
 mov rbx,rax
 mov r12,rax
 mov r13,rsi
 call hash_bytes
 mov rdi,rbx
 mov rsi,[rip+build_prover_identity_start]
 call release
 lea rsi,[rbp+SHARED_DIGEST]
 lea rdi,[rip+build_prover_identity_start+8]
 mov ecx,4
 cld
 repe cmpsq
 jne io_failure

 call new_proof_file
 mov [rbp+PROOF_INPUT],rax
 lea rsi,[rbp+PROOF_REQUEST]
 movabs rax,0x3330465250414948    # HIAPRF03
 cmp QWORD PTR [rbp+REGISTER_SELECTED],0
 jne proof_request_selected
 movabs rax,0x3130465250414948    # HIAPRF01
 cmp QWORD PTR [rbp+SIMD_SHAPE],0
 je proof_request_selected
 movabs rax,0x3130305053414948    # HIASP001
 mov rcx,[rbp+VERIFIED_TARGET_ISA]
 mov [rsi+8],rcx
proof_request_selected:
 mov [rsi],rax
 mov QWORD PTR [rsi+16],10000
 mov rax,[rbp+88]
 mov [rsi+24],rax
 mov rax,[rbp+56]
 mov [rsi+32],rax
 mov rax,[rbp+SHARED_EXTENT]
 mov [rsi+40],rax
 mov edi,[rbp+PROOF_INPUT]
 mov edx,48
 call write_proof_bytes
 mov rsi,[rbp]
 mov rdx,[rbp+88]
 call write_proof_bytes
 mov rsi,[rbp+48]
 mov rdx,[rbp+56]
 call write_proof_bytes
 mov rsi,[rbp+SHARED_ARTIFACT]
 mov rdx,[rbp+SHARED_EXTENT]
 call write_proof_bytes
 call seal_proof_file
 mov eax,8
 xor esi,esi
 xor edx,edx
 syscall
 test rax,rax
 jnz io_failure

 call new_proof_file
 mov [rbp+PROOF_OUTPUT],rax
 mov eax,39
 syscall
 mov [rbp+PROOF_PARENT],rax
 mov eax,57
 syscall
 test rax,rax
 js io_failure
 jz proof_child
 mov ebx,eax
wait_proof:
 mov edi,ebx
 lea rsi,[rbp+PROOF_STATUS]
 xor edx,edx
 xor r10d,r10d
 mov eax,61
 syscall
 cmp rax,-4
 je wait_proof
 cmp eax,ebx
 jne io_failure
 cmp DWORD PTR [rbp+PROOF_STATUS],0
 jne invalid
 mov edi,[rbp+PROVER_FD]
 call close_proof_file
 mov edi,[rbp+PROOF_INPUT]
 call close_proof_file
 mov edi,[rbp+PROOF_OUTPUT]
 call seal_proof_file
 mov eax,8
 xor esi,esi
 mov edx,2
 syscall
 cmp rax,464
 jb invalid
 cmp rax,PROOF_LIMIT
 ja capacity
 mov [rbp+PROOF_SIZE],rax
 mov rsi,rax
 xor edi,edi
 mov edx,1
 mov r10d,2
 mov r8d,[rbp+PROOF_OUTPUT]
 xor r9d,r9d
 mov eax,9
 syscall
 cmp rax,-4095
 jae io_failure
 mov [rbp+PROOF_REPORT],rax
 mov edi,[rbp+PROOF_OUTPUT]
 call close_proof_file

 cmp QWORD PTR [rbp+REGISTER_SELECTED],0
 jne register_supplied_report
 cmp QWORD PTR [rbp+SIMD_SHAPE],0
 jne simd_supplied_report
 # HIA admits only a positive receipt for these exact immutable final bytes.
 mov rdi,[rbp+PROOF_REPORT]
 mov rsi,[rbp+PROOF_SIZE]
 mov rbx,[rbp+SHARED_FRAME]
 lea r8,[rbx+24]
 mov r9d,32
 lea rdx,[rbp+REPORT_SCRATCH]
 xor ecx,ecx
 call build_shared_report_start
 cmp rax,1
 jb invalid
 cmp rax,6
 ja invalid
 mov rbx,[rbp+SHARED_FRAME]
 add rbx,[rbp+SHARED_FRAME_EXTENT]
 mov [rbx+32],rax
 mov r12,[rbp+PROOF_REPORT]
 mov r13,[rbp+PROOF_SIZE]
 call hash_bytes
 lea rsi,[rbp+SHARED_DIGEST]
 mov rdi,rbx
 mov ecx,4
 cld
 rep movsq
 mov rax,[rbp+SHARED_FRAME]
 movabs rdx,0x3330524253414948    # HIASBR03
 mov [rax],rdx
 mov rax,[rbp+CHECKED_SELECTION]
 mov rcx,[rbp+CHECKED_SCALAR_REFUSAL]                # Source-emitter refusal, zero until a strategy rejects.
 shl rcx,8
 or rax,rcx
 mov [rbx+40],rax
 mov rsi,[rbp+PROOF_REPORT]
 mov rax,[rsi+24]
 mov [rbx+48],rax
 mov rax,[rsi+32]
 mov [rbx+56],rax
 lea rdi,[rbx+64]
 add rsi,80
 mov ecx,8                       # Identified Core and independent object SHA-256s
 cld
 rep movsq
 add rsi,32                      # The artifact digest was checked by admit_proof.
 mov ecx,4                       # Independently bound final text SHA-256
 rep movsq
 add QWORD PTR [rbp+SHARED_FRAME_EXTENT],160
release_proof_report:
 mov rdi,[rbp+PROOF_REPORT]
 mov rsi,[rbp+PROOF_SIZE]
 call release
 mov rdi,[rbp]
 mov esi,SOURCE_N
 call release
 add rsp,8
 ret

proof_child:
 mov eax,157
 mov edi,1                       # PR_SET_PDEATHSIG
 mov esi,9
 xor edx,edx
 xor r10d,r10d
 xor r8d,r8d
 syscall
 test rax,rax
 js io_failure
 mov eax,110
 syscall
 cmp rax,[rbp+PROOF_PARENT]
 jne io_failure
 mov edi,[rbp+PROOF_INPUT]
 xor esi,esi
 call dup_proof_file
 mov edi,[rbp+PROOF_OUTPUT]
 mov esi,1
 call dup_proof_file
 mov eax,436
 mov edi,3
 mov esi,-1
 mov edx,4                       # CLOSE_RANGE_CLOEXEC
 syscall
 test rax,rax
 js io_failure
 sub rsp,32
 lea rax,[rip+prover_name]
 mov [rsp],rax
 mov QWORD PTR [rsp+8],0
 mov QWORD PTR [rsp+16],0
 mov edi,[rbp+PROVER_FD]
 lea rsi,[rip+proof_empty]
 mov rdx,rsp
 lea r10,[rsp+16]
 mov r8d,4096
 mov eax,322
 syscall
 jmp io_failure

# Invoke a pinned HIA image held in a source-verified DEFLATE record.
# Source syntax may enter before user Core admission; the caller separately
# enforces the existing complete admission for the translated user program.
# rax names the record. The ordinary six HIA call arguments stay intact.
call_verified_component:
 push rbx
 push r12
 push r13
 mov rbx,rax
 push r9
 push r8
 push rcx
 push rdx
 push rsi
 push rdi
 mov rdi,rbx
 call map_verified_component
 mov r12,rax
 pop rdi
 pop rsi
 pop rdx
 pop rcx
 pop r8
 pop r9
 call r12
 mov r13,rax
 mov rdi,r12
 mov rsi,[rbx]
 call release
 mov rax,r13
 pop r13
 pop r12
 pop rbx
 ret

# Decode into private writable pages, verify their entire digest, then
# grant execute permission to those pages for exactly one HIA call.
map_verified_component:
 push rbx
 push r12
 push r13
 push r14
 push r15
 mov rbx,rdi
 mov rsi,[rbx]
 sub rsi,1
 cmp rsi,1048575
 ja invalid
 inc rsi
 mov rcx,[rbx+8]
 sub rcx,1
 cmp rcx,1048575
 ja invalid
 call allocate
 mov r14,rax
 mov esi,4096
 call allocate
 mov r15,rax
 lea rdi,[rbx+48]
 mov rsi,[rbx+8]
 mov rdx,r14
 mov rcx,[rbx]
 mov r8,r15
 mov r9d,4096
 call build_release_inflate_start
 cmp rax,[rbx]
 jne invalid
 mov rdi,r15
 mov esi,4096
 call release
 mov r12,r14
 mov r13,[rbx]
 call hash_bytes
 lea rdi,[rbx+16]
 lea rsi,[rbp+SHARED_DIGEST]
 mov ecx,4
 cld
 repe cmpsq
 jne invalid
 mov rdi,r14
 mov rsi,[rbx]
 mov edx,5
 call protect
 mov rax,r14
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbx
 ret

# The whole-Core HIA image already owns the exact diagnostic bytes and status.
# Bind its immutable trailer to the original source length before formatting.
# HIA derives the parent of the admitted absolute path and interprets the two
# kernel observations. The final publisher still enforces no-replace atomically.
check_verified_output_path:
 push rbx
 push r12
 push r13
 push r14
 push r15
 sub rsp,192
 mov [rsp+8],rdi
 movabs rax,0x313054554f414948    # HIAOUT01
 mov [rsp],rax
 xor eax,eax
 mov [rsp+16],rax
 mov [rsp+24],rax
 mov [rsp+32],rax
 mov [rsp+40],rax
 mov r12,[r15+40]
 mov r13,[r15+48]
 lea rdi,[rip+build_scalar_subject_start]
 call map_verified_component
 mov r14,rax
 mov esi,4096
 call allocate
 mov rbx,rax
 mov rdi,r12
 mov rsi,r13
 mov rdx,rbx
 mov ecx,4096
 mov r8,rsp
 mov r9d,48
 call r14
 cmp rax,2
 jb invalid
 cmp rax,4096
 ja invalid
path_destination_stat:
 mov edi,-100
 mov rsi,r12
 lea rdx,[rsp+48]
 mov r10d,256                  # AT_SYMLINK_NOFOLLOW observes dangling entries.
 mov eax,262                   # newfstatat
 syscall
 cmp rax,-4
 je path_destination_stat
 mov [rsp+24],rax
path_parent_stat:
 mov edi,-100
 mov rsi,rbx
 lea rdx,[rsp+48]
 xor r10d,r10d
 mov eax,262
 syscall
 cmp rax,-4
 je path_parent_stat
 mov [rsp+32],rax
 test rax,rax
 jnz path_observations_ready
 mov eax,[rsp+48+24]           # st_mode on Linux x86-64.
 mov [rsp+40],rax
path_observations_ready:
 mov QWORD PTR [rsp+16],1
 mov rdi,r12
 mov rsi,r13
 mov rdx,rbx
 mov ecx,4096
 mov r8,rsp
 mov r9d,48
 call r14
 cmp rax,1
 je verified_output_available
 cmp rax,64
 jb invalid
 cmp rax,4096
 ja invalid
 mov rsi,rbx
 mov rdx,rax
 jmp write_source_diagnostic
verified_output_available:
 mov rdi,rbx
 mov esi,4096
 call release
 mov rdi,r14
 mov rsi,[rip+build_scalar_subject_start]
 call release
 add rsp,192
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbx
 ret

try_core_driver_error:
 sub rsp,24
 movabs rax,0x3130474443414948     # HIACDG01
 mov [rsp],rax
 mov rax,[rbp+88]
 mov [rsp+8],rax
 mov rax,[rbp+1112]
 mov [rsp+16],rax
 mov esi,CORE_N
 call allocate
 mov [rbp+DRIVER_ERROR_BUF],rax
 mov rdi,r13
 mov esi,CORE_N
 mov rdx,rax
 mov ecx,CORE_N
 mov r8,rsp
 mov r9d,24
 lea rax,[rip+build_scalar_subject_start]
 call call_verified_component
 test rax,rax
 jz core_driver_error_unavailable
 cmp rax,CORE_N
 ja invalid
 mov rdx,rax
 mov rsi,[rbp+DRIVER_ERROR_BUF]
 jmp write_source_diagnostic
core_driver_error_unavailable:
 mov rdi,[rbp+DRIVER_ERROR_BUF]
 mov esi,CORE_N
 call release
 mov rax,[rbp+1112]
 add rsp,24
 ret

# This runs only after the scalar and SIMD source choices have declined.
# Reuse the native source decoder to observe the checked profile in order.
try_checked_driver_error:
 sub rsp,8
 mov esi,65536
 call allocate
 mov [rbp+DRIVER_ERROR_BUF],rax
 mov esi,16<<20
 call allocate
 mov [rbp+SIMD_WORK_PTR],rax
 movabs rcx,0x3230474443414948     # HIACDG02
 mov [rax],rcx
 mov rcx,[rbp+CHECKED_SCALAR_REFUSAL]
 mov [rax+8],rcx
 mov rdi,[rbp]
 mov rsi,[rbp+88]
 mov rdx,[rbp+DRIVER_ERROR_BUF]
 mov ecx,65536
 mov r8,rax
 mov r9d,16<<20
 lea rax,[rip+build_scalar_subject_start]
 call call_verified_component
 test rax,rax
 jz checked_driver_error_unavailable
 cmp rax,65536
 ja invalid
 mov rdx,rax
 mov rsi,[rbp+DRIVER_ERROR_BUF]
 jmp write_source_diagnostic
checked_driver_error_unavailable:
 mov rdi,[rbp+DRIVER_ERROR_BUF]
 mov esi,65536
 call release
 mov rdi,[rbp+SIMD_WORK_PTR]
 mov esi,16<<20
 call release
 add rsp,8
 ret

try_verified_register:
 sub rsp,8
 mov esi,65536
 call allocate
 mov [rbp+SIMD_SUBJECT_PTR],rax
 mov esi,16<<20
 call allocate
 mov [rbp+SIMD_WORK_PTR],rax
 mov rdi,[rbp]
 mov rsi,[rbp+88]
 mov rdx,[rbp+SIMD_SUBJECT_PTR]
 mov ecx,65536
 mov r8,rax
 mov r9d,16<<20
 lea rax,[rip+build_scalar_subject_start]
 call call_verified_component
 mov [rbp+SIMD_SUBJECT_BYTES],rax
 mov rdi,[rbp+SIMD_WORK_PTR]
 mov esi,16<<20
 call release
 mov rax,[rbp+SIMD_SUBJECT_BYTES]
 mov rdi,[rbp+SIMD_SUBJECT_PTR]
 cmp rax,16
 je register_subject_refused
 cmp rax,16
 jb invalid
 cmp rax,65536
 ja invalid
 movabs rcx,0x3130454c53414948    # HIASLE01
 cmp [rdi],rcx
 jne invalid
 mov esi,65536
 call protect_readonly
 mov esi,ART_N
 call allocate
 mov [rbp+48],rax
 mov esi,8192
 call allocate
 mov [rbp+SIMD_WORK_PTR],rax
 mov rdi,[rbp+SIMD_SUBJECT_PTR]
 mov rsi,[rbp+SIMD_SUBJECT_BYTES]
 mov rdx,[rbp+48]
 mov ecx,16384
 mov r8,rax
 mov r9d,8192
 lea rax,[rip+build_scalar_object_start]
 call call_verified_component
 mov [rbp+56],rax
 mov rdi,[rbp+SIMD_WORK_PTR]
 test rax,rax
 jz register_allocation_refused
 cmp rax,64
 jb invalid
 cmp rax,16384
 ja invalid
 cmp QWORD PTR [rdi+64],0
 jne invalid
 mov rax,[rdi+56]
 mov [rbp+REGISTER_PROFILE],rax
 mov rax,[rdi+48]
 mov [rbp+REGISTER_HOT_BYTES],rax
 mov esi,8192
 call release
 mov rdi,[rbp+48]
 mov esi,ART_N
 call protect_readonly
 mov rdi,[rbp+SIMD_SUBJECT_PTR]
 mov esi,65536
 call release
 mov QWORD PTR [rbp+REGISTER_SELECTED],1
 jmp link_verified_object
register_allocation_refused:
 mov rax,[rdi+64]
 mov [rbp+CHECKED_SCALAR_REFUSAL],rax
 mov esi,8192
 call release
 mov rdi,[rbp+48]
 mov esi,ART_N
 call release
 mov QWORD PTR [rbp+48],0
 jmp register_refusal_ready
register_subject_refused:
 movabs rcx,0x3130524c53414948    # HIASLR01
 cmp [rdi],rcx
 jne invalid
 mov rax,[rdi+8]
 mov [rbp+CHECKED_SCALAR_REFUSAL],rax
register_refusal_ready:
 mov rax,[rbp+CHECKED_SCALAR_REFUSAL]
 dec rax
 cmp rax,11
 ja invalid
 mov rdi,[rbp+SIMD_SUBJECT_PTR]
 mov esi,65536
 call release
 xor eax,eax
 add rsp,8
 ret

try_verified_simd:
 sub rsp,8
 mov esi,65536
 call allocate
 mov [rbp+SIMD_SUBJECT_PTR],rax
 mov esi,16<<20
 call allocate
 mov [rbp+SIMD_WORK_PTR],rax
 mov rdi,[rbp]
 mov rsi,[rbp+88]
 mov rdx,[rbp+SIMD_SUBJECT_PTR]
 mov ecx,65536
 mov r8,rax
 mov r9d,16<<20
 lea rax,[rip+build_simd_subject_start]
 call call_verified_component
 mov [rbp+SIMD_SUBJECT_BYTES],rax
 mov rdi,[rbp+SIMD_WORK_PTR]
 mov esi,16<<20
 call release
 mov rax,[rbp+SIMD_SUBJECT_BYTES]
 test rax,rax
 jz no_verified_simd_match
 cmp rax,25
 jb invalid
 cmp rax,152
 ja invalid
 call select_verified_native_target
 mov rax,[rbp+SIMD_SUBJECT_BYTES]
 mov rbx,[rbp+SIMD_SUBJECT_PTR]
 mov rcx,[rbp+VERIFIED_TARGET_ISA]
 mov [rbx+rax],rcx
 add QWORD PTR [rbp+SIMD_SUBJECT_BYTES],8
 mov rcx,[rbx+8]
 mov [rbp+SIMD_SHAPE],rcx
 mov rdi,rbx
 mov esi,65536
 call protect_readonly
 mov esi,ART_N
 call allocate
 mov [rbp+48],rax
 mov esi,2048
 call allocate
 mov [rbp+SIMD_WORK_PTR],rax
 mov rdi,[rbp+SIMD_SUBJECT_PTR]
 mov rsi,[rbp+SIMD_SUBJECT_BYTES]
 mov rdx,[rbp+48]
 mov ecx,ART_N
 mov r8,rax
 mov r9d,2048
 lea rax,[rip+build_simd_object_start]
 call call_verified_component
 cmp rax,64
 jb invalid
 cmp rax,VERIFIED_OBJECT_LIMIT
 ja invalid
 mov [rbp+56],rax
 mov rdi,[rbp+48]
 mov esi,ART_N
 call protect_readonly
 mov rdi,[rbp+SIMD_WORK_PTR]
 mov esi,2048
 call release
 mov rdi,[rbp+SIMD_SUBJECT_PTR]
 mov esi,65536
 call release
link_verified_object:
 mov edi,2
 cmp QWORD PTR [rbp+REGISTER_SELECTED],0
 je verified_output_selected
 mov edi,1
verified_output_selected:
 call check_verified_output_path
 mov esi,ART_N
 call allocate
 mov [rbp+SHARED_ARTIFACT],rax
 mov esi,512
 call allocate
 mov [rbp+SIMD_WORK_PTR],rax
 mov rdi,[rbp+48]
 mov rsi,[rbp+56]
 mov rdx,[rbp+SHARED_ARTIFACT]
 mov ecx,VERIFIED_LINK_LIMIT
 mov r8,rax
 mov r9d,512
 call build_verified_linker_start
 cmp rax,64
 jb invalid
 cmp rax,VERIFIED_LINK_LIMIT
 ja invalid
 mov [rbp+SHARED_EXTENT],rax
 mov rdi,[rbp+SHARED_ARTIFACT]
 mov esi,ART_N
 call protect_readonly
 mov rdi,[rbp+SIMD_WORK_PTR]
 mov esi,512
 call release
 mov r12,[rbp+SHARED_ARTIFACT]
 mov r13,[rbp+SHARED_EXTENT]
 call hash_bytes
 cmp QWORD PTR [rbp+REGISTER_SELECTED],0
 jne register_report_context
 mov rdi,[rbp+SIMD_REPORT_CONTEXT]
 lea rsi,[rbp+SHARED_DIGEST]
 cld
 mov ecx,4
 rep movsq
 lea rsi,[rip+build_verified_linker_identity_start]
 mov ecx,4
 rep movsq
 mov rax,[rbp+SHARED_EXTENT]
 stosq
 mov rax,[rbp+SIMD_SHAPE]
 stosq
 mov rax,[rbp+VERIFIED_TARGET_ISA]
 stosq
 lea rsi,[rip+build_prover_identity_start+8]
 mov ecx,4
 rep movsq
 mov rax,[r15+48]
 cmp rax,4095
 ja invalid
 stosq
 mov rcx,rax
 mov rsi,[r15+40]
 rep movsb
verified_context_ready:
 call prove_shared_artifact
 mov rdi,[rbp+48]
 mov esi,ART_N
 call release
 mov rax,[rbp+SHARED_ARTIFACT]
 mov [rbp+48],rax
 mov rax,[rbp+SHARED_EXTENT]
 mov [rbp+56],rax
 mov rdi,[rbp+8]
 mov esi,CORE_N
 call release
 mov rdi,[rbp+16]
 mov esi,EVT_MAP
 call release
 mov eax,1
 add rsp,8
 ret
no_verified_simd_match:
 mov rdi,[rbp+SIMD_SUBJECT_PTR]
 movabs rax,0x3130534353414948    # HIASCS01, valid v1 scalar shape
 cmp [rdi],rax
 jne no_checked_selection_detail
 mov rax,[rdi+8]
 mov [rbp+CHECKED_SELECTION],rax
no_checked_selection_detail:
 mov esi,65536
 call release
 xor eax,eax
 add rsp,8
 ret

# Capture CPUID and OS-enabled XCR0 on each allowed CPU. The source-owned HIA
# selector evaluates the intersection after the original affinity is restored.
# The current process is a private build child and executes no emitted kernel.
select_verified_native_target:
 push rbx
 push r12
 push r13
 push r14
 push r15
 sub rsp,35968
 mov esi,SIMD_REPORT_BYTES
 call allocate
 mov [rbp+SIMD_REPORT_CONTEXT],rax
 mov r12,rsp                      # original affinity
 lea r13,[rsp+1024]               # requested singleton
 lea r14,[rsp+2048]               # observed affinity
 mov eax,204
 xor edi,edi
 mov esi,1024
 mov rdx,r12
 syscall
 test eax,eax
 jle io_failure
 cmp eax,1024
 ja io_failure
 mov [rsp+35872],rax              # observed cpuset extent
 lea rdi,[rsp+3072]               # wire header and up to 1024 observations
 movabs rax,0x3155504349414948    # HIAICPU1
 stosq
 xor eax,eax
 stosq
 mov rdi,r13
 mov ecx,128
 rep stosq
 xor r15d,r15d
native_target_next_cpu:
 mov rcx,[rsp+35872]
 shl rcx,3
 cmp r15,rcx
 jae native_target_restore
 bt QWORD PTR [r12],r15
 jnc native_target_advance
 bts QWORD PTR [r13],r15
 mov eax,203
 xor edi,edi
 mov rsi,[rsp+35872]
 mov rdx,r13
 syscall
 test eax,eax
 jne io_failure
 mov eax,204
 xor edi,edi
 mov esi,1024
 mov rdx,r14
 syscall
 cmp rax,[rsp+35872]
 jne io_failure
 mov rcx,rax
 mov rsi,r13
 mov rdi,r14
 repe cmpsb
 jne io_failure
 mov r8,[rsp+3080]
 cmp r8,1024
 jae io_failure
 inc QWORD PTR [rsp+3080]
 shl r8,5
 lea r8,[rsp+r8+3088]
 xor eax,eax
 cpuid
 mov [r8],rax                     # max_basic
 mov QWORD PTR [r8+8],0
 mov QWORD PTR [r8+16],0
 mov QWORD PTR [r8+24],0
 test eax,eax
 jz native_target_cpu_captured
 mov eax,1
 cpuid
 mov [r8+8],rcx                   # CPUID.1:ECX
 bt ecx,27
 jnc native_target_leaf7
 xor ecx,ecx
 xgetbv
 shl rdx,32
 or rax,rdx
 mov [r8+16],rax                  # XCR0
native_target_leaf7:
 cmp QWORD PTR [r8],7
 jb native_target_cpu_captured
 mov eax,7
 xor ecx,ecx
 cpuid
 mov [r8+24],rbx                  # CPUID.7.0:EBX
native_target_cpu_captured:
 mov r9,[rsp+3080]
 dec r9
 imul r9,r9,40
 mov rdi,[rbp+SIMD_REPORT_CONTEXT]
 lea rdi,[rdi+r9+SIMD_CPU_ROWS]
 mov [rdi],r15
 add rdi,8
 mov rsi,r8
 mov ecx,4
 cld
 rep movsq
 btr QWORD PTR [r13],r15
native_target_advance:
 inc r15
 jmp native_target_next_cpu
native_target_restore:
 mov eax,203
 xor edi,edi
 mov rsi,[rsp+35872]
 mov rdx,r12
 syscall
 test eax,eax
 jne io_failure
 mov eax,204
 xor edi,edi
 mov esi,1024
 mov rdx,r14
 syscall
 cmp rax,[rsp+35872]
 jne io_failure
 mov rcx,rax
 mov rsi,r12
 mov rdi,r14
 repe cmpsb
 jne io_failure
 mov rsi,[rsp+3080]
 shl rsi,5
 add rsi,16
 lea rdi,[rsp+3072]
 lea rdx,[rsp+35880]
 mov ecx,16
 lea r8,[rsp+35896]
 mov r9d,8
 lea rax,[rip+build_simd_object_start]
 call call_verified_component
 cmp eax,8
 jne io_failure
 mov rax,[rsp+35880]
 cmp rax,1
 jb io_failure
 cmp rax,3
 ja io_failure
 cmp QWORD PTR [rbp+VERIFIED_TARGET_ISA],0
 jne native_keep_requested_isa
 mov [rbp+VERIFIED_TARGET_ISA],rax
native_keep_requested_isa:
 mov rdi,[rbp+SIMD_REPORT_CONTEXT]
 mov rcx,[rsp+35872]
 mov [rdi+SIMD_AFFINITY_WIDTH],rcx
 lea rdi,[rdi+SIMD_AFFINITY_MASK]
 mov rsi,r12
 cld
 rep movsb
 mov rdi,[rbp+SIMD_REPORT_CONTEXT]
 mov rcx,[rsp+3080]
 mov [rdi+SIMD_CPU_COUNT],rcx
 mov rcx,[rbp+CHECKED_SCALAR_REFUSAL]
 mov [rdi+SIMD_SCALAR_REASON],rcx
 lea r12,[rip+select_verified_native_target]
 lea r13,[rip+native_target_probe_end]
 sub r13,r12
 call hash_bytes
 mov rdi,[rbp+SIMD_REPORT_CONTEXT]
 add rdi,SIMD_PROBE_DIGEST
 lea rsi,[rbp+SHARED_DIGEST]
 mov ecx,4
 rep movsq
 add rsp,35968
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbx
 ret
native_target_probe_end:

# The independent report image extracts the actual ET_REL section and export.
# The source emitter's hot extent must agree with this physical observation.
register_report_context:
 mov esi,8192
 call allocate
 mov [rbp+SHARED_FRAME],rax
 mov rdi,rax
 lea rsi,[rbp+SHARED_DIGEST]
 add rdi,24
 mov ecx,4
 cld
 rep movsq
 mov rbx,[rbp+SHARED_FRAME]
 movabs rax,0x3130525352414948    # HIARSR01
 mov [rbx],rax
 mov rax,[rbp+SHARED_EXTENT]
 mov [rbx+8],rax
 mov rax,[r15+48]
 dec rax
 cmp rax,4094
 ja invalid
 inc rax
 mov [rbx+16],rax
 mov esi,4096
 call allocate
 mov [rbp+REGISTER_OBJECT_INFO],rax
 mov rdi,[rbp+48]
 mov rsi,[rbp+56]
 mov rdx,rax
 mov ecx,4096
 lea r8,[rip+register_metadata_mode]
 mov r9d,8
 call build_shared_report_start
 cmp rax,33
 jb invalid
 cmp rax,288
 ja invalid
 mov rdx,[rbp+REGISTER_OBJECT_INFO]
 sub rax,32
 cmp rax,[rdx+24]
 jne invalid
 mov rax,[rdx+16]
 cmp rax,[rbp+REGISTER_HOT_BYTES]
 jne invalid
 mov r12,[rbp+48]
 add r12,[rdx]
 mov r13,[rdx+8]
 call hash_bytes
 lea rdi,[rbx+56]
 lea rsi,[rbp+SHARED_DIGEST]
 mov ecx,4
 cld
 rep movsq
 lea rsi,[rip+build_scalar_object_start+16]
 mov ecx,4
 rep movsq
 lea rsi,[rip+build_verified_linker_identity_start]
 mov ecx,4
 rep movsq
 lea rsi,[rip+build_prover_identity_start+8]
 mov ecx,4
 rep movsq
 mov rsi,[rbp+REGISTER_OBJECT_INFO]
 add rsi,8
 mov ecx,3                    # .text extent, hot extent and export length.
 rep movsq
 mov rcx,[rbx+200]
 rep movsb
 mov rsi,[r15+40]
 mov rcx,[rbx+16]
 rep movsb
 sub rdi,rbx
 mov [rbp+SHARED_FRAME_EXTENT],rdi
 mov rdi,[rbp+REGISTER_OBJECT_INFO]
 mov esi,4096
 call release
 jmp verified_context_ready
register_metadata_mode:
 .ascii "HIASRO01"

register_supplied_report:
 cmp QWORD PTR [rbp+PROOF_SIZE],1176
 jb invalid
 mov rsi,[rbp+PROOF_REPORT]
 movabs rax,0x3330525250414948    # HIAPRR03
 cmp [rsi],rax
 jne invalid
 cmp QWORD PTR [rsi+8],1
 jne invalid
 mov rax,[rbp+REGISTER_PROFILE]
 cmp rax,[rsi+16]
 jne invalid
 mov r12,rsi
 mov r13,[rbp+PROOF_SIZE]
 call hash_bytes
 mov rbx,[rbp+SHARED_FRAME]
 add rbx,[rbp+SHARED_FRAME_EXTENT]
 mov rdi,rbx
 lea rsi,[rbp+SHARED_DIGEST]
 mov ecx,4
 cld
 rep movsq
 mov rax,[rbp+REGISTER_PROFILE]
 stosq
 xor eax,eax                   # A selected register leaf has no prior refusals.
 stosq
 mov rsi,[rbp+PROOF_REPORT]
 mov rax,[rsi+24]
 stosq
 mov rax,[rsi+32]
 stosq
 add rsi,80
 mov ecx,8                    # Raw source and object identities.
 rep movsq
 add rsi,32
 mov ecx,4                    # Independently observed linked text.
 rep movsq
 mov rsi,[rbp+PROOF_REPORT]
 add rsi,[rbp+PROOF_SIZE]
 sub rsi,32
 mov ecx,4                    # Verified canonical Core identity.
 rep movsq
 add QWORD PTR [rbp+SHARED_FRAME_EXTENT],192
 mov rdi,[rbp+SHARED_FRAME]
 mov esi,8192
 call protect_readonly
 mov esi,262144
 call allocate
 mov [r15+24],rax
 mov rdi,[rbp+SHARED_FRAME]
 mov rsi,[rbp+SHARED_FRAME_EXTENT]
 mov rdx,rax
 mov ecx,262144
 mov r8,[rbp+PROOF_REPORT]
 mov r9,[rbp+PROOF_SIZE]
 call build_shared_report_start
 cmp rax,64
 jb invalid
 cmp rax,262144
 ja invalid
 mov [r15+32],rax
 mov rdi,[r15+24]
 mov esi,262144
 call protect_readonly
 mov rdi,[rbp+SHARED_FRAME]
 mov esi,8192
 call release
 jmp release_proof_report

simd_supplied_report:
 cmp QWORD PTR [rbp+PROOF_SIZE],464
 jne invalid
 # Ensure proof completion still refers to the caller's captured CPU affinity.
 sub rsp,1024
 mov eax,204
 xor edi,edi
 mov esi,1024
 mov rdx,rsp
 syscall
 mov rdi,[rbp+SIMD_REPORT_CONTEXT]
 cmp rax,[rdi+SIMD_AFFINITY_WIDTH]
 jne invalid
 mov rcx,rax
 lea rdi,[rdi+SIMD_AFFINITY_MASK]
 mov rsi,rsp
 cld
 repe cmpsb
 jne invalid
 add rsp,1024
 sub rsp,16
 mov edi,1
 mov rsi,rsp
 mov eax,228
 syscall
 test eax,eax
 jne io_failure
 mov rax,[rsp]
 sub rax,[rbp+BUILD_STARTED]
 imul rax,rax,1000000000
 add rax,[rsp+8]
 sub rax,[rbp+BUILD_STARTED+8]
 add rsp,16
 test rax,rax
 jle io_failure
 mov rdi,[rbp+SIMD_REPORT_CONTEXT]
 mov [rdi+SIMD_ELAPSED_NS],rax
 mov esi,SIMD_REPORT_BYTES
 call protect_readonly
 mov esi,262144
 call allocate
 mov [r15+24],rax
 mov rdi,[rbp+PROOF_REPORT]
 mov rsi,[rbp+PROOF_SIZE]
 mov rdx,rax
 mov ecx,262144
 mov r8,[rbp+SIMD_REPORT_CONTEXT]
 mov r9d,SIMD_REPORT_BYTES
 call build_shared_report_start
 cmp rax,64
 jb invalid
 cmp rax,262144
 ja invalid
 mov [r15+32],rax
 mov rdi,[r15+24]
 mov esi,262144
 call protect_readonly
 mov rdi,[rbp+SIMD_REPORT_CONTEXT]
 mov esi,SIMD_REPORT_BYTES
 call release
 jmp release_proof_report

new_proof_file:
 lea rdi,[rip+prover_name]
 mov esi,3
 mov eax,319
 syscall
 test rax,rax
 js io_failure
 cmp eax,2
 ja proof_file_ready
 mov edi,eax
 mov esi,1030
 mov edx,3
 mov eax,72
 syscall
 test rax,rax
 js io_failure
 push rax
 call close_proof_file
 pop rax
proof_file_ready:
 ret

seal_proof_file:
 mov eax,72
 mov esi,1033
 mov edx,15
 syscall
 test rax,rax
 js io_failure
require_sealed:
 mov eax,72
 mov esi,1034
 syscall
 cmp eax,15
 jne io_failure
 ret

dup_proof_file:
 xor edx,edx
 mov eax,292
 syscall
 test rax,rax
 js io_failure
 ret

close_proof_file:
 mov eax,3
 syscall
 test rax,rax
 js io_failure
 ret

write_proof_bytes:
 test rdx,rdx
 jz proof_bytes_ready
 mov eax,1
 syscall
 cmp rax,-4
 je write_proof_bytes
 test rax,rax
 jle io_failure
 cmp rax,rdx
 ja io_failure
 sub rdx,rax
 add rsi,rax
 jmp write_proof_bytes
proof_bytes_ready:
 ret
prover_name: .asciz "hia-safe-core-prove"
proof_empty: .byte 0
verified_build_mode: .asciz "hia-build-verified"
plan_build_mode: .asciz "--planned-layout"

write_owned:
 mov r12,rsi
 mov r13,rdx
write_owned_loop:
 test r13,r13
 jz write_owned_done
 mov edx,4096
 cmp r13,rdx
 cmovb rdx,r13
 mov rsi,r12
 push 1
 pop rdi
 push 1
 pop rax
 syscall
 cmp rax,-4
 je write_owned_loop
 test rax,rax
 jle io_failure
 cmp rax,rdx
 ja io_failure
 add r12,rax
 sub r13,rax
 jmp write_owned_loop
write_owned_done:
 ret
shared_build_mode:
 .asciz "hia-build-shared"
lower_nominal:
 mov rdi,r12
 mov rsi,[rbp+88]
 call nominal_lower_for_core
 test rdx,rdx
 jz io_failure
 cmp rdx,RAW_N
 ja capacity
 mov [rbp+LOWERED_CORE],rax
 mov [rbp+LOWERED_EXTENT],rdx
 mov rsi,rcx
 lea rdi,[rbp+NOMINAL_HASH]
 lea rbx,[rsi+64]
 cld
copy_digest:
 # The HIA report owner returns eight SHA-256 words in 64-bit slots.
 lodsq
 mov rdx,rax
 shr rdx,32
 jnz io_failure
 bswap eax
 stosd
 cmp rsi,rbx
 jb copy_digest
 mov QWORD PTR [rbp+NOMINAL_PRESENT],1
 # Retry independent Core admission in fresh, disjoint memory.
 mov rdi,r12
 mov rsi,[rbp+SOURCE_EXTENT]
 call release
 mov rdi,r13
 mov esi,CORE_N
 call release
 mov rsi,[rbp+SOURCE_EXTENT]
 call allocate
 mov r12,rax
 mov [rbp],rax
 mov rdi,rax
 mov rsi,[rbp+LOWERED_CORE]
 mov rcx,[rbp+LOWERED_EXTENT]
 mov [rbp+88],rcx
 cld
 rep movsb
 cmp QWORD PTR [rbp+PLAN_FD],0
 je allocate_lowered_core
 call capture_build_plan
allocate_lowered_core:
 mov esi,CORE_N
 call allocate
 mov r13,rax
 mov [rbp+8],rax
 mov rdi,r12
 mov esi,RAW_N
 call protect_readonly
 jmp check_core

frontend_arguments:
 mov rdi,r12
 mov esi,SOURCE_N
 mov rdx,[rbp+16]
 mov ecx,EVT_N
 mov r8,r13
 mov r9d,CORE_N
 ret
c_length:
 xor eax,eax
c_length_loop:
 cmp rax,rcx
 jae usage
 cmp BYTE PTR [rdi+rax],0
 je c_length_done
 inc rax
 jmp c_length_loop
c_length_done:
 ret
allocate:
 xor edi,edi
 push 3
 pop rdx
 push 34
 pop r10
 push -1
 pop r8
 xor r9d,r9d
 push 9
 pop rax
 syscall
 cmp rax,-4095
 jae io_failure
 ret
protect_readonly:
 push 1
 pop rdx
 jmp protect
protect_writable:
 push 3
 pop rdx
protect:
 push 10
 pop rax
 syscall
 test rax,rax
 jnz io_failure
 ret
release:
 push 11
 pop rax
 syscall
 test rax,rax
 jnz io_failure
 ret
byte_state:
 mov rdx,[rbp+24]
 mov ecx,CODE_N
 mov r8,[rbp+40]
 mov r9,[rbp+32]
 sub rsp,8
 call r14
 add rsp,8
 test rax,rax
 jnz native_status
 ret
require_native_zero:
 test rax,rax
 jnz native_status
 ret
native_status:
 mov rdx,rax
 shr rdx,32
 jnz io_failure
 mov edx,0xfffffffe
 cmp rax,rdx
 je capacity
 mov edx,0xfffffffd
 cmp rax,rdx
 je io_failure
 jmp invalid
source_stat_refused:
 cmp eax,4
 je source_read_failed
 cmp eax,2
 je source_stat_reason
 cmp eax,3
 jne io_failure
source_stat_reason:
 mov edx,[rbx+56]
 mov esi,2
 jmp report_source_error
source_read_failed:
 cmp QWORD PTR [rbp+120],0
 je io_failure
 mov esi,1
 xor edx,edx
 jmp report_source_error
source_size_changed:
 cmp QWORD PTR [rbp+120],0
 je capacity
 mov esi,3
 xor edx,edx
report_source_error:
 # The HIA report owner selects the public diagnostic from the observed file
 # operation and stat mode. Transport errors keep the internal I/O status.
 sub rsp,48
 movabs rax,0x3152454f49414948
 mov [rsp],rax
 mov [rsp+8],rsi
 mov [rsp+16],rdx
 mov esi,4096
 call allocate
 mov [rsp+24],rax
 mov rdi,rsp
 mov esi,24
 mov rdx,rax
 mov ecx,4096
 lea r8,[rsp+32]
 mov r9d,8
 call build_shared_report_start
 test rax,rax
 jz io_failure
 cmp rax,256
 ja io_failure
 mov rdx,rax
 mov rsi,[rsp+24]
write_source_diagnostic:
 mov eax,1
 mov edi,1
 syscall
 cmp rax,-4
 je write_source_diagnostic
 test rax,rax
 jle io_failure
 add rsi,rax
 sub rdx,rax
 jnz write_source_diagnostic
 jmp invalid
invalid:
 push 2
 pop rdi
 jmp exit
capacity:
 push 3
 pop rdi
 jmp exit
io_failure:
 push 4
 pop rdi
 jmp exit
usage:
 push 64
 pop rdi
exit:
 push 60
 pop rax
 syscall
 ud2

# Source selection and syntax stay in the HIA image. This carrier only gives
# it disjoint bounded views, copies successful Core bytes, and writes a
# bounded HIA-produced diagnostic. Each caller still performs Core admission.
.text
explicit_source_for_core:
 push rbx
 push rbp
 push r12
 push r13
 push r14
 push r15
 sub rsp,8
 mov r12,rdi
 mov r13,rsi
 xor edi,edi
 mov esi,16908288
 mov edx,3
 mov r10d,34
 mov r8,-1
 xor r9d,r9d
 mov eax,9
 syscall
 test rax,rax
 js explicit_source_transport_failure
 mov r14,rax
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov ecx,16777216
 lea r8,[r14+16777216]
 mov r9d,131072
 lea rax,[rip+explicit_source_input_start]
 call call_verified_component
 mov ebp,eax
 test eax,eax
 jz explicit_source_unchanged
 cmp eax,1
 je explicit_source_translated
 cmp eax,2
 jb explicit_source_transport_failure
 cmp eax,3
 ja explicit_source_transport_failure
 mov rdx,[r14+16777216]
 test rdx,rdx
 jz explicit_source_transport_failure
 cmp rdx,512
 ja explicit_source_transport_failure
 mov rsi,r14
explicit_source_diagnostic:
 mov edi,1
 mov eax,1
 syscall
 cmp rax,-4
 je explicit_source_diagnostic
 test rax,rax
 jle explicit_source_transport_failure
 add rsi,rax
 sub rdx,rax
 jnz explicit_source_diagnostic
 mov edi,ebp
 jmp explicit_source_exit
explicit_source_translated:
 mov rbx,[r14+16777216]
 test rbx,rbx
 jz explicit_source_transport_failure
 cmp rbx,8388608
 ja explicit_source_transport_failure
 mov rdi,r12
 mov rsi,r14
 mov rcx,rbx
 cld
 rep movsb
 jmp explicit_source_release
explicit_source_unchanged:
 mov rbx,r13
explicit_source_release:
 mov rdi,r14
 mov esi,16908288
 mov eax,11
 syscall
 test rax,rax
 jnz explicit_source_transport_failure
 mov rax,rbx
 add rsp,8
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbp
 pop rbx
 ret
explicit_source_transport_failure:
 mov edi,4
explicit_source_exit:
 mov eax,60
 syscall
 ud2
