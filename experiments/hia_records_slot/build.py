"""Add single-predecessor scalar forwarding to a private lanes compiler checkout."""
import argparse
from hashlib import sha256
from pathlib import Path


AUTHOR="abb7789cbf8f273d899b96adc0ce5bb355e0281286260cfdc53661f93c18ae21"
WORD="6fc849ae6f071903ce7fbce2ccf19f63e8e90591beaeb9871359616cd2303d1a"
THREAD="7080ecc4c079c1facb0f4271b0b697de0f514fd16d96cd4d25539f641d24f926"


def checked(path,pin):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError("changed input "+path.name)
    return data.decode()


def once(text,before,after):
    if text.count(before)!=1:
        raise ValueError(before)
    return text.replace(before,after)


def build(root,thread):
    author=root/"tools/generate_hia_selfhost.py"
    text=checked(author,AUTHOR)
    checked(root/"tools/hia_selfhost_word_memory.py",WORD)
    passes=checked(thread,THREAD).split("def edges(term):",1)[1].split("def generate(",1)[0]
    passes+=Path(__file__).with_name("pool.py").read_text().split("\n",1)[1]+"\n"
    text=once(text,"def document(*, compact=True):","from copy import deepcopy\n\n\ndef edges(term):"+passes+
              "def document(*, compact=True):")
    text=once(text,"fold_authoring_constants(compact_authoring_cfg(doc))",
              "pool(fold_authoring_constants(compact_authoring_cfg(optimize(compact_authoring_cfg(doc)))))")
    text=once(text,"    fill_range(w, CBASE, 17408, 0)",'''    # 1,536 saturating edge counts. The first name-discovery pass
    # visits every syntactic edge exactly once, including parallel arms.
    fill_range(w, 1044672, 1536, 0)
    fill_range(w, CBASE, 17408, 0)''')
    text=once(text,"    fill_range(w, LITERAL_FLAGS, 2048, 0)",'''    # 2,048 function-local physical scalar slots, encoded as u16
    # little endian slot+1. Zero leaves the SSA number unchanged.
    fill_range(w, 1040576, 4096, 0)
    fill_range(w, LITERAL_FLAGS, 2048, 0)''')
    text=once(text,"        put(w, BBASE + get(w, 88) * BSTRIDE + 288 + arm * 8, bid)",'''        if get(w, 432) == 1:
            store(w, 1044672+bid, choose(byte(w, 1044672+bid)==0,1,2))
        put(w, BBASE + get(w, 88) * BSTRIDE + 288 + arm * 8, bid)''')
    # A backward transfer may overwrite a predecessor slot still needed
    # by another arm argument. Stage the entire simultaneous transfer.
    text=once(text,"if bid == get(w, 88):","if bid <= get(w, 88):")
    text=once(text,"i = choose(bid == get(w, 88),0,n)","i = choose(bid <= get(w, 88),0,n)")
    section='''                    load_var(o, w, 0, v, 0)
                    store_var(o, w, target, 0)
                    if t >= 6 and t <= 9:
                        load_var(o, w, 0, v, 1)
                        store_var(o, w, target, 1)'''
    text=once(text,section,'''                    if share_slot(w,bid,v,t,target)==0:
'''+"\n".join("    "+line for line in section.splitlines()))
    text=once(text,"    slot = formal_slot(w, v)",'''        mapped = get(w,1040576+v*2) & 65535
        v = choose(mapped!=0,mapped-1,v)
    slot = formal_slot(w, v)''')
    text=once(text,"def formal_slot(w:mutbuf, v:u64) -> u64:",'''def share_slot(w:mutbuf,bid:u64,v:u64,t:u64,target:u64) -> u64:
    # A forward destination with one incoming edge has no competing
    # writer. Its immutable scalar parameter can name the same physical
    # source word until the next transfer along that same edge.
    if bid<=get(w,88) or v>=2048 or target>=2048 or (t>=6 and t<=9):
        return 0
    if byte(w,1044672+bid)!=1 or byte(w,LITERAL_FLAGS+v)!=0:
        return 0
    # Low 16 bits only. Even v=2047 has eight readable private bytes.
    slot = get(w,1040576+v*2) & 65535
    slot = choose(slot!=0,slot,v+1)
    store(w,1040576+2*target,slot & 255)
    store(w,1040577+2*target,slot >> 8)
    return 1

def formal_slot(w:mutbuf, v:u64) -> u64:''')
    author.write_text(text)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--thread",type=Path,required=True)
    build(**vars(p.parse_args()))
