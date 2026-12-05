import hashlib,json,pathlib
root=pathlib.Path('/home/qq/hia-p1-current-consumers-7be5b2c0120d-20261205/current-pipe-caller-controls-v2')
selected={}
for observed in sorted((root/'actual-originals').glob('actual-pipe-caller-*/CONTROL-OBSERVATION.json')):
 value=json.loads(observed.read_bytes())
 label='actual-publisher-refusal' if value.get('actual_current_publisher_process') else 'actual-DEVNULL-vs-pipe'
 directory=observed.parent
 paths=[path for path in directory.iterdir() if path.is_file()]
 paths.extend(path for path in (directory/'callers').rglob('*') if path.is_file())
 for path in paths:selected[label+'/'+path.relative_to(directory).as_posix()]=path
 if value.get('actual_current_publisher_process'):
  audit=pathlib.Path(value['actual_audit_original_root'])
  for path in audit.iterdir():
   if path.is_file():selected[label+'/original-audit/'+path.name]=path
  launch=json.loads((audit/'LAUNCH.json').read_bytes())
  reference=launch['plan']
  plan_path=pathlib.Path(reference['path']); plan=json.loads(plan_path.read_bytes())
  selected[label+'/original-audit/PLAN.json']=plan_path
  selected[label+'/original-audit/STUDY-INVENTORY.json']=pathlib.Path(plan['study']['inventory']['path'])
index={'root':str(root),'files':[]}
for name,path in sorted(selected.items()):
 raw=path.read_bytes()
 index['files'].append({'archive_path':name,'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
(root/'ORIGINAL-INDEX.json').write_text(json.dumps(index,sort_keys=True,indent=2)+chr(10))
print(json.dumps(index))
