"""Static move-wide-only lower bound/proposed MOVN alternative; not emitter output."""
import argparse,itertools,json
from pathlib import Path
import z3
from static_proof import sha,unsat,MASK
def theorem():
    imm=z3.BitVec('literal',64);dst=z3.BitVec('reg',32);lanes=[z3.Extract(16*i+15,16*i,imm) for i in range(4)];rows=[]
    for cats in itertools.product(range(3),repeat=4):
        zset=[i for i,x in enumerate(cats) if x!=0];nset=[i for i,x in enumerate(cats) if x!=1];zcount=max(1,len(zset));ncount=max(1,len(nset));movn=ncount<zcount;ids=(nset if movn else zset) or [0]
        cond=[z3.ULE(dst,17)]
        for i,c in enumerate(cats):
            cond.append(lanes[i]==0 if c==0 else (lanes[i]==65535 if c==1 else z3.And(lanes[i]!=0,lanes[i]!=65535)))
        words=[];got=z3.BitVecVal(0,64)
        for j,i in enumerate(ids):
            lane=lanes[i] if j or not movn else ~lanes[i]
            base=(0x92800000 if movn else 0xd2800000) if j==0 else 0xf2800000
            word=z3.BitVecVal(base,32)|(z3.BitVecVal(i,32)<<21)|(z3.ZeroExt(16,lane)<<5)|dst
            v=z3.ZeroExt(48,z3.Extract(20,5,word))<<(16*i)
            if j==0:got=~v if movn else v
            else:got=(got&z3.BitVecVal(MASK^(65535<<(16*i)),64))|v
            words.append(word)
        q=unsat('static-minimal-move-wide-materialization-'+''.join(map(str,cats)),got==imm,cond)
        # Any initialized move-wide sequence starting MOVZ/MOVN can
        # change at most one background-different lane per instruction.
        # Explicitly rule out coverage with k-1 lane writes for both
        # backgrounds, independently from selected encoding.
        lower=[]
        for label,required in [('zero',zset),('ones',nset)]:
            if len(required)<=1:continue
            slots=[z3.Int(f'{label}_write_{i}') for i in range(len(required)-1)]
            cover=z3.And(*[z3.Or(*[s==i for s in slots]) for i in required])
            lower.append(unsat('lane-coverage-lower-bound-'+label+'-'+''.join(map(str,cats)),z3.Not(cover),[z3.And(s>=0,s<4) for s in slots]))
        rows.append({'lane_categories':cats,'MOVZ_only_count':zcount,'MOVN_only_count':ncount,'selected_template':'MOVN' if movn else 'MOVZ','minimum_move_wide_count':len(ids),'all_input_static_encoding_proof':q,'lower_bound_coverage_proofs':lower})
    return rows
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=theorem();assert len(r)==81
    v={'actual_static_category_proofs':len(r),'actual_static_lane_coverage_lower_bound_proofs':sum(len(x['lower_bound_coverage_proofs']) for x in r),'categories_where_MOVN_strictly_improves':sum(x['selected_template']=='MOVN' for x in r),'scope':'move-wide family only, one initial MOVZ or MOVN and subsequent MOVK single-lane writes; not all AArch64 instructions or whole-program performance','native_source_candidate_implemented':False,'new_target_execution':False,'rows':r}
    a.output.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print({k:x for k,x in v.items() if k!='rows'})
if __name__=='__main__':main()
