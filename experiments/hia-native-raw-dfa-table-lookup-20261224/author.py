"""Native HIA byte plan for bounded static read-only transition table lookup."""
import ast,sys,json,hashlib,struct
from pathlib import Path
core,root=map(Path,sys.argv[1:3]);sys.path.insert(0,str(core.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import emit_program_machine
for name,count,multi in [('diamond',634,20),('loop',695,6)]:
 d=root/name
 plan=[
 ('phase-bound','4881ff'+struct.pack('<I',count).hex()),('bad-phase','7342'),('byte-bound','4881feff000000'),('bad-byte','7739'),
 ('table-base','488d054f000000'),('read-row','488b14f8'),('multi-tag','81fa01010000'),('branch-multi','740c'),('single-match','39f2'),('single-bad','7522'),('single-result','48c1fa20'),('return-single','4889d0'),('ret','c3'),
 ('multi-offset','48c1ea20'),('multi-base','4801c2'),('multi-check0','3932'),('multi-go0','7417'),('multi-check1','397208'),('multi-go1','7417'),('multi-check2','397210'),('multi-go2','7417'),('multi-check3','397218'),('multi-go3','7417'),('invalid','48c7c0ffffffff'),('ret','c3'),
 ('multi-result0','48634204'),('ret','c3'),('multi-result1','4863420c'),('ret','c3'),('multi-result2','48634214'),('ret','c3'),('multi-result3','4863421c'),('ret','c3'),('align','90')]
 raw=b''.join(bytes.fromhex(x[1]) for x in plan);assert len(raw)==104
 words=[int.from_bytes(raw[i:i+8],'little') for i in range(0,len(raw),8)]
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
 doc={'schema':'hepta.hia.program.v8','module':'detached_'+name+'_readonly_dfa_lookup_leaf','exports':['plan_byte'],'functions':functions}
 (d/'table_plan.hepta').write_text(render_assembly(doc));p=assemble_program((d/'table_plan.hepta').read_bytes());(d/'plan.o').write_bytes(emit_program_machine(p).object_bytes)
 (d/'PLAN.json').write_text(json.dumps({'explicit_instructions':plan,'code_bytes':len(raw),'states':count,'multi_rows':multi,'table_bytes':count*8+multi*32,'code_sha256':hashlib.sha256(raw).hexdigest(),'author_core_sha256':p.sha256,'scope':'finite transition table only; ordinary parser not changed'},sort_keys=True,indent=2)+'\n')
 print(name,p.sha256)
