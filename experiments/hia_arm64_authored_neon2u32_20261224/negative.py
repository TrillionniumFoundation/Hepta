"""Actual packed operation/lane width and FMOV input mutants, not executed."""
import argparse,json,struct
from pathlib import Path
import z3
from prove import prove,fixtures

def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();rows=[];carry=[]
    for f in fixtures():
        text=(a.actual/f['name']/'actual.text').read_bytes();op=f['operation'];w=struct.unpack_from('<I',text,8)[0];wrong=(w^0x00c00000) if op in ('int.add.wrap','int.sub.wrap') else w^0x20000000
        for name,at,new in [('wrong-lane-width-or-operation',8,wrong),('wrong-second-FMOV-input',4,0x9e670001)]:
            b=bytearray(text);old=struct.unpack_from('<I',b,at)[0];assert old!=new;struct.pack_into('<I',b,at,new)
            try:prove(f['document'],bytes(b))
            except ValueError as e:assert str(e)=='actual packed NEON proof sat';rows.append({'fixture':f['name'],'control':name,'actual_pc':at,'actual_old_word':hex(old),'actual_mutant_word':hex(new),'actual_result':'SAT','executed':False})
            else:raise AssertionError('wrong packed lane result accepted')
        if op in ('int.add.wrap','int.sub.wrap'):
            x,y=z3.BitVecs('carry_x carry_y',64);fn=(lambda a,b:a+b) if op=='int.add.wrap' else (lambda a,b:a-b);lo=fn(z3.Extract(31,0,x),z3.Extract(31,0,y));hi=fn(z3.Extract(63,32,x),z3.Extract(63,32,y));solver=z3.Solver();solver.set(timeout=5000);solver.add(fn(x,y)!=z3.Concat(hi,lo));assert solver.check()==z3.sat;m=solver.model();carry.append({'fixture':f['name'],'raw_scalar_replacement_counterexample':'SAT','left':m.eval(x,model_completion=True).as_long(),'right':m.eval(y,model_completion=True).as_long(),'executed':False})
    a.output.write_text(json.dumps({'actual_machine_controls':rows,'all_eight_machine_controls_SAT':len(rows)==8,'packed_vs_raw_scalar_math_controls':carry,'executed':False},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
