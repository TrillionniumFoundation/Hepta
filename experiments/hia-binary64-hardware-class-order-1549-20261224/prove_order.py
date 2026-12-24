"""Actual prior canonical source vs selected integer class and ISA comparison flags."""
import gzip,json
from decode import pin,require
def prove(z,prior,checked):
 f=prior.symbolic(checked,z);(x,),cls,_=f[prior.CLASS];(a,b),order,_=f[prior.ORDER];q=lambda n:z.BitVecVal(n,32);B=lambda n:z.BitVecVal(n,64);m=x&B((1<<63)-1)
 wantcls=z.If(m==0,q(0),z.If(z.ULT(m,1<<52),q(1),z.If(z.ULT(m,0x7ff0000000000000),q(2),z.If(m==0x7ff0000000000000,q(3),q(4)))))
 aa=z.fpBVToFP(a,z.Float64());bb=z.fpBVToFP(b,z.Float64());un=z.Or(z.fpIsNaN(aa),z.fpIsNaN(bb));eq=z.fpEQ(aa,bb);lt=z.fpLT(aa,bb)
 # Intel UCOMISD condition mapping: unordered sets CF/ZF/PF, ordered
 # less sets CF, equal sets ZF, greater clears all. MOV/CMOV/LEA and
 # MXCSR restoration preserve these comparison flags.
 cf=z.Or(lt,un);zf=z.Or(eq,un);pf=un
 x64=z.If(pf,q(3),z.If(zf,q(1),z.If(cf,q(0),q(2))))
 # ARM FCMP: less N=1, equal Z=1, unordered V=1. NZCV is caller-clobbered.
 a64=z.If(un,q(3),z.If(eq,q(1),z.If(lt,q(0),q(2))))
 queries=[]
 def check(name,expr,vars,expect='unsat'):
  r=prior.proof_query(z,name,expr,expect,vars);queries.append(r)
 check('all_actual_class_bits_exact_threshold',cls!=wantcls,[x])
 check('all_actual_prior_order_matches_ucomisd_cmov_flags',order!=x64,[a,b])
 check('all_actual_prior_order_matches_fcmp_csel_flags',order!=a64,[a,b])
 check('unordered_override_omitted_is_wrong',order!=z.If(zf,q(1),z.If(cf,q(0),q(2))),[a,b],'sat')
 check('signed_zero_raw_bit_equality_is_wrong',z.And(a==0,b==1<<63,order!=z.If(a==b,q(1),q(0))),[a,b],'sat')
 check('A64_unordered_flag_reversed_is_wrong',order!=z.If(z.Not(un),q(3),z.If(eq,q(1),z.If(lt,q(0),q(2)))),[a,b],'sat')
 return queries
