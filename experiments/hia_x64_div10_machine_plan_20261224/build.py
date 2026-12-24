from pathlib import Path
import sys,hashlib,struct,json,subprocess
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'hia-train3-1410-review'))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import build_program_machine
p=assemble_program((D/'div10.hepta').read_bytes())
build_program_machine(p,D/'ordinary-direct.so',kind='shared',linker='ld')
# Explicit machine plan candidate, not a general compiler lowering.
# SysV x86-64 u64->u64: RDI argument, RAX result, RDX caller-saved.
# movabs rax, magic; mul rdi; mov rax,rdx; shr rax,3; ret
magic=14757395258967641293
code=b'\x48\xb8'+struct.pack('<Q',magic)+b'\x48\xf7\xe7\x48\x89\xd0\x48\xc1\xe8\x03\xc3'
(D/'explicit-plan.bin').write_bytes(code)
print('ordinary exported',subprocess.check_output(['nm','-D',str(D/'ordinary-direct.so')],text=True).strip())
print('exact plan bytes',len(code),hashlib.sha256(code).hexdigest())
