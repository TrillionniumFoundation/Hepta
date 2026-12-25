"""Explicit bounded HIALIN03 stdin packet; unchanged selfhost_exec entry."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse
from tools import generate_hia_source_line_span as author
from tools.generate_hia_native_preflight_v3_line02 import derive_line02_source
from hepta.hia_agent_assembly import render_assembly
from tools.hia_selfhost_names import profile_source

LINE02_SHA='3cc9a8df383a67ad6580c81a0601144eb9249c800e36275cef6686f5bced33e5'
def generate(root):
    exact=(Path(root)/'hepta/_source_display_v1/source-line-span-v2.hepta').read_bytes()
    if sha256(exact).hexdigest()!=LINE02_SHA or derive_line02_source(root)!=exact:
        raise ValueError('exact previously qualified HIALIN02 source prerequisite')
    src=author.SOURCE
    before='''    if length(s)<32 or length(s)>1048576:
        return 4294967295
    if load_word(s,0)!=MAGIC or load_word(s,24)!=0:
        return 4294967295
    line=load_word(s,8)
    n=load_word(s,16)
    if line==0 or n!=length(s)-32:
        return 4294967295
    if length(o)<40:
        return 4294967294
'''
    after='''    if length(s)<32 or length(s)>1048576 or length(w)<32:
        return 4294967295
    if load_word(s,0)!=MAGIC03 or load_word(s,24)!=0:
        return 4294967295
    requested=load_word(s,8)
    raw_size=load_word(s,16)
    if requested==0 or raw_size!=length(s)-32:
        return 4294967295
    if length(o)<40:
        return 4294967294
    # The existing standalone entry provides private workspace; only the
    # validated packet header is copied into it. No native header is obtained
    # from ambient storage, arguments or authority.
    store_word(w,0,load_word(s,0))
    store_word(w,8,requested)
    store_word(w,16,raw_size)
    store_word(w,24,load_word(s,24))
    line=load_word(w,8)
'''
    if src.count(before)!=1:raise ValueError('original physical line function drift')
    src=src.replace(before,after).replace('MAGIC03',str(int.from_bytes(b'HIALIN03','little')))
    # Selected-row UTF-8, absence, CRLF, and width result helpers are exact
    # preceding HIALIN01/HIALIN02 native logic. Only the packet origin and
    # offset32 (as in original line01) differ from the raw HIALIN02 input.
    with patch.object(author,'SOURCE',src):
        flat=render_assembly(author.document()).encode()
    return flat,profile_source(flat,'selfhost_exec')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(exist_ok=False)
    for name,raw in zip(('line03-flat.hepta','line03-exec.hepta'),generate(a.root)):
        (a.output/name).write_bytes(raw);print(name,len(raw),sha256(raw).hexdigest())
