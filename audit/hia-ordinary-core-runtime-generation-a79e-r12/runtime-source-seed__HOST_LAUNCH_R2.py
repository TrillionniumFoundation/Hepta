import hashlib,json,os,sys
from pathlib import Path
data=json.loads(sys.stdin.buffer.read());cfg=json.loads(data['input'])
root=Path('/home/qq/HeptaRuntimeTasks/hia-runtime-core63-source-writers-a79e-r2/operator-r2');tmp=Path('/home/qq/hrcw-r2')
assert not root.exists() and root.parent.resolve(strict=True)==root.parent and not tmp.exists()
os.umask(0o022);root.mkdir(mode=0o700);tmp.mkdir(mode=0o700)
def write(name,raw):
 p=root/name;fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:assert f.write(raw)==len(raw);f.flush();os.fsync(f.fileno())
 assert p.read_bytes()==raw and p.stat().st_nlink==1
 return str(p)
driver=data['driver'].encode();inputs=data['input'].encode()
assert len(driver)==cfg['driver_pin']['bytes'] and hashlib.sha256(driver).hexdigest()==cfg['driver_pin']['sha256']
driver_path=write('OPERATOR.py',driver);input_path=write('INPUT.json',inputs)
write('HOST_LAUNCH.py',sys.orig_argv[sys.orig_argv.index('-c')+1].encode())
environment={'HOME':'/home/qq','PATH':cfg['prefix']+'/bin:/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1','TMPDIR':str(tmp)}
argv=[cfg['python']['path'],'-I','-B',driver_path,'--runtime',cfg['runtime']['path'],'--core',cfg['core']['path'],'--output-parent',str(root),'--expected-runtime',cfg['runtime']['head'],'--operator-input',input_path]
write('INVOCATION.json',(json.dumps({'argv':argv,'cwd':cfg['runtime']['path'],'environment':environment,'driver':cfg['driver_pin'],'input':{'bytes':len(inputs),'sha256':hashlib.sha256(inputs).hexdigest()},'whole_seconds':570,'github_origin':False},sort_keys=True,indent=2)+'\n').encode())
for fd,name in [(1,'CONSOLE.stdout'),(2,'CONSOLE.stderr')]:
 dst=os.open(root/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600);os.dup2(dst,fd);os.close(dst)
os.chdir(cfg['runtime']['path']);os.execve(argv[0],argv,environment)
