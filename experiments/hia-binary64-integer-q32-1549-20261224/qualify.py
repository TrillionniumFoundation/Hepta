#!/usr/bin/env python3
"""Actual stock source, independent exact/Rust oracle and x64 direct conversion qualification."""
import argparse,collections,gzip,hashlib,importlib.util,json,platform,shutil,struct,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from oracle import FORWARD,REVERSE,EXPORTS,forward,reverse,datasets,MASK,S,INF
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def require(ok,why):
 if not ok:raise ValueError(why)
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def run(cmd,t=60):
 r=subprocess.run([str(v) for v in cmd],capture_output=True,timeout=t);require(r.returncode==0,'actual command failed '+r.stderr.decode(errors='replace')[-500:]+' stdout '+r.stdout.decode(errors='replace')[-300:]);return r.stdout,r.stderr
def fnv_rows(rows):
 h=14695981039346656037
 for row in rows:
  for v in row:h=((h^v)*1099511628211)&MASK
 return f'{h:016x}'
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve(strict=True);rust=a.rustc.resolve(strict=True);out=a.output.absolute()
 require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh external output required');require(shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'disk floor3.5GiB');require(platform.system()=='Linux' and platform.machine()=='x86_64','actual x64 required')
 require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock source')
 sys.path.insert(0,str(core));from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();src=(HERE/'binary64_integer_q32.hepta').read_bytes();checked=assemble_program(src);require(set(checked.as_dict()['exports'])==set(EXPORTS),'exact conversion export inventory')
 pr=gzip.decompress((HERE/'ACTUAL_SOURCE_PROOFS.json.gz').read_bytes());proof=json.loads(pr);require(proof['source']==pin(src) and proof['verified_core']==pin(checked.canonical_bytes) and len(proof['actual_UNSAT_queries'])==23 and all(v['actual']=='unsat' for v in proof['actual_UNSAT_queries']),'actual source proof differs')
 # Each mutant exercises actual stock VM, not mutated machine code.
 mutants=[]
 for label,before,after,export,x in [
  ('forward_sticky_lost',b'jammed:u64 = bit.or(q,sticky_bit)',b'jammed:u64 = bit.or(q,zero)',FORWARD[0],(1<<63)+1025),
  ('forward_round_ties_up',b'inc:bool = bool.or(above,odd_tie)',b'inc:bool = bool.or(above,at_half)',FORWARD[0],(1<<53)+1),
  ('wrong_signed_magnitude',b'negated:u64 = int.sub.wrap(zero,bits)',b'negated:u64 = int.add.wrap(zero,bits)',FORWARD[1],MASK),
  ('wrong_Q32_forward_scale',b'fn u64_q32_to_binary64_bits(x:u64) -> (u64) effects(trap) entry(start)\nblock start(x:u64)\n  base:u64 = const() {"value":991}',b'fn u64_q32_to_binary64_bits(x:u64) -> (u64) effects(trap) entry(start)\nblock start(x:u64)\n  base:u64 = const() {"value":992}',FORWARD[2],1),
  ('reverse_round_ties_up',b'increment:bool = bool.or(above_half,tie_odd)',b'increment:bool = bool.or(above_half,at_half)',REVERSE[1],0x3fe0000000000000),
  ('unsigned_negative_admitted',b'wrong_unsigned_negative:bool = bool.and(negative_unsigned,nonzero_mag)',b'wrong_unsigned_negative:bool = bool.and(negative_unsigned,special)',REVERSE[0],0xbff0000000000000),
  ('unsigned_valid_high_exponent_refused',b'too_large_exp:bool = compare.gt(exp,large_max)',b'too_large_exp:bool = compare.ge(exp,large_max)',REVERSE[0],0x43e0000000000000),
  ('wrong_signed_Q32_min_limit',b'negative_limit:u64 = const() {"value":9223372036854775808}',b'negative_limit:u64 = const() {"value":9223372036854775807}',REVERSE[4],0xc1e0000000000000),
  ('wrong_nan_status_priority',b'special_status:u32 = select(has_fraction,nan_code,infinity_code)',b'special_status:u32 = select(has_fraction,infinity_code,nan_code)',REVERSE[0],INF|1),
  ('wrong_Q32_reverse_scale',b'fn binary64_rne_u64_q32_value(bits:u64) -> (u64) effects(trap) entry(start)\nblock start(bits:u64)\n  scale:u64 = const() {"value":32}',b'fn binary64_rne_u64_q32_value(bits:u64) -> (u64) effects(trap) entry(start)\nblock start(bits:u64)\n  scale:u64 = const() {"value":31}',REVERSE[3],0x3ff0000000000000)]:
  require(src.count(before)==1,'exact source mutation seam differs '+label);m=assemble_program(src.replace(before,after,1));r=execute_program(m,export,[x]);values=forward(x) if export in FORWARD else reverse(x);want=values[(FORWARD if export in FORWARD else REVERSE).index(export)];require(r['status']=='returned' and r['result']!=want,'actual mutation not discriminating '+label);mutants.append({'case':label,'export':export,'input':x,'actual_mutated_VM':r['result'],'independent_expected':want,'mutated_core':pin(m.canonical_bytes),'mutated_machine_executed':False})
 out.mkdir(mode=0o700);rversion=run([rust,'--version'])[0].decode().strip();require(rversion.startswith('rustc 1.95.0 '),'pinned Rust version');ref=out/'rust_reference';run([rust,'--edition=2024','-C','opt-level=2',HERE/'reference.rs','-o',ref])
 fgroups,rgroups=datasets();fvals=[v for _,vs in fgroups for v in vs];rvals=[v for _,vs in rgroups for v in vs];frows=[(v,*forward(v)) for v in fvals];rrows=[(v,*reverse(v)) for v in rvals]
 refpins={}
 for name,rows,width in [('forward',frows,4),('reverse',rrows,6)]:
  inp=b''.join(struct.pack('<Q',v[0]) for v in rows);expected=b''.join(struct.pack('<'+'Q'*width,*v[1:]) for v in rows);actual=subprocess.run([str(ref),name],input=inp,capture_output=True,timeout=40);require(actual.returncode==0 and actual.stdout==expected,'actual Rust versus exact independent '+name+' differs');refpins[name]={'input':pin(inp),'actual_output':pin(actual.stdout),'rows':len(rows)}
 print('ACTUAL_RUST_REFERENCE',len(frows),len(rrows),flush=True)
 vms={'forward':[],'reverse':[]}
 vm_f=fgroups[0][1]+fgroups[1][1][::4]+fgroups[2][1][::4]+fgroups[3][1][-128:]
 vm_r=rgroups[0][1]+rgroups[1][1][::127]+rgroups[2][1][::13]+rgroups[3][1][-128:]
 for label,vs,exports,oracle in [('forward',vm_f,FORWARD,forward),('reverse',vm_r,REVERSE,reverse)]:
  for x in vs:
   result=[]
   for name in exports:
    r=execute_program(checked,name,[x]);require(r['status']=='returned','actual stock VM failed');result.append(r['result'])
   require(tuple(result)==oracle(x),'actual source VM mismatch '+label+' '+hex(x));vms[label].append((x,*result))
 print('ACTUAL_STOCK_VM',len(vm_f),len(vm_r),flush=True)
 # Existing exact stock emitted direct object; prior independent ELF
 # binding source reused from immutable coalesced experiment without edits.
 helper=out/'prior_elf.py';helper.write_bytes(git(core,'show','d5bb880f08a168c916cda32fc13ca75b53c87d59:experiments/hia-binary64-coalesced-1549-20261224/elf_binding.py'));sp=importlib.util.spec_from_file_location('prior_elf',helper);eb=importlib.util.module_from_spec(sp);sp.loader.exec_module(eb);eb.EXPORTS=EXPORTS
 obj=out/'binary64_integer_q32.x86_64.o';shared=out/'binary64_integer_q32.x86_64.so';arm=out/'binary64_integer_q32.aarch64.o';im=emit_program_machine(checked);text,xi=eb.inspect_object(im.object_bytes,62);require(text==im.text_bytes and im.core_sha256==checked.sha256 and set(im.exports)==set(EXPORTS),'stock x64 exact emission')
 ol=[];sl=[];rr=compile_program_machine(im,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=ol,timeout_seconds=20);require(not ol and obj.read_bytes()==im.object_bytes and rr['claims']['direct_machine_code'] and not rr['claims']['external_linker_used'] and all(not rr['claims'][k] for k in ('llvm_ir_used','llvm_codegen_used','assembler_used','rust_codegen_used','c_codegen_used','fallback_used')),'actual direct object claims differ')
 sr=compile_program_machine(im,program=checked,output=shared,kind='shared',linker='ld',command_log=sl,timeout_seconds=20);require(sr['claims']['direct_machine_code'] and sr['claims']['external_linker_used'] and not sr['claims']['assembler_used'],'stock link claims differs');binding=eb.bind_linked_text(obj.read_bytes(),shared.read_bytes());symbols=eb.inspect_symbols(shared.read_bytes())
 rows,names,data,st=eb.elf(shared.read_bytes(),62,3);lt=names.index('.text');anchor=next(v for v in eb.symbol_table(rows,names,data,st,'.dynsym') if v['name']==FORWARD[0]);file_off=rows[lt][4];anchor_off=anchor['value']-rows[lt][3];neg=[]
 for label,offset in [('wrong_nonrelocation_byte',file_off),('wrong_relocated_call',file_off+binding['original_relocations'][0]['object_text_offset'])]:
  b=bytearray(shared.read_bytes());b[offset]^=1
  try:eb.bind_linked_text(obj.read_bytes(),bytes(b))
  except ValueError as e:neg.append({'case':label,'actual_refusal':str(e),'mutated_machine_executed':False})
  else:raise ValueError('changed linked image admitted')
 ae=emit_program_aarch64_direct(checked);at,ai=eb.inspect_object(ae.object_bytes,183);require(at==ae.text_bytes and ae.core_sha256==checked.sha256 and set(ae.exports)==set(EXPORTS),'stock A64 exact emission');arm.write_bytes(ae.object_bytes)
 fpacked=b''.join(struct.pack('<5Q',*r) for r in frows);rpacked=b''.join(struct.pack('<7Q',*r) for r in rrows);fixture=out/'fixture.bin';fixture.write_bytes(b'HIA64IQ3'+struct.pack('<Q',len(frows))+fpacked+struct.pack('<Q',len(rrows))+rpacked)
 obs=out/'observer';run(['gcc','-O2','-Wall','-Wextra','-Werror',HERE/'observer.c','-ldl','-o',obs]);raw,stderr=run([obs,shared,fixture,file_off,len(text),anchor_off]);require(not stderr,'actual native stderr')
 expected=f'PASS forward {len(frows)} {len(frows)*4} {fnv_rows(frows)}\nPASS reverse {len(rrows)} {len(rrows)*6} {fnv_rows(rrows)}\nPASS entire_loaded_linked_text_pre_post\n'.encode();require(raw==expected,'actual native full result rows differ '+raw.decode())
 counts={name:dict(collections.Counter(v[1+2*j] for v in rrows)) for j,name in enumerate(('u64','u64_q32','i64_q32'))}
 archive=out/'MACHINE_ARTIFACTS.zip';members={p.name:p.read_bytes() for p in (obj,shared,arm)}
 with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
  for n,b in sorted(members.items()):
   zi=zipfile.ZipInfo(n,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zi.compress_type=zipfile.ZIP_DEFLATED;zz.writestr(zi,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 with zipfile.ZipFile(archive) as zz:require({n:zz.read(n) for n in zz.namelist()}==members,'actual artifact archive readback differs')
 require(shared.read_bytes()==members[shared.name],'actual shared image changed');_require_source_scope();require(not git(core,'status','--short'),'stock source changed')
 report={'schema':'hepta.audit.binary64-integer-q32-conversion-1549.v1','status':'ACTUAL_PURE_HIA_INTEGER_Q32_CONVERSION_X64_RUST_ORACLE_PASS','exact_core':CORE,'exact_tree':TREE,'actual_source':pin(src),'actual_verified_core':pin(checked.canonical_bytes),'actual_source_proof_report':pin(pr),'actual_new_UNSAT_count':23,'actual_source_mutation_controls':mutants,'actual_forward_dataset_counts':{k:len(v) for k,v in fgroups},'actual_reverse_dataset_counts':{k:len(v) for k,v in rgroups},'actual_rust_version':rversion,'actual_rust_reference_binary':pin(ref.read_bytes()),'actual_rust_reference_traces':refpins,'actual_forward_rows':len(frows),'actual_reverse_rows':len(rrows),'actual_forward_native_calls':len(frows)*4,'actual_reverse_native_calls':len(rrows)*6,'actual_total_native_calls':len(frows)*4+len(rrows)*6,'actual_stock_VM_rows':{k:len(v) for k,v in vms.items()},'actual_stock_VM_calls':len(vm_f)*4+len(vm_r)*6,'actual_stock_VM_packed_rows':{k:pin(b''.join(struct.pack('<'+'Q'*len(r),*r) for r in v)) for k,v in vms.items()},'actual_forward_packed_rows':pin(fpacked),'actual_reverse_packed_rows':pin(rpacked),'actual_reverse_status_counts':counts,'actual_x64_native_observer_stdout':raw.decode(),'actual_link_binding':binding,'actual_two_link_negative_controls':neg,'actual_x64_loaded_entire_linked_text_pre_post':binding['linked_text'],'actual_x64_object':pin(obj.read_bytes()),'actual_x64_structure':xi,'actual_x64_shared':pin(shared.read_bytes()),'actual_loaded_export_pins':{k:pin(v) for k,v in symbols.items()},'actual_A64_object_only':pin(arm.read_bytes()),'actual_A64_structure':ai,'actual_fixture':pin(fixture.read_bytes()),'actual_archive':pin(archive.read_bytes()),'artifact_members':{k:pin(v) for k,v in members.items()},'scope':'complementary pure integer and Q32 exact RNE raw-u64 bitpattern conversion; statuses 0 OK,1 NaN,2 infinity,3 range, result zero on refuse; unsigned negative accepted only rounded zero; no typed f64, no original API changes','whole_backend_refinement_proved':False,'production_or_owner_executed':False}
 raw=wire(report);require(not any(x in raw for x in (b'/workspace/',b'/home/',b'/tmp/')),'private path in report');(out/'PUBLIC_REPORT.json').write_bytes(raw);print(json.dumps({'actual_report':pin(raw),'counts':counts,'total_native_calls':report['actual_total_native_calls'],'VM_calls':report['actual_stock_VM_calls']},sort_keys=True),flush=True)
if __name__=='__main__':main()
