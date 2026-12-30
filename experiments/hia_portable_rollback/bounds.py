"""Local proofs of frame arithmetic and copy/commit steps, independent of machine decoding."""
import json
import z3 as z


def main():
    if z.get_version_string()!="4.15.4":
        raise ValueError("expected z3-solver 4.15.4")
    results = {}
    def prove(label, pre, claim, expected=z.unsat):
        s=z.Solver()
        s.set(timeout=5000)
        s.add(*pre)
        if s.check()!=z.sat:
            raise ValueError(label+" inconsistent setup")
        s.add(z.Not(claim))
        result=s.check()
        if result!=expected:
            raise ValueError((label,result))
        results[label]=str(result)

    m,sp,p,n,i,slot = z.Ints("m sp p n i slot")
    total = 1168 + 16*((m+15)/16)
    low = sp-total
    shadow = low+1168
    valid = [0<=m,m<=65535,0<=sp,sp<2**64,sp>=total]
    prove("frame_extent",valid,z.And(total>=1168,total<=66704,total%16==0,
          shadow+m<=sp,sp-shadow-m<16))
    prove("slot_range",valid+[slot>=0,slot<144],low+8*slot+8<=low+1152)
    prove("metadata_range",valid,z.And(low+1152<shadow,low+1160+8==shadow))
    done = z.Int("done")
    prove("page_step",valid+[done>=0,done%4096==0,done+4096<=total],
          z.And(sp-done-4096>=low,sp-done-4096<sp))
    prove("page_tail",valid+[done>=0,done%4096==0,done<=total,total-done<4096],
          z.And(done<=16*4096,sp-done-low>=0,sp-done-low<4096))
    origin = [p>=0,p+n<2**64,n>=0,n<=65535]
    for arch,past in (("arm",sp),("x64",sp+8)):
        entered = z.Or(n==0,p>=past,low>=p+n)
        prove(arch+"_guard",valid+origin+[past<2**64,entered,i>=0,i<n],
              z.Or(p+i<low,p+i>=past))
    prove("unchecked_alias_control",valid+origin+[m>0,n==m,p==shadow],p+n<=low,z.sat)
    prove("short_frame_control",valid+[m%16!=0],16*(m/16)>=m,z.sat)

    # For either stage or commit, distinct regions, a symbolic byte and a
    # symbolic observer index j suffice for one arbitrary loop step.
    j = z.Int("j")
    mem = z.Array("mem",z.IntSort(),z.BitVecSort(8))
    obs = valid+[p>0,p+m<2**64,z.Or(p>=sp,p+m<=low),i>=0,i<m,j>=0,j<m]
    for mode,src,dst in (("stage",p,shadow),("commit",shadow,p)):
        step=z.Store(mem,dst+i,mem[src+i])
        prove(mode+"_source_unchanged",obs,step[src+j]==mem[src+j])
        prove(mode+"_exact_write",obs,step[dst+j]==z.If(i==j,mem[src+j],mem[dst+j]))
    prove("staged_write_hidden",obs,z.Store(mem,shadow+i,z.BitVecVal(7,8))[p+j]==mem[p+j])
    prove("direct_write_control",obs,z.Store(mem,p+i,z.BitVecVal(7,8))[p+j]==mem[p+j],z.sat)
    print(json.dumps(results,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
