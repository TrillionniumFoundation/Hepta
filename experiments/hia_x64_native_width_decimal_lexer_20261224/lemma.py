"""Independent arithmetic guard lemma, not machine-code refinement of lexical parser."""
from pathlib import Path
import hashlib,json,sys,z3
sha=lambda b:hashlib.sha256(b).hexdigest();wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def req(x,m):
 if not x:raise ValueError(m)
def main():
 out=Path(sys.argv[1]);rows=[]
 for width in (8,32,64):
  maxv=(1<<width)-1;q,r=divmod(maxv,10);assert r==5
  ctx=z3.Context();a=z3.Int('a',ctx=ctx);d=z3.Int('d',ctx=ctx);dom=z3.And(a>=0,a<=maxv,d>=0,d<=9);guard=z3.Or(a<q,z3.And(a==q,d<=r));val=10*a+d
  bv=lambda n,w=64:z3.BitVecVal(n,w,ctx=ctx);ab=z3.BitVec('acc64',64,ctx=ctx);db=z3.BitVec('digit64',64,ctx=ctx);bd=z3.And(z3.ULE(ab,bv(maxv)),z3.ULE(db,bv(9)));bg=z3.Or(z3.ULT(ab,bv(q)),z3.And(ab==bv(q),z3.ULE(db,bv(r))));wide=z3.ZeroExt(4,ab)*bv(10,68)+z3.ZeroExt(4,db);bound=z3.ULE(wide,bv(maxv,68));wrapped=ab*bv(10)+db
  checks=[('integer_guard_iff_exact_width_bound',z3.And(dom,z3.Xor(guard,val<=maxv)),'unsat'),('u64_bitvector_guard_iff_wide_bound',z3.And(bd,z3.Xor(bg,bound)),'unsat'),('accepted_wrap_is_exact_and_no_carry_out',z3.And(bd,bg,z3.Or(z3.Extract(67,64,wide)!=bv(0,4),z3.ZeroExt(4,wrapped)!=wide)),'unsat'),('wrong_remainder_plus_one_counterexample',z3.And(dom,a==q,d==r+1,z3.Or(a<q,z3.And(a==q,d<=r+1)),val>maxv),'sat')]
  for name,x,wanted in checks:
   s=z3.Solver(ctx=ctx);s.set(timeout=10000);s.add(x);raw=s.to_smt2().encode();actual=str(s.check());req(actual==wanted,(width,name,actual));p=out/(f'lemma-u{width}-{name}.smt2');p.write_bytes(raw);rows.append({'width':width,'name':name,'expected':wanted,'actual':actual,'sha256':sha(raw)})
 (out/'lemma.json').write_bytes(wire({'status':'INDEPENDENT_WIDTH_DECIMAL_PREMULTIPLY_GUARD_LEMMA_PASS','rows':rows,'not_parser_machine_refinement':True,'whole_ISA_proved':False}));print('actual guard queries',len(rows),'sha',sha((out/'lemma.json').read_bytes()))
if __name__=='__main__':main()
