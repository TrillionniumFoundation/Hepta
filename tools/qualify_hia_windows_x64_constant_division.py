#!/usr/bin/env python3
"""Exact-source proof-first ordinary Win64 COFF fixture and scoped native host qualification."""
from __future__ import annotations
import argparse,hashlib,json,os,platform,re,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from experiments.hia_win64_constant_division_20261224 import qualify as q
from tests.test_hia_windows_x64_constant_division_plan import core,plan,TARGET
from hepta.hia_windows_x64_constant_division_plan import build_verified_windows_x64_constant_division_object
from hepta.hia_windows_x64_constant_division_validation import validate_windows_x64_constant_division_object
from hepta.hia_windows_x64_scalar_validation import bind_windows_x64_scalar_object
FIXTURE=ROOT/'experiments/hia_win64_constant_division_20261224'
SCHEMA='hepta.hia.win64-constant-divide-fixtures.v1'
SUFFIXES=('.core.hepta','.obj','.proof.json','.build.json','.cases.bin','.h')

def h(b):return hashlib.sha256(b).hexdigest()
def require(ok,why):
 if not ok:raise ValueError(why)
def write_json(p,v):p.write_bytes((json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode())
def read_regular(p,limit):
 require(p.is_file() and not p.is_symlink(),'ordinary fixture file required');a=p.stat();require(0<a.st_size<=limit,'bounded fixture bytes');b=p.read_bytes();z=p.stat()
 fields=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
 require(fields(a)==fields(z) and len(b)==a.st_size,'fixture changed');return b

def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args],timeout=30).decode().strip()
def pin(expected):
 require(type(expected)is str and re.fullmatch('[0-9a-f]{40}',expected) and git('rev-parse','HEAD')==expected,'exact clean source commit required')
 require(not git('status','--porcelain=v1','--untracked-files=all'),'clean exact source checkout required');return {'commit':expected,'tree':git('rev-parse','HEAD^{tree}')}
def new_path(p):
 p=p.resolve();require(p!=ROOT and ROOT not in p.parents and not p.exists(),'new evidence directory outside source required');p.mkdir(parents=True);return p

def validate_receipt(proof,version,d,v,m,s,raw,obj):
 require(proof['ok'] and proof['status']=='verified_object_not_executed' and proof['version']==version and proof['target']==TARGET
         and proof['core_sha256']==h(raw) and proof['artifact_sha256']==h(obj) and proof['divisor_u64_decimal']==str(d)
         and (proof['decoded_variant'],proof['decoded_magic_u64_decimal'],proof['decoded_shift'])==(v,str(m) if m is not None else None,s)
         and [x['result'] for x in proof['obligations']]==['sat','unsat','unsat'] and proof['scope']['producer_used'] is False
         and proof['scope']['plan_used'] is False and proof['scope']['native_windows_execution_observed'] is False,'exact independent proof binding required')

def prepare(out,source):
 require(platform.system()=='Linux' and platform.machine()=='x86_64','Linux AMD64 producer required');rows=[]
 for i,(version,d,v,m,s) in enumerate(q.SPECS):
  stem=f'leaf{i:02d}';c=core(d);raw=c.canonical_bytes;obj_path=out/(stem+'.obj');(out/(stem+'.core.hepta')).write_bytes(raw)
  receipt=build_verified_windows_x64_constant_division_object(c,obj_path,target=TARGET,version=version,machine_plan=plan(c,version,d,v,m,s));proof=receipt.pop('proof');obj=read_regular(obj_path,512);validate_receipt(proof,version,d,v,m,s,raw,obj)
  text,binding=bind_windows_x64_scalar_object(obj,export='divide',target=TARGET);require(binding==proof['object_binding'],'complete object text proof')
  write_json(out/(stem+'.proof.json'),proof);write_json(out/(stem+'.build.json'),receipt)
  (out/(stem+'.cases.bin')).write_bytes(q.corpus(version,d));(out/(stem+'.h')).write_bytes(q.expected_header(version,d,text))
  files={suffix:h(read_regular(out/(stem+suffix),1024*1024)) for suffix in SUFFIXES}
  rows.append({'id':stem,'version':version,'divisor_u64_decimal':str(d),'variant':v,'magic_u64_decimal':str(m) if m is not None else None,'shift':s,
               'core_sha256':c.sha256,'text_sha256':h(text),'text_hex':text.hex(),'text_bytes':len(text),'object_bytes':len(obj),'files':files,'case_count':len(q.values(version,d))})
 manifest={'schema':SCHEMA,'source':source,'producer':'Linux x86_64 hosted direct COFF','native_windows_execution_observed':False,'rows':rows,
           'expected_cases':sum(r['case_count'] for r in rows),'observer_sources':{name:h(read_regular(FIXTURE/name,1024*1024)) for name in ('driver.c','observe_linux.S','observe_windows.asm','qualify.py')}}
 write_json(out/'manifest.json',manifest);return manifest

def verify_inputs(bundle,source,*,reprove=True):
 require(bundle.is_dir() and not bundle.is_symlink(),'normal fixture bundle required');expected={'manifest.json'}|{f'leaf{i:02d}'+s for i in range(len(q.SPECS)) for s in SUFFIXES}
 require({p.name for p in bundle.iterdir()}==expected,'exact fixture member inventory');mb=read_regular(bundle/'manifest.json',1024*1024);manifest=json.loads(mb)
 require(manifest['schema']==SCHEMA and manifest['source']==source and manifest['native_windows_execution_observed'] is False and len(manifest['rows'])==len(q.SPECS),'exact source and original fixture count')
 for name,digest in manifest['observer_sources'].items():require(name in ('driver.c','observe_linux.S','observe_windows.asm','qualify.py') and h(read_regular(FIXTURE/name,1024*1024))==digest,'observer source differs')
 require(set(manifest['observer_sources'])=={'driver.c','observe_linux.S','observe_windows.asm','qualify.py'},'exact observer inventory')
 for i,(row,(version,d,v,m,s)) in enumerate(zip(manifest['rows'],q.SPECS,strict=True)):
  stem=f'leaf{i:02d}';require(row['id']==stem and (row['version'],row['divisor_u64_decimal'],row['variant'],row['magic_u64_decimal'],row['shift'])==(version,str(d),v,str(m) if m is not None else None,s),'exact original plan fixture')
  require(set(row['files'])==set(SUFFIXES),'exact file digest inventory');data={suffix:read_regular(bundle/(stem+suffix),1024*1024) for suffix in SUFFIXES}
  require(all(h(data[suffix])==row['files'][suffix] for suffix in SUFFIXES),'fixture file digest differs')
  raw=data['.core.hepta'];obj=data['.obj'];c=core(d);require(raw==c.canonical_bytes and h(raw)==row['core_sha256'] and len(obj)==row['object_bytes'],'exact canonical source and object extent')
  proof=json.loads(data['.proof.json']);build=json.loads(data['.build.json']);validate_receipt(proof,version,d,v,m,s,raw,obj);require(build['artifact_sha256']==h(obj) and build['core_sha256']==h(raw),'exact original publication receipt')
  text,binding=bind_windows_x64_scalar_object(obj,export='divide',target=TARGET);require(binding==proof['object_binding'] and h(text)==row['text_sha256'] and text.hex()==row['text_hex'] and len(text)==row['text_bytes'],'complete exact object text extent')
  require(data['.cases.bin']==q.corpus(version,d) and data['.h']==q.expected_header(version,d,text) and row['case_count']==len(q.values(version,d)),'exact independent original corpus/header')
  if reprove:
   local=validate_windows_x64_constant_division_object(raw,obj,target=TARGET,version=version);validate_receipt(local,version,d,v,m,s,raw,obj);require(local['object_binding']==binding,'independent local COFF binding')
 require(manifest['expected_cases']==sum(row['case_count'] for row in manifest['rows']),'exact aggregate original corpus coverage')
 return manifest,h(mb)

def windows_native_commands(cl,link,work,caller,obj,exe):
    """Compile only the observer C source; give HIA COFF exclusively to link.exe."""
    cobj=work/'driver.obj'
    compile_observer=[cl,'/nologo','/c','/O2','/W4','/TC','/I'+str(work),FIXTURE/'driver.c','/Fo'+str(cobj)]
    link_original=[link,'/nologo','/MACHINE:X64','/SUBSYSTEM:CONSOLE','/INCREMENTAL:NO','/EXPORT:divide','/OUT:'+str(exe),cobj,caller,obj]
    return compile_observer,link_original

def qualify(bundle,out,source,*,mode):
 native=mode=='windows';require((native and platform.system()=='Windows' and platform.machine().lower()=='amd64') or (mode=='linux_cross_abi' and platform.system()=='Linux' and platform.machine()=='x86_64'),'actual requested host required')
 manifest,manifest_sha=verify_inputs(bundle,source,reprove=True);commands=[];records=[]
 def run(label,args,cwd,timeout=60):
  r=subprocess.run([str(x) for x in args],cwd=cwd,capture_output=True,timeout=timeout)
  (out/(label+'.stdout')).write_bytes(r.stdout);(out/(label+'.stderr')).write_bytes(r.stderr);commands.append({'label':label,'exit':r.returncode,'stdout_sha256':h(r.stdout),'stderr_sha256':h(r.stderr),'stdout_bytes':len(r.stdout),'stderr_bytes':len(r.stderr)})
  require(r.returncode==0,'actual command failure '+label+': '+r.stderr.decode(errors='replace')[-2000:]);return r.stdout
 if native:
  ml=shutil.which('ml64.exe');cl=shutil.which('cl.exe');link=shutil.which('link.exe');require(ml and cl and link,'preinstalled MSVC x64 observer tools required');caller=out/'observer.obj'
  run('assemble-observer-only',[ml,'/nologo','/Cp','/c','/Fo'+str(caller),FIXTURE/'observe_windows.asm'],out)
 else:
  cc=shutil.which('cc');ld=shutil.which('ld');require(cc and ld,'existing Linux cc and GNU ld required');caller=out/'observer.o'
  run('assemble-observer-only',[cc,'-c',FIXTURE/'observe_linux.S','-o',caller],out)
 for row in manifest['rows']:
  stem=row['id'];d=int(row['divisor_u64_decimal']);version=row['version'];text=bytes.fromhex(row['text_hex']);work=out/stem;work.mkdir()
  header=work/'case_data.h';header.write_bytes(read_regular(bundle/(stem+'.h'),1024*1024));obj=(bundle/(stem+'.obj')).resolve();cases=(bundle/(stem+'.cases.bin')).resolve();exe=work/('observer.exe' if native else 'observer')
  if native:
   compile_cmd,link_cmd=windows_native_commands(cl,link,work,caller,obj,exe)
   run(stem+'-compile-observer-only',compile_cmd,work)
   run(stem+'-link-original-coff',link_cmd,work)
   pe=q.bind_pe(read_regular(exe,32*1024*1024),text);raw=run(stem+'-native',[exe,obj,cases],work);actual=q.verify_raw(raw,version,d,text,host='native_windows_amd64',pe=pe)
  else:
   run(stem+'-link-linux-observer',[cc,'-O2','-Wall','-Wextra','-Werror','-I',work,FIXTURE/'driver.c',caller,'-o',exe],work)
   static=work/'static-only.exe';run(stem+'-static-pe-link',[ld,'-mi386pep','--entry=divide','--export-all-symbols','-o',static,obj],work)
   pe=q.bind_pe(read_regular(static,32*1024*1024),text);raw=run(stem+'-raw-cross-abi',[exe,obj,cases],work);actual=q.verify_raw(raw,version,d,text,host='linux_cross_abi')
  records.append({'id':stem,'core_sha256':row['core_sha256'],'object_sha256':row['files']['.obj'],'text_sha256':row['text_sha256'],'text_bytes':row['text_bytes'],
                  'observer_exe_sha256':h(read_regular(exe,32*1024*1024)),'pe_binding':pe,'pe_execution_observed':native,'observation':actual})
 result={'status':'PASS_ACTUAL_WINDOWS_AMD64' if native else 'PASS_LINUX_MICROSOFT_CROSS_ABI_AND_STATIC_PE_ONLY','source':source,'manifest_sha256':manifest_sha,
         'native_windows_execution_observed':native,'actual_calls':sum(r['observation']['actual_calls'] for r in records),'actual_abi_rows':sum(r['observation']['actual_abi_rows'] for r in records),
         'mapping_rows':sum(r['observation']['mapping_rows'] for r in records),'records':records,'commands':commands,'production_activated':False,'whole_platform_qualified':False}
 require(result['actual_calls']==manifest['expected_cases'],'complete original and boundary corpus coverage');write_json(out/'summary.json',result);return result

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=('prepare','linux_cross_abi','windows'),required=True);parser.add_argument('--expected-commit',required=True);parser.add_argument('--fixtures',type=Path);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
 source=pin(args.expected_commit);out=new_path(args.output)
 if args.mode=='prepare':result=prepare(out,source)
 else:
  require(args.fixtures is not None,'exact fixture directory required');result=qualify(args.fixtures.resolve(),out,source,mode=args.mode)
 print(json.dumps({'status':result.get('status','PROOF_OBJECTS_ONLY'),'source':source,'native_windows_execution_observed':result['native_windows_execution_observed'],'actual_calls':result.get('actual_calls',0),'expected_cases':result.get('expected_cases')}))

if __name__=='__main__':main()
