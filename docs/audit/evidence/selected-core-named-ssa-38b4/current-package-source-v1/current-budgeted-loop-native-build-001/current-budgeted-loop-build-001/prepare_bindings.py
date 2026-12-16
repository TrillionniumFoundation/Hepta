"""Pure-data derivation from the completed CFG observation; no product invocation."""
from pathlib import Path
import ast,difflib,hashlib,json
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'current-budgeted-cfg-build-002'
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def replace(s,a,b,count=1):
 assert s.count(a)==count,(a,s.count(a),count)
 return s.replace(a,b)
def assignment(s,name,value):
 n=next(n for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
 return replace(s,ast.get_source_segment(s,n),name+' = '+repr(value))
def funcs(s):return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
old=(OLD/'prepare_observer_inputs.py').read_text()
new=old.replace('CFG','LOOP').replace('cfg','loop')
new=assignment(new,'EMISSION_RESULT_PIN',{'bytes':27449,'sha256':'8b6b8b796ea8324f5e6c0187fc0b1815256f1d55ca401abd1b8147af316e28c1','git_blob':'4772b2d636cfdd6dae59363a3ba04316d835c1cd'})
new=replace(new,'9315ae0627557c22330a0b757353dec43538e4a8','1c22ede4077bafaf7159138c43d12d8d7eff7c4e')
new=new.replace('== 123','== 135').replace('"source_files": 123','"source_files": 135')
new=replace(new,'"native_calls": 7, "module_count": 3','"native_calls": 5, "module_count": 2')
new=replace(new,'"module_count": 3','"module_count": 2')
ast.parse(new)
with (HERE/'prepare_observer_inputs.py').open('x') as f:f.write(new)
(HERE/'INPUT_PREPARER.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='retained/prepare_observer_inputs.py',tofile='loop/prepare_observer_inputs.py')))
print(json.dumps({'input_preparer':pin(new.encode()),'native_calls_run':0}))
