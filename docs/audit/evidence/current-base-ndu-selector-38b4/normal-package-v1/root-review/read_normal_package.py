"""Read all original normal package bytes without importing project code."""
from pathlib import Path
import hashlib
import io
import json
import re
import zipfile

ROOT = Path('/tmp/runtime-current-base-ndu-normal-original-001')
OUT = Path('/tmp/root-current-base-bound-source-38b4')

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def tree(rows):
    root = {}
    for row in rows:
        pieces = row['path'].split('/')
        assert not any(p in ('', '.', '..') for p in pieces)
        node = root
        for name in pieces[:-1]:
            node = node.setdefault(name, {})
        assert pieces[-1] not in node
        node[pieces[-1]] = row
    def encode(node):
        output = []
        for name, value in node.items():
            directory = 'path' not in value
            mode, digest = ('40000', encode(value)) if directory else (value['mode'], value['sha'])
            output.append((name.encode() + (b'/' if directory else b''),
                           mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(digest)))
        raw = b''.join(b for _, b in sorted(output))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return encode(root)

def main():
    archive = (ROOT / 'ORIGINAL_ARTIFACT.zip').read_bytes()
    assert pin(archive) == {'bytes':4377116,'sha256':'d4ab7e5465cbf43df2f4cbafd0d425adb42a18bbf63047d0fc6327b798257ed5','git_blob':'26d79e0773e391ee6b9b4459e99e0d590d4b76f3'}
    previous = json.loads((ROOT / 'readback/READBACK.json').read_bytes())
    declared = {x['name']: x for x in previous['members']}
    raws = {}
    rows = []
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            name = info.filename
            assert name not in raws and name in declared
            raw = z.read(info)
            row = {'name':name, **pin(raw), 'crc32':info.CRC, 'zip_mode':info.external_attr >> 16}
            assert row == declared[name]
            rows.append(row)
            raws[name] = raw
    assert len(rows) == 18 and sum(r['bytes'] for r in rows) == 20657772
    prefix = 'normal-base-ndu-001/'
    result = json.loads(raws[prefix + 'RESULT.json'])
    assert result['status'] == 'PASS'
    assert result['source_input'] == '5a624b9a50498f0cab64b102f21e18c034012fb7'
    assert result['source_tree'] == 'd907038a8da49694e9ea4b1512e23c5765739827'
    maps = {n: json.loads(raws[prefix+n]) for n in ('BEFORE.json','AFTER_GENERATE.json','AFTER_CHECK.json','AFTER_CONTROLS.json')}
    assert all(not x['errors'] for x in maps.values())
    assert maps['AFTER_GENERATE.json'] == maps['AFTER_CHECK.json'] == maps['AFTER_CONTROLS.json']
    before, after = maps['BEFORE.json']['files'], maps['AFTER_GENERATE.json']['files']
    assert len(before) == len(after) == 11353 and set(before) == set(after)
    name = 'examples/hia_bootstrap/ndu_package_members.hepta'
    assert [p for p in before if before[p] != after[p]] == [name]
    entries = json.loads(raws['INPUT_TREE.json'])['entries']
    assert len(entries) == 11353 and sum(r['size'] for r in entries) == 722503442
    for entry in entries:
        row = before[entry['path']]
        assert (row['git_blob'],row['bytes'],row['mode']) == (entry['sha'],entry['size'],int(entry['mode'][-3:],8))
    assert tree(entries) == result['source_tree']
    generated = raws[prefix+'outputs/'+name]
    assert pin(generated) == {'bytes':274660,'sha256':'33a938e64a909674839ebc8bd948df3d7cfbfd14fb35825f5a1347e094ef3223','git_blob':'a5658df6134e3eae545044eff1455037b06cce48'}
    for key, value in pin(generated).items():
        assert after[name][key] == value
    updated = [dict(r,sha=pin(generated)['git_blob'],size=len(generated)) if r['path']==name else r for r in entries]
    assert tree(updated) == '76493eaa6def97a1937159a903df97eecf6195f2'
    for label, budget in (('generate',120),('check',120),('controls',180)):
        stage = json.loads(raws[prefix+label+'/RESULT.json'])
        assert stage == result['stages'][label]
        assert stage['returncode']==0 and stage['successful'] is True and stage['timed_out'] is False
        assert stage['root_process_reaped'] is True and stage['process_group_present_after_cleanup'] is False
        assert stage['residual_process_group_after_root_wait'] is False
        assert stage['timeout_seconds']==budget and stage['cleanup_grace_seconds']==[3,3]
        assert stage['exception'] is None and not stage['cleanup_errors']
        for stream in ('stdout','stderr'):
            assert pin(raws[prefix+label+'/'+stream]) == stage[stream]
    tests = json.loads(raws[prefix+'TESTS.json'])
    stderr = raws[prefix+'controls/stderr']
    assert tests['tests_run']==8 and tests['skipped']==0 and tests['successful_gate'] is True
    assert len(re.findall(rb'^test_.* \.\.\. ok$',stderr,re.MULTILINE))==8
    assert re.findall(rb'^Ran ([0-9]+) tests in ',stderr,re.MULTILINE)==[b'8'] and stderr.endswith(b'\nOK\n')
    record = {'schema':'hepta.audit.root-current-base-package-readback.v1','status':'ALL_ORIGINAL_DATA_PASS',
              'archive':pin(archive),'members':rows,'source_head':result['source_input'],'source_tree_before':tree(entries),
              'source_tree_after':tree(updated),'source_files':11353,'source_bytes_after':sum(r['size'] for r in updated),
              'generated_output':pin(generated),'actual_tests':8,'actual_skips':0,
              'all_four_maps_complete':True,'unchanged_paths':11352,'original_stages':result['stages'],
              'original_wall_ns':result['wall_ns'],'new_native_or_product_calls':0,'project_imports':0,
              'whole_release_qualified':False,'sixteen_retained_controls_executed':False,
              'ownership_scope':'Original process-group observation; no ECHILD or historical-descendant proof added.'}
    (OUT/'NORMAL_PACKAGE_READBACK.json').write_text(json.dumps(record,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in record.items() if k not in ('members','original_stages')}))

if __name__=='__main__':
    main()
