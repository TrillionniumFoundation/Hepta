import base64, hashlib, io, json, lzma, pathlib, zipfile
source=pathlib.Path('/tmp/hia-aa7-common-peer-recovery-a79e-r1/PUBLIC_CAPSULE.json')
out=pathlib.Path('/tmp/hia-root-r50-aa7-common-r1')
out.mkdir(parents=True,exist_ok=True)
def pin(b):
 return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def require(b,p):
 q=pin(b)
 assert all(q[k]==p[k] for k in ['bytes','sha256','git_blob']), (q,p)
 return q
b=source.read_bytes()
require(b,{'bytes':2989148,'sha256':'0231ced9ac5b4a6c45d2f8889db534a7cc3a15f222a5c15564347d668016b983','git_blob':'4682bd9217c4537e28f797e84064d375a35cf4a3'})
j=json.loads(b)
packed=base64.b64decode(j['data_base64'],validate=True)
assert base64.b64encode(packed).decode()==j['data_base64']
require(packed,j['packed_pin'])
expanded=lzma.decompress(packed)
require(expanded,j['expanded_zip_pin'])
z=zipfile.ZipFile(io.BytesIO(expanded))
names=z.namelist()
assert len(names)==len(set(names))==j['manifest']['file_count']==101
assert set(names)=={x['name'] for x in j['manifest']['files']}
files=[]
for row in j['manifest']['files']:
 data=z.read(row['name'])
 require(data,row)
 assert z.getinfo(row['name']).external_attr>>16 & 0o7777==row['mode']
 files.append({'name':row['name'],**pin(data),'mode':row['mode'],'crc_verified':True})
assert sum(x['bytes'] for x in files)==j['manifest']['expanded_bytes']==61248403
completion=z.read('review/COMPLETION.json')
require(completion,{'bytes':6219,'sha256':'231b4af46e68d4b382af8916bd8618dcc707898e43f8feeb96703f88175a14c8','git_blob':'4a0875b1393c7b6bb7a9db830b0dbfcf7af3d806'})
c=json.loads(completion)
assert c==j['completion'] and c['status']=='PASS' and c['project_executions']==0
original_reports=[]
for p in c['original_report_pins']:
 original_reports.append({'path':p['path'],**require(z.read('original/'+p['path']),p)})
r={'schema':'hia.aa7-common.root-public-capsule-review.v1','status':'PASS_ALL_101_ORIGINAL_MEMBERS','capsule':pin(b),'compressed':pin(packed),'expanded_zip':pin(expanded),'files':files,'original_report_pins':original_reports,'original_archive':c['original_archive'],'verified_counts':c['verified_counts'],'limits':c['limits'],'scope':'Independent root verification of remote-pinned complete capsule, every ZIP member CRC/SHA/Git/mode and exact original report pins. Semantics use separately retained full original readers; no product replay.','new_project_execution':0,'new_library_save':0}
data=(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
(out/'ROOT_CAPSULE_REVIEW.json').write_bytes(data)
print(json.dumps({'status':r['status'],'file_count':len(files),'raw_bytes':sum(x['bytes'] for x in files),'report':pin(data),'path':str(out/'ROOT_CAPSULE_REVIEW.json')},sort_keys=True))
