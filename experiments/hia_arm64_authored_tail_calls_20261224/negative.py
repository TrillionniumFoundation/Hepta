"""Actual tail B/ABI negative controls, never execute mutants."""
import argparse,json,struct
from pathlib import Path
from prove import fixtures,prove

def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();rows=[]
    for f in fixtures():
        text=(a.actual/f['name']/'tail.text').read_bytes();words=struct.unpack('<'+'I'*(len(text)//4),text);i=next(i for i,w in enumerate(words) if w>>26==5)
        for name,pc,word,expected in [('wrong-B-displacement',4*i,words[i]+1,'target-refusal'),('wrong-BL-link',4*i,words[i]|0x80000000,'structural-refusal'),('wrong-first-staged-arg',0,words[0]&~(31<<16),'SAT')]:
            b=bytearray(text);old=struct.unpack_from('<I',b,pc)[0];assert old!=word;struct.pack_into('<I',b,pc,word);status=''
            try:prove(f['document'],bytes(b))
            except AssertionError:status='structural-refusal'
            except ValueError as e:
                if str(e)=='actual tail target mismatch':status='target-refusal'
                elif str(e)=='actual tail machine proof sat':status='SAT'
                else:raise
            assert status==expected,(name,status,expected);rows.append({'fixture':f['name'],'control':name,'actual_pc':pc,'actual_old_word':hex(old),'actual_mutant_word':hex(word),'actual_result':status,'executed':False})
    a.output.write_text(json.dumps({'actual_controls':rows,'all_six_refused':len(rows)==6,'executed':False},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
