from pathlib import Path
import ctypes,csv,hashlib,json,os,statistics,sys
CORE,D,BASE=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest()
p=assemble_program((D/'measured_context.hepta').read_bytes());q=assemble_program((BASE/'context_planner.hepta').read_bytes());assert p.sha256=='f4cc66e73f5e4e2cc0df1baf4867c1b66565c580d33107709490c53514ee2a92' and emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
nf={f['name']:f for f in p.as_dict()['functions']};of={f['name']:f for f in q.as_dict()['functions']};assert all(nf[k]==v for k,v in of.items()) and set(nf)-set(of)=={'select_measured','selected_measured_byte'}
raw=(D/'planner.so').read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);s=dll.select_measured;s.argtypes=[ctypes.c_uint64]*5;s.restype=ctypes.c_uint64;b=dll.selected_measured_byte;b.argtypes=[ctypes.c_uint64]*6;b.restype=ctypes.c_uint64;verify_loaded_symbols(fd,{'select_measured':s,'selected_measured_byte':b})
def timing(prefix):
 files=sorted(D.glob(prefix+'-*.csv'));assert len(files)==3
 rows=[r for f in files for r in csv.DictReader(f.open())];assert len(rows)==48*21*4
 groups={}
 for r in rows:groups.setdefault(r['case'],{}).setdefault((r['round'],r['pair']),{})[int(r['arm'])]=(int(r['ns']),int(r['reps']),r['sum'])
 assert all(len(v)==21 and all(set(x)==set(range(4)) and len(set(t[1:] for t in x.values()))==1 for x in v.values()) for v in groups.values())
 return groups,{f.name:sha(f.read_bytes()) for f in files},sum(int(r['reps']) for r in rows)
groups,pins,calls=timing('calibration');cases={r['name']:r for r in json.loads((BASE/'actual.json').read_bytes())['actual_rows']};ctx=[];selections=bytes_calls=neg=0
weights=[(1,1,0),(0,0,1),(8,16,1),(128,64,1)]
for name,pairs in groups.items():
 r=cases[name];d=r['desc'];c=r['candidate_costs'];cond=[max(1,min(65535,round(statistics.median(x[i][0]/x[i][1] for x in pairs.values())*1024))) for i in range(4)];packed=sum(v<<(16*i) for i,v in enumerate(cond))
 chosen=[]
 for bw,iw,tw in weights:
  scores=[bw*c[i][0]+iw*c[i][1]+tw*cond[i] for i in range(4)];e=min(range(4),key=lambda i:(scores[i],i));got=s(d,bw,iw,tw,packed);selections+=1;assert got==e
  rawcode=bytes.fromhex(r['candidate_actual_bytes'][e]);n=b(d,bw,iw,tw,packed,0);bytes_calls+=1;assert n==len(rawcode);actual=bytes(b(d,bw,iw,tw,packed,i) for i in range(1,n+1));bytes_calls+=n;assert actual==rawcode and b(d,bw,iw,tw,packed,n+1)==0xffffffff;bytes_calls+=1
  chosen.append({'weights':[bw,iw,tw],'profile':e,'objective':scores[e]})
 for args in ((0,0,0,packed),(1025,0,1,packed),(0,1025,1,packed),(0,0,1025,packed),(0,0,1,packed&~65535),(0,0,1,0)):
  assert s(d,*args)==0xffffffff and b(d,*args,0)==0xffffffff;selections+=1;bytes_calls+=1;neg+=1
 ctx.append({'case':name,'descriptor':d,'calibration_ns_per_call_x1024':cond,'packed_observed_costs':packed,'selections':chosen})
verify_loaded_symbols(fd,{'select_measured':s,'selected_measured_byte':b})
out={'schema':'hepta.audit.native-x64-dag-measured-context-selection.v1','actual_source_sha256':sha((D/'measured_context.hepta').read_bytes()),'core_sha256':p.sha256,'exact_inherited_functions':len(of),'actual_native_selection_calls':selections,'actual_native_selected_byte_calls':bytes_calls,'actual_invalid_controls':neg,'actual_calibration_calls':calls,'calibration_csv_sha256':pins,'actual_source_context_cases':len(ctx),'cases_with_context_sensitive_choice':sum(len(set(x['profile'] for x in r['selections']))>1 for r in ctx),'calibration_cost_units':'process CPU ns/call times1024 rounded and bounded, observation not safety authority','cases':ctx}
(D/'PLAN.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='cases'},sort_keys=True))
