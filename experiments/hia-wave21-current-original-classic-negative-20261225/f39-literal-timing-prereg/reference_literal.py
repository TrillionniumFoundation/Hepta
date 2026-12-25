"""Separate bounded independent semantic VM/reference replays, not native speed score."""
import hashlib,json,sys,time
from pathlib import Path
T=Path(__file__).resolve().parent;R=T.parent;W=R.parent.parent;S=W/'hia-wave21-native-ingress-layout-joint/source'
def h(b):return hashlib.sha256(b).hexdigest()
def main(out,fixture,kind):
 sys.path.insert(0,str(S));from hepta.hia_agent_assembly import assemble_program;from hepta import hia_program_runtime as vm
 d=R/'inputs'/fixture;r=json.loads((d/'receipt.json').read_bytes());q=json.loads((d/'request.json').read_bytes());src=(d/'input.bin').read_bytes();prior=(d/'output.bin').read_bytes()
 assert h(src)==r['source_sha256'] and h(prior)==r['output_sha256'];source=(S/'examples/hia_bootstrap/selfhost.hepta' if kind=='A' else T/'generated/candidate.hepta').read_bytes()
 t=time.perf_counter_ns();c=time.process_time_ns();program=assemble_program(source);verify_ns=time.perf_counter_ns()-t;verify_cpu=time.process_time_ns()-c
 roots=[vm._Owner(-1,bytearray(src)),vm._Owner(-2,bytearray(b'\xa5'*q['capacity'])),vm._Owner(-3,bytearray([q['workspace_fill']])*q['workspace_size'])]
 m=vm._Machine(program,10_000_000,16*1024**2,None,256);t=time.perf_counter_ns();c=time.process_time_ns()
 try:values=m.invoke(m.functions['f0'],[vm._View(roots[0],False),vm._View(roots[1],True),vm._View(roots[2],True)]);error=None
 except (vm.HIAProgramTrap,vm.HIAProgramBudgetExceeded) as e:values=None;error={'code':e.code,'class':type(e).__name__,'message':str(e)}
 wall=time.perf_counter_ns()-t;cpu=time.process_time_ns()-c
 actual=bytes(roots[1].data);work=bytes(roots[2].data)
 (out/'output.bin').write_bytes(actual);(out/'workspace.bin').write_bytes(work)
 result={'source_sha256':h(source),'input_sha256':h(src),'fixture':fixture,'kind':kind,'steps':m.steps,'values':values,'error':error,'verify_wall_ns':verify_ns,'verify_cpu_ns':verify_cpu,'semantic_vm_wall_ns':wall,'semantic_vm_cpu_ns':cpu,'output_sha256':h(actual),'workspace_sha256':h(work),'source_unchanged':bytes(roots[0].data)==src,'prior_output_exact':actual==prior,'prior_header_exact':{k:int.from_bytes(work[int(k):int(k)+8],'little') for k in r['workspace_header']}==r['workspace_header'],'not_native_speed_score':True}
 (out/'result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':
 d=Path(sys.argv[1]).resolve();fixture=sys.argv[2];kind=sys.argv[3];assert fixture in ('names-minimum','names-median','scalar-casts-minimum') and kind in ('A','B')
 if len(sys.argv)>4:main(d,fixture,kind)
 else:
  d.mkdir();sys.path.insert(0,str(S));from tools.hia_selfhost_process_owner import run_owned
  r=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),str(d),fixture,kind,'inside'],cwd=str(d),env={'PATH':'/usr/bin:/bin','HOME':str(d),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=d/'stdout.raw',stderr_path=d/'stderr.raw',receipt_path=d/'owner.json',qualification_seconds=180,cleanup_seconds=3)
  print(r['returncode'],r['cleanup'])
