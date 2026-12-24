"""Reproduce native assembly EOF v2 source without changing original v1 author."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_assembly_core_frontend as author
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"hepta/_assembly_eof_v2/assembly-eof-diagnostic-v2.hepta"

def req(x,m):
    if not x:raise ValueError(m)

def generate_source():
    original=(ROOT/"examples/hia_bootstrap/assembly_core_frontend.hepta").read_bytes()
    req(sha256(original).hexdigest()=="c585ac80b034e05e0e03371f1eb9aefece3a6bb238860422f65a15d3a65f6f0d","exact v1 source")
    req(render_assembly(author.document()).encode()==original,"v1 source author reproduction")
    source=author.SOURCE
    init='    store_word(w, 136, positions)\n    valid = text_valid(s)'
    eof='    if load_word(w, 48) != 1:\n        return 4294967295'
    req(source.count(init)==source.count(eof)==1,'exact original parse branches')
    req(all(f'word(w, {offset})' not in source and f'word(w, {offset},' not in source for offset in (208,240)),'unused workspace words')
    source=source.replace(init,'    store_word(w, 136, positions)\n    store_word(w, 208, 2)\n    valid = text_valid(s)')
    source=source.replace(eof,'''    if load_word(w, 48) != 1:
            phase = load_word(w, 48)
            if phase >= 2 and phase <= 4:
                final_line = number
                if start > length(s):
                    final_line = number - 1
                store_word(w, 112, final_line)
                store_word(w, 240, 1)
            return 4294967295''')
    with patch.object(author,'SOURCE',source):
        result=render_assembly(author.document()).encode()
    req(sha256(result).hexdigest()=="a500d3d4073cdbe65d3faf8a48e3680c0b9761416c8b999fb3780ac3b894e47c","exact EOF v2 source")
    return result

if __name__=="__main__":
    req(generate_source()==SOURCE.read_bytes(),"checked-in EOF v2 source differs")
    print("exact native EOF v2 source reproduced")
