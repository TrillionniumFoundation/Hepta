"""Retain every new mathematical attempt and verify its exact original data.

No Lean invocation, HIA import, native image mapping or product execution occurs.
All paths are preserved through a content-deduplicated, fully checked archive.
"""
from pathlib import Path
import base64
import gzip
import hashlib
import io
import json
import re
import tarfile
import time

ROOT=Path(__file__).resolve().parent
PRIOR=Path('/workspace/scratch/38b49c2e4241/platform-f127-formal-001')
OFFSET=Path('/workspace/scratch/38b49c2e4241/platform-private-offset-001')
TOOL=Path('/tmp/hia-emitter-lean419-001/lean-4.19.0-linux')
OUT=ROOT/'checkpoint002'
SELECTED={'HiaEmitterPrimitivesSource':'source001','HiaEmitterPrimitives':'primitives004',
          'HiaEmitterReads':'reads001','HiaEmitterLoop':'loop002','HiaEmitterState':'state001',
          'HiaEmitterSymbols':'symbols002'}
ALLOWED={'propext','Classical.choice','Quot.sound'}

def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}

def physical(path):
    s=path.stat();return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def check_pin(b,p):
    assert pin(b)=={k:p[k] for k in ('bytes','sha256','git_blob')}

def checked_dependencies(stdout):
    records=[]
    pattern=re.compile(r"'([^']+)' (?:depends on axioms: \[([^]]*)\]|does not depend on any axioms)\n?")
    position=0
    for m in pattern.finditer(stdout):
        assert not stdout[position:m.start()].strip(),repr(stdout[position:m.start()])
        axioms=[x.strip() for x in (m[2] or '').split(',') if x.strip()]
        assert set(axioms)<=ALLOWED,(m[1],axioms)
        records.append({'theorem':m[1],'axioms':axioms});position=m.end()
    assert not stdout[position:].strip(),repr(stdout[position:])
    return records

def main():
    began=time.monotonic_ns();OUT.mkdir(mode=0o700,exist_ok=False)
    checker_before=json.loads((ROOT/'CHECKER_BEFORE.json').read_text())
    checker_after={}
    for f in sorted(TOOL.rglob('*')):
        if f.is_file():checker_after[f.relative_to(TOOL).as_posix()]={**pin(f.read_bytes()),'physical':physical(f)}
    assert checker_after==checker_before and len(checker_after)==809
    (ROOT/'CHECKER_AFTER.json').write_text(json.dumps(checker_after,indent=2,sort_keys=True)+'\n')
    restoration=json.loads((ROOT/'checker-restoration-001/RESULT.json').read_text())
    assert restoration['passed'] and restoration['source_unchanged'] and restoration['existing_system_proxy_ca_unchanged']
    assert restoration['owner']['qualification_seconds']==180 and restoration['owner']['cleanup_seconds']==3
    assert restoration['owner']['cleanup']['observed_echild'] and restoration['owner']['returncode']==0
    attempts=[];successes=[];dependency_records=[]
    for folder in sorted((ROOT/'attempts').iterdir()):
        result=json.loads((folder/'RESULT.json').read_text());owner=json.loads((folder/'OWNER.json').read_text())
        decorated=result['owner']
        assert set(decorated)==set(owner)|{'receipt_sha256','supervisor_returncode'}
        assert {k:decorated[k] for k in owner}==owner
        assert decorated['receipt_sha256']==hashlib.sha256((folder/'OWNER.json').read_bytes()).hexdigest()
        assert decorated['supervisor_returncode']==owner['returncode']
        assert result['budget_seconds']==owner['qualification_seconds']==60
        assert result['cleanup_seconds']==owner['cleanup_seconds']==3
        assert owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and not owner['timed_out']
        assert not result['hia_or_native_target_executed']
        assert result['source_before']==result['source_after'] and result['checked_imports_before']==result['checked_imports_after']
        assert result['owner_source_before']==result['owner_source_after']
        assert json.loads((folder/'CHECKER_BEFORE.json').read_text())==checker_before
        assert json.loads((folder/'CHECKER_AFTER.json').read_text())==checker_before
        assert result['source_unchanged'] and result['checked_imports_unchanged'] and result['checker_before_after_equal']
        expected=set(result['source_before'])|set(result['checked_imports_before'])
        for name,identity in result['source_before'].items():check_pin((folder/'work'/name).read_bytes(),identity)
        for name,identity in result['checked_imports_before'].items():check_pin((folder/'work'/name).read_bytes(),identity)
        if 'output_module' in result:
            artifact=folder/'work'/(result['module']+'.olean');check_pin(artifact.read_bytes(),result['output_module'])
            expected.add(artifact.name)
        assert expected=={f.name for f in (folder/'work').iterdir()},folder.name
        entry={'attempt':folder.name,'module':result['module'],'passed':result['passed'],
               'returncode':owner['returncode'],'source':result['source_before'][result['module']+'.lean'],
               'owner':pin((folder/'OWNER.json').read_bytes()),'stdout':pin((folder/'stdout.txt').read_bytes()),
               'stderr':pin((folder/'stderr.txt').read_bytes())}
        is_selected=SELECTED.get(result['module'])==folder.name
        entry['selected']=is_selected
        if is_selected:
            assert result['passed'] and owner['returncode']==0 and not result['excluded_axioms_present']
            source=(folder/'work'/(result['module']+'.lean')).read_bytes()
            assert source==(ROOT/'source/formal'/(result['module']+'.lean')).read_bytes()
            assert not (folder/'stderr.txt').read_bytes()
            records=checked_dependencies((folder/'stdout.txt').read_text())
            expected_names=['HiaEmitterPrimitives.'+n for n in re.findall(r'^#print axioms (\w+)$',source.decode(),re.M)]
            assert [r['theorem'] for r in records]==expected_names
            assert not re.search(r'^\s*(?:axiom\s|unsafe\s|sorry\b|admit\b)',source.decode(),re.M)
            for rec in records:dependency_records.append({'module':result['module'],**rec})
            entry['dependencies']=records;successes.append(entry)
        else:
            assert not result['passed'] and owner['returncode']!=0
        attempts.append(entry)
    assert len(attempts)==11 and len(successes)==6 and len(dependency_records)==38
    extraction=json.loads((ROOT/'SOURCE_EXTRACTION.json').read_text())
    paths=json.loads((ROOT/'EMITTER_PATHS_V2.json').read_text())
    assert extraction['passed'] and paths['passed'] and len(paths['source_paths'])==8
    assert extraction['producer_source']['git_blob']==paths['producer_source']['git_blob']=='0c6bcb83bd05cb1aceb4ac8f896ca919627108c3'
    check_pin((ROOT/'source/formal/HiaEmitterPrimitivesSource.lean').read_bytes(),extraction['generated_lean'])
    check_pin((ROOT/'check_emitter_paths.py').read_bytes(),paths['reader_source'])
    previous_manifest=json.loads((PRIOR/'result-byte-checkpoint-001/MANIFEST.json').read_text())
    previous={r['path']:r for r in previous_manifest['files']}
    mapped={f.relative_to(ROOT).as_posix():f for f in sorted(ROOT.rglob('*'))
            if f.is_file() and OUT not in f.parents and '__pycache__' not in f.parts}
    for f in sorted((PRIOR/'pinned-source').rglob('*')):
        if f.is_file() and '__pycache__' not in f.parts:
            key=f.relative_to(PRIOR).as_posix();check_pin(f.read_bytes(),previous[key]);mapped['prior/'+key]=f
    for directory in ['source/formal','retained-checked-modules']:
        for f in sorted((PRIOR/directory).glob('*')):
            if f.is_file():
                key=f.relative_to(PRIOR).as_posix();check_pin(f.read_bytes(),previous[key]);mapped['prior/'+key]=f
    mapped['prior/result-byte-manifest.json']=PRIOR/'result-byte-checkpoint-001/MANIFEST.json'
    mapped['prior/private-offset-public-receipt.json']=OFFSET/'PUBLIC_RECEIPT.json'
    producer=OFFSET/'recovered/inputs/source/examples/hia_bootstrap/current_budgeted_core_object.hepta'
    check_pin(producer.read_bytes(),extraction['producer_source']);mapped['inputs/current_budgeted_core_object.hepta']=producer
    for row in json.loads((ROOT/'RUNTIME_SEMANTICS_BINDING.json').read_text())['full_source_files']:
        f=OFFSET/'recovered/inputs/source'/row['path'];check_pin(f.read_bytes(),row);mapped['inputs/'+row['path']]=f
    all_before={name:physical(f) for name,f in mapped.items()}
    rows=[];objects={}
    for name,f in mapped.items():
        data=f.read_bytes();identity=pin(data)
        if identity['git_blob'] in objects:assert objects[identity['git_blob']]==data
        objects[identity['git_blob']]=data
        rows.append({'path':name,**identity,'mode':physical(f)[2]&0o777,'physical':physical(f)})
    manifest={'schema':'hepta.emitter-originals.v1','files':sorted(rows,key=lambda r:r['path']),
              'paths':len(rows),'expanded_bytes':sum(r['bytes'] for r in rows),
              'unique_contents':len(objects),'unique_bytes':sum(len(b) for b in objects.values()),
              'physical_stamps_are_current_observations':True,'transport_stamps_are_not_inherited':True}
    manifest_bytes=(json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode()
    (OUT/'MANIFEST.json').write_bytes(manifest_bytes)
    packed=OUT/'ORIGINALS.tar.gz'
    with packed.open('xb') as stream,gzip.GzipFile(filename='',mode='wb',fileobj=stream,mtime=0,compresslevel=6) as compressed:
        with tarfile.open(fileobj=compressed,mode='w') as tar:
            for name,raw in [('MANIFEST.json',manifest_bytes)]+[('objects/'+sha,objects[sha]) for sha in sorted(objects)]:
                info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o600;info.mtime=0
                tar.addfile(info,io.BytesIO(raw))
    raw=packed.read_bytes();read_objects={}
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as tar:
        assert len(tar.getmembers())==len(objects)+1
        assert tar.extractfile('MANIFEST.json').read()==manifest_bytes
        for sha,body in objects.items():
            restored=tar.extractfile('objects/'+sha).read();assert restored==body
            read_objects[sha]=pin(restored)
    for row in rows:assert read_objects[row['git_blob']]=={k:row[k] for k in ('bytes','sha256','git_blob')}
    parts=[]
    for number,offset in enumerate(range(0,len(raw),1024*1024)):
        data=base64.b64encode(raw[offset:offset+1024*1024]);name=f'ORIGINALS.part{number:02d}.b64'
        (OUT/name).write_bytes(data);parts.append({'path':name,**pin(data)})
    reconstructed=b''.join(base64.b64decode((OUT/p['path']).read_bytes(),validate=True) for p in parts)
    assert reconstructed==raw
    all_after={name:physical(f) for name,f in mapped.items()};assert all_after==all_before
    part_document={'schema':'hepta.emitter-original-parts.v1','archive':pin(raw),'parts':parts,
                   'manifest':pin(manifest_bytes)}
    (OUT/'PARTS.json').write_text(json.dumps(part_document,indent=2,sort_keys=True)+'\n')
    result={'schema':'hepta.emitter-proof-custody.v1','passed':True,'elapsed_ns':time.monotonic_ns()-began,
            'parent_commit':'5bd4118cde88a289b2bd5ccc43b1f337677c0b51','modules':len(successes),
            'printed_dependencies':len(dependency_records),'dependencies':dependency_records,
            'attempts':attempts,'retained_failures':len(attempts)-len(successes),
            'checker_files':len(checker_after),'checker_bytes':sum(r['bytes'] for r in checker_after.values()),
            'all_new_checker_physical_and_content_before_after_equal':True,'all_original_input_records_stable':True,
            'working_copies_complete_after_readback_only':True,
            'working_copy_identity_before_call_observed_independently':False,
            'paths':manifest['paths'],'expanded_bytes':manifest['expanded_bytes'],
            'unique_contents':manifest['unique_contents'],'unique_bytes':manifest['unique_bytes'],
            'archive':pin(raw),'all_current_physical_before':all_before,'all_current_physical_after':all_after,
            'new_hia_or_native_or_target_calls':0,'old_math_attempts_repeated':False,
            'selected_primitive_source_model_proved':True,'source_parser_formally_proved':False,
            'unconditional_compiler_refinement_proved':False,'normal_or_cold_or_installed_qualification_granted':False}
    (OUT/'READBACK.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('attempts','dependencies','all_current_physical_before','all_current_physical_after')},indent=2))

if __name__=='__main__':main()
