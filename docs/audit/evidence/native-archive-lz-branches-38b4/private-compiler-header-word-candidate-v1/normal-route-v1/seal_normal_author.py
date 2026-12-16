"""Keep the actual ordinary author results and the separate normal-route source review."""
from pathlib import Path
import ast,hashlib,json,os,stat,zipfile
P=Path(__file__).resolve().parent;D=P/'normal-custody';D.mkdir(mode=0o700)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
sources={}
for p in sorted((P/'dependency-trace/original').rglob('*.py')):
 raw=p.read_bytes();tree=ast.parse(raw);funcs={}
 for n in ast.walk(tree):
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
   body=b''.join(raw.splitlines(True)[n.lineno-1:n.end_lineno]);funcs[n.name]={'line':n.lineno,'end_line':n.end_lineno,'pin':pin(body)}
 sources[p.relative_to(P/'dependency-trace/original').as_posix()]={'file':pin(raw),'functions':funcs}
for rel in ('tools/hia_current_core_component_inputs.py','tools/build_hia_current_core_compiler.py'):
 raw=(P/'original'/rel).read_bytes();tree=ast.parse(raw);funcs={}
 for n in ast.walk(tree):
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
   funcs[n.name]={'line':n.lineno,'end_line':n.end_lineno,'pin':pin(b''.join(raw.splitlines(True)[n.lineno-1:n.end_lineno]))}
 sources[rel]={'file':pin(raw),'functions':funcs}
chain=[
 {'from':'hia_current_core_native_profile.graph','to':'append_components -> Stage.flat','relationship':'Build three raw roles from actual HIA through assembly/projector/profile seed; frontend/object=v1, linker=div. The post-cold COMPONENT_PRODUCTION record is not an input to this graph.'},
 {'from':'hia_native_cold_construct.main','to':'native current source toolchain','relationship':'Use retained immutable preseed and normal build plan, including three raw components. No two-object module compiler is required by this constructor.'},
 {'from':'hia_native_cold_chain.main','to':'hia-cold -> source phase plans -> hia_cold_qualification_chain_plan.append_chain','relationship':'Original complete cold source gate retains 180-second owner. B0 is built with assembly/projector/factory; B0->B1->B2->B3 and exact output/workspace checks use the independent monolithic route.'},
 {'from':'build_hia_current_budgeted_core_components.main','to':'hia_current_core_component_custody.build_current_components','relationship':'admit_cold_build precedes output creation and actual compile_recorded_batch; full current source identity is required.'},
 {'from':'build_current_components','to':'compile_recorded_batch -> COMPONENT_PRODUCTION.json','relationship':'Produce three source-bound roles with retained full requests/replies and nine originals. Old isolated emissions are not accepted as this normal publication.'},
 {'from':'NormalCoreComponentInputs','to':'admit_cold_build and full production/batch relations','relationship':'Re-admits current complete source identity, all source/image/producer/bootstrap relationships and original physical captures.'},
 {'from':'build_hia_private_header_core_compiler','to':'NormalCoreComponentInputs -> seven phases / five calls','relationship':'The candidate normal128 builder remains downstream of normal production; no gate bypass or fabricated production record.'}
]
report={'schema':'hepta.audit.private-header-core128-production-dependency.v1','reviewed_source_commit':'4a53fcfef34719ba55cb6491a5e1b84117e1d40f','reviewed_source_tree':'3e75f39c640164cfe4ae28f704fa4421aca18662','sources':sources,'call_chain':chain,
 'conclusion':'No necessary cycle exists in these concrete current entry routes: original factory/monolithic cold can precede normal component production and the two-module builder.',
 'conditional_cycle':'Requiring this same normal two-module compiler to be the input of its first own cold gate would add a new cycle; that requirement is absent from the reviewed entry paths.',
 'scope_limit':'Static dependency review of the listed complete files, not a repository-wide proof of absence of every optional caller.',
 'normal_current_source_cold_gate_passed':False,'normal_component_production_128_created':False,
 'next_experiment':'Reuse the actual previous audit seven-phase/five-call harness and complete producer originals; bind explicit128 source/predecessor. This is a separate experimental module/ABI/link domain and transfers no normal cold qualification.',
 'native_calls_in_this_review':0,'project_imports_in_this_review':0}
(P/'DEPENDENCY_CHAIN.json').write_bytes(wire(report))
A=P/'normal-author-attempt001';r=json.loads((A/'RESULT.json').read_bytes())
assert r['passed'] is True and r['before']==r['after'] and len(r['before'])==88
members={}
def add(name,p):
 raw=p.read_bytes();s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink()
 assert name not in members;members[name]=(raw,s.st_mode)
for root in ('normal-integration-v1','normal-author-attempt001','dependency-trace/original'):
 for p in sorted((P/root).rglob('*')):
  if p.is_file():add('task/'+p.relative_to(P).as_posix(),p)
for name in ('NORMAL_AUTHOR_INPUTS.json','observe_normal_author.py','read_normal_author.py','NORMAL_AUTHOR_READBACK.json',
 'NORMAL_AUTHOR_TOOL.json','NORMAL_AUTHOR_PREP_TOOL.json','CORE128_NORMAL_AUTHOR_FINAL_ACTUAL_TOOL.json',
 'CORE128_NORMAL_AUTHOR_READER_FIRST_ACTUAL_TOOL.json','CORE128_NORMAL_STATIC_FIRST_ACTUAL_TOOL.json',
 'prepare_normal_route.py','check_normal_route_static.py','DEPENDENCY_CHAIN.json','seal_normal_author.py'):
 add('task/'+name,P/name)
for rel in ('tools/hia_current_core_component_inputs.py','tools/build_hia_current_core_compiler.py','tools/hia_current_core_build_phase.py','hepta/hia_current_budgeted_core_compiler.py'):
 add('task/original/'+rel,P/'original'/rel)
frozen=[]
for i,(name,row) in enumerate(sorted(r['before'].items())):
 p=Path(name);raw=p.read_bytes();s=p.lstat()
 actual={'pin':pin(raw),'physical':{k:getattr(s,k) for k in ('st_dev','st_ino','st_nlink','st_size','st_mode','st_mtime_ns','st_ctime_ns')}}
 assert actual==row
 member='frozen/'+str(i).zfill(3)+'/'+p.name;add(member,p)
 frozen.append({'original_path':name,'archive_path':member,**row})
members['FROZEN_INPUTS.json']=(wire(frozen),stat.S_IFREG|0o600)
for name,row in r['products'].items():assert pin((A/name).read_bytes())==row
manifest={'schema':'hepta.audit.private-header-normal-author-capsule.v1','member_count':len(members),
 'expanded_bytes':sum(len(v[0]) for v in members.values()),'members':[{'path':n,'pin':pin(b),'mode':oct(m)} for n,(b,m) in sorted(members.items())],
 'scope':'Actual normal author generate/check, all88 frozen inputs and all6 products; separate eight-file normal128 route and retained first static-checker failure. No128 native calls.'}
(D/'MANIFEST.json').write_bytes(wire(manifest));target=D/'NORMAL_AUTHOR_ORIGINALS.zip'
with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,(raw,mode) in sorted(members.items()):
  i=zipfile.ZipInfo(name);i.create_system=3;i.external_attr=mode<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,raw,compresslevel=9)
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None and z.namelist()==sorted(members)
 for i in z.infolist():
  raw,mode=members[i.filename];assert z.read(i)==raw and i.external_attr>>16==mode and i.file_size==len(raw)
out={'schema':'hepta.audit.private-header-normal-author-custody.v1','status':'COMPLETE_NORMAL_AUTHOR_CAPSULE_READBACK_PASS',
 'zip':pin(target.read_bytes()),'manifest':pin((D/'MANIFEST.json').read_bytes()),'member_count':len(members),'expanded_bytes':manifest['expanded_bytes'],
 'frozen_input_count':len(frozen),'normal_author_calls':2,'products':len(r['products']),'native_calls':0,'project_imports':0}
(D/'READBACK.json').write_bytes(wire(out));print(json.dumps(out,sort_keys=True))
