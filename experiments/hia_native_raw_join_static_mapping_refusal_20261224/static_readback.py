"""Static-only readback of initial original aggregate240 mapping refusal artifacts.
No native loader, no remap, no target execution. Do not read interrupted partition attempt.
"""
from pathlib import Path
import hashlib,json,struct,sys,z3,gzip,base64
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_windows_x64_scalar import _coff
from source_oracle import ordinary_desc
from decoder import decode,expected
H=Path(__file__).resolve().parent;initial,source,prior,out=map(Path,sys.argv[1:5]);out.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def req(x,m):
 if not x:raise ValueError(m)
p=json.loads((prior/'REPORT.json').read_bytes());q=json.loads((source/'report.json').read_bytes());ctrl=json.loads((source/'controls.json').read_bytes());req(h(prior/'REPORT.json')=='c8b3b63605fc8f94948644db30f4c7d040b134ee3e4a15cfb9ab3170a2a090a4' and h(source/'report.json')=='9059b9e80625d43cfe24d20715f2d73ea331fcc9e47e6017bd7a6be38f725b1d' and h(source/'controls.json')==q['controls_sha256'],'exact original prior/control receipt')
original=(initial/'historical_1.o').read_bytes();linked=(initial/'historical_1.so').read_bytes()
req(sha(original)==p['actual_native_elfs']['1']['native_exact_object_sha256'] and sha(linked)==p['actual_native_elfs']['1']['actual_linked_dso_sha256'],'actual initial original aggregate native ELF/link exact')
req('bounded explicit native symbol set required' in (initial/'first.log').read_text(),'observed original mapping refusal retained')
def funcs(data):
 req(data[:6]==b'\x7fELF\x02\x01','exact native ELF64')
 hdr=struct.unpack_from('<16sHHIQQQIHHHHHH',data);req(hdr[2]==62 and hdr[11]==64,'exact x64 ELF sections')
 shoff=hdr[6];ns=hdr[12];shstr=hdr[13];req(shoff+64*ns<=len(data),'exact complete ELF section inventory')
 ss=[struct.unpack_from('<IIQQQQIIQQ',data,shoff+64*i) for i in range(ns)]
 def sec(s):
  req(s[4]+s[5]<=len(data),'exact section extent');return data[s[4]:s[4]+s[5]]
 strs=sec(ss[shstr])
 def string(data,p):
  req(p<len(data) and b'\0' in data[p:],'exact symbol name');return data[p:data.index(0,p)].decode('ascii')
 idx={string(strs,x[0]):(i,x) for i,x in enumerate(ss)};tid,t=idx['.text'];sym=idx['.symtab'][1];st=sec(ss[sym[6]]);b=sec(sym);text=sec(t);result={}
 for i in range(0,len(b),24):
  nm,info,other,sh,value,size=struct.unpack_from('<IBBHQQ',b,i)
  if info&15==2 and sh==tid and size>0:
   name=string(st,nm);off=value-t[3];req(0<=off and off+size<=len(text) and name not in result,'exact function text offset');result[name]=text[off:off+size]
 return result
elf_functions=funcs(original);linked_functions=funcs(linked)
req(len(elf_functions)==240 and all(linked_functions.get(n)==b for n,b in elf_functions.items()),'exact 240 historical functions original static ELF/linked text')
src={x['name']:x for x in ctrl['sources']};old={abi:{x['source']:x for x in p['actual_cases'][str(abi)]} for abi in (1,2)};names=[x['source'] for x in p['actual_cases']['1']]+[x['name'] for x in ctrl['sources'] if not x['prior_exact']]
vals=z3.BitVecs('a0 a1 a2 a3',64);queries={};coffs={};results=[];static_checks=0
for i,name in enumerate(names):
 z=src[name];raw=(source/(name+'.hepta')).read_bytes();c=assemble_program(raw);desc,case=ordinary_desc(c);req(desc==z['native_descriptor'] and c.sha256==z['core_sha256'] and sha(raw)==z['source_sha256'],'exact actual raw source native descriptor and independent ordinary source')
 for abi in (1,2):
  if abi==1 and not z['prior_exact']:continue # no persisted individual new SysV machine bytes in initial refusal.
  key=f'{abi}-{i}';sym=old[abi][name]['symbol'] if z['prior_exact'] else c.as_dict()['exports'][0]
  if abi==1:code=elf_functions[sym];artifact='original_aggregate_240_native_ELF'
  else:
   obj=(initial/(key+'.obj')).read_bytes();hdr=struct.unpack_from('<HHIIIHH',obj);req(hdr[0]==0x8664 and hdr[1]==1,'native exact COFF x64 single section')
   sec=struct.unpack_from('<8sIIIIIIHHI',obj,20);req(sec[0].rstrip(b'\0')==b'.text' and sec[7]==0 and sec[4]==60,'exact native private static text extent');code=obj[sec[4]:sec[4]+sec[3]];req(obj==_coff(code,sym),'actual initial native COFF exact independent reference')
   if z['prior_exact']:req(sha(obj)==old[abi][name]['actual_native_coff_sha256'],'actual exact original native COFF')
   coffs[sha(obj)]=obj.hex();artifact=sha(obj)
  got,bt,jt=decode(code,vals,abi)
  if z['prior_exact']:req(code.hex()==old[abi][name]['actual_code_hex'] and bt==old[abi][name]['actual_branch_target'] and jt==old[abi][name]['actual_join_target'],'exact original machine code and CFG target boundaries')
  rawproof=(initial/(key+'.smt2')).read_bytes();orig=z3.Solver();orig.set(timeout=10000);orig.from_string(rawproof.decode());req(orig.check()==z3.unsat,'actual retained initial static proof UNSAT')
  rebuilt=z3.Solver();rebuilt.set(timeout=10000);rebuilt.add(got!=expected(case,vals));req(rebuilt.check()==z3.unsat,'independent static same-source machine proof')
  eq=z3.Solver();eq.set(timeout=10000);eq.add(z3.Xor(z3.And(*orig.assertions()),z3.And(*rebuilt.assertions())));req(eq.check()==z3.unsat,'exact retained/rebuilt proof formula equivalence')
  queries[sha(rawproof)]=base64.b64encode(rawproof).decode();results.append({'source':name,'abi':abi,'source_sha256':sha(raw),'core_sha256':c.sha256,'native_descriptor':desc,'machine_hex':code.hex(),'static_artifact':artifact,'proof_sha256':sha(rawproof),'actual_branch_target':bt,'actual_join_target':jt,'historical_exact':z['prior_exact'],'not_target_abi_qualified':True});static_checks+=1
req(len(results)==482 and len(coffs)==242,'exact 240 historical SysV aggregate +242 native COFF machine bytes')
for name,b in [('queries.json.gz',wire(queries)),('coff_objects.json.gz',wire(coffs)),('static_objects.json.gz',wire({'aggregate_elf':original.hex(),'aggregate_link':linked.hex()}))]:(out/name).write_bytes(gzip.compress(b,mtime=0,compresslevel=9))
report={'status':'ACTUAL_STATIC_SOURCE_TO_JOIN_TARGET_BOUNDED_MAPPING_REFUSED','exact_raw_source_report_sha256':h(source/'report.json'),'exact_prior_target_report_sha256':h(prior/'REPORT.json'),'observed_initial_mapping_refusal':'E_NATIVE_MAPPING: bounded explicit native symbol set required','original_symbol_count':240,'unchanged_mapping_bound':128,'actual_original_aggregate_elf_sha256':sha(original),'actual_original_aggregate_linked_sha256':sha(linked),'actual_original_aggregate_static_readback_funcs':len(elf_functions),'actual_native_ms_coff_static_objects':len(coffs),'actual_persisted_machine_bytes_direct_proof_replayed':static_checks,'actual_independently_rebuilt_static_proofs':static_checks,'actual_original_rebuilt_formula_equiv_unsat':static_checks,'actual_historical_static_matches':sum(z['historical_exact'] for z in results),'new_ms_static_objects':sum(not z['historical_exact'] for z in results),'new_sysv_no_persisted_machine_bytes_not_qualified':2,'initial_target_abi_not_executed':True,'interrupted_subsequent_partition_attempt_not_qualified':True,'no_subsequent_target_execution_or_remap_authorized':True,'production':False,'native_B3':False,'ordinary_default_changed':False,'static_results':results,'compact':{f.name:h(f) for f in out.glob('*.gz')}}
(out/'report.json').write_bytes(wire(report));print(json.dumps({k:v for k,v in report.items() if k!='static_results'},sort_keys=True))
