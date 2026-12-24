"""Actual supplied byte negative controls, never execute mutants."""
import argparse,json,struct
from pathlib import Path
from prove import prove,fixtures

def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();rows=[]
    for f in fixtures():
        text=(a.actual/f['name']/'actual.text').read_bytes();words=struct.unpack('<'+'I'*(len(text)//4),text)
        for name,pred,new,expect in [('multiply-to-add',lambda w:w&0xffe0fc00==0x9b007c00,lambda w:0x8b000000|(w&0x001f03ff),'SAT'),('wrong-BL-target',lambda w:w>>26==0b100101,lambda w:w+1,'target-refusal'),('wrong-LR-restore',lambda w:w&0xffc003e0==0xf94003e0 and w&31==30,lambda w:(w&~31)|29,'structural-refusal')]:
            at=4*next(i for i,w in enumerate(words) if pred(w));b=bytearray(text);old=struct.unpack_from('<I',b,at)[0];struct.pack_into('<I',b,at,new(old));status=''
            try:prove(f['document'],bytes(b))
            except AssertionError:status='structural-refusal'
            except ValueError as exc:
                if str(exc)=='actual compact machine proof sat':status='SAT'
                elif str(exc)=='actual direct call target mismatch':status='target-refusal'
                else:raise
            assert status==expect,(f['name'],name,status,expect);rows.append({'fixture':f['name'],'control':name,'actual_pc':at,'actual_old_word':hex(old),'actual_mutant_word':hex(new(old)),'actual_independent_proof':status,'executed':False})
    a.output.write_text(json.dumps({'actual_controls':rows,'all_six_refused':len(rows)==6,'executed':False},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
