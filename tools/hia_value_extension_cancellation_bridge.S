/* Fixed source-bound platform graph and owner. No request selects a target. */
.intel_syntax noprefix
.text
.global hia_value_extension_graph
.global hia_value_extension_owner
.global hia_value_extension_bridge_end
.type hia_value_extension_graph,@function
hia_value_extension_graph:
.Vx_graph_local:
 push rbx
 push r12
 push r13
 sub rsp,16
 test r8,r8
 jz .Vx_graph_bad
 cmp r9,1280
 jb .Vx_graph_bad
 test rdx,rdx
 jz .Vx_graph_bad
 cmp rcx,8192
 jb .Vx_graph_bad
 mov rax,0x3142415856414948
 cmp [r8+1200],rax
 jne .Vx_graph_bad
 cmp QWORD PTR [r8+1208],2
 jne .Vx_graph_bad
 lea rax,[rip+.Vx_graph_local]
 cmp [r8+1216],rax
 jne .Vx_graph_bad
 lea rax,[rip+.Vx_owner_local]
 cmp [r8+1224],rax
 jne .Vx_graph_bad
 cmp QWORD PTR [r8+1240],512
 jne .Vx_graph_bad
 mov rbx,[r8+1232]
 test rbx,rbx
 jz .Vx_graph_bad
 mov rax,0x3154435856414948
 cmp [rbx],rax
 jne .Vx_graph_bad
 cmp [rbx+8],rbx
 jne .Vx_graph_bad
 cmp QWORD PTR [rbx+24],2
 jne .Vx_graph_bad
 cmp QWORD PTR [rbx+48],256
 jne .Vx_graph_bad
 lea rax,[rip+.Vx_graph_local]
 cmp [rbx+64],rax
 jne .Vx_graph_bad
 lea rax,[rip+.Vx_owner_local]
 cmp [rbx+72],rax
 jne .Vx_graph_bad
 mov rax,[rbx+80]
 test rax,rax
 jz .Vx_graph_bad
 cmp [r8+1248],rax
 jne .Vx_graph_bad
 mov rax,[rbx+56]
 cmp [r8+1256],rax
 jne .Vx_graph_bad
 mov r12,[rbx+40]
 test r12,r12
 jz .Vx_graph_bad
 cmp [r12+16],r8
 jne .Vx_graph_bad
 cmp [r12+40],r9
 jne .Vx_graph_bad
 cmp QWORD PTR [r12+32],1
 jne .Vx_graph_bad
 mov rax,[rbx+16]
 cmp [r12+8],rax
 jne .Vx_graph_bad
 mov rax,[rbx+56]
 cmp [r12+152],rax
 jne .Vx_graph_bad
 cmp QWORD PTR [rbx+88],-1
 je .Vx_graph_bad
 cmp QWORD PTR [r8+1264],-1
 je .Vx_graph_bad
 mov r13,r8
 mov [rsp],rdx
.Vx_graph_active:
 mov rax,[rbx+88]
 cmp rax,-1
 je .Vx_graph_bad
 lea rdx,[rax+1]
 lock cmpxchg QWORD PTR [rbx+88],rdx
 jne .Vx_graph_active
 mov rdx,[rsp]
 inc QWORD PTR [r13+1264]
 mov rax,0x3232515642414948
 cmp [rdi],rax
 je .Vx_types
 mov rax,0x3931515642414948
 cmp [rdi],rax
 je .Vx_kernel
 mov rax,0x3032515642414948
 cmp [rdi],rax
 jne .Vx_old_collections
 cmp QWORD PTR [rdi+8],137
 je .Vx_metadata
 jmp .Vx_collections
.Vx_old_collections:
 mov rax,0x3731515642414948
 cmp [rdi],rax
 je .Vx_collections
 cmp QWORD PTR [rdi+8],124
 jb .Vx_platform
 cmp QWORD PTR [rdi+8],129
 ja .Vx_platform
.Vx_collections:
 call value_extension_collections_hole
 jmp .Vx_after_graph
.Vx_kernel:
 cmp QWORD PTR [rdi+104],0
 je .Vx_legacy_kernel
 cmp QWORD PTR [rdi+104],17
 je .Vx_types
 cmp QWORD PTR [rdi+104],22
 je .Vx_types
 call value_extension_protocol_hole
 jmp .Vx_after_graph
.Vx_types:
 call value_extension_types_hole
 jmp .Vx_after_graph
.Vx_legacy_kernel:
 call value_extension_kernel_hole
 jmp .Vx_after_graph
.Vx_metadata:
 call value_extension_metadata_hole
 jmp .Vx_after_graph
.Vx_platform:
 call value_extension_platform_hole
.Vx_after_graph:
 dec QWORD PTR [r13+1264]
 lock dec QWORD PTR [rbx+88]
 jmp .Vx_graph_done
.Vx_graph_bad:
 mov eax,0xfffffffd
.Vx_graph_done:
 add rsp,16
 pop r13
 pop r12
 pop rbx
 ret
.size hia_value_extension_graph,.-hia_value_extension_graph

.p2align 4
.type hia_value_extension_owner,@function
hia_value_extension_owner:
.Vx_owner_local:
 push rbx
 push rbp
 push r12
 push r13
 push r14
 push r15
 sub rsp,24
 mov r12,rdi
 mov r13,rsi
 mov r14,rdx
 mov r15,rcx
 mov rbx,r8
 mov rbp,r9
 test r12,r12
 jz .Vx_bad
 cmp r13,128
 jne .Vx_bad
 test r14,r14
 jz .Vx_bad
 mov rax,0x31514b5856414948
 cmp [r12],rax
 je .Vxi_begin
 cmp r15,512
 jne .Vx_bad
 test rbx,rbx
 jz .Vx_bad
 test r14,7
 jnz .Vx_bad
 test rbx,7
 jnz .Vx_bad
 mov rax,r12
 add rax,r13
 jc .Vx_bad
 mov [rsp],rax
 mov rax,r14
 add rax,r15
 jc .Vx_bad
 mov [rsp+8],rax
 mov rax,rbx
 add rax,rbp
 jc .Vx_bad
 mov [rsp+16],rax
 cmp r12,[rsp+8]
 jae .Vx_so
 cmp r14,[rsp]
 jb .Vx_bad
.Vx_so:
 cmp r12,[rsp+16]
 jae .Vx_sw
 cmp rbx,[rsp]
 jb .Vx_bad
.Vx_sw:
 cmp r14,[rsp+16]
 jae .Vx_ow
 cmp rbx,[rsp+8]
 jb .Vx_bad
.Vx_ow:
 mov rax,0x3151435056414948
 cmp [r12],rax
 je .Vx_pc_admit
 mov rax,0x3151303156414948
 cmp [r12],rax
 je .Vx_pc_admit
 mov rax,0x3146303156414948
 cmp [r12],rax
 je .Vx_pc_admit
 mov rax,0x3151444956414948
 cmp [r12],rax
 je .Vx_identity_request
 mov ecx,16
.Vx_reserved:
 cmp QWORD PTR [r12+rcx],0
 jne .Vx_bad
 add ecx,8
 cmp ecx,128
 jb .Vx_reserved
 mov rax,0x3151495856414948
 cmp [r12],rax
 jne .Vx_close
 cmp rbp,2048
 jne .Vx_bad
 cmp QWORD PTR [r12+8],0
 jne .Vx_bad
 mov [r14+384],r14
 mov [r14+392],rbx
 jmp .Vx_admitted
.Vx_close:
 mov rax,0x3151395856414948
 cmp [r12],rax
 je .Vx_identity_query
 mov rax,0x3151435856414948
 cmp [r12],rax
 jne .Vx_bad
 cmp rbp,512
 jne .Vx_bad
 cmp QWORD PTR [r12+8],1
 jb .Vx_bad
 cmp QWORD PTR [r12+8],2
 ja .Vx_bad
 mov rax,0x3154435856414948
 cmp [rbx],rax
 jne .Vx_bad
 cmp [rbx+8],rbx
 jne .Vx_bad
 mov [r14+384],rbx
 mov rax,[rbx+40]
 mov [r14+392],rax
 jmp .Vx_admitted
.Vx_pc_admit:
 cmp rbp,512
 jne .Vx_bad
 mov rax,0x3154435856414948
 cmp [rbx],rax
 jne .Vx_bad
 cmp [rbx+8],rbx
 jne .Vx_bad
 lea rax,[rip+.Vx_graph_local]
 cmp [rbx+64],rax
 jne .Vx_bad
 lea rax,[rip+.Vx_owner_local]
 cmp [rbx+72],rax
 jne .Vx_bad
 mov [r14+384],rbx
 mov rax,[rbx+40]
 mov [r14+392],rax
 jmp .Vx_admitted
.Vx_identity_query:
 cmp rbp,512
 jne .Vx_bad
 cmp QWORD PTR [r12+8],0
 jne .Vx_bad
 mov rax,0x3154435856414948
 cmp [rbx],rax
 jne .Vx_bad
 cmp [rbx+8],rbx
 jne .Vx_bad
 mov [r14+384],rbx
 mov rax,[rbx+40]
 mov [r14+392],rax
.Vx_admitted:
 lea rax,[rip+.Vx_owner_local]
 mov [r14+400],rax
 lea rax,[rip+.Vx_graph_local]
 mov [r14+408],rax
 mov QWORD PTR [r14+416],0
 mov QWORD PTR [r14+424],0
 mov QWORD PTR [r14+488],0
 lea rax,[rip+.Vx_pc_fixed]
 mov [r14+496],rax
 mov [r14+504],r14
 mov rax,0x3151395856414948
 cmp [r12],rax
 jne .Vx_loop
 lea rax,[rip+.Vx_identity_fixed]
 mov [r14+496],rax
.Vx_loop:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 call value_extension_owner_hole
 test eax,eax
 jz .Vx_policy_done
 cmp eax,8
 je .Vx_pc_lock
 cmp eax,9
 je .Vx_pc_unlock
 cmp eax,10
 je .Vx_pc_call
 cmp eax,5
 je .Vx_identity_drain
 cmp eax,6
 je .Vx_identity_lock
 cmp eax,7
 je .Vx_identity_unlock
 cmp eax,1
 je .Vx_system
 cmp eax,2
 je .Vx_lock
 cmp eax,3
 je .Vx_snapshot
 cmp eax,4
 je .Vx_unlock
 jmp .Vx_done
.Vx_policy_done:
 mov rax,0x3151495856414948
 cmp [r12],rax
 jne .Vx_policy_zero
 mov rax,0x3154435856414948
 cmp [r14],rax
 jne .Vx_policy_zero
 cmp QWORD PTR [r14+24],2
 jne .Vx_policy_zero
 mov rax,0x3150434449414948
 mov [r14+208],rax
 lea rax,[rip+.Vx_identity_fixed]
 mov [r14+216],rax
 mov rax,0x3250434350414948
 mov [r14+232],rax
 lea rax,[rip+.Vx_pc_fixed]
 mov [r14+256],rax
 mov rax,[r14+80]
 mov [r14+272],rax
.Vx_policy_zero:
 mov rax,0x3151303156414948
 cmp [r12],rax
 je .Vx_pc_cap_tail
 mov rax,0x3146303156414948
 cmp [r12],rax
 je .Vx_pc_rfq_tail
 mov rax,0x3151435056414948
 cmp [r12],rax
 je .Vx_pc_reply_tail
 xor eax,eax
 jmp .Vx_done
.Vx_pc_cap_tail:
 lea rdi,[r14+224]
 mov ecx,36
 jmp .Vx_pc_zero_tail
.Vx_pc_rfq_tail:
 lea rdi,[r14+160]
 mov ecx,44
 jmp .Vx_pc_zero_tail
.Vx_pc_reply_tail:
 lea rdi,[r14+216]
 mov ecx,37
.Vx_pc_zero_tail:
 xor eax,eax
 rep stosq
 jmp .Vx_done
.Vx_identity_request:
 cmp rbp,512
 jne .Vx_bad
 mov rax,0x3154435856414948
 cmp [rbx],rax
 jne .Vx_bad
 cmp [rbx+8],rbx
 jne .Vx_bad
 cmp QWORD PTR [rbx+24],2
 jne .Vx_bad
 lea rax,[rip+.Vx_graph_local]
 cmp [rbx+64],rax
 jne .Vx_bad
 lea rax,[rip+.Vx_owner_local]
 cmp [rbx+72],rax
 jne .Vx_bad
 mov rax,0x3150434449414948
 cmp [rbx+208],rax
 jne .Vx_bad
 lea rax,[rip+.Vx_identity_fixed]
 cmp [rbx+216],rax
 jne .Vx_bad
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 call .Vx_identity_fixed
 jmp .Vx_done
.Vx_identity_drain:
 sub rsp,640
 mov rdi,rsp
 xor eax,eax
 mov ecx,80
 rep stosq
 mov rax,0x3151444956414948
 mov [rsp],rax
 mov QWORD PTR [rsp+8],3
 mov rdi,rsp
 mov esi,128
 lea rdx,[rsp+128]
 mov ecx,512
 mov r8,rbx
 mov r9d,512
 call .Vx_identity_fixed
 mov [r14+416],rax
 lea rsi,[rsp+128]
 mov rdi,r14
 mov ecx,16
 rep movsq
 add rsp,640
 jmp .Vx_loop
.Vx_identity_lock:
 xor eax,eax
 mov edx,1
 lock cmpxchg QWORD PTR [rbx+128],rdx
 mov [r14+416],rax
 jmp .Vx_loop
.Vx_identity_unlock:
 lea rdi,[rbx+128]
 xor eax,eax
 xchg [rdi],rax
 mov eax,202
 mov esi,129
 mov edx,2147483647
 xor r10d,r10d
 xor r8d,r8d
 xor r9d,r9d
 syscall
 mov [r14+416],rax
 jmp .Vx_loop
.Vx_pc_lock:
 xor eax,eax
 mov edx,1
 lock cmpxchg QWORD PTR [rbx+296],rdx
 mov [r14+416],rax
 jmp .Vx_loop
.Vx_pc_unlock:
 lea rdi,[rbx+296]
 xor eax,eax
 xchg [rdi],rax
 mov eax,202
 mov esi,129
 mov edx,2147483647
 xor r10d,r10d
 xor r8d,r8d
 xor r9d,r9d
 syscall
 mov [r14+416],rax
 jmp .Vx_loop
.Vx_pc_call:
 cmp QWORD PTR [rbx+240],0
 je .Vx_bad
 cmp QWORD PTR [rbx+248],100683776
 jne .Vx_bad
 mov rax,[rbx+240]
 add rax,256
 jc .Vx_bad
 cmp [rbx+264],rax
 jne .Vx_bad
 cmp QWORD PTR [r14+344],12
 ja .Vx_bad
 sub rsp,64
 mov rdi,rsp
 xor eax,eax
 mov ecx,8
 rep stosq
 mov rax,0x3230514350414948
 mov [rsp],rax
 mov rax,[r14+344]
 mov [rsp+8],rax
 cmp QWORD PTR [r14+320],1
 je .Vx_pc_input_raw
 cmp QWORD PTR [r14+320],2
 jne .Vx_pc_native
 lea rsi,[r14+256]
 jmp .Vx_pc_raw_copy
.Vx_pc_input_raw:
 lea rsi,[r12+24]
.Vx_pc_raw_copy:
 lea rdi,[rsp+16]
 mov ecx,3
 rep movsq
.Vx_pc_native:
 mov rdi,rsp
 mov esi,64
 mov rdx,[rbx+240]
 add rdx,4096
 mov ecx,100679680
 mov r8,[rbx+264]
 mov r9d,256
 call .Vx_pc_fixed
 mov [r14+416],rax
 mov rsi,[rbx+240]
 add rsi,4096
 mov rdi,r14
 mov ecx,16
 rep movsq
 add rsp,64
 jmp .Vx_loop
.Vx_system:
 mov rax,[r14+432]
 mov rdi,[r14+440]
 mov rsi,[r14+448]
 mov rdx,[r14+456]
 mov r10,[r14+464]
 mov r8,[r14+472]
 mov r9,[r14+480]
 syscall
 mov [r14+416],rax
 jmp .Vx_loop
.Vx_lock:
 mov r10,[r14+392]
 xor eax,eax
 mov edx,1
 lock cmpxchg [r10+32],rdx
 mov [r14+416],rax
 jmp .Vx_loop
.Vx_snapshot:
 mov r10,[r14+392]
 mov rax,[r10]
 mov [r14+128],rax
 mov rax,[r10+8]
 mov [r14+136],rax
 mov rax,[r10+24]
 mov [r14+144],rax
 mov rax,[r10+16]
 mov [r14+152],rax
 mov rax,[r10+40]
 mov [r14+160],rax
 mov rax,[r10+152]
 mov [r14+168],rax
 mov rax,[r10+120]
 mov [r14+176],rax
 mov r10,[r14+152]
 test r10,r10
 jz .Vx_snap_empty
 cmp QWORD PTR [r14+160],1280
 jb .Vx_snap_empty
 mov ecx,0
.Vx_snap_words:
 mov rax,[r10+rcx+1200]
 mov [r14+rcx+184],rax
 add ecx,8
 cmp ecx,80
 jb .Vx_snap_words
 jmp .Vx_loop
.Vx_snap_empty:
 mov ecx,0
.Vx_empty_words:
 mov QWORD PTR [r14+rcx+184],0
 add ecx,8
 cmp ecx,80
 jb .Vx_empty_words
 jmp .Vx_loop
.Vx_unlock:
 mov rdi,[r14+392]
 add rdi,32
 xor eax,eax
 xchg [rdi],rax
 mov eax,202
 mov esi,129
 mov edx,2147483647
 xor r10d,r10d
 xor r8d,r8d
 xor r9d,r9d
 syscall
 mov [r14+416],rax
 jmp .Vx_loop

.Vxi_begin:
 cmp r15,128
 jne .Vx_bad
 test rbx,rbx
 jz .Vx_bad
 test rbx,7
 jnz .Vx_bad
 cmp rbp,3932160
 jne .Vx_bad
 mov rax,r12
 add rax,128
 jc .Vx_bad
 mov [rsp],rax
 mov rax,r14
 add rax,128
 jc .Vx_bad
 mov [rsp+8],rax
 mov rax,rbx
 add rax,3932160
 jc .Vx_bad
 mov [rsp+16],rax
 cmp r12,[rsp+8]
 jae .Vxi_so
 cmp r14,[rsp]
 jb .Vx_bad
.Vxi_so:
 cmp r12,[rsp+16]
 jae .Vxi_sw
 cmp rbx,[rsp]
 jb .Vx_bad
.Vxi_sw:
 cmp r14,[rsp+16]
 jae .Vxi_ow
 cmp rbx,[rsp+8]
 jb .Vx_bad
.Vxi_ow:
 mov rax,0x31434b4956414948
 cmp [rbx],rax
 jne .Vx_bad
 cmp [rbx+8],rbx
 jne .Vx_bad
 cmp QWORD PTR [rbx+16],3932160
 jne .Vx_bad
 cmp QWORD PTR [rbx+64],0
 je .Vx_bad
 mov r10,[rbx+24]
 test r10,r10
 jz .Vx_bad
 test r10,7
 jnz .Vx_bad
 mov rax,0x3154435856414948
 cmp [r10],rax
 jne .Vx_bad
 cmp [r10+8],r10
 jne .Vx_bad
 cmp QWORD PTR [r10+24],2
 jne .Vx_bad
 cmp QWORD PTR [r10+48],256
 jne .Vx_bad
 lea rax,[rip+.Vx_graph_local]
 cmp [r10+64],rax
 jne .Vx_bad
 lea rax,[rip+.Vx_owner_local]
 cmp [r10+72],rax
 jne .Vx_bad
 mov rax,[r10+80]
 test rax,rax
 jz .Vx_bad
 cmp [rbx+32],rax
 jne .Vx_bad
 mov rax,[r10+32]
 cmp [rbx+48],rax
 jne .Vx_bad
 mov rax,[r10+56]
 test rax,rax
 jz .Vx_bad
 cmp [rbx+56],rax
 jne .Vx_bad
 mov r11,[r10+40]
 test r11,r11
 jz .Vx_bad
 cmp [rbx+40],r11
 jne .Vx_bad
 cmp [r11+152],rax
 jne .Vx_bad
 mov rax,0x3130435642414948
 cmp [r11],rax
 jne .Vx_bad
 mov eax,39
 syscall
 cmp [r10+16],rax
 jne .Vx_bad
 mov r11,[r10+40]
 cmp [r11+8],rax
 jne .Vx_bad
.Vxi_active:
 mov rax,[r10+88]
 cmp rax,-1
 je .Vx_bad
 lea rdx,[rax+1]
 lock cmpxchg QWORD PTR [r10+88],rdx
 jne .Vxi_active
 cmp QWORD PTR [r10+24],2
 jne .Vxi_inactive
 mov [rsp],r10
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 cmp QWORD PTR [r12+120],1
 je .Vxi_general
 call value_extension_intrinsic_hole
 jmp .Vxi_complete
.Vxi_general:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 call value_extension_general_hole
 cmp eax,16
 je .Vxi_calls
 cmp eax,17
 je .Vxi_sets
 cmp eax,18
 je .Vxi_errors
 cmp eax,19
 je .Vxi_objects
 jmp .Vxi_complete
.Vxi_calls:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 call value_extension_calls_hole
 jmp .Vxi_step
.Vxi_sets:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 call value_extension_sets_hole
 jmp .Vxi_step
.Vxi_errors:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 call value_extension_errors_hole
 jmp .Vxi_step
.Vxi_objects:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 call value_extension_object_protocol_hole
 cmp eax,20
 je .Vxi_identity
 cmp eax,21
 je .Vxi_provider
 cmp eax,22
 je .Vxi_identity_wait
 cmp eax,23
 je .Vxi_cancellation
 jmp .Vxi_step
.Vxi_cancellation:
 lea rdi,[rbx+1179648]
 mov esi,128
 lea rdx,[rbx+1310720]
 mov ecx,512
 mov r8,[rbx+24]
 mov r9d,512
 call .Vx_owner_local
 mov [rbx+1120],rax
 jmp .Vxi_objects
.Vxi_identity:
 lea rdi,[rbx+1179648]
 mov esi,128
 lea rdx,[rbx+1310720]
 mov ecx,512
 mov r8,[rbx+24]
 mov r9d,512
 call .Vx_identity_fixed
 mov [rbx+1120],rax
 jmp .Vxi_objects
.Vxi_provider:
 mov r10,[rbx+40]
 mov r11,[r10+224]
 test r11,r11
 jz .Vxi_provider_bad
 mov r8,[r10+232]
 test r8,r8
 jz .Vxi_provider_bad
 test r8,7
 jnz .Vxi_provider_bad
 cmp QWORD PTR [r10+240],512
 jne .Vxi_provider_bad
 mov rax,0x3258435246414948
 cmp [r8],rax
 jne .Vxi_provider_bad
 cmp [r8+16],r8
 jne .Vxi_provider_bad
 cmp [r8+24],r11
 jne .Vxi_provider_bad
 mov rax,[r10+248]
 test rax,rax
 jz .Vxi_provider_bad
 cmp [r8+80],rax
 jne .Vxi_provider_bad
 mov rax,[r10+8]
 cmp [r8+8],rax
 jne .Vxi_provider_bad
 lea rdi,[rbx+1179648]
 mov esi,128
 lea rdx,[rbx+1310720]
 mov ecx,160
 mov r9d,512
 call r11
 mov [rbx+1120],rax
 jmp .Vxi_objects
.Vxi_provider_bad:
 mov eax,0xfffffffd
 mov [rbx+1120],rax
 jmp .Vxi_objects
.Vxi_identity_wait:
 mov eax,35
 lea rdi,[rbx+1136]
 xor esi,esi
 syscall
 mov [rbx+1120],rax
 jmp .Vxi_objects
.Vxi_step:
 test eax,eax
 jz .Vxi_general
 cmp eax,1
 jne .Vxi_complete
 xor eax,eax
.Vxi_complete:
 mov r10,[rsp]
 lock dec QWORD PTR [r10+88]
 jmp .Vx_done
.Vxi_inactive:
 lock dec QWORD PTR [r10+88]
 jmp .Vx_bad

.Vx_bad:
 mov eax,0xfffffffd
.Vx_done:
 add rsp,24
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbp
 pop rbx
 ret
.size hia_value_extension_owner,.-hia_value_extension_owner
.Vx_identity_fixed:
 jmp value_extension_identity_hole
# Public cancellation lifecycle over fixed HIA handles and real Future token kernel.
# The source request carries only an operation and opaque registered capability.
# All policy and registry decisions are HIA; this prefix supplies fixed roles.
.intel_syntax noprefix
.text
.type .Vx_pc_fixed,@function
.Vx_pc_fixed:
 push rbx
 push rbp
 push r12
 push r13
 push r14
 push r15
 sub rsp,8
 mov r12,rdi
 mov r15,rsi
 mov r13,rdx
 mov rbp,rcx
 mov r14,r8
 mov rbx,r9
 # Reject null, undersized, wrapping and overlapping views before any write.
 test r12,r12
 jz .Lpublic_bad
 test r13,r13
 jz .Lpublic_bad
 test r14,r14
 jz .Lpublic_bad
 cmp r15,64
 jne .Lpublic_bad
 cmp rbp,100679680
 jb .Lpublic_bad
 cmp rbx,256
 jb .Lpublic_bad
 test r14b,7
 jnz .Lpublic_bad
 mov rax,r12
 add rax,r15
 jc .Lpublic_bad
 mov rdx,r13
 add rdx,rbp
 jc .Lpublic_bad
 mov rcx,r14
 add rcx,rbx
 jc .Lpublic_bad
 cmp rax,r13
 jbe .Lpublic_so_ok
 cmp rdx,r12
 ja .Lpublic_bad
.Lpublic_so_ok:
 cmp rax,r14
 jbe .Lpublic_sw_ok
 cmp rcx,r12
 ja .Lpublic_bad
.Lpublic_sw_ok:
 cmp rdx,r14
 jbe .Lpublic_ow_ok
 cmp rcx,r13
 ja .Lpublic_bad
.Lpublic_ow_ok:
 mov qword ptr [r13+256],0
.Lpublic_loop:
 mov rdi,r12
 mov rsi,r15
 mov rdx,r13
 mov rcx,rbp
 mov r8,r14
 mov r9,rbx
 .byte 0xe8
public_policy_hole:
 .long 0
 test eax,eax
 je .Lpublic_return
 cmp eax,10
 je .Lpublic_loop
 cmp eax,12
 jne .Lpublic_return
 lea rdi,[r13+4096]
 mov rsi,[r13]
 lea rdx,[r13+16384]
 mov ecx,100663296
 mov r8,r14
 mov r9,rbx
 call pc_handles_entry
 mov [r13+384],rax
 jmp .Lpublic_loop
.Lpublic_bad:
 mov eax,0xfffffffd
.Lpublic_return:
 add rsp,8
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbp
 pop rbx
 ret
.size .Vx_pc_fixed,.-.Vx_pc_fixed

.type pc_effects_entry,@function
pc_effects_entry:
 push rbx
 push rbp
 push r12
 push r13
 push r14
 push r15
 sub rsp,8
 mov r12,rdi
 mov r15,rsi
 mov r13,rdx
 mov rbp,rcx
 mov r14,r8
 mov rbx,r9
 cmp r15,256
 jne .Leffects_bad
 cmp rbp,8192
 jb .Leffects_bad
 cmp rbx,512
 jb .Leffects_bad
 mov qword ptr [r13+256],0
.Leffects_loop:
 mov rdi,r12
 mov rsi,r15
 mov rdx,r13
 mov rcx,rbp
 mov r8,r14
 mov r9,rbx
 .byte 0xe8
effects_policy_hole:
 .long 0
 cmp eax,12
 jne .Leffects_return
 lea rdi,[r13+2048]
 mov esi,64
 lea rdx,[r13+4096]
 mov ecx,512
 mov r8,r14
 mov r9,rbx
 call pc_kernel_entry
 mov [r13+384],rax
 jmp .Leffects_loop
.Leffects_bad:
 mov eax,0xfffffffd
.Leffects_return:
 add rsp,8
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbp
 pop rbx
 ret
.size pc_effects_entry,.-pc_effects_entry

# Owned runtime and lease references. All lifecycle decisions are HIA.
.intel_syntax noprefix
.text
.type pc_handles_entry,@function
pc_handles_entry:
 push rbx
 push rbp
 push r12
 push r13
 push r14
 push r15
 sub rsp,152
 mov r12,rdi
 mov r15,rsi
 mov r13,rdx
 mov rbp,rcx
 mov r14,r8
 mov rbx,r9
 cmp rbp,100663296
 jb .Lhandles_bad
 cmp rbx,256
 jb .Lhandles_bad
 mov qword ptr [r13+128],0
 mov qword ptr [rsp],0
 mov [rsp+8],r14
 mov [rsp+16],r12
 mov [rsp+24],r13
.Lhandles_loop:
 mov rdi,r12
 mov rsi,r15
 mov rdx,r13
 mov rcx,rbp
 mov r8,r14
 mov r9,rbx
 .byte 0xe8
 handles_policy_hole:
 .long 0
 test eax,eax
 je .Lhandles_return
 cmp eax,10
 je .Lhandles_loop
 cmp eax,1
 je .Lhandles_syscall
 cmp eax,2
 je .Lhandles_cas
 cmp eax,3
 je .Lhandles_exchange
 cmp eax,4
 je .Lhandles_address
 cmp eax,6
 je .Lhandles_allocate
 cmp eax,7
 je .Lhandles_free
 cmp eax,8
 je .Lhandles_copy
 cmp eax,12
 jne .Lhandles_return
 xor ecx,ecx
.Lhandles_role_translate:
 mov rax,[r13+rcx*8]
 cmp rax,3
 ja .Lhandles_bad
 mov rdx,[r13+8+rcx*8]
 add rdx,[rsp+rax*8]
 mov [rsp+88+rcx*8],rdx
 add ecx,3
 cmp ecx,9
 jb .Lhandles_role_translate
 mov rdi,[rsp+88]
 mov rsi,[r13+16]
 mov rdx,[rsp+112]
 mov rcx,[r13+40]
 mov r8,[rsp+136]
 mov r9,[r13+64]
 call pc_effects_entry
 jmp .Lhandles_feedback
.Lhandles_syscall:
 mov r10,[r13+8]
 xor ecx,ecx
.Lhandles_translate:
 mov rax,[r13+16+rcx*8]
 mov r11,r10
 and r11d,3
 add rax,[rsp+r11*8]
 mov [rsp+32+rcx*8],rax
 shr r10,2
 inc ecx
 cmp ecx,6
 jb .Lhandles_translate
 mov rdi,[rsp+32]
 mov rsi,[rsp+40]
 mov rdx,[rsp+48]
 mov r10,[rsp+56]
 mov r8,[rsp+64]
 mov r9,[rsp+72]
 mov rax,[r13]
 syscall
 jmp .Lhandles_feedback
.Lhandles_cas:
 mov rdx,[r13]
 add rdx,r14
 mov eax,[r13+8]
 mov ecx,[r13+16]
 lock cmpxchg dword ptr [rdx],ecx
 jmp .Lhandles_feedback
.Lhandles_exchange:
 mov rdx,[r13]
 add rdx,r14
 mov eax,[r13+8]
 xchg dword ptr [rdx],eax
 jmp .Lhandles_feedback
.Lhandles_address:
 mov rax,[r13]
 add rax,r13
 jmp .Lhandles_feedback
.Lhandles_allocate:
 mov rdi,[r13]
 call public_malloc
 jmp .Lhandles_feedback
.Lhandles_free:
 mov rdi,[r13]
 call public_deallocate
 xor eax,eax
 jmp .Lhandles_feedback
.Lhandles_copy:
 mov rax,[r13]
 cmp rax,3
 ja .Lhandles_bad
 mov rsi,[r13+8]
 add rsi,[rsp+rax*8]
 mov rax,[r13+16]
 cmp rax,3
 ja .Lhandles_bad
 mov rdi,[r13+24]
 add rdi,[rsp+rax*8]
 mov rcx,[r13+32]
 cld
 rep movsb
 xor eax,eax
.Lhandles_feedback:
 mov [r13+376],rax
 jmp .Lhandles_loop
.Lhandles_bad:
 mov eax,0xfffffffd
.Lhandles_return:
 add rsp,152
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbp
 pop rbx
 ret
.size pc_handles_entry,.-pc_handles_entry


# Fixed Future host facts: syscall, atomic lock word, native node allocation,
# fixed-size metadata copy, and the actual callback selected by the HIA owner.
.intel_syntax noprefix
.text
.type pc_kernel_entry,@function
pc_kernel_entry:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp,136
    mov r12,rdi
    mov r15,rsi
    mov r13,rdx
    mov rbp,rcx
    mov r14,r8
    mov rbx,r9
    cmp rbp,512
    jb .Lkernel_bad
    mov qword ptr [r13+64],0
    mov qword ptr [rsp],0
    mov [rsp+8],r14
    mov [rsp+16],r12
    mov [rsp+24],r13
.Lkernel_loop:
    mov rdi,r12
    mov rsi,r15
    mov rdx,r13
    mov rcx,rbp
    mov r8,r14
    mov r9,rbx
    .byte 0xe8
kernel_policy_hole:
    .long 0
    test eax,eax
    je .Lkernel_done
    cmp eax,10
    je .Lkernel_loop
    cmp eax,1
    je .Lkernel_syscall
    cmp eax,2
    je .Lkernel_cas
    cmp eax,3
    je .Lkernel_exchange
    cmp eax,4
    je .Lkernel_read_node
    cmp eax,5
    je .Lkernel_write_node
    cmp eax,6
    je .Lkernel_allocate
    cmp eax,7
    je .Lkernel_free
    cmp eax,8
    je .Lkernel_callback
    cmp eax,9
    je .Lkernel_drop
.Lkernel_bad:
    mov eax,0xfffffffd
    jmp .Lkernel_return
.Lkernel_syscall:
    mov r10,[r13+8]
    xor ecx,ecx
.Lkernel_translate:
    mov rax,[r13+16+rcx*8]
    mov r11,r10
    and r11d,3
    add rax,[rsp+r11*8]
    mov [rsp+32+rcx*8],rax
    shr r10,2
    inc ecx
    cmp ecx,6
    jb .Lkernel_translate
    mov rdi,[rsp+32]
    mov rsi,[rsp+40]
    mov rdx,[rsp+48]
    mov r10,[rsp+56]
    mov r8,[rsp+64]
    mov r9,[rsp+72]
    mov rax,[r13]
    syscall
    jmp .Lkernel_feedback
.Lkernel_cas:
    mov rdx,[r13]
    cmp rdx,128
    je .Lkernel_atomic_ok
    cmp rdx,132
    jne .Lkernel_bad
.Lkernel_atomic_ok:
    add rdx,r14
    mov eax,[r13+8]
    mov ecx,[r13+16]
    lock cmpxchg dword ptr [rdx],ecx
    jmp .Lkernel_feedback
.Lkernel_exchange:
    mov rdx,[r13]
    cmp rdx,128
    je .Lkernel_exchange_ok
    cmp rdx,132
    jne .Lkernel_bad
.Lkernel_exchange_ok:
    add rdx,r14
    mov eax,[r13+8]
    xchg dword ptr [rdx],eax
    jmp .Lkernel_feedback
.Lkernel_read_node:
    mov rsi,[r13]
    lea rdi,[r13+256]
    mov ecx,8
    cld
    rep movsq
    xor eax,eax
    jmp .Lkernel_feedback
.Lkernel_write_node:
    mov rdi,[r13]
    lea rsi,[r13+256]
    mov ecx,8
    cld
    rep movsq
    xor eax,eax
    jmp .Lkernel_feedback
.Lkernel_allocate:
    mov edi,64
    call public_malloc
    jmp .Lkernel_feedback
.Lkernel_free:
    mov rdi,[r13]
    call public_deallocate
    xor eax,eax
    jmp .Lkernel_feedback
.Lkernel_callback:
    mov r11,[r13]
    mov rdi,r14
    mov rsi,[r13+8]
    call r11
    jmp .Lkernel_feedback
.Lkernel_drop:
    mov r11,[r13]
    mov rdi,[r13+8]
    call r11
.Lkernel_feedback:
    mov [r13+448],rax
    jmp .Lkernel_loop
.Lkernel_done:
    mov eax,[r13+8]
.Lkernel_return:
    add rsp,136
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.size pc_kernel_entry, .-pc_kernel_entry


# Closed allocation adapter copied from the qualified public Future role.

# SysV malloc(size)->pointer or NULL, free(owned_pointer)->void.
# No caller-selected callbacks, libc imports or fixed aggregate byte quota.
# Only pointers minted here and retained by the HIA registry may reach free.
.intel_syntax noprefix
.text

.type public_malloc,@function
public_malloc:
    push rbx
    mov rbx,rdi
    mov rsi,rdi
    add rsi,32
    jc .La_alloc_fail
    xor edi,edi
    mov edx,3
    mov r10d,34
    mov r8,-1
    xor r9d,r9d
    mov eax,9
    syscall
    cmp rax,-4095
    jae .La_alloc_fail
    mov r10,0x314c414b4e414948
    mov [rax],r10
    lea rcx,[rbx+32]
    mov [rax+8],rcx
    mov [rax+16],rbx
    not rbx
    mov [rax+24],rbx
    add rax,32
    pop rbx
    ret
.La_alloc_fail:
    xor eax,eax
    pop rbx
    ret
.size public_malloc,.-public_malloc


.type public_deallocate,@function
public_deallocate:
    test rdi,rdi
    je .La_free_done
    test dil,15
    jne .La_invalid
    cmp rdi,32
    jb .La_invalid
    sub rdi,32
    mov rax,0x314c414b4e414948
    cmp [rdi],rax
    jne .La_invalid
    mov rsi,[rdi+8]
    mov rdx,[rdi+16]
    mov rcx,rdx
    not rcx
    cmp [rdi+24],rcx
    jne .La_invalid
    add rdx,32
    jc .La_invalid
    cmp rdx,rsi
    jne .La_invalid
    mov eax,11
    syscall
    test rax,rax
    jne .La_invalid
.La_free_done:
    ret
.La_invalid:
    ud2
.size public_deallocate,.-public_deallocate





hia_value_extension_bridge_end:
.section .note.GNU-stack,"",@progbits
