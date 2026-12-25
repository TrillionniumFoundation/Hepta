from pathlib import Path
from collections import Counter
import argparse, ast, hashlib, json, zipfile
parser=argparse.ArgumentParser(description='Read-only exact W62 baseline wheel inventory')
parser.add_argument('--wheel',type=Path,required=True)
p=parser.parse_args().wheel
assert hashlib.sha256(p.read_bytes()).hexdigest()=='70590d5629bf154ce1b37b24d7ba761f8be36c290ab46aee1dab6c98def12678'
def sha(b): return hashlib.sha256(b).hexdigest()
with zipfile.ZipFile(p) as z:
 rows=[]; sources=[]
 for i in sorted(z.infolist(),key=lambda x:x.filename):
  if i.is_dir():continue
  b=z.read(i.filename); suffix=Path(i.filename).suffix
  row={'path':i.filename,'size':len(b),'sha256':sha(b),'suffix':suffix,'line_count':b.count(b'\n') if suffix in {'.py','.hepta'} else None}
  rows.append(row)
  if suffix=='.py':
   # Static count only. Do not infer runtime execution, authority, or native replacement from these definitions.
   a=ast.parse(b,filename=i.filename); sources.append({'path':i.filename,'top_level_functions':sum(isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) for x in a.body),'top_level_classes':sum(isinstance(x,ast.ClassDef) for x in a.body)})
 assert len(rows)==687 and len({x['path'] for x in rows})==687
 r={'status':'STATIC_INVENTORY_ONLY','candidate':'W62 exact verified baseline wheel; not W79 combined package','wheel':p.name,'wheel_sha256':sha(p.read_bytes()),'wheel_bytes':p.stat().st_size,'members':len(rows),'suffix_counts':dict(Counter(x['suffix'] for x in rows)),'source_bytes_by_suffix':{s:sum(x['size'] for x in rows if x['suffix']==s) for s in ('.py','.hepta')},'source_lines_by_suffix':{s:sum(x['line_count'] for x in rows if x['suffix']==s) for s in ('.py','.hepta')},'python_definition_counts':{'files':len(sources),'top_level_functions':sum(x['top_level_functions'] for x in sources),'top_level_classes':sum(x['top_level_classes'] for x in sources)},'limitations':['Exact file inventory, not instruction or runtime coverage.','Python presence is not evidence that every module is active or owns semantics; HIA presence does not demonstrate native execution.','The package still contains substantial host source and a Python-distributed wheel. Full HIA-only closure is not established by selected original-author gates.','Final union not staged. No defaults, native runtime, or package content modified.'],'members_exact':rows,'python_file_ast_counts':sources}
 print(json.dumps(r,sort_keys=True,indent=2))
