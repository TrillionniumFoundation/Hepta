"""Exercise the unchanged original admission expressions on complete trace data."""
from pathlib import Path
import ast,copy,gzip,hashlib,json,re,time,zipfile
from hashlib import sha256

BASE=Path('/tmp/hia-cold-tail-diagnostic-a0c846c577cc-v1/diagnostic-D29')
ORIGINAL=Path('/tmp/f29-original-positive-workflows-v1/formal')

def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def write(name,raw):
 path=BASE/name;path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('xb') as f:f.write(raw)
 assert path.read_bytes()==raw
 return pin(raw)

class DataTrace:
 def __init__(self,raw):self.raw=raw
 def read_text(self):return self.raw.decode()
 def read_bytes(self):return self.raw

def main():
 started=time.monotonic_ns();before=(BASE/'before.py').read_bytes();after=(BASE/'after.py').read_bytes()
 assert pin(before)['git_blob']=='0951785a6e540c24e4f763438be8f2af2f3936b0'
 ta,tb=ast.parse(before),ast.parse(after)
 f=lambda t:next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='_native_call')
 a,b=f(ta),f(tb)
 def command(n):return next(x for x in n.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='command' for t in x.targets))
 oldcmd=copy.deepcopy(command(a));newcmd=command(b);newcmd.value=copy.deepcopy(oldcmd.value)
 assert ast.dump(a,include_attributes=False)==ast.dump(b,include_attributes=False)
 original_function=ast.get_source_segment(before.decode(),a).encode()+b'\n'
 write('trace-admission/original-native-call.py',original_function)
 trial=next(n for n in a.body if isinstance(n,ast.Try))
 index=next(i for i,n in enumerate(trial.body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='text' for t in n.targets))
 statements=trial.body[index:-1]
 assert len(statements)==4 and isinstance(trial.body[-1],ast.Return)
 assert [type(n).__name__ for n in statements]==['Assign','Assign','Expr','Expr']
 helpers=[n for n in ta.body if isinstance(n,ast.FunctionDef) and n.name in ('_require','_pin')]
 assert len(helpers)==2
 ns={'re':re,'sha256':sha256};exec(compile(ast.Module(body=helpers,type_ignores=[]),'exact-original-data-helpers','exec'),ns)
 block=compile(ast.Module(body=statements,type_ignores=[]),'exact-original-four-admission-statements','exec')
 def evaluate(raw,argv):
  local={'trace':DataTrace(raw),'argv':argv,'row':{}}
  exec(block,ns,local);return local['row']
 inventory=json.loads((ORIGINAL/'full-readback.json').read_bytes());rows={r['path']:r for r in inventory['all_members']}
 tracepath='hia-formal-cold.native-cold.observer/native-owner.exec.trace';observerpath='hia-formal-cold.native-cold.observer/build.json'
 with zipfile.ZipFile(ORIGINAL/'original.zip') as z:
  raw=z.read(tracepath);observerraw=z.read(observerpath)
 for name,data in [(tracepath,raw),(observerpath,observerraw)]:
  assert pin(data)=={k:rows[name][k] for k in ('bytes','sha256','git_blob')}
 observer=json.loads(observerraw);assert len(observer['calls'])==1
 call=observer['calls'][0];assert call['returncode']==0 and call['native_descendants_only']
 assert call['trace']=={k:pin(raw)[k] for k in ('bytes','sha256')}
 old=evaluate(raw,call['argv']);assert old['execve']==call['execve']==1 and old['execveat']==call['execveat']==51203
 lines=raw.decode().splitlines(keepends=True);decorated=[];complete_syscalls=0
 for line in lines:
  match=re.fullmatch(r'(\d+\s+)(.*?)(\n?)',line);assert match
  prefix,body,newline=match.groups()
  timed=bool(re.search(r'(?:^|\s)(?:execve|execveat)\(',body) or '<... execve' in body) and ' = ' in body
  if timed:body+=' <0.000001>';complete_syscalls+=1
  decorated.append(prefix+'1796400000.123456 '+body+newline)
 transformed=''.join(decorated).encode();new=evaluate(transformed,call['argv'])
 assert {k:old[k] for k in ('native_descendants_only','execve','execveat')}=={k:new[k] for k in ('native_descendants_only','execve','execveat')}
 assert len(transformed.splitlines())==len(raw.splitlines())
 added_sync=b'2703  1796400000.123456 fsync(17) = 0 <0.000001>\n2703  1796400000.123457 fdatasync(18) = 0 <0.000001>\n'
 with_sync=evaluate(transformed+added_sync,call['argv']);assert with_sync['execveat']==51203 and with_sync['execve']==1
 controls=[]
 for name,data,argv in [
  ('reject_second_execve',transformed+decorated[0].encode(),call['argv']),
  ('reject_wrong_original_entry',transformed,['/unrelated/entry',*call['argv'][1:]]),
  ('reject_completed_execveat_without_AT_EMPTY_PATH',transformed.replace(b'AT_EMPTY_PATH',b'0',1),call['argv'])]:
  try:evaluate(data,argv)
  except ValueError as e:controls.append({'name':name,'expected_rejection':str(e),'rejected':True})
  else:raise AssertionError(name)
 write('trace-admission/original-trace.txt.gz',gzip.compress(raw,mtime=0))
 write('trace-admission/time-decorated-synthetic-trace.txt.gz',gzip.compress(transformed,mtime=0))
 write('trace-admission/original-observer.json',observerraw)
 report={'schema':'hepta.D29.strace-time-prefix-original-admission-data-review.v1','passed_data_only':True,
  'native_executed':False,'actual_timestamped_strace_executed':False,
  'source_before':pin(before),'source_after':pin(after),'full_native_call_identical_except_strace_argv':True,
  'original_function':pin(original_function),'original_four_admission_AST_statements_executed_unchanged':True,
  'full_original_trace':pin(raw),'full_original_observer':pin(observerraw),
  'original_trace_zip_member':tracepath,'original_run':47401314575,'original_job':145280170207,
  'original_head':'ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9','original_artifact':15877606481,
  'original_full_lines':len(lines),'original_execve':old['execve'],'original_execveat':old['execveat'],
  'synthetic_decorated_full_trace':pin(transformed),'synthetic_complete_calls_given_duration':complete_syscalls,
  'synthetic_transformation':'Insert one decimal epoch timestamp after each original PID prefix; append one angle-bracket duration only to completed execve/execveat syscall lines. Preserve every original call, signal, unfinished/resumed record and every other byte.',
  'all_51203_execveat_and_single_execve_still_admitted':True,
  'additional_two_synthetic_fsync_fdatasync_lines_preserve_all_exec_counts':True,
  'negative_controls':controls,'all_original_returncode_stderr_and_exec_admission_guards_unchanged':True,
  'scope':'This proves compatibility of the exact original parser with the timestamp/duration decoration. It is source/data evidence, not an actual timestamped native run or new qualification.',
  'elapsed_ns':time.monotonic_ns()-started}
 write('trace-admission/report.json',(json.dumps(report,sort_keys=True,indent=2)+'\n').encode())
 print(json.dumps(report,sort_keys=True))

if __name__=='__main__':main()
