"""Independent actual readback of retained failed HIAREX01 image, no rebuild."""
import argparse,ctypes,gzip,hashlib,importlib.util,json,sys
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser()
 for n in ('root','old-qualifier','image','capture','statement','lex','output'):
  p.add_argument('--'+n,type=lambda x:Path(x).resolve(),required=True)
 a=p.parse_args();sys.path.insert(0,str(a.root))
 spec=importlib.util.spec_from_file_location('q',a.old_qualifier);q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
 from hepta.hia_json_preflight_native import NativeHiaJsonImage
 b=gzip.decompress(a.capture.read_bytes());s=gzip.decompress(a.statement.read_bytes());l=gzip.decompress(a.lex.read_bytes())
 assert (H(b),H(s),H(l))==(q.CAP,q.STMT,q.LEX)
 im=a.image.read_bytes();assert H(im)=='c12987faeb05fc15cd00a0c364a02e96278b419529c3e80144ec3ddbc9acc2c2'
 native=NativeHiaJsonImage(im,H(im));guard=bytes(range(32));rows=[];counts={}
 try:
  assert ctypes.string_at(native._image_address,native._image_size)==im
  for r,p,e in q.frames(json.loads(b),json.loads(s),l):
   initial=(p,b'\xa5'*81,b'\x6b'*32);buffers=[ctypes.create_string_buffer(guard+x+guard) for x in initial];addr=[ctypes.addressof(v)+32 for v in buffers]
   rc=int(native._entry(addr[0],len(p),addr[1],81,addr[2],32));actual=[bytes(x.raw[:-1]) for x in buffers]
   assert all(x[:32]==guard and x[-32:]==guard for x in actual)
   inp,o,w=(x[32:-32] for x in actual);assert inp==p and w==initial[2]
   if r['kind']=='BoolOp':
    assert rc==0xffffffff and o==initial[1];status='REFUSED'
   else:
    assert rc==64 and o==e+b'\xa5'*17;status='MATCH'
   k=r['kind']+'-'+status;counts[k]=counts.get(k,0)+1
   rows.append({'coordinate':r['coordinate'],'kind':r['kind'],'frame_sha256':H(p),'expected_sha256':H(e),'actual_full_output_sha256':H(o),'return':rc,'status':status})
  assert ctypes.string_at(native._image_address,native._image_size)==im
 finally:native._mapping.close()
 assert counts=={'Name-MATCH':4827,'Constant-MATCH':4253,'BoolOp-REFUSED':262}
 raw=json.dumps(rows,sort_keys=True,separators=(',',':')).encode();a.output.mkdir()
 (a.output/'ROWS.json.gz').write_bytes(gzip.compress(raw,mtime=0))
 r={'status':'FAILED_V1_ACTUAL_COMPLETE_READBACK','image_sha256':H(im),'counts':counts,'actual_count':len(rows),'rows_raw_sha256':H(raw),'all_guards_and_no_write_on_refusal':True}
 (a.output/'REPORT.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(json.dumps(r,sort_keys=True))
if __name__=='__main__':main()
