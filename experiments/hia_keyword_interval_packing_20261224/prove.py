"""Independent bit-vector partition equivalence plan; no native execution."""
from pathlib import Path
import json

def interval_indices(size):
    if size>32:return None
    return tuple((group,i) for group,(lo,hi) in enumerate(((0,min(size,8)),(min(size,8),min(size,16)),(min(size,16),min(size,24)),(min(size,24),size))) for i in range(lo,hi))

def prove():
    from z3 import BitVec,BitVecVal,ZeroExt,Solver,sat
    data=[BitVec('byte_'+str(i),8) for i in range(32)];base=BitVec('begin',64);checks=[]
    for size in range(33):
        new=interval_indices(size);old=tuple((i//8,i) for i in range(size));assert new==old
        a=[BitVecVal(0,64) for _ in range(4)];b=[BitVecVal(0,64) for _ in range(4)]
        for g,i in old:a[g]=a[g]|(ZeroExt(56,data[i])<<((i-8*g)*8))
        for g,i in new:b[g]=b[g]|(ZeroExt(56,data[i])<<((i-8*g)*8))
        for j in range(4):
            s=Solver();s.add(a[j]!=b[j]);assert s.check()!=sat
        for (ga,i),(gb,j) in zip(old,new,strict=True):
            assert ga==gb and 0<=i-8*ga<8 and 0<=j-8*gb<8
            s=Solver();s.add(base+BitVecVal(i,64)!=base+BitVecVal(j,64));assert s.check()!=sat
        checks.append({'size':size,'ordered_exact_source_reads':size,'all_four_symbolic_packed_words_equal':True,'unsigned_address_wrap_equal':True})
    assert all(interval_indices(x) is None for x in (33,34,255,1<<63,(1<<64)-1))
    return {'status':'SYMBOLIC_EXACT_INTERVAL_PARTITION_PASS','all_sizes_0_through_32':checks,'size_over_32_no_reads':True,'source_reads_and_group_shift_order_equal_for_arbitrary_uint64_base_and_all_byte_values':True,'scope':'pure ordered reads; table code unchanged; actual native and source capacity gates separately required'}
if __name__=='__main__':print(json.dumps(prove(),sort_keys=True))
