from pathlib import Path
d=Path(__file__).parent;base=Path('hia-native-x64-elf-multiexport-prep/author.py').read_text()
prefix=base[:base.index("SOURCE='''")];raw=base.split("SOURCE='''",1)[1].split("\n'''",1)[0];raw=raw[:raw.index('def p10(')]
raw=raw.replace('d:u64','strsize:u64').replace('d==0 or d>4','strsize<1+2*n or strsize>1+129*n').replace('strbytes=1+n*(5+d)','strbytes=strsize').replace('shstr0=st+1+n*(5+d)','shstr0=st+strsize').replace('valid(total,n,d,al)','valid(total,n,strsize,al)').replace('section_byte(total,n,d,al','section_byte(total,n,strsize,al')
start=raw.index('    if i>=st and i<shstr0:');end=raw.index('    if i>=shstr0',start)
raw=raw[:start]+'''    if i>=st and i<shstr0:
        if i==st:
            return 0
        return (3<<32)|(i-st)
'''+raw[end:]
raw=raw[:raw.index('def symbol_byte(')]+(d/'functions.txt').read_text()
tail=base[base.index('nodes=ast.parse(SOURCE)'):].replace('native_x64_multi_export_elf_container','native_x64_named_multi_export_elf_container').replace("'exports':['container_byte','offset_step','symbol_byte','name_byte']","'exports':['container_byte','offset_step','str_step','symbol_byte','name_emit','lex_next','lex_finish','rank_step','rank_mask']")
(d/'author.py').write_text(prefix+"SOURCE='''\n"+raw+"\n'''\n"+tail)
