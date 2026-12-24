"""Exhaustive finite physical x64 row planning and independent bounded frontier theorem."""
from pathlib import Path
import ctypes,hashlib,json,os,struct,sys,collections
import z3
CORE,D,BASE=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest();src=assemble_program((BASE/'stream_register.hepta').read_bytes());assert src.sha256=='a604297709f85608b3d5937aecdc4f1a65f48a1c05e8dc9f4c596885cb4a2fa3';assert emit_program_machine(src).object_bytes==(BASE/'planner.o').read_bytes()
raw=(BASE/'planner.so').read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);step=dll.step;finish=dll.finish;frontier=dll.frontier;step.argtypes=[ctypes.c_uint64]*5;finish.argtypes=[ctypes.c_uint64]*4;frontier.argtypes=[ctypes.c_uint64]*4;step.restype=finish.restype=frontier.restype=ctypes.c_uint64;verify_loaded_symbols(fd,{'step':step,'finish':finish,'frontier':frontier})
MASK=(1<<64)-1;REG=[0,1,2,6,7,8,9,10,11]
# Independent complete row operand/result register semantics.
vals={r:z3.BitVec('r'+str(r),64) for r in REG};zero=z3.BitVecVal(0,64)
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def decode(code,ret=False):
 regs=dict(vals);i=0
 while i<len(code):
  if code[i]==195:assert ret and i==len(code)-1;return regs,True
  rex=code[i];assert rex&0xf8==0x48 and rex&2==0 and i+2<len(code)
  opcode=code[i+1];mul=opcode==15
  if mul:assert code[i+2]==175 and i+3<len(code)
  m=code[i+3 if mul else i+2];assert m>>6==3;r=((m>>3)&7)+(8 if rex&4 else 0);v=(m&7)+(8 if rex&1 else 0);assert r in regs and v in regs
  if mul:regs[r]=regs[r]*regs[v];i+=4;continue
  if opcode==137:regs[v]=regs[r]
  else:regs[v]=calc({1:1,41:2,33:4,9:5,49:6}[opcode],regs[v],regs[r])
  i+=3
 return regs,False
# Precisely one canonical virtual mapping for all 9 physical positions, every
# left/right position, every after-live subset, six operations. Stale mapping
# values have distinct virtual IDs; arbitrary renaming is a separate lemma.
slot=9;n=16;out=slot+1;ctrl=n|(slot<<6);m=sum(i<<(6*i) for i in range(9));counts=collections.Counter();proved={};refusals=[];digest=hashlib.sha256();native=0
def ask(*args):
 global native
 native+=1;return step(*args)
for op in range(1,7):
 for a in range(9):
  for b in range(9):
   row=op|(a<<3)|(b<<9)
   for subset in range(512):
    after=subset|(1<<out)
    # Independent policy in physical position space; all old values present,
    # no dependency on source planner code for expected selection.
    if not (subset>>a)&1:dest=a
    elif op!=2 and not (subset>>b)&1:dest=b
    else:dest=next((i for i in range(9) if i not in (a,b) and not (subset>>i)&1),None)
    size=ask(ctrl,row,m,after,0);nextmap=ask(ctrl,row,m,after,256)
    if dest is None:
     assert size==nextmap==MASK;assert subset.bit_count()+1>=9
     counts['explicit_pressure_refusal']+=1
     if len(refusals)<24:refusals.append({'op':op,'left':a,'right':b,'after':after})
     digest.update(struct.pack('<6Q',op,a,b,subset,size,nextmap));continue
    assert 3<=size<=7
    wantmap=m&~(63<<(6*dest));wantmap|=out<<(6*dest);assert nextmap==wantmap
    code=bytes(ask(ctrl,row,m,after,q) for q in range(1,size+1));assert ask(ctrl,row,m,after,size+1)==MASK
    key=(op,a,b,dest,code.hex())
    if key not in proved:
     regs,ended=decode(code);assert not ended
     want=calc(op,vals[REG[a]],vals[REG[b]])
     s=z3.Solver();s.add(z3.Or(regs[REG[dest]]!=want,*[regs[r]!=vals[r] for r in REG if r!=REG[dest]]));assert s.check()==z3.unsat,key
     proved[key]={'op':op,'a':a,'b':b,'dest':dest,'hex':code.hex(),'direct_all_input_unsat':True,'query_sha256':sha(s.to_smt2().encode())}
    counts['accepted']+=1;digest.update(struct.pack('<6Q',op,a,b,subset,size,nextmap));digest.update(code)
# Terminal result move covers all9 physical registers.
terminal=[]
for r in range(9):
 q=finish(n,r,m,0);assert q in (1,4);bs=bytes(finish(n,r,m,i) for i in range(1,q+1));assert finish(n,r,m,q+1)==MASK;regs,end=decode(bs,True);assert end
 s=z3.Solver();s.add(z3.Or(regs[0]!=vals[REG[r]],*[regs[j]!=vals[j] for j in REG if j!=0]));assert s.check()==z3.unsat
 terminal.append({'ret_position':r,'hex':bs.hex(),'query_sha256':sha(s.to_smt2().encode())})
# Bounded abstract liveness theorem: start suffix frontier with 1 live result;
# backwards each binary op removes at most one defined result and adds at most
# two operands, increasing cardinality at most one. At cut k, at most k+2
# prior SSA values and n-k+1 needed frontier values. This proof is independent
# of the finite row cases and is not a full machine proof of the native planner.
k,nv,c=z3.Ints('k n count');proofs=[]
def prove(tag,*formula):
 s=z3.Solver();s.add(*formula);assert s.check()==z3.unsat,tag;proofs.append({'name':tag,'sha256':sha(s.to_smt2().encode()),'smt2':s.to_smt2()})
prove('maximum_frontier_17_for_32_binary_ops',nv>=1,nv<=32,k>=0,k<=nv,c>=0,c<=k+2,c<=nv-k+1,c>=18)
before,after,removed,added=z3.Ints('before after removed added')
prove('reverse_binary_step_growth_at_most_one',after>=0,removed==1,added>=0,added<=2,before==after-removed+added,before>after+1)
prove('dead_row_preserves_frontier',after>=0,removed==0,added==0,before==after-removed+added,before!=after)
# A64 3-address output may overwrite either dead input. If both live, at most
# 16 prior after-live values when output is live and frontier<=17.
available,prior=z3.Ints('available prior')
prove('a64_18_register_capacity',c>=1,c<=17,prior==c-1,available>=18-prior,available<=0)
# x64 two-address policy: if neither direct reuse allowed, at most7 after-live
# prior values plus one forbidden dead right input (subtraction). With
# frontier<=8, at most8 exclusions, so at least one of9 destination slots free.
extra,excluded=z3.Ints('extra excluded')
prove('x64_9_register_sufficient_frontier_8',c>=1,c<=8,prior==c-1,extra>=0,extra<=1,excluded<=prior+extra,available>=9-excluded,available<=0)
# Virtual-identifier substitution does not affect count/capacity; actual finite
# row cases specifically exhaust physical placement and subset, not all maps.
verify_loaded_symbols(fd,{'step':step,'finish':finish,'frontier':frontier});assert os.pread(fd,len(raw)+1,0)==raw
report={'schema':'hepta.audit.native-stream-register-row-formal.v1','exact_planner_core_sha256':src.sha256,'exact_planner_object_sha256':sha((BASE/'planner.o').read_bytes()),'actual_native_row_queries':native,'actual_total_cases':sum(counts.values()),'actual_counts':dict(counts),'actual_distinct_machine_row_proofs':len(proved),'actual_complete_row_proofs':list(proved.values()),'actual_terminal_proofs':terminal,'actual_abstract_frontier_capacity_proofs':proofs,'actual_pressure_examples':refusals,'actual_transcript_digest':digest.hexdigest(),'scope':'all 6 ops ×9×9 source physical register placements ×512 after-live subsets for a fixed bijective virtual labeling; direct exact decoder and SMT for every distinct actual emitted row, abstract cut-capacity theorem under bounded binary DAG assumptions. No target leaf execution here, no whole planner/general backend/ordinary/default/production proof.'}
(D/'ACTUAL.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('actual_complete_row_proofs','actual_abstract_frontier_capacity_proofs','actual_pressure_examples','actual_terminal_proofs')},sort_keys=True))
