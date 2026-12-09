"""Validate and copy the complete HIA borrowed-u64 error image unchanged.

HIA source owns the u64 status/length mapping. No assembly prefix or call
relocation is added to the compiler-produced image.
"""
from pathlib import Path
import re
from tools.generate_hia_ndu_evaluator import document
from hepta.hia_agent_assembly import render_assembly
ROOT=Path(__file__).resolve().parents[1]
SOURCE=r'''
def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<16 or length(o)<2097152:
        return 4294967293
    if word_load(s,0)!=MAGIC or word_load(s,8)!=length(s)-16 or length(s)-16<16 or length(s)-16>1048576:
        return 4294967295
    size=length(s)-16
    i=0
    while i<size:
        store(o,i,byte(s,16+i))
        i=i+1
    return size
'''
def program():
    return re.sub(r'\bMAGIC\b',str(int.from_bytes(b'HIAERR01','little')),SOURCE)
def main():
    d=document(program(),'ndu_rank_native_owner_error_packer');p=ROOT/'examples/hia_bootstrap/ndu_rank_native_owner_error_packer.hepta';p.write_text(render_assembly(d));print(p.name,p.stat().st_size)
if __name__=='__main__':main()
