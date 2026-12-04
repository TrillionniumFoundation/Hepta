.intel_syntax noprefix
.text
.equ RAW_N,8388608
.equ SOURCE_N,41943040
.equ CORE_N,67108864
.equ CANON_N,16777216
.equ CANON_MAP,16781312
.ifdef HIA_VERIFIED_PUBLISH
.global nominal_publish
/* Only the in-process Core verifier calls this entry. There is no framed
   external entry which could substitute bytes or their source identity. */
nominal_publish:
 mov r12,rdi
 mov r13,rsi
 mov r14,rdx
 mov r15,rcx
 mov esi,16384
 call allocate
 mov rbp,rax
 mov [rbp+160],r13
 mov [rbp+168],r14
 mov [rbp+176],r15
 lea rax,[rip+publish_frontend_start]
 mov [rbp+320],rax
 lea rax,[rip+publish_program_start]
 mov [rbp+336],rax
 lea rax,[rip+publish_policy_start]
 mov [rbp+344],rax
.else
.global _start
_start:
 cmp QWORD PTR [rsp],2
 jne usage
 mov r12,[rsp+16]
 mov esi,16384
 call allocate
 mov rbp,rax
 .byte 0x48,0x8d,0x05
core_address_hole: .long 0
 mov [rbp+328],rax
 .byte 0x48,0x8d,0x05
front_address_hole: .long 0
 mov [rbp+320],rax
 .byte 0x48,0x8d,0x05
owner_address_hole: .long 0
 mov [rbp+336],rax
 .byte 0x48,0x8d,0x05
publication_address_hole: .long 0
 mov [rbp+344],rax
.endif
 mov esi,270336
 call allocate
 mov [rbp],rax
 mov rbx,rax
 mov rdi,r12
 call c_length
 mov [rbp+360],rax
 mov [rbx+8],rax
 movabs rax,3544411325348268360
 mov [rbx],rax
 lea rdi,[rbx+48]
 mov rsi,r12
 mov rcx,[rbp+360]
 cld
 rep movsb
 mov rdi,rbx
 add rdi,[rbp+360]
 add rdi,48
 mov esi,4096
 mov eax,79
 syscall
 mov [rbx+24],rax
 xor ecx,ecx
 test rax,rax
 js cwd_ready
 jz io_failure
 cmp rax,4096
 ja io_failure
 lea rcx,[rax-1]
cwd_ready:
 mov [rbx+32],rcx
 add rcx,[rbp+360]
 add rcx,48
 mov [rbp+8],rcx
 mov rdi,rbx
 mov esi,270336
 call readonly
 mov rdi,rbx
 mov rsi,[rbp+8]
 lea rdx,[rbp+768]
 mov ecx,8
 lea r8,[rbp+776]
 mov r9d,8
 call QWORD PTR [rbp+336]
 test rax,rax
 jnz HIA_status
 mov esi,262144
 call allocate
 mov [rbp+16],rax
 mov esi,1048576
 call allocate
 mov [rbp+32],rax
 mov rdi,[rbp]
 mov rsi,[rbp+8]
 mov rdx,[rbp+16]
 mov ecx,262144
 mov r8,[rbp+32]
 mov r9d,1048576
 call QWORD PTR [rbp+320]
 test rax,rax
 jz io_failure
 cmp rax,4095
 ja io_failure
 mov [rbp+24],rax
 mov rdi,[rbp+16]
 mov esi,262144
 call readonly
 mov rdi,[rbp]
 mov esi,270336
 call release
 mov rdi,[rbp+32]
 mov esi,1048576
 call release
.ifdef HIA_VERIFIED_PUBLISH
 mov rax,[rbp+168]
 mov [rbp+72],rax
 mov esi,CANON_MAP
 call allocate
 mov [rbp+64],rax
 lea rdi,[rax+4096]
 mov rsi,[rbp+160]
 mov rcx,[rbp+72]
 cld
 rep movsb
.else
 mov esi,SOURCE_N
 call allocate
 mov [rbp+40],rax
 mov esi,CORE_N
 call allocate
 mov [rbp+56],rax
 mov esi,CANON_MAP
 call allocate
 mov [rbp+64],rax
 mov esi,4096
 call allocate
 mov [rbp+80],rax
 movabs rdx,3544411312715024712
 mov [rax],rdx
read_input:
 xor edi,edi
 mov rsi,[rbp+40]
 add rsi,[rbp+48]
 mov edx,RAW_N+1
 sub rdx,[rbp+48]
 xor eax,eax
 syscall
 cmp rax,-4
 je read_input
 test rax,rax
 js io_failure
 jz input_complete
 cmp rax,rdx
 ja io_failure
 add [rbp+48],rax
 cmp QWORD PTR [rbp+48],RAW_N
 ja capacity
 jmp read_input
input_complete:
 mov rdi,[rbp+40]
 mov esi,RAW_N
 call readonly
 mov rdi,[rbp+40]
 mov rsi,[rbp+48]
 mov rdx,[rbp+56]
 mov ecx,CORE_N
 lea r8,[rdi+RAW_N]
 mov r9d,33554432
 call QWORD PTR [rbp+328]
 mov rbx,[rbp+80]
 mov [rbx+8],rax
 mov rdi,[rbp+56]
 mov esi,CORE_N
 call release
 mov r8,[rbp+40]
 add r8,RAW_N
 mov QWORD PTR [r8+48],262144
 mov QWORD PTR [r8+56],64
 mov rdi,[rbp+40]
 mov rsi,[rbp+48]
 mov rdx,[rbp+64]
 add rdx,4096
 mov ecx,CANON_N
 mov r9d,33554432
 call QWORD PTR [rbp+320]
 mov rbx,[rbp+80]
 mov [rbx+16],rax
 mov rax,[rbp+48]
 mov [rbx+24],rax
 mov rdi,rbx
 mov esi,4096
 call readonly
 mov rdi,[rbp+80]
 mov esi,32
 lea rdx,[rbp+768]
 mov ecx,8
 lea r8,[rbp+776]
 mov r9d,8
 call QWORD PTR [rbp+336]
 test rax,rax
 jnz HIA_status
 mov rbx,[rbp+80]
 mov rax,[rbx+16]
 mov [rbp+72],rax
 mov rdi,rbx
 mov esi,4096
 call release
 mov rdi,[rbp+40]
 mov esi,SOURCE_N
 call release
.endif
 mov rdi,[rbp+64]
 mov esi,CANON_MAP
 call readonly
.ifdef HIA_VERIFIED_PUBLISH
 call observe_destination
.endif
 mov esi,4096
 call allocate
 mov [rbp+88],rax
 mov esi,4096
 call allocate
 mov [rbp+96],rax
 lea rdi,[rip+sha_initialize]
 mov esi,1
 call hash_arguments
 call QWORD PTR [rbp+336]
 test rax,rax
 jnz io_failure
 # Mechanical bounded copies retain the original SHA packet <=8MiB+1.
 mov esi,8392704
 call allocate
 mov [rbp+136],rax
hash_copy_next:
 mov rax,[rbp+72]
 sub rax,[rbp+144]
 mov edx,8388608
 cmp rax,rdx
 cmova rax,rdx
 mov [rbp+152],rax
 mov rdi,[rbp+136]
 mov BYTE PTR [rdi+4095],1
 add rdi,4096
 mov rsi,[rbp+64]
 add rsi,4096
 add rsi,[rbp+144]
 mov rcx,rax
 cld
 rep movsb
 mov rdi,[rbp+136]
 mov esi,8392704
 call readonly
 mov rdi,[rbp+136]
 add rdi,4095
 mov rsi,[rbp+152]
 inc rsi
 call hash_arguments
 call QWORD PTR [rbp+336]
 test rax,rax
 jnz io_failure
 mov rax,[rbp+152]
 add [rbp+144],rax
 mov rdi,[rbp+136]
 mov esi,8392704
 mov edx,3
 call protect
 mov rax,[rbp+144]
 cmp rax,[rbp+72]
 jb hash_copy_next
 mov rdi,[rbp+136]
 mov esi,8392704
 call release
 lea rdi,[rip+sha_finalize]
 mov esi,1
 call hash_arguments
 call QWORD PTR [rbp+336]
 cmp rax,32
 jne io_failure
 mov rdi,[rbp+96]
 mov esi,4096
 call readonly
 mov esi,8192
 call allocate
 mov [rbp+104],rax
 mov rbx,rax
 movabs rdx,3544423407342930248
 mov [rbx],rdx
 mov QWORD PTR [rbx+8],1
 mov rax,[rbp+72]
 mov [rbx+16],rax
 mov rax,[rbp+24]
 mov [rbx+24],rax
 lea rdi,[rbx+32]
 mov rsi,[rbp+96]
 mov ecx,32
 cld
 rep movsb
 lea rdi,[rbx+80]
 mov rsi,[rbp+16]
 mov rcx,[rbp+24]
 rep movsb
.ifdef HIA_VERIFIED_PUBLISH
 mov rsi,[rbp+176]
 test rsi,rsi
 jz report_frame_ready
 mov QWORD PTR [rbx+8],2
 /* Native SHA presents eight zero-extended, big-endian numeric words. */
 mov ecx,8
source_hash_word:
 lodsq
 bswap eax
 stosd
 loop source_hash_word
 mov QWORD PTR [rbp+184],32
report_frame_ready:
.endif
 mov rdi,rbx
 mov esi,8192
 call readonly
 mov rdi,[rbp+88]
 mov esi,4096
 call release
 mov rdi,[rbp+96]
 mov esi,4096
 call release
 mov esi,262144
 call allocate
 mov [rbp+112],rax
 mov esi,32768
 call allocate
 mov [rbp+128],rax
 mov rdi,[rbp+104]
 mov rsi,[rbp+24]
 add rsi,80
.ifdef HIA_VERIFIED_PUBLISH
 add rsi,[rbp+184]
.endif
 mov rdx,[rbp+112]
 mov ecx,262144
 mov r8,[rbp+128]
 mov r9d,32768
 call QWORD PTR [rbp+336]
 test rax,rax
 jz io_failure
 cmp rax,262144
 ja io_failure
 mov [rbp+120],rax
 mov rdi,[rbp+112]
 mov esi,262144
 call readonly
 mov rdi,[rbp+104]
 mov esi,8192
 call release
 mov rdi,[rbp+128]
 mov esi,32768
 call release
 # Same opaque ABI for parent creation and then exact byte publication.
 mov rax,[rbp+16]
 mov [rbp+256],rax
 mov rax,[rbp+24]
 mov [rbp+264],rax
 mov rax,[rbp+336]
 mov [rbp+352],rax
 movabs r12,3544406867423873352
 call effect_allocate
 call effect_loop
 call effect_release
 mov rax,[rbp+64]
 add rax,4096
 mov [rbp+256],rax
 mov rax,[rbp+72]
 mov [rbp+264],rax
 mov rax,[rbp+344]
 mov [rbp+352],rax
 movabs r12,3544406931680610632
 call effect_allocate
 mov rbx,[rbp+288]
 mov rax,[rbp+24]
 mov [rbx+40],rax
 mov rax,[rbp+72]
 mov [rbx+48],rax
 mov rdi,[rbp+272]
 add rdi,4096
 mov rsi,[rbp+16]
 mov rcx,[rbp+24]
 inc rcx
 cld
 rep movsb
 call effect_loop
 call effect_release
 mov rdi,[rbp+16]
 mov esi,262144
 call release
 mov rdi,[rbp+64]
 mov esi,CANON_MAP
 call release
 call write_report
 mov rdi,[rbp+112]
 mov esi,262144
 call release
 mov rdi,rbp
 mov esi,16384
 call release
 xor edi,edi
 jmp exit
hash_arguments:
 mov rdx,[rbp+96]
 mov ecx,32
 mov r8,[rbp+88]
 mov r9d,1184
 ret
effect_allocate:
 # Subroutine contains no native CABI calls; allocate/syscall only.
 mov esi,1048576
 call allocate
 mov [rbp+272],rax
 mov QWORD PTR [rbp+280],1048576
 mov esi,98304
 call allocate
 mov [rbp+288],rax
 mov QWORD PTR [rbp+296],98304
 mov [rax],r12
.ifdef HIA_VERIFIED_PUBLISH
 # Language-owned diagnostics are a private verified-publication mode.
 movabs rdx,3544411265470384456
 mov [rax+232],rdx
.endif
 ret
effect_release:
 mov rdi,[rbp+272]
 mov esi,1048576
 call release
 mov rdi,[rbp+288]
 mov esi,98304
 call release
 ret
effect_loop:
 sub rsp,8
effect_next:
 mov rdi,[rbp+256]
 mov rsi,[rbp+264]
 mov rdx,[rbp+272]
 mov rcx,[rbp+280]
 mov r8,[rbp+288]
 mov r9,[rbp+296]
 call QWORD PTR [rbp+352]
 cmp rax,96
 jne HIA_status
 mov rdi,[rbp+272]
 mov esi,1048576
 call readonly
 mov r12,[rbp+272]
 movabs rax,3544409130703866184
 cmp [r12],rax
 jne io_failure
 cmp QWORD PTR [r12+16],2
 je effect_done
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
 mov ecx,6
 cld
 rep movsq
 xor edx,edx
effect_translate:
 test bl,1
 jz effect_argument_ready
 mov rax,[rsp+rdx*8]
 mov rcx,rax
 shr rcx,48
 cmp rcx,1
 jb io_failure
 cmp rcx,3
 ja io_failure
 dec rcx
 shl rcx,4
 shl rax,16
 shr rax,16
 cmp rax,[rbp+rcx+264]
 jae io_failure
 add rax,[rbp+rcx+256]
 mov [rsp+rdx*8],rax
effect_argument_ready:
 shr rbx,1
 inc edx
 cmp edx,6
 jb effect_translate
 mov rax,[rsp+48]
 mov rdi,[rsp]
 mov rsi,[rsp+8]
 mov rdx,[rsp+16]
 mov r10,[rsp+24]
 mov r8,[rsp+32]
 mov r9,[rsp+40]
 syscall
 add rsp,64
 mov r13,[rbp+288]
 mov [r13+32],rax
 mov rax,[r12+8]
 mov [r13+24],rax
 mov rdi,r12
 mov esi,1048576
 mov edx,3
 call protect
 jmp effect_next
effect_done:
 mov rdi,[r12+24]
 cmp rdi,255
 ja io_failure
.ifdef HIA_VERIFIED_PUBLISH
 cmp rdi,90
 je render_parent_refusal
 cmp rdi,91
 je render_collision_refusal
.endif
 test rdi,rdi
 jnz exit
 add rsp,8
 ret
.ifdef HIA_VERIFIED_PUBLISH
render_parent_refusal:
 # Only the parent policy may classify a symlink that resolves to a directory.
 mov rax,[rbp+352]
 cmp rax,[rbp+336]
 jne io_failure
 mov QWORD PTR [rbp+904],-4096
 jmp render_destination_observation
render_collision_refusal:
 # The byte publisher reaches this terminal after its original full cleanup.
 mov rax,[rbp+352]
 cmp rax,[rbp+344]
 jne io_failure
 mov QWORD PTR [rbp+904],0
 jmp render_destination_observation
observe_destination:
 sub rsp,8
observe_destination_retry:
 mov edi,-100
 mov rsi,[rbp+16]
 lea rdx,[rbp+912]
 mov r10d,256
 mov eax,262
 syscall
 cmp rax,-4
 je observe_destination_retry
 mov [rbp+904],rax
render_destination_observation:
 mov rax,QWORD PTR [rip+destination_observation_magic]
 mov [rbp+896],rax
 mov esi,4096
 call allocate
 mov [rbp+112],rax
 xor edi,edi
 xor esi,esi
 mov rdx,rax
 mov ecx,4096
 lea r8,[rbp+896]
 mov r9d,16
 call QWORD PTR [rbp+336]
 test rax,rax
 jnz destination_refusal
 cmp QWORD PTR [rbp+904],0
 je io_failure
 cmp QWORD PTR [rbp+904],-4096
 je io_failure
 mov rdi,[rbp+112]
 mov esi,4096
 call release
 add rsp,8
 ret
destination_refusal:
 cmp rax,4096
 ja io_failure
 mov [rbp+120],rax
 call write_report
 mov edi,2
 jmp exit
.endif
write_report:
 mov r12,[rbp+112]
 mov r13,[rbp+120]
write_next:
 test r13,r13
 jz write_done
 mov edx,4096
 cmp r13,rdx
 cmovb rdx,r13
 mov rsi,r12
 mov edi,1
 mov eax,1
 syscall
 cmp rax,-4
 je write_next
 test rax,rax
 jle io_failure
 cmp rax,rdx
 ja io_failure
 add r12,rax
 sub r13,rax
 jmp write_next
write_done:
 ret
c_length:
 xor eax,eax
c_length_loop:
 cmp rax,131072
 jae io_failure
 cmp BYTE PTR [rdi+rax],0
 je c_length_done
 inc rax
 jmp c_length_loop
c_length_done:
 ret
allocate:
 xor edi,edi
 mov edx,3
 mov r10d,34
 mov r8,-1
 xor r9d,r9d
 mov eax,9
 syscall
 cmp rax,-4095
 jae io_failure
 ret
readonly:
 mov edx,1
protect:
 mov eax,10
 syscall
 test rax,rax
 jnz io_failure
 ret
release:
 mov eax,11
 syscall
 test rax,rax
 jnz io_failure
 ret
HIA_status:
 cmp rax,255
 ja io_failure
 mov rdi,rax
 jmp exit
usage:
 mov edi,64
 jmp exit
capacity:
 mov edi,3
 jmp exit
io_failure:
 mov edi,4
exit:
 mov eax,60
 syscall
 ud2
sha_initialize: .byte 0
sha_finalize: .byte 2
.ifdef HIA_VERIFIED_PUBLISH
destination_observation_magic: .ascii "HIAPEX01"
.endif
.section .note.GNU-stack,"",@progbits
