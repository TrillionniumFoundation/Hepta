from pathlib import Path
import argparse,zipfile,json,csv,hashlib,base64,io
parser=argparse.ArgumentParser(description='Read-only W62 wheel RECORD and installed source check')
parser.add_argument('--wheel',type=Path,required=True)
parser.add_argument('--installed',type=Path,required=True)
parser.add_argument('--inventory',type=Path,required=True)
args=parser.parse_args(); p=args.wheel
assert hashlib.sha256(p.read_bytes()).hexdigest()=='70590d5629bf154ce1b37b24d7ba761f8be36c290ab46aee1dab6c98def12678'
v=json.loads(args.inventory.read_text())
with zipfile.ZipFile(p) as z:
 records=list(csv.reader(io.StringIO(z.read('hia_core-0.3.0.dist-info/RECORD').decode())))
 names={x.filename for x in z.infolist() if not x.is_dir()}
 assert len(records)==len(names)==687 and {x[0] for x in records}==names
 n=0
 for name,h,size in records:
  s=z.read(name)
  if not h:
   assert name.endswith('/RECORD') and not size
   continue
  assert h=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(s).digest()).decode().rstrip('=') and int(size)==len(s)
  n+=1
 assert {x['path'] for x in v['members_exact']}==names
 for x in v['members_exact']:
  s=z.read(x['path'])
  assert (len(s),hashlib.sha256(s).hexdigest())==(x['size'],x['sha256'])
 installed=args.installed
 py_hia=[x for x in v['members_exact'] if x['suffix'] in ('.py','.hepta')]
 assert all((installed/x['path']).is_file() and hashlib.sha256((installed/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in py_hia)
 result={'status':'PASS_STATIC_W62_WHEEL_MEMBER_RECORD_AND_INSTALLED_SOURCE_READBACK','wheel_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'members':len(names),'record_hash_size_rows':n,'record_self_no_hash':1,'inventory_rows_exact':len(names),'installed_python_hia_files_exact':len(py_hia),'actual_current_execution':False,'scope':'Read-only baseline package identity, not native coverage or current final artifact.'}
print(json.dumps(result,indent=2,sort_keys=True))
