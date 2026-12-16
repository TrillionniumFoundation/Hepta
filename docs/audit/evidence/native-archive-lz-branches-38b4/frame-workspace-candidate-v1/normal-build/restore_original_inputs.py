"""Recover only fixed compiler data from a previously complete ordinary capsule."""
from pathlib import Path
import hashlib,json,os,stat,zipfile

HERE=Path(__file__).resolve().parent
ZIP_PIN={'bytes':3150365,'git_blob':'7456cd0a6af8727196473e4db8a2d917f2aed8b1'}
KEYS=('assembly','backend','normal_author_baseline','original_author_core','original_core',
      'original_driver','original_flat','original_hia','original_pack_input','original_policy',
      'original_projected','packer','producer_report','projector','restore_metadata','sha256')

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def main():
    os.umask(0o077)
    capsule=HERE/'original-normal-build.zip'
    raw=capsule.read_bytes()
    assert {k:pin(raw)[k] for k in ZIP_PIN}==ZIP_PIN
    cfg=json.loads((HERE/'retained/INPUTS.json').read_bytes())
    original=HERE/'original'
    original.mkdir(mode=0o700)
    rows={}
    with zipfile.ZipFile(capsule) as archive:
        assert len(archive.namelist())==len(set(archive.namelist()))
        for key in KEYS:
            member='inputs/'+key
            info=archive.getinfo(member)
            data=archive.read(info)
            assert pin(data)=={k:cfg['inputs'][key][k] for k in ('bytes','sha256','git_blob')},key
            dest=original/key
            with dest.open('xb') as stream:stream.write(data)
            os.chmod(dest,0o500 if key in ('assembly','backend','packer','projector') else 0o600)
            assert dest.read_bytes()==data
            st=dest.lstat()
            assert stat.S_ISREG(st.st_mode) and st.st_nlink==1
            rows[key]={'path':str(dest),'pin':pin(data),'member':member,
                       'archive_crc32':info.CRC,'archive_mode':info.external_attr>>16,
                       'new_physical':{k:getattr(st,k) for k in ('st_dev','st_ino','st_mode','st_size','st_mtime_ns','st_ctime_ns','st_nlink')},
                       'retained_input_path':cfg['inputs'][key]['path']}
    result={'status':'FIXED_ORIGINAL_INPUT_BYTES_RECOVERED','native_calls':0,
            'source_head':cfg['source_head'],'normal_run':cfg['normal_run'],'normal_artifact':cfg['normal_artifact'],
            'capsule':pin(raw),'rows':rows,'recovery_is_new_physical_files':True,
            'old_inode_continuity_claimed':False,'qualification_transferred':False}
    data=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    with (HERE/'RESTORED_ORIGINALS.json').open('xb') as stream:stream.write(data)
    print(json.dumps({'status':result['status'],'files':len(rows),'bytes':sum(x['pin']['bytes'] for x in rows.values()),'report':pin(data)}))
if __name__=='__main__':main()

