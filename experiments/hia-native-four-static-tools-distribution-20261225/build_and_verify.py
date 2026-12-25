import argparse, gzip, hashlib, io, json, pathlib, platform, stat, struct, subprocess, tarfile, time, zipfile
from collections import Counter
P=pathlib.Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--compiler-evidence',type=pathlib.Path,default=P.parent/'hia-compiler-filter-exact-E1-custody-20261225');ap.add_argument('--line-evidence',type=pathlib.Path,default=P.parent/'hia-line03-static-packet-filter-20261225');ap.add_argument('--parser-evidence',type=pathlib.Path,required=True);ap.add_argument('--position-evidence',type=pathlib.Path,required=True);ap.add_argument('--output',type=pathlib.Path,required=True);args=ap.parse_args()
C=args.compiler_evidence.resolve();L=args.line_evidence.resolve();R=args.parser_evidence.resolve();Q=args.position_evidence.resolve();OUT=args.output.resolve();OUT.mkdir(parents=True,exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def info(b):return {'bytes':len(b),'sha256':sha(b)}
def j(o):return (json.dumps(o,sort_keys=True,indent=2)+'\n').encode()
cs=json.loads((C/'SUMMARY.json').read_text()); ls=json.loads((L/'SUMMARY.json').read_text());rs=json.loads((R/'SUMMARY.json').read_text());qs=json.loads((Q/'SUMMARY.json').read_text())
def checked_zip(p,h):
 data=p.read_bytes() if isinstance(p,pathlib.Path) else p;assert sha(data)==h,(p,sha(data),h);z=zipfile.ZipFile(io.BytesIO(data));assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()));return z
ca=checked_zip(C/'NATIVE-COMPILER-ARTIFACT.zip',cs['artifact_zip_sha256']);la=checked_zip(L/'NATIVE-LINE03-ARTIFACTS.zip',ls['artifact_zip_sha256'])
ra=checked_zip(R/'NATIVE-HIAPRE03-ARTIFACTS.zip',rs['artifact_zip_sha256'])
qa=checked_zip(Q/'NATIVE-HIAPOS03-ARTIFACTS.zip',qs['artifact_zip_sha256'])
files={
 'bin/hia-positions03-filter':(qa.read('exec-first.elf'),0o755,qs['new_exec_sha256']),
 'source/positions03-filter.hepta':(qa.read('positions-envelope-exec.hepta'),0o644,qs['new_exec_source_sha256']),
 'bin/hia-preflight03-filter':(ra.read('parser-envelope-exec.elf'),0o755,rs['actual_static_sha256']),
 'source/preflight03-filter.hepta':(ra.read('parser-envelope-exec.hepta'),0o644,rs['static_source_sha256']),
 'bin/hia-compile-filter':(ca.read('compiler-filter.elf'),0o755,cs['fresh_E1_sha256']),
 'source/compiler-filter.hepta':(ca.read('compiler-source.hepta'),0o644,cs['fresh_source_sha256']),
 'bin/hia-line03-filter':(la.read('line03-exec.elf'),0o755,ls['exec_sha256']),
 'source/line03-filter.hepta':(la.read('line03-exec.hepta'),0o644,ls['exec_source_sha256']),
}
for name,(b,mode,h) in files.items():assert sha(b)==h,(name,sha(b),h)
readme=b'''# HIA native compilation and static diagnostics, scoped historical build\n\nLinux x86-64 only. Extract the tar archive, preserving executable bits.\n`bin/hia-compile-filter` accepts HIA source on stdin (at most 1 MiB) and writes compiled bytes on stdout. It accepts no arguments. Outputs are bytes only; this distribution never runs generated programs.\n`bin/hia-line03-filter` accepts the existing HIALIN03 packet on stdin: eight bytes HIALIN03, little-endian positive u64 line number, u64 raw-byte-length, u64 zero, then raw bytes. The total cap is 1 MiB (raw cap 1,048,544). Its 40-byte result is the existing five-word line record.\n`bin/hia-preflight03-filter` accepts raw assembly stdin up to 1 MiB, zero arguments. Exit0 delivers a 64-byte LE HIAPRE03 diagnostic envelope (magic, native status, version, reason, phase, physical line, input byte length, Core payload byte length) plus complete payload up to 1,048,512 bytes, not Core admission. Exit3 empty is transport saturation, never a manufactured parser reason. Positions are disabled.\n`bin/hia-positions03-filter` accepts raw assembly stdin up to 1 MiB, zero arguments. A 72-byte HIAPOS03 envelope contains original status/version/reason/phase/line/source length/private Core length/record count; successful output carries only exact 128-byte position records (max 7,680). The private parser Core capacity is 1 MiB. Transport exit3 empty is not an original parser diagnostic. No Core is returned or executed, no full native rendered source map claim.\nAll four executables are unchanged, previously qualified static HIA-built ELF files, not wrappers, and execute independently with no Python, dynamic linker or PATH dependency. Corresponding exact source is included. No installation/default change. This historical source qualification is not current-source cold admission, full language CLI, Agent interface, or full HIA-only replacement. The existing separate HIALIN02 full-raw limit remains unchanged.\n'''
files['README.md']=(readme,0o644,sha(readme))
def elf(b):
 assert b[:16]==b'\x7fELF\x02\x01\x01'+b'\0'*9
 typ,mach,ver,entry,phoff,shoff,flags,ehsize,phsize,phnum,shsize,shnum,shstr=struct.unpack_from('<HHIQQQIHHHHHH',b,16)
 assert (typ,mach,ver,phnum)==(2,62,1,2)
 rows=[struct.unpack_from('<IIQQQQQQ',b,phoff+i*phsize) for i in range(phnum)]
 assert [(r[0],r[1]) for r in rows]==[(1,5),(0x6474e551,6)]
 assert rows[0][5]==rows[0][6]==len(b) and rows[0][3]<=entry<rows[0][3]+rows[0][6]
 return {'type':'ET_EXEC','machine':'EM_X86_64','entry':entry,'program_headers':[{'type':row[0],'flags':row[1],'filesz':row[5],'memsz':row[6]} for row in rows],'interpreter':False,'dynamic_segments':False,'executable_stack':False}
manifest={'schema':'hepta.hia.scoped-native-tools.v1','historical_compiler_PR':2065,'historical_line_PR':2069,'parser_source_sha256':rs['static_source_sha256'],'position_source_sha256':qs['new_exec_source_sha256'],'members':{n:{**info(b),'mode':oct(m),**({'elf':elf(b)} if n.startswith('bin/') else {})} for n,(b,m,h) in files.items()},'scope':{'compile_only':True,'physical_line_packet':True,'static_parser_diagnostics':True,'static_position_records':True,'current_cold_admission':False,'default_changed':False,'generated_program_execution':False,'python_runtime_dependency':False}}
b=j(manifest);files['MANIFEST.json']=(b,0o644,sha(b))
def archive():
 raw=io.BytesIO()
 with gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0,compresslevel=9) as gz:
  with tarfile.open(fileobj=gz,mode='w',format=tarfile.USTAR_FORMAT) as tar:
   for n,(b,m,h) in sorted(files.items()):
    i=tarfile.TarInfo(n);i.size=len(b);i.mode=m;i.uid=i.gid=i.mtime=0;tar.addfile(i,io.BytesIO(b))
 return raw.getvalue()
arc=archive();assert arc==archive();(OUT/'NATIVE-TOOLS.tar.gz').write_bytes(arc)
parts=rs['fresh_raw_archive'];blocks=[]
for item in parts['parts']:
 b=(R/item['path']).read_bytes();assert len(b)==item['bytes'] and sha(b)==item['sha256'];blocks.append(b)
zipdata=b''.join(blocks);assert len(zipdata)==parts['complete_bytes'];rz=checked_zip(zipdata,parts['complete_sha256']);rmanifest=json.loads(rz.read('MANIFEST.json'));assert len(rmanifest)+1==len(rz.namelist())
qm=json.loads((Q/'FRESH-RAW-REDACTED.zip.parts.json').read_bytes());qblocks=[]
for item in qm['parts']:
 b=(Q/item.get('name',item.get('path'))).read_bytes();assert len(b)==item['bytes'] and sha(b)==item['sha256'];qblocks.append(b)
qzip=b''.join(qblocks);qhash=qm.get('sha256',qm.get('complete_sha256'));assert len(qzip)==qm.get('bytes',qm.get('complete_bytes'));qz=checked_zip(qzip,qhash);assert qhash==qs['published_path_redacted_archive_sha256']
redraw=(Q/'PATH-REDACTION.json.gz').read_bytes();assert sha(redraw)==qs['path_redaction_manifest_sha256'];red=json.loads(gzip.decompress(redraw));assert red['published_path_redacted_sha256']==qhash and red['original_raw_sha256']==qs['original_local_raw_archive_sha256'] and len(red['rows'])==red['changed_members']==528
for row in red['rows']:
 b=qz.read(row['path']);assert len(b)==row['published_bytes'] and sha(b)==row['published_sha256']
qreport_raw=gzip.decompress((Q/'REPORT.json.gz').read_bytes());assert sha(qreport_raw)==qs['raw_report_sha256'];qreport=json.loads(qreport_raw);qreceipts={x['static']['receipt_sha256']:x['static'] for x in [*qreport['rows'],*qreport['transport_controls']] if 'static' in x};assert len(qreceipts)==260
fixtures=[]
for tool,z,prefix,summary in [('hia-compile-filter',checked_zip(C/'FRESH-COMPILE-RAW.zip',cs['raw_archive_sha256']),'filter-',cs),('hia-line03-filter',checked_zip(L/'FRESH-RAW.zip',ls['raw_zip_sha256']),'exec-',ls),('hia-preflight03-filter',rz,'exec-',{'raw_members':rmanifest}),('hia-positions03-filter',qz,'exec-',None)]:
 for name in sorted(n for n in z.namelist() if n.startswith(prefix) and n.endswith('/owner.json')):
  d=name.rsplit('/',1)[0]
  def read(suffix):
   key=f'{d}/{suffix}';b=z.read(key)
   if summary is not None:
    record=summary['raw_members'][key];assert sha(b)==record['published_sha256'];assert record['original_sha256']!=record['published_sha256'] or len(b)==record['bytes']
   return b
  req=json.loads(read('request.json'));owner=json.loads(read('owner.json'));assert owner['cleanup']['observed_echild'] and not owner['timed_out']
  inp=read('stdin.raw');stdout=read('stdout.raw');stderr=read('stderr.raw');assert req['input_sha256']==sha(inp)
  if tool=='hia-positions03-filter':
   actual=qreceipts.pop(sha(read('owner.json')));assert actual['input_sha256']==sha(inp) and actual['output_sha256']==sha(stdout) and actual['output_bytes']==len(stdout) and actual['stderr_hex']==stderr.hex() and actual['returncode']==owner['returncode']
  fixtures.append((tool,d,req['arguments'],inp,owner['returncode'],stdout,stderr))
assert Counter(x[0] for x in fixtures)=={'hia-compile-filter':11,'hia-line03-filter':239,'hia-preflight03-filter':257,'hia-positions03-filter':260} and not qreceipts
rows=[]
for idx in range(2):
 target=OUT/f'extracted-{idx}'
 target.mkdir(exist_ok=False)
 with tarfile.open(fileobj=io.BytesIO(arc),mode='r:gz') as tar:
  assert len(tar.getmembers())==len(files)
  for q in tar.getmembers():
   assert q.name in files and q.isfile();b,m,h=files[q.name];assert q.mode==m and tar.extractfile(q).read()==b
  tar.extractall(target,filter='data')
 for n,(b,m,h) in files.items():
  p=target/n;assert p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==m
 for tool,name,args,inp,expected_rc,expected_out,expected_err in fixtures:
  t=time.monotonic_ns();r=subprocess.run([str(target/'bin'/tool),*args],input=inp,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={'PATH':'','LANG':'C','LC_ALL':'C'},cwd=target,timeout=15);ns=time.monotonic_ns()-t
  assert (r.returncode,r.stdout,r.stderr)==(expected_rc,expected_out,expected_err),(idx,tool,name,r.returncode,expected_rc,info(r.stdout),info(expected_out))
  rows.append({'extraction':idx,'tool':tool,'case':name,'arguments':args,'input':info(inp),'stdout':info(r.stdout),'stderr':info(r.stderr),'exit':r.returncode,'wall_ns':ns})
 print('actual extraction',idx,'calls',len(fixtures),'passed',flush=True)
report={'status':'PASS_SCOPED_NATIVE_DISTRIBUTION','archive':info(arc),'deterministic_archive':True,'fresh_extractions':2,'actual_process_calls':len(rows),'case_counts':dict(Counter(x['tool'] for x in rows)),'returncodes':dict(Counter(str(x['exit']) for x in rows)),'manifest':manifest,'platform':platform.platform(),'empty_path':True,'outputs_executed':False,'published_predecessor_archives_verified':True,'observations':rows}
(OUT/'REPORT.json.gz').write_bytes(gzip.compress(j(report),mtime=0));(OUT/'SUMMARY.json').write_bytes(j({k:v for k,v in report.items() if k!='observations'}));(OUT/'README.md').write_bytes(readme)
print(json.dumps({k:v for k,v in report.items() if k not in ('observations','manifest')},indent=2))
