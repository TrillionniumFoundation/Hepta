# Fixed ABI and operating-system ports for core_cli/register_relay.hepta.
# HIA owns stage selection, JSON/hex bytes, optional SHA comparison and errors.
# The original source, layout, output, work and 4096-byte arena limits remain.
.equ REGISTER_OUTPUT_N,16777216
.equ REGISTER_WORK_N,134217728
.equ REGISTER_ARENA_N,4096
.equ PLAN_LENGTH,0
.equ PLAN_DIGEST,8
.equ JSON_PACKET,16
.equ JSON_LENGTH,24
.equ NATIVE_OUTPUT,32
.equ NATIVE_WORK,40
.equ SCHEDULE_LENGTH,48
.equ HASH_DIGEST,64
.equ HASH_WORK,96
.equ RELAY_PHASE,1248
.equ RELAY_VALUE,1256
.equ RELAY_CORE_LENGTH,1264
.equ RELAY_EXPECTED,1280
.equ RELAY_EXPECTED_HEX,1296

realize_register_plan:
 push rbx
 push rsi
 push rdx
 mov esi,REGISTER_ARENA_N
 call allocate
 mov rbx,rax
 pop rdx
 pop QWORD PTR [rbx+PLAN_LENGTH]
 mov [rbx+PLAN_DIGEST],rdx
 mov rax,[rbp+88]
 mov [rbx+RELAY_CORE_LENGTH],rax
 test rdx,rdx
 jz register_relay_next
 mov QWORD PTR [rbx+RELAY_EXPECTED],1
 lea rdi,[rbx+RELAY_EXPECTED_HEX]
 mov rsi,rdx
 mov ecx,8
 cld
 rep movsq
register_relay_next:
 mov rdi,r12
 mov rsi,[rbx+PLAN_LENGTH]
 add rsi,SOURCE_N
 mov rdx,[rbx+JSON_PACKET]
 xor ecx,ecx
 test rdx,rdx
 jz register_relay_views
 mov rcx,[rbx+JSON_LENGTH]
register_relay_views:
 mov r8,rbx
 mov r9d,REGISTER_ARENA_N
 .ifdef HIA_NOMINAL_REGISTERS
 call build_register_relay_start
 .else
 .byte 0xe8
register_relay_hole: .long 0
 .endif
 cmp eax,1
 je register_relay_plan_hash
 cmp eax,2
 je register_relay_core_hash
 cmp eax,3
 je register_relay_allocate_json
 cmp eax,4
 je register_relay_allocate_native
 cmp eax,5
 je register_relay_schedule
 cmp eax,6
 je register_relay_copy_schedule
 cmp eax,7
 je register_relay_layout
 cmp eax,8
 je register_relay_copy_layout
 cmp eax,9
 je register_relay_cleanup
 cmp eax,0xfffffffe
 je capacity
 cmp eax,0xfffffffd
 je io_failure
 jmp invalid

register_relay_plan_hash:
 lea rdi,[r12+SOURCE_N]
 mov rsi,[rbx+PLAN_LENGTH]
 jmp register_relay_hash
register_relay_core_hash:
 mov rdi,r12
 mov rsi,[rbx+RELAY_CORE_LENGTH]
register_relay_hash:
 lea rdx,[rbx+HASH_DIGEST]
 mov ecx,32
 lea r8,[rbx+HASH_WORK]
 mov r9d,1088
 .ifdef HIA_NOMINAL_REGISTERS
 call build_register_hash_start
 .else
 .byte 0xe8
register_hash_hole: .long 0
 .endif
 mov [rbx+RELAY_VALUE],rax
 jmp register_relay_next

register_relay_allocate_json:
 mov rsi,[rbx+JSON_LENGTH]
 call allocate
 mov [rbx+JSON_PACKET],rax
 jmp register_relay_next
register_relay_allocate_native:
 mov rdi,[rbx+JSON_PACKET]
 mov rsi,[rbx+JSON_LENGTH]
 mov edx,1
 call protect
 mov esi,REGISTER_OUTPUT_N
 call allocate
 mov [rbx+NATIVE_OUTPUT],rax
 mov esi,REGISTER_WORK_N
 call allocate
 mov [rbx+NATIVE_WORK],rax
 jmp register_relay_next

register_relay_schedule:
 mov rdi,[rbx+JSON_PACKET]
 mov rsi,[rbx+JSON_LENGTH]
 mov rdx,[rbx+NATIVE_OUTPUT]
 mov ecx,REGISTER_OUTPUT_N
 mov r8,[rbx+NATIVE_WORK]
 mov r9d,REGISTER_WORK_N
 .ifdef HIA_NOMINAL_REGISTERS
 call build_register_schedule_start
 .else
 .byte 0xe8
register_schedule_hole: .long 0
 .endif
 mov [rbx+RELAY_VALUE],rax
 jmp register_relay_next
register_relay_copy_schedule:
 lea rdi,[r12+SOURCE_N]
 mov rsi,[rbx+NATIVE_OUTPUT]
 mov rcx,[rbx+SCHEDULE_LENGTH]
 cld
 rep movsb
 jmp register_relay_next
register_relay_layout:
 mov rdi,[rbx+JSON_PACKET]
 mov rsi,[rbx+JSON_LENGTH]
 mov rdx,[rbx+NATIVE_OUTPUT]
 mov ecx,REGISTER_OUTPUT_N
 mov r8,[rbx+NATIVE_WORK]
 mov r9d,REGISTER_WORK_N
 .ifdef HIA_NOMINAL_REGISTERS
 call build_register_layout_start
 .else
 .byte 0xe8
register_layout_hole: .long 0
 .endif
 mov [rbx+RELAY_VALUE],rax
 jmp register_relay_next
register_relay_copy_layout:
 lea rdi,[r12+SOURCE_N]
 add rdi,[rbx+SCHEDULE_LENGTH]
 mov rsi,[rbx+NATIVE_OUTPUT]
 mov rcx,[rbx+RELAY_VALUE]
 cld
 rep movsb
 jmp register_relay_next
register_relay_cleanup:
 mov rdi,[rbx+JSON_PACKET]
 mov rsi,[rbx+JSON_LENGTH]
 call release
 mov rdi,[rbx+NATIVE_OUTPUT]
 mov esi,REGISTER_OUTPUT_N
 call release
 mov rdi,[rbx+NATIVE_WORK]
 mov esi,REGISTER_WORK_N
 call release
 mov rdi,rbx
 mov esi,REGISTER_ARENA_N
 call release
 pop rbx
 ret
