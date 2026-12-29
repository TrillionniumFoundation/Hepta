"""Exercise exact entry selection and triplet calling conventions on small modules."""
from collections import Counter
import ctypes as ct
import json
import mmap
from pathlib import Path
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check import NEW, ROOT, asm, authoring, compile_object, digest, link, need, snapshot, trap

SEED = 0xfedcba9876543210
WORD = 0xff0080aa12345678
PROFILES = dict(bufread='a:readbuf',bufpair='a:readbuf,b:mutbuf',bufseed='a:readbuf,b:mutbuf,k:u32',
                bufat64='a:readbuf,i:usize',bufedit='b:mutbuf,i:usize,d:u8,f:bool',bufword='b:mutbuf')


def request(mode,name='goal'):
    return f'{mode}({name})\n'.encode()


def module(mode,version=9):
    header = f'hia-asm.v1 hepta.hia.program.v{version} example\n'
    params = PROFILES[mode]
    result = 'u64' if mode=='bufword' else 'u32'
    effects = 'read,trap' if 'mutbuf' not in params else 'read,write,trap'
    def fn(name,statement):
        return (f'fn {name}({params}) -> ({result}) effects({effects}) entry(start)\n'
                f'block start({params})\n  {statement}\nend\n')
    answer = WORD if mode=='bufword' else 10
    body = 'ret(k)' if mode=='bufseed' else f'num:{result} = const() {{"value":{answer}}}\n  ret(num)'
    other = f'num:{result} = const() {{"value":9}}\n  ret(num)'
    return (header+fn('goalpost',other)+fn('goal',body)).encode()


def negatives():
    data = module('bufread',8)
    prefix = request('bufread')
    main = prefix+data
    title,body = data.split(b'\n',1)
    exports = request('exports')
    invalid = dict(empty=request('bufread','')+data,duplicate=request('bufread','goal,goal')+data,
                   many=request('bufread','goal,goalpost')+data,absent=request('bufread','go')+data,
                   no_module=prefix,no_lf=prefix[:-1]+data,twice=prefix+main,reserved=main.replace(b'goal',b'malloc'),
                   declaration=prefix+title+b'\n'+exports+body,trailing=request('bufread','goal,')+data,
                   scalar_first=exports+main,scalar_second=prefix+exports+data,scalar=exports+data,
                   tag_first=b'HBR1'+main,tag_second=prefix+b'HBR1'+data,unsupported=request('bufname')+data,
                   executable=main.replace(b'example',b'selfhost_exec'),wrong_version=main.replace(b'v8',b'v6'),
                   legacy=main.replace(b'v8',b'v7'),old_seed=request('bufseed')+module('bufseed',8),
                   extra_effect=main.replace(b'read,trap',b'read,write,trap'),
                   missing_effect=main.replace(b'read,trap',b'read'),
                   no_result=main.replace(b'(u32)',b'()').replace(b'ret(num)',b'ret()'),
                   two_results=main.replace(b'(u32)',b'(u32,u32)').replace(b'ret(num)',b'ret(num,num)'),
                   different_return=main.replace(b'u32',b'u64'),
                   mutable_first=request('bufpair')+module('bufpair').replace(b'a:readbuf,b:mutbuf',b'b:mutbuf,a:readbuf'),
                   index_width=request('bufat64')+module('bufat64').replace(b'i:usize',b'i:u32'),
                   delta_width=request('bufedit')+module('bufedit').replace(b'd:u8',b'd:u32'),
                   flag_width=request('bufedit')+module('bufedit').replace(b'f:bool',b'f:u8'))
    for key in PROFILES:
        for target in PROFILES:
            if key!=target:
                invalid[key+'_as_'+target] = request(target)+module(key)
    return invalid


def exercise(fn, mode, selected, counts):
    fn.argtypes = (ct.c_void_p,ct.c_uint64)*3
    fn.restype = ct.c_uint32
    pad = b'~'*16
    def invoke(source,work,ret,expected):
        # Shared valid disjoint buffers make partial writes before a trap observable.
        data = source,b'guard',work
        objects = [mmap.mmap(-1,len(raw)+32) for raw in data]
        for obj,raw in zip(objects,data,strict=True):
            obj[:] = pad+raw+pad
        args = [v for obj,raw in zip(objects,data,strict=True)
                for v in (ct.addressof(ct.c_char.from_buffer(obj,16)),len(raw))]
        if ret is None:
            trap(fn,args)
            counts['expected_traps'] += 1
        else:
            need(fn(*args)==ret,'return value '+mode)
        for obj,raw in zip(objects,(source,b'guard',expected),strict=True):
            need(obj[:]==pad+raw+pad,'result extent or pre-trap prefix '+mode)
            obj.close()
        counts['calls'] += 1

    packet = struct.pack('<QBB',2,127,1)
    work = struct.pack('<Q',SEED)+b'leave'
    result = 9 if selected=='goalpost' else (SEED & 0xffffffff if mode=='bufseed' else 10)
    if mode=='bufword':
        answer = struct.pack('<Q',9 if selected=='goalpost' else WORD)
        invoke(packet,work,8,answer+work[8:])
        for length in range(8):
            invoke(packet,work[:length],None,answer[:length])
    else:
        invoke(packet,work,result,work)
    if mode in ('bufseed','bufat64'):
        for length in range(8):
            invoke(packet,work[:length],None,work[:length])
    if mode=='bufedit':
        for length in range(10):
            invoke(packet[:length],work,None,work)
        for flag in range(256):
            invoke(packet[:9]+bytes([flag]),work,result if flag<=1 else 0xffffffff,work)
            counts['flag_cases'] += 1


def run(build):
    head = snapshot(build)
    need(digest((HERE/'check.py').read_bytes())=='60d2791cd8f691ee1d60db08679ec4c47d4582fa2ed34dbb270664e7c7b479f7',
         'test harness')
    old,new = build/'tuples',build/'borrowed'
    counts,accepted,rejected = Counter(),[],{}
    with tempfile.TemporaryDirectory() as directory:
        for label,raw in negatives().items():
            print(label,file=sys.stderr,flush=True)
            for tool in (old,new):
                compile_object(tool,raw,2,directory)
            rejected[label] = digest(raw)
        need(len(set(rejected.values()))==len(rejected),'duplicate negative control')
        for mode in PROFILES:
            for version in ([9] if mode=='bufseed' else [8,9]):
                source = module(mode,version)
                core = asm.assemble_program(source)
                v1,v2,_ = authoring(core,asm)
                need(source==v1.encode(),'canonical fixture')
                for name in ('goal','goalpost'):
                    header = request(mode,name)
                    compile_object(old,header+source,2,directory)
                    data = compile_object(new,header+source,0,directory)
                    need(compile_object(new,header+v2.encode(),0,directory)==data,'assembly notation')
                    image = link(directory,mode+str(version)+name,data)
                    exercise(ct.CDLL(str(image)).f0,mode,name,counts)
                    accepted.append((mode,version,name,digest(data)))
    need(snapshot(build)==head and len(accepted)==22 and len(rejected)==59,'coverage')
    counts.update(accepted=len(accepted),rejected=len(rejected))
    return dict(schema='hepta.hia.selfhost-capacity.borrowed-boundaries.v1',counts=counts,
                accepted=accepted,rejected=rejected,compiler_sha256=NEW,head=head,
                driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
