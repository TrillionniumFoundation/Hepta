"""Actual worker exception settlement through the public Runtime and BG chain."""
from pathlib import Path
import os,sys,ctypes as C,struct,json,hashlib,signal,argparse,shutil,fcntl
parser=argparse.ArgumentParser()
parser.add_argument('--root',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--evidence-root',type=Path,required=True)
parser.add_argument('--reference-root',type=Path,required=True)
parser.add_argument('--runtime-checkpoint',type=Path,required=True)
parser.add_argument('--runtime-tools-root',type=Path,required=True)
parser.add_argument('--case',choices=('normal','missing-rank','changed-rank'),required=True)
args=parser.parse_args()
B=Path(__file__).resolve().parents[1];R=args.reference_root;E=args.evidence_root
FROZEN=args.runtime_checkpoint;W=args.runtime_tools_root
assert hashlib.sha256((FROZEN/'manifest.json').read_bytes()).hexdigest()=='5c1ab0ed1380146524d1e2d2a327d24a3fec2e740acabdb9b767c8c56846110a'
D=args.output;D.mkdir(exist_ok=False);signal.alarm(400)
install=D/'install'
shutil.copytree(args.root.parent,install,symlinks=True,copy_function=os.link)
path=install/args.root.name
path.unlink();shutil.copy2(args.root,path)
assert hashlib.sha256(path.read_bytes()).digest()==hashlib.sha256(args.root.read_bytes()).digest()
def actual_fd_rows():
 rows={}
 for p in Path('/proc/self/fd').iterdir():
  try:rows[p.name]=os.readlink(p)
  except FileNotFoundError:pass
 return rows
os.environ['Z3_LIBRARY_PATH']=str(E/'z3-qa-runtime')
os.chdir(B);sys.path[:0]=[str(B),str(R),str(E/'z3-qa-runtime/python')]
import tools;tools.__path__=[str(FROZEN/'source/tools'),str(B/'tools'),str(W/'tools'),str(R/'tools')]
import importlib.abc,importlib.machinery
class FrozenTools(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.startswith('tools.'):
            return importlib.machinery.PathFinder.find_spec(fullname,[str(FROZEN/'source/tools'),str(B/'tools'),str(W/'tools'),str(R/'tools')])
sys.meta_path.insert(0,FrozenTools())
from tools import qualify_hia_generation_lease_owner as q
from tools import qualify_hia_generation_runtime_global as globalqa
from tools import qualify_hia_native_runtime_resources as resources
tools.__path__=[str(FROZEN/'source/tools'),str(B/'tools'),str(W/'tools'),str(R/'tools')]

from tools import qualify_hia_generation_runtime_public_factory as factory

initial_fd_rows=actual_fd_rows()
artifact=install/'hia-background-rank.so'
original=artifact.read_bytes()
if args.case=='missing-rank':
    artifact.rename(artifact.with_name('hia-background-rank-held.so'))
elif args.case=='changed-rank':
    artifact.unlink()
    damaged=bytearray(original);damaged[-1]^=1
    artifact.write_bytes(damaged)
f=factory.installed.InstalledFixture(path,D)
n=f.owner
baseline=(q.get(n.context,72),q.get(n.context,1208))
fn=n.lib.hia_generation_background_bind
fn.argtypes=[C.c_void_p,C.c_uint64]*3;fn.restype=C.c_uint32
rows=[]
def native(raw):
    source=C.create_string_buffer(raw,len(raw));out=C.create_string_buffer(b'\xa5'*(3<<20),3<<20)
    rc=int(fn(source,len(raw),out,len(out),n.context,2048))
    assert source.raw==raw
    return rc,out.raw
def wire(op):
    return struct.pack('<16Q',int.from_bytes(b'HIAGBNQ1','little'),op,*([0]*14))
def call(op):
    rc,raw=native(wire(op))
    row=dict(op=op,rc=rc,head=[q.get(raw,i)for i in range(0,128,8)])
    rows.append(row);(D/'calls.json').write_text(json.dumps(rows,indent=2)+'\n')
    assert rc==0 and raw[:8]==b'HIAGBNR1',row
    return raw
unchanged=n.context.raw
bad=[b'HIAGBNXX'+wire(0)[8:],wire(0)[:-1],wire(0)[:16]+struct.pack('<Q',1)+wire(0)[24:]]
for raw in bad:
    rc,_=native(raw)
    assert rc==4294967293 and n.context.raw==unchanged,rc
r=call(0)
if args.case=='normal':
    assert q.get(r,8)==0 and q.get(r,16)==2 and q.get(r,24)==1 and q.get(r,32)==0 and q.get(r,80)==254
    gp=q.get(n.context,1088);anchor=C.string_at(gp+7340544,512)
    assert q.get(anchor,40)==54525952 and q.get(anchor,480)==2 and q.get(anchor,488)==0
    assert all(q.get(anchor,i)!=0 for i in(448,456,464,472))
    entry=q.get(anchor,448)
    rankbuild=json.loads(Path('/tmp/hia-bg-enospc-620a-rank-independent-native-v1/build.json').read_text())
    rawobj=Path(rankbuild['object']['path']).read_bytes()
    sh=struct.unpack_from('<Q',rawobj,40)[0];at,nbytes=struct.unpack_from('<QQ',rawobj,sh+88)
    assert C.string_at(entry,nbytes)==rawobj[at:at+nbytes]
    addresses=[q.get(anchor,184),entry]
    def mapped(address):
        return any(int(line.split()[0].split('-')[0],16)<=address<int(line.split()[0].split('-')[1],16)for line in Path('/proc/self/maps').read_text().splitlines())
    assert all(map(mapped,addresses))
    held_anchor=anchor
    busy=call(0)
    assert q.get(busy,8)==6 and q.get(busy,16)==2 and q.get(busy,32)==0
    assert C.string_at(gp+7340544,512)==held_anchor
    closed=call(1)
    assert q.get(closed,8)==0 and q.get(closed,16)==4 and q.get(closed,24)==q.get(closed,40)==1 and q.get(closed,32)==0
    assert not any(map(mapped,addresses))
else:
    assert q.get(r,8)!=0 and q.get(r,16)==4 and q.get(r,24)==q.get(r,40)==1 and q.get(r,32)==0,rows
    assert q.get(r,88)==0 and q.get(r,96)==0
assert q.get(n.context,680)==190
assert (q.get(n.context,72),q.get(n.context,1208))==baseline
anchor=C.string_at(q.get(n.context,1088)+7340544,512)
assert q.get(anchor,32)==0 and q.get(anchor,40)==0 and q.get(anchor,48)==4
assert all(q.get(anchor,i)==0 for i in(80,88,96,104,112,128,136,144,368,376,400,408,416,448,456,464,472,488))
f.finish()
assert actual_fd_rows()==initial_fd_rows
report=dict(schema='hia.BG.actual-independent-rank-binding.v1',passed=True,case=args.case,
 actual_native_init=True,host_binding_write=False,actual_parent_source_fd=True,
 rank_borrow_and_mapping_retired=True,all_guards_and_fd_retired=True,
 invalid_public_frames=3,calls=rows,root_sha256=hashlib.sha256(args.root.read_bytes()).hexdigest(),
 whole_background_closed=False)
(D/'report.json').write_text(json.dumps(report,indent=2)+'\n')
signal.alarm(0)
print('ACTUAL_RANK_BINDING_CUSTODY_PASS',args.case,flush=True)
