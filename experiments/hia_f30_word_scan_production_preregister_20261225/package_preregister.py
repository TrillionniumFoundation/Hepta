from pathlib import Path
import json,hashlib,zipfile,shutil,stat
p=Path(__file__).resolve().parent;out=p/'preregister-publish';out.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(p/'preregister.json').read_bytes()
assert sha(raw)=='75159598637331e382ace350e8ce155c5c0c4f1f42832c2deafc132c6915d90d'
d=json.loads(raw);assert d['timing_started'] is False
archive=p/'frozen-input-content.zip';rows={}
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for split,cases in d['splits'].items():
        assert len(cases)==26
        for row in cases:
            f=Path(row['path']);b=f.read_bytes();h=sha(b)
            assert h==row['sha256'] and len(b)==row['bytes'] and h not in rows
            rows[h]={'split':split,'position':row['position'],'id':row['id'],'original_path':row['path'],'sha256':h,'bytes':len(b),'mode':stat.S_IMODE(f.stat().st_mode),'origin':row['origin']}
            info=zipfile.ZipInfo(h);info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
assert len(rows)==52
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())==set(rows)
    for h,row in rows.items():
        f=Path(row['original_path']);b=z.read(h)
        assert b==f.read_bytes() and sha(b)==h and len(b)==row['bytes'] and stat.S_IMODE(f.stat().st_mode)==row['mode']
parts=[];h=hashlib.sha256()
with archive.open('rb') as f:
    for i,b in enumerate(iter(lambda:f.read(180000),b'')):
        name=f'frozen-input-content.zip.part{i:03d}';(out/name).write_bytes(b)
        parts.append({'path':name,'sha256':sha(b),'bytes':len(b)})
for r in parts:
    b=(out/r['path']).read_bytes();assert sha(b)==r['sha256'];h.update(b)
assert h.hexdigest()==sha(archive.read_bytes())
(out/'input-custody.json').write_text(json.dumps({'schema':'hepta.hia.f30-preregister-frozen-source-content.v1',
 'preregister_sha256':sha(raw),'frozen_exact_source_files':rows,'source_count':len(rows),'source_bytes':sum(r['bytes'] for r in rows.values()),
 'packed_bytes':archive.stat().st_size,'packed_sha256':h.hexdigest(),'parts':parts,
 'all_frozen_input_byte_mode_readback_exact':True,'measurement_executed':False,
 'recovery':'join ordered parts; ZIP entries named by exact SHA; restore original input paths and modes. Do not alter the frozen preregister document.'},indent=2,sort_keys=True)+'\n')
for name in ('preregister.json','preregister.py','campaign.py','run_owner.py','archive_terminal.py','package_preregister.py'):
    shutil.copyfile(p/name,out/name)
print(len(rows),sum(r['bytes'] for r in rows.values()),archive.stat().st_size,len(parts),h.hexdigest())
