from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parent
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def fields(row):
 return {key:row[key]for key in ('path','mode','type','sha')}
def tree_sha(rows):
 names=[row['path']for row in rows];assert len(set(names))==len(names)
 raw=b''
 for row in sorted(rows,key=lambda r:(r['path']+('/'if r['type']=='tree'else '')).encode()):
  assert '/'not in row['path'] and '\0'not in row['path']
  mode=row['mode'].lstrip('0');assert mode in ('40000','100644','100755','120000')
  raw+=mode.encode()+b' '+row['path'].encode()+b'\0'+bytes.fromhex(row['sha'])
 return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()

spec=json.loads((ROOT/'r13-functional-freeze-spec.json').read_bytes())
assert pin((ROOT/'r13-functional-freeze-spec.json').read_bytes())['git_blob']=='7169d279db39b6497444db63076bb66829666c1c'
proof=json.loads((ROOT/'r13-functional-tree-proof.json').read_bytes())
trees=json.loads((ROOT/'r13-functional-trees-fresh.json').read_bytes())
source=json.loads((ROOT/'r13-source-handoff-v2.json').read_bytes())
actual={}
for row in trees:
 assert row['sha']==row['body']['sha']==tree_sha(row['body']['tree'])
 assert row['body']['truncated'] is False
 actual[row['path'],row['kind']]=row['body']['tree']
assert len(actual)==8
assert tree_sha(actual['','old'])==spec['base']['tree']=='70b46373f3d277617b9891eed464fa6583de941a'
assert tree_sha(actual['','new'])==spec['functional']['tree']=='e5ae5af871b5e84fbf426a0cf6757e569efa5473'
leaves=spec['runtime_product_paths'];assert len(leaves)==13
paths={row['path']:row for row in leaves}
assert len(paths)==13
for name,entry in source['files'].items():
 row=paths[name]
 assert row['before']==(dict(entry['before_pin'],git_mode='100644') if entry['before_pin'] else None)
 assert row['after']==dict(entry['after_pin'],git_mode='100644')
for prefix in ('','.github','.github/scripts','.github/workflows'):
 old={row['path']:fields(row)for row in actual[prefix,'old']}
 new={row['path']:fields(row)for row in actual[prefix,'new']}
 expected={name:dict(row)for name,row in old.items()}
 for path,row in paths.items():
  parent,name=path.rsplit('/',1)
  if parent!=prefix:continue
  prior=row['before']
  if prior is None:assert name not in old
  else:
   assert old[name]=={'path':name,'mode':prior['git_mode'],'type':'blob','sha':prior['git_blob']}
  after=row['after']
  expected[name]={'path':name,'mode':after['git_mode'],'type':'blob','sha':after['git_blob']}
 for child in ('.github','.github/scripts','.github/workflows'):
  parent,name=child.rsplit('/',1) if '/'in child else ('',child)
  if parent==prefix:
   assert old[name]['sha']==tree_sha(actual[child,'old'])
   expected[name]['sha']=tree_sha(actual[child,'new'])
 assert expected==new
 assert tree_sha(list(expected.values()))==proof['canonical_old_and_new_trees'][prefix]['sha']
 assert {r['path']:fields(r) for r in proof['canonical_old_and_new_trees'][prefix]['tree']}==new

tuples={row['path']:(json.loads(row['before']),json.loads(row['after']))for row in spec['tuple_files']}
for row in spec['tuple_files']:
 for key in ('before','after'):
  expected=paths[row['path']][key]
  assert pin(row[key].encode())=={k:expected[k] for k in ('bytes','sha256','git_blob')}
old,current=tuples['.github/hia-current-native-source-tuple.json']
prior,common=tuples['.github/hia-common-source-tuple.json']
assert current['hepta_distribution']=='495810ff84ad91b2dd5547251274af2658d09f05'
assert current['hepta_distribution_tree']=='302b7f66a1740a73e1bac4835ad0c34850a94502'
assert current['hepta_source']=='dd415780d8abe91c151800e22daffd82ddbab7fd'
assert current['hepta_source_tree']=='4cf68d695c5e35463d2c28fa2bf124c43805f86c'
assert current['runtime_source']=='event-head' and current['state']=='READY_FOR_EXECUTION'
assert current['hepta_catalog']==current['runtime_catalog']==old['hepta_catalog']==old['runtime_catalog']
assert common['historical_references'][:-1]==prior['historical_references']
assert common['historical_references'][-1]=={'bootstrap_distribution_commit':old['hepta_distribution'],'hepta_source_commit':old['hepta_source']}
assert common['current']['bootstrap_distribution']=={'commit':current['hepta_distribution'],'tree':current['hepta_distribution_tree'],'parent':current['hepta_source']}
assert common['current']['hepta_source']=={'commit':current['hepta_source'],'tree':current['hepta_source_tree'],'catalog_sha256':current['hepta_catalog']['sha256']}
d32raw=(ROOT/'d32-original-freeze-spec.json').read_bytes()
assert pin(d32raw)=={'bytes':15910,'git_blob':'c5229b47566d2655ce9f8685b072dda0054c8740','sha256':'0b3dad06539d7ba7611feaba706181df8ee1720b72a85ac46cac94a9cc93c33f'}
d32=json.loads(d32raw)
expected=[{'path':r['path'],'bytes':r['bytes'],'git_mode':r['mode'],'git_blob':r['git_blob'],'sha256':r['sha256']}for r in d32['original13']]
assert current['delivery']==expected
old_delivery={r['path']:r for r in old['delivery']}
changed=[r['path']for r in current['delivery']if r!=old_delivery[r['path']]]
assert changed==[r['path']for r in d32['changes']] and len(changed)==5
assert spec['domain_limits']['historical_regular_current_compiler']=='d3e2c90173cf733e42b299d0c4274df4b593a12f'
assert spec['source_controls']['workflow46']['status']=='46/46 PASS'
report={'schema':'hepta.r13.functional-root-review.v1','functional':spec['functional'],'base':spec['base'],'eight_full_canonical_git_trees_independently_recomputed':True,'only13_reviewed_product_paths_changed':True,'old_modes_preserved':True,'new_files':2,'byte_delta':sum(r['after']['bytes']-(r['before']['bytes']if r['before']else 0)for r in leaves),'actual_D32_delivery13_match_all_fields':True,'five_delivery_changes':changed,'common_and_current_tuples_equal_source_and_delivery':True,'F31_D31_preserved_as_history':True,'historical_public58_compiler_separate':'d3e2c90173cf733e42b299d0c4274df4b593a12f','full_relation_and_7derived':'PENDING','whole_current_native_or_installed_qualified':False}
assert report['byte_delta']==36577
(ROOT/'r13-functional-root-review.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
