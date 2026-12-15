"""Read complete existing root bytes and create a new transport only."""
from pathlib import Path
import base64, binascii, hashlib, io, json, stat, zipfile

ROOT = Path(__file__).resolve().parent
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def wire(value):
    return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
def admitted(encoded, expected):
    raw=base64.b64decode(encoded,validate=True)
    actual=pin(raw)
    assert actual['bytes']==expected['bytes'] and actual['sha256']==expected['sha256']
    assert actual['git_blob']==expected.get('git_blob',expected.get('git_sha'))
    return raw
payload=json.loads((ROOT/'PAYLOAD.json').read_bytes())
raw_zip=admitted(payload['source_archive']['base64'],payload['source_archive'])
receipt_raw=admitted(payload['receipt']['base64'],payload['receipt'])
assert pin(receipt_raw)=={'bytes':2059,'sha256':'be2029ae3dc8301a852db910ba4ef02b0424951941fc6f2a8464c4ecb321258e',
                         'git_blob':'2254b7c3c626ee9773fbf4d17011c5b9e41787d5'}
receipt=json.loads(receipt_raw)
assert wire(receipt)==receipt_raw
names=[row['name'] for row in receipt['bootstrap']]
assert names==['hia-seed-assembly','hia-seed-projector','hia-seed-backend','hia-seed-filter-pack',
               'hia-cold-qualification-driver','hia-independent-subprocess','hia-cold-process-owner']
assert receipt['schema']=='hepta.hia.native-cold-bootstrap-inputs.v1'
assert receipt['historical_qualification_reused'] is False
records={}
inputs={}
with zipfile.ZipFile(io.BytesIO(raw_zip)) as archive:
    infos=archive.infolist()
    assert [item.filename for item in infos]==names
    assert archive.testzip() is None
    for item in infos:
        assert stat.S_ISREG(item.external_attr>>16)
        assert stat.S_IMODE(item.external_attr>>16)==0o500
        raw=archive.read(item)
        assert len(raw)==item.file_size and binascii.crc32(raw)&0xffffffff==item.CRC
        if item.filename in ('hia-cold-qualification-driver','hia-cold-process-owner'):
            continue
        row=next(row for row in receipt['bootstrap'] if row['name']==item.filename)
        assert {key:pin(raw)[key] for key in ('bytes','sha256')}=={key:row[key] for key in ('bytes','sha256')}
        inputs[item.filename]=raw
        records[item.filename]={'source':'public exact-byte archive member','archive':{
            key:payload['source_archive'][key] for key in ('commit','path','bytes','sha256','git_sha')},
            'member':item.filename,'original_receipt_path':row['path'],**pin(raw)}
for row in payload['original_roots']:
    raw=admitted(row['base64'],row)
    original=next(original for original in receipt['bootstrap'] if original['name']==row['name'])
    assert {key:pin(raw)[key] for key in ('bytes','sha256')}=={key:original[key] for key in ('bytes','sha256')}
    assert row['name'] not in inputs
    assert row['original_info']['mode']==0o500 and row['original_info']['metadata']['link_count']==1
    assert sum(part['bytes'] for part in row['chunks'])==len(raw)
    assert [part['offset'] for part in row['chunks']]==list(range(0,len(raw),65536))
    assert all(part['version']==row['original_info']['version'] for part in row['chunks'])
    for part in row['chunks']:
        piece=raw[part['offset']:part['next_offset']]
        assert len(piece)==part['bytes'] and hashlib.sha256(piece).hexdigest()==part['sha256']
    inputs[row['name']]=raw
    records[row['name']]={'source':'actual version-bound remote complete read',
        'original_info':row['original_info'],'chunks':row['chunks'],
        'original_receipt_path':original['path'],**pin(raw)}
assert set(inputs)==set(names)
with zipfile.ZipFile('/workspace/scratch/38b49c2e4241/hia-audit-38b4/normal-df7/original-normal-prepare.zip') as archive:
    preseed_raw=archive.read('inputs/preseed-original-report.json')
    observation_raw=archive.read('inputs/preseed-original-observation.json')
preseed=json.loads(preseed_raw)
assert pin(preseed_raw)['git_blob']=='0368f01e716bc52143d41fd834cd7324ca268125'
assert pin(observation_raw)['git_blob']=='604f4a94e033cf8e7848662fb912a9c4e6e3565b'
assert [{key:row[key] for key in ('name','bytes','sha256')} for row in preseed['historical_bootstrap_inputs']]==[
    {key:row[key] for key in ('name','bytes','sha256')} for row in receipt['bootstrap']]
assert preseed['initial_root_receipt']['bytes']==2059
assert preseed['initial_root_receipt']['sha256']==pin(receipt_raw)['sha256']
assert len(preseed['invocations'])==61 and all(row['returncode']==0 for row in preseed['invocations'])
inputs['original-roots.json']=receipt_raw
buffer=io.BytesIO()
with zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
    for name in names+['original-roots.json']:
        info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
        info.create_system=3
        info.compress_type=zipfile.ZIP_DEFLATED
        info.external_attr=(stat.S_IFREG|(0o400 if name=='original-roots.json' else 0o500))<<16
        archive.writestr(info,inputs[name],compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
transport=buffer.getvalue()
with zipfile.ZipFile(io.BytesIO(transport)) as archive:
    assert [i.filename for i in archive.infolist()]==names+['original-roots.json']
    assert archive.testzip() is None
    for name,raw in inputs.items():
        assert archive.read(name)==raw
output=ROOT/'original-seven-roots-transport.zip'
assert not output.exists()
output.write_bytes(transport)
result={
 'schema':'hepta.audit.original-seven-root-data-transport.v1',
 'status':'PASS','scope':'IMMUTABLE_INPUT_DATA_ONLY',
 'native_executed':False,'preseed_executed':False,'old_qualification_transferred':False,
 'root_count':7,'archive_members':8,'root_bytes':sum(len(inputs[name]) for name in names),
 'transport':{'path':output.name,**pin(transport)},
 'new_transport_is_not_an_original_execution_receipt':True,
 'original_root_receipt':pin(receipt_raw),
 'old_preseed_report':pin(preseed_raw),'old_preseed_observation':pin(observation_raw),
 'all_original_root_pins_match_complete_receipt_and_preseed_history':True,
 'original_root_receipt_complete_bytes_preserved':True,
 'roots':records,
 'member_pins':{name:pin(raw) for name,raw in inputs.items()},
 'separate_read_failures':'First receipt metadata read and eight parallel chunk requests returned SSH 255; complete subsequent bounded reads succeeded. No program was run or repeated.'
}
(ROOT/'CUSTODY.json').write_bytes(wire(result))
(ROOT/'original-root-receipt.json').write_bytes(receipt_raw)
(ROOT/'original-preseed-report.json').write_bytes(preseed_raw)
(ROOT/'original-preseed-observation.json').write_bytes(observation_raw)
print(json.dumps({'status':'PASS','transport':result['transport'],'members':8,
                  'root_bytes':result['root_bytes'],'custody':pin(wire(result)),
                  'native_executed':False},sort_keys=True))
