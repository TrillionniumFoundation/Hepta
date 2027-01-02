import hashlib, json, os, time, zipfile
from pathlib import Path
ROOT = Path('/tmp/hia-cli-r5-root-original-review-r2')
ARCHIVE = Path('/tmp/hia-cli-r5-cloud-first-originals-recovery-a79e-r2/Hepta_CLI_R5_Cloud143_First_Success_Original.zip')
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def native(st):
    return {k:getattr(st,'st_'+k) for k in ('dev','ino','mode','nlink','uid','gid','size','mtime_ns','ctime_ns')}
start=time.monotonic()
mr=(ROOT/'MANIFEST.original.json').read_bytes()
adjusted=False
expected='d2a4d17c70b1ad0693f92d0f0a148203f3b8306fb4269896b4cc130aeeadf538'
if len(mr)==249716 and mr.endswith(b'\n\n') and hashlib.sha256(mr[:-1]).hexdigest()==expected:
    mr=mr[:-1]
    (ROOT/'MANIFEST.original.json').write_bytes(mr)
    adjusted=True
assert len(mr)==249715 and hashlib.sha256(mr).hexdigest()==expected
m=json.loads(mr)
declared={r['path']:r for r in m['files']}
before=native(ARCHIVE.stat())
assert before['size']==14600951
data={}
index=[]
with ARCHIVE.open('rb') as src:
    assert native(os.fstat(src.fileno()))==before
    digest=hashlib.file_digest(src,'sha256').hexdigest()
    assert digest=='38e3122976ee4c0e76f1308a6c50d76f895ba33d2631e111dbfb0676033c7013'
    src.seek(0)
    with zipfile.ZipFile(src) as archive:
        for member in archive.infolist():
            assert not member.is_dir() and member.filename not in data
            raw=archive.read(member)
            actual=pin(raw)
            assert len(raw)==member.file_size
            if member.filename in declared:
                row=declared[member.filename]
                assert actual=={k:row[k] for k in actual}, member.filename
            else:
                assert member.filename.startswith('git-object-publication/')
            data[member.filename]=raw
            index.append({'path':member.filename,**actual,'crc32':format(member.CRC,'08x')})
    opened_after=native(os.fstat(src.fileno()))
after=native(ARCHIVE.stat())
assert before==opened_after==after
assert len(data)==99 and len(declared)==95 and set(declared).issubset(data)
assert sum(declared[p]['bytes'] for p in declared)==63997872
pairs=[]
for stage in ('prepare','maintenance'):
    for stem in ('python_base','python_prefix'):
        pairs.append((stage+'/'+stem+'_BEFORE.json',stage+'/'+stem+'_AFTER.json'))
    for stem in ('INPUTS','MAPPINGS'):
        pairs.append((stage+'/'+stem+'_BEFORE.json',stage+'/'+stem+'_AFTER.json'))
pairs.extend([('prepare/source_BEFORE.json','prepare/source_AFTER.json'),
('maintenance/CONTROLS_SOURCE_BEFORE.json','maintenance/SOURCE_DELIVERY_AFTER.json'),
('git-object-publication/SOURCE_TOOLS_BEFORE.json','git-object-publication/SOURCE_TOOLS_AFTER.json')])
for a,b in pairs:
    assert data[a]==data[b],(a,b)
final=json.loads(data['FINAL.json'])
assert final['status']=='PASS' and not final['closure_failures']
assert final['candidate_tree']=='54ff8596c8e6d1920bb710c76d644c3f48133bd4'
assert final['github']['sha']=='84ef0b9de72b6d1833132f5c50cd4e5b3b3fbc56'
assert final['github']['run_id']=='53260553766' and final['github']['run_attempt']=='1'
assert (final['source_files'],final['source_bytes'])==(7505,303620946)
pub=json.loads(data['git-object-publication/RESULT.json'])
report={'schema':'hia.root.cli-r5-original-archive-review.v1','status':'PASS',
'archive':{'bytes':before['size'],'sha256':digest},'native_before':before,'native_after':after,
'complete_originals':95,'complete_original_bytes':63997872,'all_members':index,
'archive_members':99,'expanded_bytes':sum(r['bytes'] for r in index),
'complete_raw_bookends_equal':pairs,'manifest_copy_extra_LF_corrected_before_review':adjusted,
'publisher_result':pub,'source_final':final,
'metadata_read_seconds':time.monotonic()-start,
'scope':'Complete original archive and source-generation record review only; no project code, tests, native images or proofs rerun.',
'product_qualified':False}
raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
out=ROOT/'ROOT_ARCHIVE_REVIEW.json'
with out.open('xb') as dst: dst.write(raw)
print(json.dumps({'status':'PASS','report':str(out),**pin(raw),'archive_members':99,'originals':95,'expanded_bytes':report['expanded_bytes'],'seconds':report['metadata_read_seconds']}))
