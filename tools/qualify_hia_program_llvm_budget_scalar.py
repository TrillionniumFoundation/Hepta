"""Original-Python comparison for the fixed native resource interval role."""
from pathlib import Path
import argparse,ctypes as C,hashlib,json,mmap,os,platform,random,signal,struct,time,traceback
from hepta import hia_heap_bound as original
from hepta.hia_program import integer_range
from tools.generate_hia_program_llvm_common import OP_NAMES
TYPES=('i8','u8','i16','u16','i32','u32','i64','u64','isize','usize')
def interval(v):
    if v is None:return None
    if type(v)is bool:return ('bool',v)
    if type(v)is int:return ('int',v,v)
    return ('int',v.lo,v.hi)
def frame_value(v):
    a=[0]*8
    if type(v)is bool:a[0]=2;a[7]=int(v)
    elif v is not None:
        p=original._span(v);a[0]=1
        a[1]=int(p.lo<0);a[2]=abs(p.lo);a[4]=int(p.hi<0);a[5]=abs(p.hi)
    return struct.pack('<8Q',*a)
def unpack_value(raw):
    q=struct.unpack('<8Q',raw)
    if q[0]==0:return None
    if q[0]==2:return ('bool',bool(q[7]))
    assert q[0]==1
    lo=(q[2]+(q[3]<<64))*(-1 if q[1]else 1)
    hi=(q[5]+(q[6]<<64))*(-1 if q[4]else 1)
    return ('int',lo,hi)
def oracle(op,t,a,b,c,mode):
    if op=='join':return original._combine_known(a,b)
    if op=='select':return (b if a else c)if type(a)is bool else original._combine_known(b,c)
    if op=='bool.not':return not a if type(a)is bool else None
    if op in ('bool.and','bool.or'):
        return ((a and b)if op=='bool.and'else(a or b))if type(a)is bool and type(b)is bool else None
    if op.startswith('compare.'):return original._exact_scalar(op,[a,b],t)
    if op.startswith(('int.add.','int.sub.','int.mul.')):return original._bounded_binary(op,a,b,t)
    if op=='int.cast':return original._bounded_cast(a,t,mode)
    if op in ('int.shl.checked','int.shr.checked'):return original._bounded_shift(op,a,b,t)
    if op in ('int.div.checked','int.rem.checked'):return original._bounded_divrem(op,a,b,t)
    if op=='int.neg.checked':
        p=original._span(a)
        if p is None:return None
        lo,hi=-p.hi,-p.lo;minimum,maximum=integer_range(t)
        if minimum<=lo<=hi<=maximum:return original._bounded(lo,hi)
        if p.lo==p.hi:original._reject('qualified/block: checked constant negation may trap')
        return None
    if op.startswith('bit.'):
        v=original._exact_scalar(op,[a]if op=='bit.not'else[a,b],t)
        if v is not None:return v
        if op=='bit.and':return original._bounded_nonnegative_and_mask(a,b,t)
        if op=='bit.not':return original._bounded_bitnot(a,t)
        return original._bounded_positive_or_xor(a,b,t)
    raise AssertionError(op)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    assert platform.python_version()=='3.14.4'
    signal.alarm(300);args.output.mkdir()
    flat=(args.build/'program_llvm_budget_scalar.flat').read_bytes()
    report=dict(schema='hia.program-llvm.budget-scalar.original-comparison.v1',passed=False,cases=0,product=dict(bytes=len(flat),sha256=hashlib.sha256(flat).hexdigest()),whole_public_llvm_qualified=False)
    started=time.monotonic();report_path=args.output/'report.json'
    def save():report_path.write_text(json.dumps(report,indent=2,sort_keys=True,default=repr)+'\n')
    image=mmap.mmap(-1,len(flat),prot=mmap.PROT_READ|mmap.PROT_WRITE);image.write(flat);base=C.addressof(C.c_char.from_buffer(image))
    libc=C.CDLL(None);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];libc.mprotect.restype=C.c_int
    assert libc.mprotect(base,len(flat),mmap.PROT_READ|mmap.PROT_EXEC)==0
    fn=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64)(base)
    src=C.create_string_buffer(256);out=C.create_string_buffer(128);work=C.create_string_buffer(4096)
    detail_messages={1:'checked constant arithmetic may trap',2:'unreviewed integer cast mode cannot qualify a heap budget',3:'checked constant shift count traps',4:'checked constant division or remainder traps',5:'qualified/block: checked constant negation may trap'}
    def test(op,t,a=None,b=None,c=None,mode='checked'):
        code=100 if op=='join'else OP_NAMES.index(op)+1
        tid=TYPES.index(t)+1
        data=struct.pack('<4Q',int.from_bytes(b'HIABSK01','little'),code,tid,{'checked':0,'wrap':1,'invalid':2}[mode])+bytes(32)+frame_value(a)+frame_value(b)+frame_value(c)
        C.memmove(src,data,256)
        rc=int(fn(src,256,out,128,work,4096));raw=bytes(out);h=struct.unpack_from('<4Q',raw)
        assert rc==0 and raw[:8]==b'HIABSKR1'and h[1]in(0,1),(op,t,rc,h)
        expected_error=None
        try:expected=interval(oracle(op,t,a,b,c,mode))
        except original.HIAHeapBoundRejected as e:expected=None;expected_error=str(e).split(': ',1)[1]
        actual=unpack_value(raw[32:96])
        actual_error=detail_messages.get(h[2])if h[1]else None
        if actual!=expected or actual_error!=expected_error:
            report['failure']=dict(op=op,type=t,a=repr(a),b=repr(b),c=repr(c),mode=mode,expected=expected,actual=actual,expected_error=expected_error,actual_error=actual_error,wire=raw.hex())
            raise AssertionError(report['failure'])
        report['cases']+=1
    rng=random.Random(0x4849414255444745)
    try:
        for t in TYPES:
            lo,hi=integer_range(t)
            ints=sorted(set([lo,lo+1,hi-1,hi,0,1,2]+([-1,-2]if lo<0 else[])))
            vals=[None,False,True]+ints+[original._Span(lo,hi),original._Span(0,min(hi,7)),original._Span(max(lo,-3),min(hi,3)),original._Span(max(lo,-7),max(lo,-1))]if lo<0 else[None,False,True]+ints+[original._Span(lo,hi),original._Span(0,min(hi,7)),original._Span(1,min(hi,3))]
            ops=list(OP_NAMES[1:11])+list(OP_NAMES[12:15])+list(OP_NAMES[16:22])+['bool.and','bool.or','join']
            for op in ops:
                for a in vals:
                    for b in vals:test(op,t,a,b)
            for op in ('bit.not','int.neg.checked','bool.not'):
                for a in vals:test(op,t,a)
            for mode in ('checked','wrap','invalid'):
                for a in vals:test('int.cast',t,a,mode=mode)
            for a in (None,False,True):
                for b in vals:
                    for c in vals:test('select',t,a,b,c)
            for i in range(1000):
                x,y=sorted([rng.randint(lo,hi),rng.randint(lo,hi)]);u,v=sorted([rng.randint(lo,hi),rng.randint(lo,hi)])
                a=x if i%4==0 else original._Span(x,y);b=u if i%3==0 else original._Span(u,v)
                test(rng.choice(ops),t,a,b)
            # Source cast intervals may originate in any integer width.
            for src_t in TYPES:
                sl,sh=integer_range(src_t)
                for a in (sl,sh,original._Span(sl,sh)):
                    for mode in ('checked','wrap'):test('int.cast',t,a,mode=mode)
            save();print('SCALAR_TYPE_PASS',t,report['cases'],flush=True)
        # Exact 64-bit products, remainder signs, and count trapping at every width.
        for t in TYPES:
            lo,hi=integer_range(t)
            for shift in (-1,0,1,7,8,15,16,31,32,63,64,65):
                for a in (lo,hi,0,1):
                    test('int.shl.checked',t,a,shift);test('int.shr.checked',t,a,shift)
        report.update(passed=True,wall_seconds=time.monotonic()-started);save()
    except BaseException as e:
        report.update(error=repr(e),traceback=traceback.format_exc(),wall_seconds=time.monotonic()-started);save();raise
    finally:image.close()
    print('BUDGET_SCALAR_ORIGINAL_COMPARISON_PASS',report['cases'],flush=True)
if __name__=='__main__':main()
