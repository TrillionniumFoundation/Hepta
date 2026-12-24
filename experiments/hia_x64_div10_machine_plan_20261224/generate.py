from pathlib import Path
import sys,hashlib
D=Path(__file__).resolve().parent
ROOT=D.parent/'hia-train3-1410-review'
sys.path.insert(0,str(ROOT))
from tools.generate_hia_artifact_publication import document
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def divide(x:u64) -> u64:
    q = (x>>1)+(x>>2)
    q = q+(q>>4)
    q = q+(q>>8)
    q = q+(q>>16)
    q = q+(q>>32)
    q = q>>3
    r = x-q*10
    if r >= 10:
        return q+1
    return q
'''
raw=render_assembly(document(SOURCE,'bounded_decimal_division')).encode()
(D/'div10.hepta').write_bytes(raw)
print(len(raw),hashlib.sha256(raw).hexdigest())
