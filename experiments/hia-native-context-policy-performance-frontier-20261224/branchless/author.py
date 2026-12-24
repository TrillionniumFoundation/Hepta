"""Explicit agent-authored SysV leaf machine plan, lowered to ordinary HIA byte relay."""
from pathlib import Path
import ast,sys,json,hashlib
core,d=map(Path,sys.argv[1:3]);sys.path.insert(0,str(core.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import emit_program_machine
# Explicit instruction plan with independently computed short branch displacements.
plan=[
('weights-time','440fb7ce'),('weights-size-low32','4189f2'),('weights-size-shift','41c1ea10'),('no-fit-packed-index','b800030000'),
('p0-size','89d6'),('p0-fit-cmp','4839fe'),('p0-fit-flag','0f97c0'),('p0-size-cost','490faff2'),('p0-time','48c1ea20'),('p0-time-cost','490fafd1'),('p0-cost-sum','4801f2'),('p0-sentinel','4883ceff'),('p0-test-flag','84c0'),('p0-conditional-cost','480f45d6'),('p0-best','4989d3'),('p0-index','be00000000'),('p0-conditional-index','480f44c6'),
('p1-size','89ce'),('p1-fit-cmp','4839fe'),('p1-fit-flag','0f97c0'),('p1-size-cost','490faff2'),('p1-time','48c1e920'),('p1-time-cost','490fafc9'),('p1-cost-sum','4801f1'),('p1-sentinel','4883ceff'),('p1-test-flag','84c0'),('p1-conditional-cost','480f45ce'),('p1-cost-cmp','4c39d9'),('p1-index','be00010000'),('p1-conditional-best','4c0f42d9'),('p1-conditional-index','480f42c6'),
('p2-size','4489c6'),('p2-fit-cmp','4839fe'),('p2-fit-flag','0f97c0'),('p2-size-cost','490faff2'),('p2-time','49c1e820'),('p2-time-cost','4d0fafc1'),('p2-cost-sum','4901f0'),('p2-sentinel','4883ceff'),('p2-test-flag','84c0'),('p2-conditional-cost','4c0f45c6'),('p2-cost-cmp','4d39d8'),('p2-index','be00020000'),('p2-conditional-index','480f42c6'),('unpack-index','48c1e808'),('return','c3')]
raw=b''.join(bytes.fromhex(x[1]) for x in plan);assert len(raw)==161
words=[int.from_bytes(raw[i:i+8].ljust(8,b'\0'),'little') for i in range(0,len(raw),8)]
src='def plan_word(i:u64)->u64:\n'
for i,w in enumerate(words):src+=f'    if i=={i}:\n        return {w}\n'
src+='    return 18446744073709551615\n'
src+=f'''
def plan_byte(pos:u64)->u64:
    if pos==0:
        return {len(raw)}
    if pos>{len(raw)}:
        return 4294967295
    i=pos-1
    word=plan_word(i>>3)
    return (word>>((i&7)*8))&255
'''
nodes=ast.parse(src).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_context_policy_native_branchless_plan','exports':['plan_byte'],'functions':functions}
(d/'leaf_plan.hepta').write_text(render_assembly(doc));p=assemble_program((d/'leaf_plan.hepta').read_bytes());(d/'plan.o').write_bytes(emit_program_machine(p).object_bytes)
(d/'PLAN.json').write_text(json.dumps({'scope':'explicit fixed one-function pure SysV machine plan, no ordinary default','instructions':plan,'size':len(raw),'expected_text_sha256':hashlib.sha256(raw).hexdigest(),'author_core_sha256':p.sha256},sort_keys=True,indent=2)+'\n')
print(p.sha256,len(raw))
