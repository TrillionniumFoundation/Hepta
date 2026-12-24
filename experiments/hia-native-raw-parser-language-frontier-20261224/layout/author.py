"""Explicit fixed SysV raw-step/finish instruction plan native HIA byte relay."""
import ast,sys,json,hashlib,struct
from pathlib import Path
core,root=map(Path,sys.argv[1:3]);sys.path.insert(0,str(core.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import emit_program_machine
for name,count,terminal in [('diamond',634,633),('loop',695,694)]:
 d=root/name
 prefix=[
 '4889f8','48c1e832','0f85c1010000','4881feff000000','0f87b4010000','89fa','81e2ff030000','83fa02','766c',
 '81fa'+struct.pack('<I',count).hex(),'0f839b010000','4c8d050e020000','498b04d0','3d01010000','740e','39f0','0f8581010000','48c1f820','eb35',
 '48c1e820','4c01c0','3930','7414','397008','7415','397010','7416','397018','7417','e95c010000',
 '48634004','eb10','4863400c','eb0a','48634014','eb04','4863401c','4881e700fcffff','4809f8','c3',
 '85d2','7490','83fa01','7405','e98f000000',
 '4989f8','49c1e81e','4181e0ff000000','4989f9','49c1e92e','4183e103','488d46d0','4883f809','774a','4983f903','0f8400010000','4d85c9','7409','4d85c0','0f84f2000000',
 '4d6bc00a','4c01c0','483dff000000','0f87df000000','49baffffff3fc03fffff','4c21d7','48c1e01e','49ffc1','49c1e12e','4c09c8','4809f8','c3',
 '4883fe29','0f85b6000000','4d85c9','0f84ad000000','4881e700fcffff','4883cf03','4889f8','c3',
 '4989f8','49c1e826','4181e0ff000000','4989f9','49c1e930','4183e103','488d46d0','4883f809','773e','4983f903','7475','4d85c9','7405','4d85c0','746b',
 '4d6bc00a','4c01c0','483dff000000','775c','49baffffffff3fc0fcff','4c21d7','48c1e026','49ffc1','49c1e130','4c09c8','4809f8','c3',
 '4883fe28','7537','4d85c9','7432','4989fa','49c1ea1e','4181e2ff000000','4d39d0','751f','4989fb','49c1eb2e','4183e303','4d39d9','750f',
 '4881e700fcffff','4883cf04','4889f8','c3','48c7c0ffffffff','c3']
 finish=['4889f8','48c1e832','755c','89f8','25ff030000','3d'+struct.pack('<I',terminal).hex(),'754e','4989f8','49c1e81e','4181e0ff000000',
 '4989f9','49c1e926','4181e1ff000000','4d39c1','752d','4989f8','49c1e82e','4183e003','4d85c0','741d','4989f9','49c1e930','4183e103','4d39c1','750d','4889f8','48c1e80a','25ffff0f00','c3','48c7c0ffffffff','c3']
 step=b''.join(bytes.fromhex(x) for x in prefix);end=b''.join(bytes.fromhex(x) for x in finish);assert len(step)==0x1d6 and len(step)+len(end)==0x243,(len(step),len(end))
 raw=step+end+bytes.fromhex('0f1f440000');assert len(raw)==584
 words=[int.from_bytes(raw[i:i+8],'little') for i in range(0,len(raw),8)];src='def plan_word(i:u64)->u64:\n'
 for i,w in enumerate(words):src+=f'    if i=={i}:\n        return {w}\n'
 src+='    return 18446744073709551615\n'
 src+='''
def plan_byte(pos:u64)->u64:
    if pos==0:
        return 584
    if pos>584:
        return 4294967295
    i=pos-1
    word=plan_word(i>>3)
    return (word>>((i&7)*8))&255
'''
 nodes=ast.parse(src).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
 for n in nodes:
  b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
 doc={'schema':'hepta.hia.program.v8','module':'detached_'+name+'_fast_layout_raw_step_plan','exports':['plan_byte'],'functions':functions}
 (d/'step_plan.hepta').write_text(render_assembly(doc));p=assemble_program((d/'step_plan.hepta').read_bytes());(d/'plan.o').write_bytes(emit_program_machine(p).object_bytes)
 (d/'PLAN.json').write_text(json.dumps({'step_instructions':prefix,'finish_instructions':finish,'step_bytes':len(step),'finish_bytes':len(end),'table_offset':len(raw),'code_sha256':hashlib.sha256(raw).hexdigest(),'author_core_sha256':p.sha256,'states':count,'terminal':terminal,'scope':'explicit canonical raw state step/finish finite profile, no ordinary route change'},sort_keys=True,indent=2)+'\n')
 print(name,p.sha256)
