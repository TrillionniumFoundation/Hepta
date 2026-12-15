"""Independent data-only peer of the completed original construct/export."""
from pathlib import Path
import gzip,hashlib,json,zipfile,zlib
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'native-continuation-001/construct-original-001'
def pin(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
manifest=json.loads((BASE/'readback-v1/MANIFEST.json').read_bytes())
archive=(BASE/'original.zip').read_bytes()
assert pin(archive)==manifest['archive'] and len(archive)==115759497
assert pin(archive)['sha256']=='39e12baed93500a36509c5823e108701db62ca28d0206bb3bf9f6c240d88939f'
by_name={r['path']:r for r in manifest['members']};assert len(by_name)==len(manifest['members'])==2039
with zipfile.ZipFile(BASE/'original.zip') as z:
 assert len(z.infolist())==len(by_name) and set(z.namelist())==set(by_name)
 total=0
 for entry in z.infolist():
  raw=z.read(entry);row=by_name[entry.filename];total+=len(raw)
  assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
  assert entry.CRC==zlib.crc32(raw)==row['crc32'] and entry.compress_size==row['compressed_bytes']
  assert entry.external_attr>>16==row['archive_mode'] and row['mode']==(row['archive_mode']&0o7777)
 assert total==manifest['expanded_bytes']==465140358
 outer=json.loads(z.read('observation/RESULT.json'));build=json.loads(z.read('build/qualification.json'));export=json.loads(z.read('export/qualification.json'));prepare=json.loads(z.read('inputs/preparation/report.json'))
 assert outer['status']=='PASS' and outer['source_head']==build['source_head']==export['source_head']=='27cf72205df9af0c740f13c1f54acc078ee2b0df'
 assert outer['source_tree']=='21d6514982d9a055a45e321b7de81a98d41835b2' and outer['source_unchanged'] and outer['source_state_unchanged'] and not outer['source_modified']
 assert outer['runner_before']==outer['runner_after'] and outer['runner_before']['head']=='e35fab1803977b55a50be6af0a619645847cc0c0'
 assert outer['captured_inputs_before']==outer['captured_inputs_after'] and len(outer['captured_inputs_before'])==1951 and outer['all_captured_inputs_attempted']
 assert not outer['postflight_errors'] and not outer['changed_sources'] and not outer['prior_qualification_transferred']
 assert [c['label'] for c in outer['calls']]==['construct','export']
 for call,limit in zip(outer['calls'],[480,180]):
  assert call['returncode']==0 and call['leader_terminal'] and call['process_group_terminal'] and call['observer_timeout_seconds']==limit
 assert outer['limits']['original_construction_native_seconds']==180 and outer['limits']['original_native_cleanup_seconds']==3
 assert build['passed'] and export['passed'] and build['returncode']==0 and build['execveat']==875 and build['total_nodes']==4751 and len(build['stages'])==7 and build['installed_count']==48
 assert prepare['qualification_nodes']==479890 and prepare['phase_count']==60 and prepare['source_count']==build['source_count']==export['current_source_count']==1913
 assert export['source_bytes']==prepare['source_bytes']==350760204 and export['all_exported_files_exact'] and export['construction_input_sources_unchanged']
 before=json.loads(gzip.decompress(z.read('observation/SOURCE_BEFORE.json.gz')))
 after=json.loads(gzip.decompress(z.read('observation/SOURCE_AFTER.json.gz')))
 assert before==after and len(before)==11344 and sum(r['bytes'] for r in before)==722051693
 tree={}
 for row in before:
  assert row['matches_git'] and row['git_blob']==row['expected_git_blob'] and row['actual_mode']==int(row['mode'],8)&0o7777
  node=tree;parts=row['path'].encode().split(b'/')
  for part in parts[:-1]:node=node.setdefault(part,{})
  assert parts[-1] not in node;node[parts[-1]]=(row['mode'].encode(),bytes.fromhex(row['git_blob']))
 def git_tree(node):
  body=bytearray()
  for name,value in sorted(node.items(),key=lambda pair:pair[0]+(b'/' if isinstance(pair[1],dict) else b'')):
   mode,sha=(b'40000',git_tree(value)) if isinstance(value,dict) else value
   body.extend(mode+b' '+name+b'\0'+sha)
  return hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).digest()
 assert git_tree(tree).hex()==outer['source_tree']
 for report in (outer,build,export):assert report['whole_cold_qualified'] is False and report['whole_native_delivery_qualified'] is False
peer=json.loads((BASE/'readback-v1/RESULT.json').read_bytes())
assert peer['status']=='PASS' and peer['native_owner']['kernel_echild']==1 and peer['native_owner']['final_empty_scan']==1 and peer['native_owner']['deadline_expired']==peer['native_owner']['cleanup_expired']==0
result=dict(schema='hepta.same-source-construct-root-originals-peer.v1',status='COMPLETE_ORIGINAL_PEER_PASS',source=outer['source_head'],tree=outer['source_tree'],runner=outer['runner_before']['head'],run=49670329044,job=152992413594,artifact=16941138882,archive=pin(archive),all_member_full_reads=2039,expanded_bytes=total,source_files=11344,source_merkle_exact=True,captured_physical_before_after_equal=1951,construct_nodes=4751,cold_nodes=479890,node_domains_kept_distinct=True,native_execveat=875,stage_count=7,products=48,exported_sources=1913,exported_bytes=350760204,outer_seconds=outer['wall_seconds'],native_seconds=build['native_nested_ns']/1e9,native_cleanup_seconds=build['native_cleanup_ns']/1e9,original_limits_preserved=True,reader_native_execution=False,whole_cold_qualified=False)
(ROOT/'ROOT_REVIEW.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
