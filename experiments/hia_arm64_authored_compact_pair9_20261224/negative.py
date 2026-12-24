"""Actual compact ninth stack read/ALU/outer-range negative controls."""
import argparse,json,struct
from pathlib import Path
from prove import prove,fixtures

def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();rows=[]
    for f in fixtures():
        text=(a.actual/f['name']/'actual.text').read_bytes();r=prove(f['document'],text);lo,hi=r['selected_actual_span']
        for name,at,new,expect in [('wrong-ninth-stack-offset',lo,0xf94007e9,'structural-refusal'),('wrong-selected-ALU',lo+4,struct.unpack_from('<I',text,lo+4)[0]^0x40000000,'SAT'),('changed-outer-byte',0,0xd503201f,'structural-refusal')]:
            b=bytearray(text);old=struct.unpack_from('<I',b,at)[0];assert old!=new;struct.pack_into('<I',b,at,new);status=''
            try:prove(f['document'],bytes(b))
            except AssertionError:status='structural-refusal'
            except ValueError as e:
                if str(e)=='actual pair9 machine proof sat':status='SAT'
                else:raise
            assert status==expect,(f['name'],name,status);rows.append({'fixture':f['name'],'control':name,'actual_pc':at,'actual_old_word':hex(old),'actual_mutant_word':hex(new),'actual_result':status,'executed':False})
    a.output.write_text(json.dumps({'actual_controls':rows,'all_six_refused':len(rows)==6,'executed':False},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
