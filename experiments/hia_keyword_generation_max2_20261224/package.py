import pathlib,zipfile,hashlib,json,shutil,os,sys
p=pathlib.Path(__file__).parent;o=p/'observed';dst=p/'publish';dst.mkdir()
sha=lambda x:hashlib.sha256(x).hexdigest();enc=lambda x:json.dumps(x,sort_keys=True,indent=2).encode()+b'\n'
raws={};rawmap={};archive_list=[]
for f in sorted(o.rglob('*')):
 if not f.is_file():continue
 rel=str(f.relative_to(o));b=f.read_bytes()
 if f.suffix!='.zip':
  h=sha(b);raws.setdefault(h,b);rawmap[rel]={'sha256':h,'size':len(b),'mode':f.stat().st_mode&511};continue
 z=zipfile.ZipFile(f);members={}
 for info in z.infolist():
  b2=z.read(info);h=sha(b2);raws.setdefault(h,b2);members[info.filename]={'sha256':h,'size':len(b2),'mode':info.external_attr>>16,'zip_date':info.date_time}
 archive_list.append({'path':rel,'original_archive_sha256':sha(b),'original_packed_bytes':len(b),'members':members})
q=dst/'raw-content.zip';
with zipfile.ZipFile(q,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for h,b in sorted(raws.items()):
  i=zipfile.ZipInfo(h);i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
with zipfile.ZipFile(q) as z:
 assert set(z.namelist())==set(raws)
 for h in raws:assert sha(z.read(h))==h and z.read(h)==raws[h]
 for a in archive_list:
  original=zipfile.ZipFile(o/a['path']);assert all(z.read(r['sha256'])==original.read(k) for k,r in a['members'].items())
 for k,r in rawmap.items():assert z.read(r['sha256'])==(o/k).read_bytes()
raw=q.read_bytes();parts=[]
for j,i in enumerate(range(0,len(raw),180000)):
 b=raw[i:i+180000];name=f'raw-content.zip.part{j:03d}';(dst/name).write_bytes(b);parts.append({'path':name,'sha256':sha(b),'size':len(b)})
assert b''.join((dst/r['path']).read_bytes() for r in parts)==raw
q.unlink()
(dst/'raw-custody.json').write_bytes(enc({'schema':'dot.keyword-generation-raw-custody.v1','raw_non_archive_files':rawmap,'archived_stage_members':archive_list,'unique_content_sha256_count':len(raws),'raw_content_zip_bytes':len(raw),'raw_content_zip_sha256':sha(raw),'parts':parts,'every_original_member_and_non_archive_file_byte_verified':True,'original_zip_container_bytes_not_reconstructed':True}))
for f in ('generation_overlap.py','scope-proof.md','prior-original-prephase-receipt-partition.json','package.py'):shutil.copyfile(p/f,dst/f)
for f in ('qualification.json','owner.json','candidate/result.json'):shutil.copyfile(o/f,dst/f.replace('/','-'))
print(len(raws),len(raw),len(parts))
