"""Independent exact hexadecimal pre-multiply bound and decimal renderer digit-step arithmetic lemma."""
from pathlib import Path
import hashlib,json,sys,z3
sha=lambda b:hashlib.sha256(b).hexdigest();wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def req(x,m):
 if not x:raise ValueError(m)
def main():
 out=Path(sys.argv[1]);rows=[]
 def check(ctx,name,x,want):
  s=z3.Solver(ctx=ctx);s.set(timeout=10000);s.add(x);data=s.to_smt2().encode();actual=str(s.check());req(actual==want,(name,actual));(out/(name+'.smt2')).write_bytes(data);rows.append({'name':name,'expected':want,'actual':actual,'sha256':sha(data)})
 for width in (8,32,64):
  m=(1<<width)-1;q,r=divmod(m,16);assert r==15;ctx=z3.Context();a=z3.Int('a',ctx=ctx);d=z3.Int('d',ctx=ctx);dom=z3.And(a>=0,a<=m,d>=0,d<=15);guard=z3.Or(a<q,z3.And(a==q,d<=r));value=a*16+d;bv=lambda n,w=64:z3.BitVecVal(n,w,ctx=ctx);ab=z3.BitVec('acc64',64,ctx=ctx);db=z3.BitVec('digit64',64,ctx=ctx);bd=z3.And(z3.ULE(ab,bv(m)),z3.ULE(db,bv(15)));bg=z3.Or(z3.ULT(ab,bv(q)),z3.And(ab==bv(q),z3.ULE(db,bv(r))));wide=z3.ZeroExt(4,ab)*bv(16,68)+z3.ZeroExt(4,db);bound=z3.ULE(wide,bv(m,68));wrapped=ab*bv(16)+db
  check(ctx,f'hex-u{width}-integer_guard_iff_bound',z3.And(dom,z3.Xor(guard,value<=m)),'unsat');check(ctx,f'hex-u{width}-bv_guard_iff_wide_bound',z3.And(bd,z3.Xor(bg,bound)),'unsat');check(ctx,f'hex-u{width}-accepted_wrap_exact',z3.And(bd,bg,z3.Or(z3.Extract(67,64,wide)!=bv(0,4),z3.ZeroExt(4,wrapped)!=wide)),'unsat');check(ctx,f'hex-u{width}-wrong_quotient_counterexample',z3.And(dom,a==q+1,d==0,z3.Or(a<q+1,z3.And(a==q+1,d<=r)),value>m),'sat')
 ctx=z3.Context();value=z3.Int('value',ctx=ctx);power=z3.Int('power',ctx=ctx);r=value;cnt=z3.IntVal(0,ctx=ctx);dom=z3.And(power>0,value>=0,value<10*power)
 for _ in range(9):
  ge=r>=power;r=z3.If(ge,r-power,r);cnt=cnt+z3.If(ge,1,0)
 exact=z3.Or(*(z3.And(cnt==k,value==r+k*power) for k in range(10)));check(ctx,'decimal-render-digit-repeated-subtraction-invariant',z3.And(dom,z3.Or(cnt<0,cnt>9,r<0,r>=power,z3.Not(exact))),'unsat')
 # Concrete control shows 8 subtractions cannot render digit9 at a valid position.
 r=value;cnt=z3.IntVal(0,ctx=ctx)
 for _ in range(8):ge=r>=power;r=z3.If(ge,r-power,r);cnt=cnt+z3.If(ge,1,0)
 check(ctx,'decimal-render-eight-subtractions-counterexample',z3.And(dom,power==10,value==90,r>=power),'sat')
 (out/'lemma.json').write_bytes(wire({'status':'INDEPENDENT_HEX_UNSIGNED_WIDTH_GUARD_AND_DECIMAL_DIGIT_LEMMA_PASS','rows':rows,'not_general_machine_refinement':True,'whole_ISA_proved':False}));print('actual independent arithmetic queries',len(rows),sha((out/'lemma.json').read_bytes()))
if __name__=='__main__':main()
