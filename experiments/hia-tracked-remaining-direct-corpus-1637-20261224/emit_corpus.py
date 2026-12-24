from pathlib import Path
import gzip,json,hashlib,subprocess,sys
CORE,INV,OUT=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
assert subprocess.check_output(['git','-C',str(CORE),'rev-parse','HEAD']).decode().strip()=='1b22cb008535be36461c43a21dec92100635ed11'
assert not subprocess.check_output(['git','-C',str(CORE),'status','--short'])
sha=lambda b:hashlib.sha256(b).hexdigest()
inv=json.load(gzip.open(INV));rows=[]
for r in inv['actual_rows']:
 if not (r.get('source_class')!='ordinary_example' and r.get('object_emission_scope',{}).get('eligible')):continue
 source=(CORE/r['path']).read_bytes();assert sha(source)==r['source']['sha256'];p=verify_program(source) if r['kind']=='json' else assemble_program(source,source_name=r['path']);d=p.as_dict()
 subject=r['path'].split('/')[-1].replace('.core.hepta','').replace('.hepta','')
 targets=list(r['actual_direct_object_emission']['x86_64-unknown-linux-gnu']['exports'])
 pins={}
 for arch,emit in [('x86_64-unknown-linux-gnu',emit_program_machine),('aarch64-unknown-linux-gnu',emit_program_aarch64_direct)]:
  im=emit(p);expected=r['actual_direct_object_emission'][arch]['object']['sha256'];assert sha(im.object_bytes)==expected
  path=OUT/(subject+('.x64.o' if arch.startswith('x86') else '.a64.o'));path.write_bytes(im.object_bytes);pins[arch]={'object_sha256':expected,'bytes':len(im.object_bytes)}
 for target in targets:
  f=next(x for x in d['functions'] if x['name']==target)
  rows.append({'source':r['path'],'source_sha256':sha(source),'core_sha256':p.sha256,'object_subject':subject,'subject':subject+'__'+target,'export':target,'params':[x['type'] for x in f['params']],'returns':f['returns'],'pins':pins})
assert len(set(r['object_subject'] for r in rows))==9 and len(rows)==18
(OUT/'CORPUS.json').write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n');print('objects',len(set(r['object_subject'] for r in rows)),'exports',len(rows))
