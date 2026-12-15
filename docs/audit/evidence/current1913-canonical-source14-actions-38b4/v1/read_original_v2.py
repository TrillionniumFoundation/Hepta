"""Read the sole source/data-gate archive without importing product code."""
from pathlib import Path, PurePosixPath
import ast
import gzip
import hashlib
import json
import re
import stat
import traceback
import zipfile

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'readback-v2'
HEAD='bab28aedddc95de6a0154c9b77734ba2591d23e2'
TREE='fb265ec2ae7961693d2645a6536b8a7b9494b70d'
RUNNER='37a6966bab5e9e60dfa4871ba8d9bd00a87c4f89'
RUNNER_TREE='06f7524a2612c0c50b9fca8431cef5711342ea4d'

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def same_pin(raw,expected):
    actual=pin(raw)
    for key in ('bytes','sha256','git_blob'):
        if key in expected: assert actual[key]==expected[key],(key,actual,expected)

def tree_sha(rows):
    top={}
    for path,row in rows.items():
        at=top
        parts=path.split('/')
        for part in parts[:-1]: at=at.setdefault(part,{})
        assert parts[-1] not in at
        at[parts[-1]]=(row['git_mode'],row['git_blob'])
    def walk(node):
        rows=[]
        for name,value in node.items():
            if isinstance(value,dict): mode,digest,key='40000',walk(value),name.encode()+b'/'
            else: mode,digest=value;key=name.encode()
            rows.append((key,mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(digest)))
        raw=b''.join(value for _,value in sorted(rows))
        return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return walk(top)

OUT.mkdir(mode=0o700,exist_ok=False)
result=dict(schema='hepta.audit.original-canonical14-source-readback.v1',status='RUNNING',
    run_id=49543979505,job_id=152540282091,artifact_id=16881652820,
    source_head=HEAD,source_tree=TREE,runner_head=RUNNER,runner_tree=RUNNER_TREE,
    source_or_native_reexecution=False,canonical_main_executed=False,
    native_qualification_transferred=False,whole_cold_qualified=False)
try:
    raw_archive=(ROOT/'original.zip').read_bytes()
    same_pin(raw_archive,dict(bytes=2061650,sha256='5b0304105c9e30d357b1b649d4b240171baa8533d6c51d0cba4d872f675515d0'))
    result['archive']=pin(raw_archive)
    with zipfile.ZipFile(ROOT/'original.zip') as z:
        infos=z.infolist()
        assert len(infos)==12 and len({i.filename for i in infos})==12
        members={}
        for info in infos:
            path=PurePosixPath(info.filename)
            assert str(path)==info.filename and not path.is_absolute() and '..' not in path.parts
            assert not info.is_dir() and not info.flag_bits&1
            assert stat.S_ISREG(info.external_attr>>16)
            raw=z.read(info)
            assert len(raw)==info.file_size
            members[info.filename]=dict(pin(raw),crc32=info.CRC,mode=stat.S_IMODE(info.external_attr>>16))
            target=OUT/'members'/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        report=json.loads(z.read('RESULT.json'))
        assert report['passed'] is True and report['source_only'] is True
        assert report['source_head']==HEAD and report['source_tree']==TREE
        assert report['source_count']==11249 and report['source_bytes']==704699514
        assert report['source_unchanged'] and report['runner_unchanged']
        assert report['source_before']==report['source_after']
        assert report['runner_before']==report['runner_after']
        assert report['native_executed'] is False and report['native_construct_qualified'] is False
        assert report['whole_cold_qualified'] is False and report['whole_native_delivery_qualified'] is False
        assert report['test_seconds']==180 and report['cleanup_seconds']==report['cleanup_escalation_seconds']==3
        test=report['test']
        assert report['expected_tests']==test['tests']==14 and test['skipped']==0
        assert test['returncode']==0 and test['timeout'] is False
        assert test['group_terminal'] is True and test['echild'] is True and test['waitpid'] is None
        same_pin(z.read('stdout.bin'),test['stdout']);same_pin(z.read('stderr.bin'),test['stderr'])
        assert not z.read('stdout.bin')
        methods=report['test_methods'];assert len(methods)==len(set(methods))==14
        actual_methods=re.findall(r'^(test_[^ ]+) \([^\n]+\) \.\.\. ok$',z.read('stderr.bin').decode(),re.M)
        assert sorted(actual_methods)==sorted(methods)
        assert b'Ran 14 tests in ' in z.read('stderr.bin') and z.read('stderr.bin').rstrip().endswith(b'OK')
        maps=[]
        for when in ('BEFORE','AFTER'):
            compressed=z.read('SOURCE_'+when+'.json.gz');raw=gzip.decompress(compressed)
            spec=report['source_'+when.lower()]
            same_pin(compressed,spec['map_gzip']);same_pin(raw,spec['map'])
            mapping=json.loads(raw);maps.append(mapping)
            assert len(mapping)==11249 and sum(r['bytes'] for r in mapping.values())==704699514
            assert tree_sha(mapping)==TREE
            for name,row in mapping.items():
                assert row['nlink']==1 and row['git_mode'] in ('100644','100755')
                assert row['mode']==int(row['git_mode'],8)&0o7777
                assert len(row['physical'])==9 and all(type(x) is int for x in row['physical'])
                assert row['physical'][5]==1 and row['physical'][6]==row['bytes']
            commit=z.read('SOURCE_'+when+'.commit')
            same_pin(commit,spec['commit'])
            assert hashlib.sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest()==HEAD
            assert commit.startswith(('tree '+TREE+'\n').encode())
        assert maps[0]==maps[1]
        assert z.read('SOURCE_BEFORE.commit')==z.read('SOURCE_AFTER.commit')
        runner=report['runner_before'];assert runner['head']==RUNNER and runner['tree']==RUNNER_TREE
        assert len(runner['files'])==2 and tree_sha(runner['files'])==RUNNER_TREE
        assert json.loads(z.read('RUNNER_BEFORE.json'))==runner==json.loads(z.read('RUNNER_AFTER.json'))
        for path,expected in runner['files'].items():same_pin(z.read('runner/'+path),expected)
        observer=z.read('runner/observe_current1913.py')
        assert pin(observer)['git_blob']=='6864f7d13aa72cd7ea35364518e855462a6b5f51'
        statements=ast.parse(observer).body
        owner_pin=next(ast.literal_eval(n.value) for n in statements if isinstance(n,ast.Assign)
            and any(isinstance(t,ast.Name) and t.id=='TEST_OWNER_PIN' for t in n.targets))
        assert owner_pin==report['original_test_owner']==dict(bytes=2144,sha256='676e0ff104eb97552f33198c9104b476e90ff521576f469bf13093f1fa57881e')
        marker=b'    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]\n'
        start=observer.index(b'\n'+marker)+1
        end_marker=b'    report["passed"] = True\n'
        end=observer.index(end_marker,start)+len(end_marker)
        same_pin(observer[start:end],owner_pin)
        authority=z.read('HIA_NATIVE_SOURCE_AUTHORITY.json')
        same_pin(authority,report['native_authority'])
        assert json.loads(authority)['paths']==sorted(set(json.loads(authority)['paths']))
        assert len(json.loads(authority)['paths'])==1913
        same_pin(authority,maps[0]['docs/HIA_NATIVE_SOURCE_AUTHORITY.json'])
        relation=report['native_contract_relation']
        assert relation['changed_actual_inputs']==[] and relation['source_inputs']==1912
        assert relation['current_source_native_producer_executed'] is False
        assert relation['source_gate_grants_native_construction'] is False
        assert relation['new_canonical_preseed_required'] and relation['normal_native_prepare_required']
        same_pin_tuple={k:maps[0]['docs/HIA_SELFHOST_CORE_SUPPORT.json'][k] for k in ('bytes','sha256')}
        assert relation['contract']==same_pin_tuple
        assert maps[0]['tools/hia_current_composition_canonical_profile.py']['git_blob']=='b19ad688eeccc7ed6c6f45455abe5ebb66bbe1b4'
        assert maps[0]['tests/test_hia_current_composition_canonical_profile.py']['git_blob']=='fffa80544f446165315528b073d5a271b7da6797'
        manifest=dict(schema='hepta.audit.original-canonical14-archive.v1',archive=result['archive'],members=members)
        (OUT/'MANIFEST.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
        result.update(status='PASS',actual_tests=14,skipped=0,test_owner_seconds=test['seconds'],
            original_outer_seconds=report['seconds'],group_terminal=True,echild=True,timeout=False,
            complete_source_bytes_modes_physical_before_after_equal=True,source_files=11249,
            source_bytes=704699514,runner_before_after_equal=True,member_count=12,
            all_members_full_crc_sha_git_checked=True,raw_commit_and_whole_source_merkle_checked=True,
            native_contract_actual_changed_inputs=[],native_authority_count=1913,
            actual_positive_scope='One bounded hosted isolated Python child constructs real Source/Capture and both private reader views; no canonical main, export, binder or native product is executed.',
            originals={n:members[n] for n in ('RESULT.json','stderr.bin','SOURCE_BEFORE.json.gz','SOURCE_AFTER.json.gz')})
except BaseException:
    result['status']='FAIL';result['error']=traceback.format_exc()
finally:
    (OUT/'RESULT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,indent=2,sort_keys=True))
raise SystemExit(0 if result['status']=='PASS' else 1)
