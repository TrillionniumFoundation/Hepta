from pathlib import Path
import json,hashlib,subprocess,os
d=Path('/tmp/hia-wave10-convergence');root=d/'source';repo=Path('/workspace/scratch/686d2b155c4e/hia-root-1788-convergence')
base_tree='bd3651b5ed81e4dbb8675caaa558d065f80ae31a'
def git(env,*a):return subprocess.check_output(['git','-C',str(repo),*a],env=env,text=True).strip()
a=Path('/tmp/hia-paired-source-map-1953/public-package');an=(a.parent/'public-package-paths.txt').read_text().splitlines();b=json.loads(Path('/tmp/hia-author-liveness-api-1953-1224/entries.json').read_text())
donors=[('1972','d02d3387208f8cdecd9f5d9fb23c6c4121c85813','08f3b37caaabb0b7860d8894bc856f8f2b5e0f3c',[{'path':n,'local':str(a/n)} for n in an]),('1973','550b8d9efd72d69dfe26807ca9b44502d80cf847','31048e86cb164b901fabae54af588fbbd0f6c3bb',b)]
reads={};custody=[]
for tag,head,expected,rows in donors:
 env={**os.environ,'GIT_INDEX_FILE':str(d/'provenance'/('donor-'+tag+'-index'))};git(env,'read-tree',base_tree)
 for x in rows:
  n=x['path'];p=Path(x['local']);data=p.read_bytes();h=git(env,'hash-object','-w',str(p))
  if 'sha' in x:assert x['sha']==h and x['mode']=='100644'
  git(env,'update-index','--add','--cacheinfo',f'100644,{h},{n}');reads.setdefault(n,{})[tag]=(data,h)
 actual=git(env,'write-tree');assert actual==expected,(tag,actual,expected)
 custody.append({'pr':tag,'head':head,'tree':actual,'actual_delta_paths':len(rows)})
conflicts={n for n,v in reads.items() if len(v)>1};assert conflicts=={'MANIFEST.in','docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json','docs/HIA_SELFHOST_CORE_SUPPORT.json','tools/hia_selfhost_contract.py'}
derived={'docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json','docs/HIA_SELFHOST_CORE_SUPPORT.json','docs/HIA_LANGUAGE_REGISTRY.json','docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json'}
merge_rows=[]
for n,values in sorted(reads.items()):
 p=root/n;original=p.read_bytes() if p.is_file() else None
 if n in derived:
  merge_rows.append({'path':n,'donor_blob_ids':{k:v[1] for k,v in values.items()},'result':'regenerate from exact combined source'});continue
 if n=='MANIFEST.in':
  ma,mb=values['1972'][0],values['1973'][0]
  assert ma.startswith(original) and mb.startswith(original)
  result=original+ma[len(original):]+mb[len(original):]
 elif n=='tools/hia_selfhost_contract.py':
  ma,mb=values['1972'][0],values['1973'][0]
  first_anchor=b'SOURCE_FILES = (\n'
  next_anchor=b"    'hepta/_assembly_eof_v2/assembly-eof-diagnostic-v2.hepta',"
  first=ma.split(first_anchor,1)[1].split(next_anchor,1)[0];assert first==b"    'tests/test_hia_local_pure_mapped_cli.py',\n"
  sa=b'def support_contract(root=ROOT):\n    return {\n'
  sb=b"        'native_local_parser_ssa_diagnostic_v2':"
  profile=ma.split(sa,1)[1].split(sb,1)[0];assert profile.startswith(b"        'native_local_mapped_source_diagnostic_v1':")
  assert ma==original.replace(first_anchor,first_anchor+first,1).replace(sa,sa+profile,1)
  ab=b"    'hepta/hia_terminal_merge_materializer.hepta',\n"
  ae=b"    'tests/test_hia_source_map_identity_native.py',"
  add=mb.split(ab,1)[1].split(ae,1)[0];assert add.count(b'\n')==5 and add.startswith(b"    'hepta/hia_author_liveness_worklist.hepta',")
  assert mb==original.replace(ab,ab+add,1)
  result=ma.replace(ab,ab+add,1)
 else:
  assert len(values)==1;result=next(iter(values.values()))[0]
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(result);p.chmod(0o644)
 merge_rows.append({'path':n,'donor_blob_ids':{k:v[1] for k,v in values.items()},'actual_sha256':hashlib.sha256(result).hexdigest(),'result':'disjoint metadata union' if n in conflicts else 'exact donor bytes'})
(d/'provenance/union-donor-custody-pending.json').write_text(json.dumps({'base_commit':'ab331cc2189cd0e0a201eeab8cc0508f0ffe2586','base_tree':base_tree,'exact_donor_trees_reconstructed':custody,'distinct_paths':len(reads),'path_rows':merge_rows},sort_keys=True,indent=2)+'\n')
print('exact reconstructed donor trees',custody,'distinct paths',len(reads))
