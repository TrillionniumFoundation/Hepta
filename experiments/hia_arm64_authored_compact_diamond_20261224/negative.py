"""Actual compact diamond condition/arm/join mutants, never executed."""
import argparse,json,struct
from pathlib import Path
from prove import prove,fixtures

def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();f=fixtures()[0];text=(a.actual/f['name']/'actual.text').read_bytes();rows=[]
    for name,at,mutate,expected in [('wrong-unsigned-branch',4,lambda w:w^1,'SAT'),('wrong-false-arm-arithmetic',16,lambda w:w^0x40000000,'SAT'),('wrong-branch-target',4,lambda w:w+32,'structural-refusal'),('wrong-join-constant',20,lambda w:w^32,'SAT')]:
        b=bytearray(text);old=struct.unpack_from('<I',b,at)[0];new=mutate(old);assert old!=new;struct.pack_into('<I',b,at,new);status=''
        try:prove(f['document'],bytes(b))
        except AssertionError:status='structural-refusal'
        except ValueError as e:
            if str(e)=='actual compact diamond proof sat':status='SAT'
            else:raise
        assert status==expected,(name,status);rows.append({'control':name,'actual_pc':at,'actual_old_word':hex(old),'actual_mutant_word':hex(new),'actual_result':status,'executed':False})
    a.output.write_text(json.dumps({'actual_controls':rows,'all_four_refused':len(rows)==4,'executed':False},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
