"""Read the existing selected-proof originals without executing product or Lean."""
from pathlib import Path,PurePosixPath
import base64,gzip,hashlib,json,re,stat,zipfile
ROOT=Path(__file__).resolve().parent
O=ROOT/'originals'
if not O.exists():
 O.mkdir()
 with zipfile.ZipFile(ROOT/'ORIGINAL_ARTIFACT.zip') as archive:
  for entry in archive.infolist():
   path=PurePosixPath(entry.filename)
   assert not path.is_absolute() and '..' not in path.parts and not stat.S_ISLNK(entry.external_attr>>16)
   destination=O/entry.filename;destination.parent.mkdir(parents=True,exist_ok=True)
   assert not destination.exists();destination.write_bytes(archive.read(entry))
if not (ROOT/'RAW_JOB_LOG.txt').exists():
 (ROOT/'RAW_JOB_LOG.txt').write_bytes(gzip.decompress((ROOT/'RAW_JOB_LOG.txt.gz').read_bytes()))
def pin(raw):
 return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def simple(raw):return {k:v for k,v in pin(raw).items() if k!='git_blob'}
def load(path):return json.loads(path.read_bytes())
def dependencies(text):
 rows=re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]$",text,re.M)
 rows += [(name,'') for name in re.findall(r"^'([^']+)' does not depend on any axioms$",text,re.M)]
 assert len(rows)==len({name for name,_ in rows})
 return {name:[part.strip() for part in body.split(',') if part.strip()] for name,body in rows}
meta=load(ROOT/'SOURCE_DELTA_META.json')
run,jobs,artifacts=[load(ROOT/f'RAW_API_{i}.json') for i in range(3)]
assert run['id']==49628926079 and run['head_sha']==meta['source'] and run['run_attempt']==1 and run['conclusion']=='success'
assert len(jobs['jobs'])==1 and jobs['jobs'][0]['id']==152844321188 and jobs['jobs'][0]['conclusion']=='success'
assert all(s['conclusion']=='success' for s in jobs['jobs'][0]['steps'])
assert len(artifacts['artifacts'])==1 and artifacts['artifacts'][0]['id']==16928280689
rawzip=(ROOT/'ORIGINAL_ARTIFACT.zip').read_bytes()
assert len(rawzip)==702330 and pin(rawzip)['sha256']=='74d0c7c0f74ba97408e93739b50c49a6afc7472c63ef08f9d989e8d231c7a81a'
members={}
with zipfile.ZipFile(ROOT/'ORIGINAL_ARTIFACT.zip') as z:
 assert len(set(z.namelist()))==len(z.namelist())==96 and z.testzip() is None
 for name in z.namelist():
  raw=z.read(name);assert raw==(O/name).read_bytes();members[name]=raw
assert sum(map(len,members.values()))==3445623
log=(ROOT/'RAW_JOB_LOG.txt').read_bytes()
assert len(log)==meta['joblog_utf8_bytes'] and gzip.decompress((ROOT/'RAW_JOB_LOG.txt.gz').read_bytes())==log
log_lines=log.decode().splitlines()
transport_bom_count=sum(line.startswith('\ufeff') for line in log_lines)
assert transport_bom_count==3
lines=[re.sub(r'^\ufeff?\d{4}-\d\d-\d\dT\S+Z ','',line) for line in log_lines]
start=lines.index('HIA_SELECTED_PROOF_ORIGINALS_BEGIN');end=lines.index('HIA_SELECTED_PROOF_ORIGINALS_END')
header=json.loads(lines[start+1]);payload=bytearray();frame_count=0
for line in lines[start+2:end]:
 assert line.startswith('HIA_SELECTED_PROOF_PART ')
 row=json.loads(line[len('HIA_SELECTED_PROOF_PART '):]);assert row['offset']==len(payload)
 part=base64.b64decode(row['base64'],validate=True);assert 0<len(part)<=header['part_bytes']==12288
 payload.extend(part);frame_count+=1
assert simple(payload)=={k:header[k] for k in ('bytes','sha256')}
data=json.loads(payload);assert data['missing']==[] and data['no_success_inferred_from_packaging'] is True
assert len(data['files'])==len(members) and {x['name'] for x in data['files']}==set(members)
for row in data['files']:
 raw=base64.b64decode(row['base64'],validate=True)
 assert raw==members[row['name']] and simple(raw)=={k:row[k] for k in ('bytes','sha256')}
tests=[]
for i,line in enumerate(lines):
 match=re.fullmatch(r'Ran (29|7) tests in ([0-9.]+)s',line)
 if match:
  assert next(s for s in lines[i+1:] if s.strip())=='OK'
  tests.append(dict(count=int(match[1]),seconds=float(match[2]),result='OK',skipped=0))
assert [t['count'] for t in tests]==[29,7]
source=O/'hia-selected-proof-source'
for stem in ('commit','tree'):
 assert (source/(stem+'-before.txt')).read_bytes()==(source/(stem+'-after.txt')).read_bytes()
assert (source/'commit-before.txt').read_text().strip()==meta['source']
assert (source/'tree-before.txt').read_text().strip()==meta['tree']
rawtree=(source/'tree-before.z').read_bytes();assert rawtree==(source/'tree-after.z').read_bytes()
tree={};entries={}
for record in rawtree.split(b'\0'):
 if not record:continue
 head,path=record.split(b'\t',1);mode,kind,sha,size=head.split();name=path.decode();assert name not in entries
 entries[name]=dict(mode=mode.decode(),kind=kind.decode(),git_blob=sha.decode(),bytes=None if size==b'-' else int(size))
 node=tree;parts=path.split(b'/')
 for part in parts[:-1]:node=node.setdefault(part,{})
 assert parts[-1] not in node;node[parts[-1]]=(mode,bytes.fromhex(sha.decode()))
def git_tree(node):
 body=bytearray()
 for name,value in sorted(node.items(),key=lambda pair:pair[0]+(b'/' if isinstance(pair[1],dict) else b'')):
  mode,sha=(b'40000',git_tree(value)) if isinstance(value,dict) else value
  body.extend(mode+b' '+name+b'\0'+sha)
 return hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).digest()
assert git_tree(tree).hex()==meta['tree']
for row in meta['changed_files']:
 raw=(ROOT/'source'/row['path']).read_bytes()
 assert pin(raw)['git_blob']==row['git_blob']==entries[row['path']]['git_blob'] and len(raw)==entries[row['path']]['bytes']
fixed=load(O/'hia-selected-proof-fixed/qualification.json')
assert fixed['ok'] is True and fixed['status']=='passed' and fixed['positive']['returncode']==0
assert fixed['native']==dict(performed=False,passed=False,refinement_proved=False)
positive=fixed['positive'];text=positive['stdout']+positive['stderr'];assert pin(text.encode())['sha256']==positive['output_sha256']
fixed_positive=dependencies(text);assert len(fixed_positive)==6 and 'sorryAx' not in text and 'error:' not in text
assert all(set(a)<={'propext','Classical.choice','Quot.sound'} for a in fixed_positive.values())
kernel_calls=[dict(family='fixed',case='positive',returncode=0,axiom_outputs=6)]
assert fixed['input_domain_size']==str(2**64) and len(fixed['negative_mutations'])==2
for row in fixed['negative_mutations']:
 assert row['returncode']==1 and row['status']=='rejected_as_expected'
 text=row['stdout']+row['stderr'];assert pin(text.encode())['sha256']==row['output_sha256'];deps=dependencies(text)
 affected={n for n,a in deps.items() if 'sorryAx' in a}
 assert affected=={'HiaSelectedCore.selected_program_correct','HiaSelectedProgramCertificate.actual_ssa_meets_fixed_specification'}
 for n in set(deps)-affected:assert deps[n]==fixed_positive[n]
 kernel_calls.append(dict(family='fixed',case=row['mutation'],returncode=1,expected_rejection=True,affected_dependencies=sorted(affected)))
summaries=[]
for family,count,source_count,negative_count in [('named',28,34,2),('bridge',96,40,5)]:
 folder=O/('hia-selected-proof-'+family);report=load(folder/'qualification.json')
 assert report['ok'] is True and report['source_before']==report['source_after'] and report['support_before']==report['support_after'] and report['input_before']==report['input_after']
 assert report['source_unchanged'] and report['support_unchanged'] and report['input_unchanged']
 assert report['source_before']['errors']==[] and len(report['source_before']['files'])==source_count
 assert report['support_before']['errors']==[] and len(report['support_before']['files'])==781
 for key in ('core_vm_or_native_execution_performed','executed_python_code_attested','isa_elf_abi_or_loaded_image_refinement_proved','whole_language_soundness_proved'):assert report['claims'][key] is False
 assert set(report['subjects'])=={'original','changed_source'} and len(report['theorems'])==count
 for case,row in report['subjects'].items():
  process=load(folder/case/'PROCESS.json');assert process==row['process']
  assert process['returncode']==0 and not process['timeout'] and process['timeout_seconds']==60 and process['within_stream_bound']
  for name,expected in row['files'].items():assert simple((folder/case/name).read_bytes())==expected
  for stream in ('stdout','stderr'):assert simple((folder/case/stream).read_bytes())==process[stream]
  text=(folder/case/'stdout').read_text()+(folder/case/'stderr').read_text();deps=dependencies(text)
  assert deps==row['axioms'] and len(deps)==count and 'error:' not in text and 'sorryAx' not in text
  assert all(set(a)<={'propext','Classical.choice','Quot.sound'} for a in deps.values())
  kernel_calls.append(dict(family=family,case=case,returncode=0,axiom_outputs=count,elapsed_ns=process['elapsed_ns']))
 row=report['negative'];case='intentional-target-mismatch';process=load(folder/case/'PROCESS.json')
 assert process==row['process'] and process['returncode']==1 and not process['timeout'] and process['timeout_seconds']==60
 for stream in ('stdout','stderr'):assert simple((folder/case/stream).read_bytes())==process[stream]
 text=(folder/case/'stdout').read_text()+(folder/case/'stderr').read_text();deps=dependencies(text)
 assert deps==row['axioms'] and len(deps)==count
 affected={n for n,a in deps.items() if 'sorryAx' in a};assert len(affected)==negative_count
 for n in set(deps)-affected:assert deps[n]==report['subjects']['original']['axioms'][n]
 if 'files' in row:
  for name,expected in row['files'].items():assert simple((folder/case/name).read_bytes())==expected
 kernel_calls.append(dict(family=family,case=case,returncode=1,expected_rejection=True,affected_dependencies=sorted(affected),elapsed_ns=process['elapsed_ns']))
 summaries.append(dict(family=family,source_count=source_count,support_files=781,positive_axiom_outputs_each=count,negative_affected_dependency_count=len(affected),unchanged_other_negative_dependencies=count-len(affected)))
assert len(kernel_calls)==9
result=dict(schema='hepta.latest-main-selected-proof-original-readback.v1',status='COMPLETE_ORIGINAL_READBACK_PASS',source=meta['source'],parent=meta['parent'],tree=meta['tree'],whole_git_tree_entries=len(entries),changed_paths_read=len(meta['changed_files']),run=49628926079,job=152844321188,attempt=1,artifact=16928280689,original_zip=pin(rawzip),members=len(members),expanded_bytes=sum(map(len,members.values())),decoded_job_log=pin(log),original_frame_count=frame_count,log_and_artifact_full_bytes_equal=True,source_controls=tests,source_tree_merkle_verified=True,all_source_tree_bytes_unchanged=True,profiles=summaries,kernel_calls=kernel_calls,lean_executed_by_this_reader=False,existing_ci_owned_by_this_audit=False,raw_json_or_python_refinement_proved=False,isa_elf_abi_or_loaded_image_refinement_proved=False,whole_language_soundness_proved=False,qualification_transferred_to_27cf=False)
result['retained_log_transport_bom_count']=transport_bom_count
(ROOT/'READBACK.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('status','source','whole_git_tree_entries','members','expanded_bytes','original_frame_count','source_controls','profiles','kernel_calls')}))
