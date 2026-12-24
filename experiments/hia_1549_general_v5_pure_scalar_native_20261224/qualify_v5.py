"""Exact stock multiarg/loop bodies with existing general Direct v5 only."""
import argparse,json,hashlib,time,copy
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_plan import MACHINE_V5,validate_plan,preservation_checks,compact_frame_witness
from hepta.hia_program_native import build_program_machine
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def main():
 p=argparse.ArgumentParser();p.add_argument('stock',type=Path);p.add_argument('output',type=Path);a=p.parse_args();out=a.output.resolve();out.mkdir()
 raw=a.stock.read_bytes();assert sha(raw)=='33522e8849ad2ebf64f25d3c1b3edb89a76e8cba69cf1c7dde005fd561296111'
 old=assemble_program(raw);assert old.sha256=='94d42e3071799677aace072d60c60fdc6013540c34a1b4f62a1db43a2983a6e0'
 spans={};n=None
 for line in raw.decode().splitlines(keepends=True):
  if line.startswith('fn '):n=line[3:].split('(')[0];spans[n]=''
  if n:spans[n]+=line
  if line=='end\n':n=None
 names=['sum_8','edge_swap']
 source=('hia-asm.v1 hepta.hia.program.v8 general_direct_v5_comparison\nexports('+','.join(names)+')\n'+''.join(spans[k] for k in names)).encode()
 c=assemble_program(source);assert {f['name']:f for f in c.as_dict()['functions']}=={f['name']:f for f in old.as_dict()['functions'] if f['name'] in names}
 (out/'v5.hepta').write_bytes(source)
 base={'schema':MACHINE_V5,'core_sha256':c.sha256,'block_order':{'sum_8':['start'],'edge_swap':['entry','loop','body','done']},'function_order':names,'scratch_registers':{'r10':'r10','r11':'r11'},'instruction_selection':{'move_immediate':'mov32_if_exact','alu_immediate':'imm8_if_exact','scalar_select':'cmov_scalar'},'function_alignment':1}
 caller={**base,'value_registers':{'sum_8':{'sum'+str(i):'r8' if i%2 else 'r9' for i in range(1,8)},'edge_swap':{'a':'r8','b':'r9','x':'r8','y':'r9','bx':'r8','by':'r9','dx':'r8','dy':'r9','answer':'r8'}}}
 wide={**base,'block_order':{'sum_8':['start'],'edge_swap':['entry','loop','body','done']},'value_registers':{'sum_8':{'p2':'rbx','p3':'r12','p4':'r13','p5':'r14','p6':'r8','p7':'r9','sum1':'r15','sum3':'rbx','sum4':'r12','sum5':'r13','sum6':'r14','sum7':'r8'},'edge_swap':{'a':'r8','b':'r9','n':'rbx','x':'r8','y':'r9','left':'rbx','zero':'r12','more':'r13','bx':'r8','by':'r9','count':'rbx','one':'r12','next':'r13','dx':'r8','dy':'r9','factor':'rbx','hi':'r12','answer':'rbx'}}}
 rows={}
 for label,plan in [('direct_default',None),('v5_caller',caller),('v5_wide',wide)]:
  witness=None
  if plan is not None:
   assert validate_plan(c,plan)==plan;witness=preservation_checks(plan,c);(out/(label+'.plan.json')).write_bytes(canon(plan))
  path=out/(label+'.o');commands=[];t=time.process_time_ns();w=time.monotonic_ns()
  r=build_program_machine(c,path,kind='object',machine_plan=plan,command_log=commands)
  elapsed={'cpu_ns':time.process_time_ns()-t,'wall_ns':time.monotonic_ns()-w}
  assert r['ok'] and r['status']=='native_emitted_not_executed' and not commands and r['claims']['direct_machine_code'] and not r['claims']['fallback_used'] and not r['claims']['self_hosted'] and not r['claims']['backend_refinement_proved'] and not r['claims']['native_execution_qualified']
  obj=path.read_bytes();assert sha(obj)==r['artifact_sha256']==r['object_sha256']
  if plan is not None:
   assert r['machine_plan_sha256']==sha(canon(plan))
   assert r['function_frames']=={k:v['planned_frame_bytes'] for k,v in compact_frame_witness(c,plan)['functions'].items()}
  else:assert r['machine_plan_sha256'] is None
  rows[label]={k:r[k] for k in ('core_sha256','implementation_sha256','machine_text_sha256','machine_text_bytes','object_sha256','artifact_bytes','function_frames','machine_plan_sha256','binary_inventory','claims')}
  rows[label].update({'preservation_checks':witness,'build_timing':elapsed,'external_commands':commands})
 refuses=[]
 for label,change in [('sum_interference',lambda p:p['value_registers']['sum_8'].__setitem__('sum2','r8')),('edge_interference',lambda p:p['value_registers']['edge_swap'].__setitem__('y','r8')),('block_duplicate',lambda p:p['block_order'].__setitem__('edge_swap',['entry','loop','body','body'])),('foreign_register',lambda p:p['value_registers']['sum_8'].__setitem__('sum1','rsp')),('stale_core',lambda p:p.__setitem__('core_sha256','0'*64))]:
  plan=copy.deepcopy(caller);change(plan);d=out/(label+'.must-not-exist.o')
  try:build_program_machine(c,d,kind='object',machine_plan=plan)
  except ValueError as e:refuses.append({'case':label,'refusal':str(e),'output_absent':not d.exists(),'plan_sha256':sha(canon(plan))})
  else:raise AssertionError('unexpected acceptance')
  assert not d.exists()
 (out/'qualification.json').write_bytes(canon({'stock_source_sha256':sha(raw),'stock_core_sha256':old.sha256,'projected_source_sha256':sha(source),'projected_core_sha256':c.sha256,'exact_stock_bodies':True,'rows':rows,'refusals':refuses,'whole_backend_refinement_proved':False,'native_selfhost':False,'production_activated':False}))
if __name__=='__main__':main()
