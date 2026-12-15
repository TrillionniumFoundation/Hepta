"""Read and package existing component originals. Execute no product code."""
from pathlib import Path
import gzip, hashlib, io, json, os, stat, tarfile

BASE = Path(__file__).resolve().parent
ORIGINALS = BASE / 'originals'
OUT = Path('/tmp/runtime-aa912-journal-component-38b4-v2/public-evidence')
OUT.mkdir(mode=0o700, exist_ok=False)

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def wire(value):
    return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()

events=[json.loads(line) for line in (ORIGINALS/'CAPTURES.jsonl').read_bytes().splitlines()]
seen={}
for event in events:
    encoded=(ORIGINALS/'objects'/event['object']).read_bytes()
    assert pin(encoded)==event['compressed']
    raw=gzip.decompress(encoded)
    assert pin(raw)==event['raw']
    seen[event['object']]=event['raw']
custody=json.loads((ORIGINALS/'CUSTODY.json').read_bytes())
assert custody['events']==len(events) and custody['unique_objects']==len(seen)
assert custody['raw_unique_bytes']==sum(x['bytes'] for x in seen.values())
assert custody['manifest']==pin((ORIGINALS/'CAPTURES.jsonl').read_bytes())
outer=json.loads((ORIGINALS/'RESULT.json').read_bytes())
component=json.loads((ORIGINALS/'COMPONENT-RESULT.json').read_bytes())
assert outer['passed'] is True and component['passed'] is True
assert outer['before']==outer['after'] and outer['source_bytes_modes_and_physical_unchanged'] is True
assert len(component['native_compiler_calls'])==47
assert all(x['returncode']==0 for x in component['native_compiler_calls'])
assert len(component['native_controls'])==10
summary=dict(schema='hepta.audit.finite-native-journal-component-summary.v2',
    result=pin((ORIGINALS/'RESULT.json').read_bytes()),
    component_result=pin((ORIGINALS/'COMPONENT-RESULT.json').read_bytes()),
    owner=pin((ORIGINALS/'owner.json').read_bytes()),
    complete_raw_capture_readback=True, raw_custody=custody,
    compiler_calls=47, component_calls=10, passed=True,
    whole_cold_qualified=False, runtime_pair_qualified=False,
    timing_scope='One finite pair per plan, opposite orders. Mixed observations; no statistical or full-cold speedup conclusion.',
    v1_status='Execution success observed, original detailed files lost on executor replacement.',
    v1_loss_blob='ad79f31a425cc0def70db93dbb7ad74c0c03a574',
    owner_capture='Original owner is written by run_owned to temporary output and copied to retained storage after run_owned returns, before successful terminal output.',
    pairs=[])
for pair in component['pairs']:
    row=dict(name=pair['name'],nodes=pair['nodes'],eligible=pair['eligible_records'],order=pair['order'],lanes={})
    for label,lane in pair['lanes'].items():
        row['lanes'][label]={k:lane[k] for k in ('logical_journal','physical_journal','physical_chunks','backrefs')}
        row['lanes'][label].update(driver_elapsed_ns=lane['driver']['elapsed_ns'],archive_elapsed_ns=lane['archive']['elapsed_ns'])
    assert row['lanes']['old']['logical_journal']==row['lanes']['new']['logical_journal']==pair['expected_logical_journal']
    assert row['lanes']['old']['physical_chunks']-row['lanes']['new']['physical_chunks']==pair['eligible_records']
    summary['pairs'].append(row)
(BASE/'CANONICAL.json').write_bytes(wire(summary))
selected={}
for folder in ('originals','preparation-originals'):
    for path in (BASE/folder).rglob('*'):
        if path.is_file(): selected[folder+'/'+path.relative_to(BASE/folder).as_posix()]=path
for name in ('observe_component.py','DURABILITY.diff','DURABILITY-PREFLIGHT.json','LAUNCH.json','TERMINAL-TOOL.json','CANONICAL.json','archive_originals.py'):
    selected[name]=BASE/name
old=BASE.parent/'native-aa912-journal-component-v1'
for name in ('observe_component.py','ARTIFACT-LOSS.json'):
    selected['v1/'+name]=old/name
manifest=[]
with (OUT/'ORIGINALS.tar.gz').open('xb') as sink:
    with gzip.GzipFile(fileobj=sink,mode='wb',mtime=0,compresslevel=6) as compressed:
        with tarfile.open(fileobj=compressed,mode='w|',format=tarfile.PAX_FORMAT) as archive:
            for name,path in sorted(selected.items()):
                info=path.lstat(); assert stat.S_ISREG(info.st_mode) and info.st_nlink==1
                raw=path.read_bytes(); entry=dict(path=name,mode=stat.S_IMODE(info.st_mode),**pin(raw)); manifest.append(entry)
                member=tarfile.TarInfo(name); member.size=len(raw); member.mode=entry['mode']; member.mtime=0
                archive.addfile(member,io.BytesIO(raw))
    sink.flush(); os.fsync(sink.fileno())
by_name={x['path']:x for x in manifest}
with tarfile.open(OUT/'ORIGINALS.tar.gz','r:gz') as archive:
    assert len(archive.getmembers())==len(manifest)
    for member in archive:
        raw=archive.extractfile(member).read(); expected=by_name.pop(member.name)
        assert member.mode==expected['mode'] and pin(raw)=={k:expected[k] for k in ('bytes','sha256','git_blob')}
assert not by_name
raw=(OUT/'ORIGINALS.tar.gz').read_bytes(); parts=[]
for index,offset in enumerate(range(0,len(raw),1<<20)):
    part=raw[offset:offset+(1<<20)]; name='part-%03d.bin'%index
    (OUT/name).write_bytes(part); parts.append(dict(path=name,offset=offset,**pin(part)))
record=dict(schema='hepta.audit.native-component-original-custody.v2',archive=pin(raw),members=manifest,parts=parts,
    member_count=len(manifest),expanded_bytes=sum(x['bytes'] for x in manifest),complete_local_readback=True,
    native_reexecuted=False,raw_capture_events=len(events),unique_raw_objects=len(seen))
(BASE/'ORIGINALS-MANIFEST.json').write_bytes(wire(record))
print(json.dumps({k:v for k,v in record.items() if k!='members'},sort_keys=True))
