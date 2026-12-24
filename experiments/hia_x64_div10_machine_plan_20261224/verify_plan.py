"""Independent decoded supplied-byte verifier for one exact u64 divide-by-ten leaf."""
from pathlib import Path
from hashlib import sha256
import struct,subprocess,json,sys
D=Path(__file__).resolve().parent
source=(D/'div10.hepta').read_bytes()
assert sha256(source).hexdigest()=='e863a38f5588d5bcefd4c998a1de8caf6a1aced22ea033ee886ff3e91b7f112f'
solver=sys.argv[1]
def decode(code):
 # Fixed explicit closed SysV scalar leaf: accept actual complete instruction
 # encodings, decode magic and shift immediates, no other op/control edge.
 if len(code)!=21 or code[:2]!=b'\x48\xb8' or code[10:13]!=b'\x48\xf7\xe7' or code[13:16]!=b'\x48\x89\xd0' or code[16:19]!=b'\x48\xc1\xe8' or code[20:]!=b'\xc3':raise ValueError('closed instruction/ABI profile')
 magic=struct.unpack('<Q',code[2:10])[0];shift=code[19]
 if not 0<=shift<=63:raise ValueError('shift count')
 return magic,shift
def prove(code,expected):
 magic,shift=decode(code)
 pre=f'''(set-logic QF_LIA)
(declare-const n Int)
(assert (and (<= 0 n) (<= n 18446744073709551615)))
(define-fun product () Int (* n {magic}))
(define-fun hi () Int (div product 18446744073709551616))
(define-fun machine () Int (div hi {1<<shift}))
'''
 checks={'exact_source_quotient':f'(not (= machine (div n 10)))'}
 if expected=='unsat':
  checks['full_product_and_result_extent']='(not (and (<= 0 product) (< product 340282366920938463463374607431768211456) (<= 0 hi) (<= hi 18446744073709551615) (<= 0 machine) (<= machine 18446744073709551615)))'
 out={}
 for label,neg in checks.items():
  query=pre+'(assert '+neg+')\n(check-sat)\n'+('(get-model)\n' if expected=='sat' else '')
  p=subprocess.run([solver,'-in','-T:20'],input=query,text=True,capture_output=True,timeout=25,check=True)
  result=p.stdout.splitlines()[0];assert result==expected,(label,p.stdout)
  out[label]={'result':result,'query_sha256':sha256(query.encode()).hexdigest(),'stdout_sha256':sha256(p.stdout.encode()).hexdigest()}
 return out
code=(D/'explicit-plan.bin').read_bytes();magic,shift=decode(code)
results={'actual_image':prove(code,'unsat'),'wrong_magic':prove(code[:2]+struct.pack('<Q',magic-1)+code[10:],'sat'),'wrong_shift':prove(code[:19]+bytes([shift+1])+code[20:],'sat')}
for bad in (code[:-1],code+b'\x90',code[:10]+b'\x48\xf7\xe6'+code[13:],code[:13]+b'\x48\x89\xc0'+code[16:],code[:19]+b'\x40'+code[20:]):
 try:decode(bad)
 except ValueError:pass
 else:raise RuntimeError('accepted invalid instruction/extra/clobber')
report={'scope':'supplied exact decoded scalar machine leaf, SysV integer ABI; proof relative to modeled mul/shift ISA semantics and source quotient, no arbitrary machine code proof','source_sha256':sha256(source).hexdigest(),'machine_sha256':sha256(code).hexdigest(),'decoded_magic':magic,'decoded_shift':shift,'supported_registers':['RDI','RAX','RDX'],'instruction_length':len(code),'structural_mutants_refused':5,'solver':subprocess.check_output([solver,'-version'],text=True).strip(),'results':results}
(D/'plan-proof-summary.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(results)
