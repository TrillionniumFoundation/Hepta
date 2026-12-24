"""Exact parity source, actual original specialized refusals, ordinary explicit v5 plans."""
import json,hashlib,sys,time,copy
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_x64_scaled_affine_object,build_x64_acyclic_branch_object
from hepta.hia_x64_scalar_leaf_module_plan import build_verified_x64_leaf_module_object,PLAN_SCHEMA,PROFILE
from hepta.hia_x64_scaled_affine_plan import SCHEMA as AFFINE
from hepta.hia_x64_acyclic_branch_validation import SCHEMA as BRANCH
from hepta.hia_scalar_leaf import build_verified_scalar_leaf
from hepta.hia_machine_plan import MACHINE_V5,validate_plan,preservation_checks,compact_frame_witness
from hepta.hia_program_native import build_program_machine
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def main():
 src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir()
 raw=(src/'parity_select.hepta').read_bytes();br=(src/'parity_branch.hepta').read_bytes()
 assert sha(raw)=='dcaade5ef53534ec36931e50a298f725391cbab69666363c596e535bb3c943ed' and sha(br)=='8063432fb4ca013d420d43f952400b06059f5fecb9c9937de132e1634c336c3d'
 c=assemble_program(raw);b=assemble_program(br);assert c.sha256=='08078f07f8cf81d784b53b6c83d736bfe873adccad9ff61db5a08cf02c8c7490' and b.sha256=='d0e8f922874414dc57597c47cb542d2a38292f063465a13edebe8e70658e8e42'
 refuses=[]
 for label,p in [('select',c),('branch',b)]:
  cases=[('x64-leaf-module',build_verified_x64_leaf_module_object,{'schema':PLAN_SCHEMA,'profile':PROFILE,'core_sha256':p.sha256,'functions':{'edge_swap':[{'op':'ret'}]}}),('scaled-affine',build_x64_scaled_affine_object,wire({'schema':AFFINE,'core_sha256':p.sha256,'functions':{'edge_swap':[{'op':'ret'}]}})),('acyclic-branch',build_x64_acyclic_branch_object,wire({'schema':BRANCH,'core_sha256':p.sha256,'instructions':[{'op':'ret'}]})),('unary-u8-leaf',build_verified_scalar_leaf,{})]
  for name,build,plan in cases:
   dest=out/(label+'-'+name+'-must-not-publish.o')
   try:build(p,dest,machine_plan=plan)
   except ValueError as e:refuses.append({'case':label,'specialized_profile':name,'reason':str(e),'output_absent':not dest.exists(),'source_core_sha256':p.sha256})
   else:raise AssertionError('unexpected pure scope acceptance')
   assert not dest.exists()
 base={'schema':MACHINE_V5,'core_sha256':c.sha256,'block_order':{'edge_swap':['entry']},'function_order':['edge_swap'],'scratch_registers':{'r10':'r10','r11':'r11'},'instruction_selection':{'move_immediate':'mov32_if_exact','alu_immediate':'imm8_if_exact','scalar_select':'cmov_scalar'},'function_alignment':1}
 caller={**base,'value_registers':{'edge_swap':{'a':'r8','b':'r9','factor':'r8','hi':'r9','answer':'r8'}}}
 wide={**base,'value_registers':{'edge_swap':{'a':'r8','b':'r9','n':'rbx','one':'r12','odd':'r13','zero':'r12','swapped':'rbx','left':'r12','right':'r13','factor':'r8','hi':'r9','answer':'r8'}}}
 selector={**base,'value_registers':{}}
 rows={}
 for label,plan in [('default',None),('v5_cmov',selector),('v5_caller',caller),('v5_wide',wide)]:
  checks=None
  if plan:
   assert validate_plan(c,plan)==plan;checks=preservation_checks(plan,c);(out/(label+'.plan.json')).write_bytes(wire(plan))
  obj=out/(label+'.o');so=out/(label+'.so');t=time.process_time_ns();r=build_program_machine(c,obj,kind='object',machine_plan=plan);bs=time.process_time_ns()-t
  linked=build_program_machine(c,so,kind='shared',linker='/usr/bin/ld',machine_plan=plan)
  assert r['object_sha256']==linked['object_sha256']==sha(obj.read_bytes()) and linked['artifact_sha256']==sha(so.read_bytes()) and not r['claims']['backend_refinement_proved'] and not r['claims']['self_hosted']
  if plan:assert r['function_frames']=={k:v['planned_frame_bytes'] for k,v in compact_frame_witness(c,plan)['functions'].items()}
  rows[label]={'object_sha256':r['object_sha256'],'object_bytes':obj.stat().st_size,'text_sha256':r['machine_text_sha256'],'text_bytes':r['machine_text_bytes'],'linked_sha256':linked['artifact_sha256'],'linked_bytes':so.stat().st_size,'function_frames':r['function_frames'],'machine_plan_sha256':r['machine_plan_sha256'],'implementation_sha256':r['implementation_sha256'],'preservation_checks':checks,'object_build_cpu_ns':bs,'whole_backend_refinement_proved':False,'native_selfhost':False}
 for label,mut in [('interference',lambda p:p['value_registers']['edge_swap'].__setitem__('b','r8')),('forbidden_register',lambda p:p['value_registers']['edge_swap'].__setitem__('b','rsp')),('stale_core',lambda p:p.__setitem__('core_sha256','0'*64))]:
  bad=copy.deepcopy(caller);mut(bad);dest=out/(label+'-must-not-publish.o')
  try:build_program_machine(c,dest,kind='object',machine_plan=bad)
  except ValueError as e:refuses.append({'case':label,'specialized_profile':False,'reason':str(e),'output_absent':not dest.exists()})
  else:raise AssertionError('unexpected ordinary plan acceptance')
  assert not dest.exists()
 (out/'qualification.json').write_bytes(wire({'exact_source_sha256':sha(raw),'exact_core_sha256':c.sha256,'scope_refusals':refuses,'ordinary_plan_objects':rows,'current_specialized_leaf_admitted':False,'default_route_changed':False,'native_selfhost':False}))
if __name__=='__main__':main()
