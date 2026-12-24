from pathlib import Path
import csv,ctypes,hashlib,json,statistics,subprocess,sys
D,OLD,BASE=map(Path,sys.argv[1:4]);old=json.loads((OLD/'actual.json').read_bytes());rows=old['actual_cases'];M=(1<<64)-1
sha=lambda b:hashlib.sha256(b).hexdigest()
native=[ctypes.CDLL(str((OLD/f'dag_module_{i}.so').resolve())) for i in (0,96,192,288)]
for i,r in enumerate(rows):
 f=getattr(native[i//96],r['name']);assert ctypes.string_at(ctypes.cast(f,ctypes.c_void_p).value,len(bytes.fromhex(r['code_hex'])))==bytes.fromhex(r['code_hex'])
s=202612241951
def mix():
 global s
 s=(s+0x9e3779b97f4a7c15)&M;z=s;z=((z^(z>>30))*0xbf58476d1ce4e5b9)&M;z=((z^(z>>27))*0x94d049bb133111eb)&M;return z^(z>>31)
inps=[];bound=[0,1,2,(1<<63)-1,1<<63,M]
for j in range(4096):
 a,b,c,d=[mix() for _ in range(4)]
 if j<36:a=bound[j//6];b=bound[j%6]
 inps.append((a,b,c,d))
def expected(r,v):
 v=list(v)
 for op,a,b,c,d in r['ops']:
  a,b,c,d=v[a],v[b],v[c],v[d]
  if op==1:x=a+b
  elif op==2:x=a-b
  elif op==3:x=a*b
  elif op==4:x=a&b
  elif op==5:x=a|b
  elif op==6:x=a^b
  elif op==7:x=c if a<b else d
  else:x=c if (a^(1<<63))<(b^(1<<63)) else d
  v.append(x&M)
 return v[r['result']]
digest=0;acc=0
for row in rows:
 for v in inps:
  r=expected(row,v);digest=(((digest<<7)|(digest>>57))&M)^r;acc=(acc+r)&M
records=list(csv.reader((D/'RUN.csv').open()));assert records[0][0]=='cpu' and records[1][0]=='correctness' and int(records[1][1])==len(rows)*len(inps) and int(records[1][2])==digest;assert len(records)==34
samples=[]
for rec in records[2:]:
 assert rec[0]=='sample';run,arm,order,cpu,wall,actual=map(int,rec[1:]);assert actual==(acc*16)&M;samples.append(dict(run=run,arm=arm,order=order,cpu_ns=cpu,wall_ns=wall,checksum=actual))
sizes={}
for arm in ('gcc','rust'):
 p=BASE/(arm+'.so');symbols={}
 for l in subprocess.check_output(['nm','-S','--defined-only',str(p)],text=True).splitlines():
  v=l.split()
  if len(v)==4 and v[-1].startswith('conditional_'):
   symbols[v[-1]]=(int(v[0],16),int(v[1],16))
 assert set(symbols)=={r['name'] for r in rows};sizes[arm]={'logical_function_bytes':sum(k[1] for k in symbols.values()),'unique_function_spans_bytes':sum(k[1] for k in set(symbols.values())),'unique_function_spans':len(set(symbols.values())),'dso_sha256':sha(p.read_bytes())}
sizes['hia']={'logical_function_bytes':sum(len(bytes.fromhex(r['code_hex'])) for r in rows),'unique_function_spans':len(rows),'native_dso_sha256s':[sha((OLD/f'dag_module_{i}.so').read_bytes()) for i in (0,96,192,288)]}
ar=json.loads((D/'ELF.json').read_bytes());al=ctypes.CDLL(str((D/'alias.so').resolve()));ptrs=[]
for i,row in enumerate(rows):
 f=getattr(al,row['name']);ptr=ctypes.cast(f,ctypes.c_void_p).value;assert ctypes.string_at(ptr,len(bytes.fromhex(row['code_hex'])))==bytes.fromhex(row['code_hex']);ptrs.append(ptr)
assert len(set(ptrs))==ar['actual_unique_spans']
sizes['alias']={'logical_function_bytes':sum(len(bytes.fromhex(row['code_hex'])) for row in rows),'unique_function_spans_bytes':ar['actual_text_bytes'],'unique_function_spans':len(set(ptrs)),'dso_sha256':sha((D/'alias.so').read_bytes())}
per=len(rows)*len(inps)*16
means={}
for i,arm in enumerate(('hia','gcc','rust','alias')):
 a=[x for x in samples if x['arm']==i];assert len(a)==8
 means[arm]={'median_cpu_ns_per_call':statistics.median(x['cpu_ns']/per for x in a),'median_wall_ns_per_call':statistics.median(x['wall_ns']/per for x in a),'cpu_min_ns_per_call':min(x['cpu_ns']/per for x in a),'cpu_max_ns_per_call':max(x['cpu_ns']/per for x in a)}
output={'schema':'hepta.audit.native-win64-conditional-native-elf-alias-bench.v1','source_receipt_sha256':sha((OLD/'actual.json').read_bytes()),'exact_hia_loaded_spans':len(rows),'actual_four_way_correctness_calls':len(rows)*len(inps)*4,'independent_expected_rows':len(rows)*len(inps),'correctness_digest':digest,'timed_calls_each_arm':per*8,'total_timed_calls':per*32,'core_count':len(rows),'bench_cpu':int(records[0][1]),'samples':samples,'sizes':sizes,'timing':means,'cpu':'shared local Linux host, single allowed CPU, process CPU and monotonic raw wall, eight rotating paired order runs','windows_os_execution':False,'scope':'same fixed 373 pure conditional/arithmetic graphs and Microsoft x64 ABI on Linux; no whole-language performance conclusion'}
(D/'REPORT.json').write_text(json.dumps(output,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in output.items() if k!='samples'},sort_keys=True))
