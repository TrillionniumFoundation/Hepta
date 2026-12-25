"""Source-only prospective native parser preflight v3 + HIALIN02.
No generator execution, compilation or test performed by this file itself.
A separate exact-parent qualification must precede any packaging.
"""
from pathlib import Path
import ast
from hashlib import sha256
from unittest.mock import patch

# New native result reason namespace: 0 generic; 1 existing EOF; 2..6
# physical lexical reasons including exact line for the final two. Only a
# distinctly pinned new image can originate these reasons.
V3_TEXT_VALID = '''
def text_valid(s:readbuf,w:mutbuf) -> u64:
    reason=global_reason(s)
    if reason!=0:
        store_word(w,240,reason+1)
        if reason==3:
            return 4294967294
        return 4294967295
    n=length(s)
    start=0
    number=1
    active=True
    while active:
        end=start
        while end<n and byte(s,end)!=10:
            end=end+1
        if end-start>16384:
            store_word(w,240,5)
            store_word(w,112,number)
            return 4294967294
        at=start
        while at<end:
            if byte(s,at)==13:
                if at+1!=end or end==n:
                    store_word(w,240,6)
                    store_word(w,112,number)
                    return 4294967295
            at=at+1
        if end==n:
            active=False
        else:
            start=end+1
            number=number+1
    return 0
'''.strip()

def derive_v3_source(parent):
    """Only run on independent projection after CPU release; not a product API."""
    from hepta.hia_agent_assembly import render_assembly
    from tools import generate_hia_assembly_core_frontend as author
    from tools import generate_hia_assembly_eof_diagnostic_v2 as eof
    from tools import generate_hia_display_preflight_reason as lexical
    root=Path(parent)
    original=(root/'hepta/_assembly_eof_v2/assembly-eof-diagnostic-v2.hepta').read_bytes()
    assert sha256(original).hexdigest()=='a500d3d4073cdbe65d3faf8a48e3680c0b9761416c8b999fb3780ac3b894e47c'
    assert eof.generate_source()==original
    lx=(root/'hepta/_source_display_v1/display-preflight-reason.hepta').read_bytes()
    assert sha256(lx).hexdigest()=='e417964cb4596cb08fb2f7152760fc3411d91502fff1666a8a44d68ce2821051'
    # Exact previously proven global_reason/UTF predicates, no host parser.
    helpers=[ast.get_source_segment(lexical.SOURCE,n) for n in ast.parse(lexical.SOURCE).body if n.name in {'global_reason','cont','utf_step'}]
    assert len(helpers)==3
    prior=author.SOURCE
    init='    store_word(w, 136, positions)\n    valid = text_valid(s)'
    end='    if load_word(w, 48) != 1:\n        return 4294967295'
    assert prior.count(init)==prior.count(end)==1
    assert all(f'word(w, {offset})' not in prior and f'word(w, {offset},' not in prior for offset in (208,240))
    source=prior.replace(init,'    store_word(w, 136, positions)\n    store_word(w, 208, 3)\n    valid = text_valid(s,w)')
    source=source.replace(end,'''    if load_word(w, 48) != 1:
            phase = load_word(w, 48)
            if phase >= 2 and phase <= 4:
                final_line = number
                if start > length(s):
                    final_line = number - 1
                store_word(w, 112, final_line)
                store_word(w, 240, 1)
            return 4294967295''')
    # Same previous parser source and EOF changes; append only exact global
    # helper functions (imported text_valid helper replaced in its original slot).
    source+='\n'+ '\n\n'.join(helpers)+'\n'
    base=author.V2_SOURCE
    old=next(ast.get_source_segment(base,n) for n in ast.parse(base).body if n.name=='text_valid')
    assert base.count(old)==1
    replaced=base.replace(old,V3_TEXT_VALID)
    with patch.object(author,'SOURCE',source),patch.object(author,'V2_SOURCE',replaced):
        return render_assembly(author.document()).encode()

def derive_line02_source(parent):
    """Independent source-only proposed HIALIN02 full raw-cap version."""
    from hepta.hia_agent_assembly import render_assembly
    from tools import generate_hia_source_line_span as line
    root=Path(parent)
    original=(root/'hepta/_source_display_v1/source-line-span.hepta').read_bytes()
    assert sha256(original).hexdigest()=='eb581d4c0c17c69fdea8b0ad952c7921ee95682e9c87a3b98f9e60d2ef160353'
    src=line.SOURCE
    replacements={
        'if length(s)<32 or length(s)>1048576:':'if length(s)>1048576 or length(w)!=32:',
        'if load_word(s,0)!=MAGIC or load_word(s,24)!=0:':'if load_word(w,0)!=MAGIC02 or load_word(w,24)!=0:',
        'line=load_word(s,8)':'line=load_word(w,8)',
        'n=load_word(s,16)':'n=load_word(w,16)',
        'if line==0 or n!=length(s)-32:':'if line==0 or n!=length(s):',
        'start=32':'start=0',
        'at=32':'at=0',
        'store_word(o,16,start-32)':'store_word(o,16,start)',
        'store_word(o,24,end-32)':'store_word(o,24,end)',
    }
    for before,after in replacements.items():
        assert src.count(before)==1
        src=src.replace(before,after)
    src=src.replace('MAGIC02',str(int.from_bytes(b'HIALIN02','little')))
    with patch.object(line,'SOURCE',src):
        return render_assembly(line.document()).encode()

def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--check',action='store_true')
    root=Path(__file__).resolve().parents[1];p.add_argument('--root',type=Path,default=root)
    args=p.parse_args()
    outputs=[
      ('hepta/_source_display_v1/source-line-span-v2.hepta',derive_line02_source(args.root),'3cc9a8df383a67ad6580c81a0601144eb9249c800e36275cef6686f5bced33e5'),
      ('hepta/_assembly_preflight_v3/assembly-preflight-diagnostic-v3.hepta',derive_v3_source(args.root),'74c25f683478f544b9e263f64da2d170d2f9a71284f29434eb8d8147734e97c2')]
    for rel,raw,expected in outputs:
        if sha256(raw).hexdigest()!=expected:raise ValueError('exact #2032 native source regeneration drift')
        target=args.root/rel
        if args.check:
            if target.read_bytes()!=raw:raise ValueError('checked-in native candidate differs')
        else:
            target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        print(rel,len(raw),expected)
if __name__=='__main__':main()
