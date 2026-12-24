"""Actual packed MUL/UQADD lane and FPSR restoration mutant controls."""
import argparse,json,struct
from pathlib import Path
from prove import prove,fixtures

def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();rows=[]
    for f in fixtures():
        text=(a.actual/f['name']/'actual.text').read_bytes();sat=f['operation']=='uqadd';controls=[('wrong-second-FMOV',8 if sat else 4,0x9e670001)]
        controls.append(('lost-saturation' if sat else 'wrong-multiply-lane-width',12 if sat else 8,0x0e618400 if sat else 0x0e219c00))
        if sat:controls.append(('missing-actual-FPSR-restore',16,0xd503201f))
        for name,at,new in controls:
            b=bytearray(text);old=struct.unpack_from('<I',b,at)[0];assert old!=new;struct.pack_into('<I',b,at,new)
            try:prove(f['document'],bytes(b))
            except ValueError as e:assert str(e)=='actual packed u16 proof sat';rows.append({'fixture':f['name'],'control':name,'actual_pc':at,'actual_old_word':hex(old),'actual_mutant_word':hex(new),'actual_result':'SAT','executed':False})
            else:raise AssertionError('wrong packed/FP state accepted')
    a.output.write_text(json.dumps({'actual_machine_controls':rows,'all_five_mutants_SAT':len(rows)==5,'actual_missing_restore_SAT':any(r['control']=='missing-actual-FPSR-restore' for r in rows),'executed':False},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
