"""Explicit source-only keyword packing candidate; no ordinary/default selection."""
import ast
from pathlib import Path
from tools import generate_hia_selfhost_keyword_modules as original
from tools import generate_hia_selfhost as legacy
OLD='    while i < size:\n        value = byte(s, begin + i)\n        if i < 8:\n            a = a | (value << (i * 8))\n        else:\n            if i < 16:\n                b = b | (value << ((i - 8) * 8))\n            else:\n                if i < 24:\n                    c = c | (value << ((i - 16) * 8))\n                else:\n                    d = d | (value << ((i - 24) * 8))\n        i = i + 1\n'
NEW='    limit = choose(size < 8, size, 8)\n    while i < limit:\n        value = byte(s, begin + i)\n        a = a | (value << (i * 8))\n        i = i + 1\n    limit = choose(size < 16, size, 16)\n    while i < limit:\n        value = byte(s, begin + i)\n        b = b | (value << ((i - 8) * 8))\n        i = i + 1\n    limit = choose(size < 24, size, 24)\n    while i < limit:\n        value = byte(s, begin + i)\n        c = c | (value << ((i - 16) * 8))\n        i = i + 1\n    while i < size:\n        value = byte(s, begin + i)\n        d = d | (value << ((i - 24) * 8))\n        i = i + 1\n'

def keyword_source_candidate():
    src=original.keyword_source()
    if src.count(OLD)!=1:raise ValueError('exact original packing source differs')
    out=src.replace(OLD,NEW,1)
    if out.replace(NEW,OLD,1)!=src:raise AssertionError('candidate inverse differs')
    return out

def semantic_nodes_candidate():
    before=original.semantic_nodes()
    if len(before)!=126 or before[33].name!='keyword':raise ValueError('exact keyword function inventory differs')
    after=list(before);after[33]=ast.parse(keyword_source_candidate()).body[0]
    if any(ast.dump(a)!=ast.dump(b) for i,(a,b) in enumerate(zip(before,after,strict=True)) if i!=33):raise AssertionError('unrelated original author AST changed')
    return after

def semantic_document_candidate():
    return original.lower(semantic_nodes_candidate(),'selfhost_keyword_core')

def original_guarded_probe_source(offset,*,candidate=False):
    from hepta.hia_agent_assembly import render_assembly
    import textwrap
    if offset not in (0,3):raise ValueError('fixture offset outside original inventory')
    entry=f'''def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < {original.LIMIT}:
        return 4294967294
    if length(s) < {offset}:
        return 4294967295
'''
    entry+=textwrap.indent(original.initialization_guard(),'    ')
    entry+=f'    return keyword(s, w, {offset}, length(s) - {offset})\n'
    keyword=keyword_source_candidate() if candidate else original.keyword_source()
    get=next(n for n in ast.parse(legacy.source_program()).body if n.name=='get')
    nodes=ast.parse(entry).body+[ast.parse(keyword).body[0],get]
    return render_assembly(original.lower(nodes,'keyword_table_probe')).encode()

def explicit_begin_size_probe_source(*,candidate=False):
    from hepta.hia_agent_assembly import render_assembly
    import textwrap
    # Same exact header reads and original guard on both arms. First 16 bytes encode arbitrary begin/size.
    entry=f'''def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < {original.LIMIT}:
        return 4294967294
    if length(s) < 16:
        return 4294967295
'''
    entry+=textwrap.indent(original.initialization_guard(),'    ')
    entry+='    return keyword(s, w, read_word(s, 0), read_word(s, 8))\n'
    keyword=keyword_source_candidate() if candidate else original.keyword_source()
    get=next(n for n in ast.parse(legacy.source_program()).body if n.name=='get')
    reader=next(n for n in ast.parse(original.WORD_HELPERS).body if n.name=='read_word')
    nodes=ast.parse(entry).body+[ast.parse(keyword).body[0],get,reader]
    return render_assembly(original.lower(nodes,'keyword_explicit_begin_size_probe')).encode()
