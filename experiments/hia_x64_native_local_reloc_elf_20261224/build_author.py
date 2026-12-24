from pathlib import Path
d=Path(__file__).parent;base=Path('hia-native-x64-elf-arbitrary-names-prep/author.py').read_text();prefix=base[:base.index("SOURCE='''")];raw=base.split("SOURCE='''",1)[1].split("\n'''",1)[0]
# General arbitrary name functions remain exact. Extend only explicit section/visibility/relocation data.
raw=raw.replace('def section_byte(total:u64,n:u64,strsize:u64,al:u64,s:u64,i:u64) -> u64:', '''def section_byte(total:u64,strsize:u64,ctrl:u64,s:u64,i:u64) -> u64:
    n=ctrl&255
    locals=(ctrl>>8)&255
    nr=(ctrl>>16)&255
    al=(ctrl>>24)&255''').replace('symoff=align8(64+total)\n    symbytes','relaoff=align8(64+total)\n    symoff=relaoff+24*nr\n    symbytes').replace('off=symoff\n        size=0\n        link=3','off=relaoff\n        size=24*nr\n        link=3').replace('info=2\n        alignment=8','info=2+locals\n        alignment=8')
raw=raw.replace('def container_byte(total:u64,n:u64,strsize:u64,al:u64,q:u64) -> u64:\n    if valid(total,n,strsize,al)==0:', '''def container_byte(total:u64,strsize:u64,ctrl:u64,q:u64) -> u64:
    n=ctrl&255
    locals=(ctrl>>8)&255
    nr=(ctrl>>16)&255
    al=(ctrl>>24)&255
    if (ctrl>>32)!=0 or locals>n or nr>2 or valid(total,n,strsize,al)==0:''').replace('sym=align8(64+total)\n    st=','rela=align8(64+total)\n    sym=rela+24*nr\n    st=')
needle='    if i>=sym and i<st:';raw=raw.replace(needle,'''    if i>=rela and i<sym:
        rem=i-rela
        index=0
        while rem>=24:
            rem=rem-24
            index=index+1
        return (4<<32)|(index<<16)|rem
'''+needle).replace('section_byte(total,n,strsize,al,rel>>6,rel&63)','section_byte(total,strsize,ctrl,rel>>6,rel&63)')
raw=raw.replace('strsize=(ctrl>>16)&65535\n    if (ctrl>>32)!=0','strsize=(ctrl>>16)&65535\n    public=(ctrl>>32)&1\n    if (ctrl>>33)!=0').replace('    if i==4:\n        return 18\n    if i==6:','    if i==4:\n        if public==1:\n            return 18\n        return 2\n    if i==5 and public==0:\n        return 2\n    if i==6:')
raw+='\n'+(d/'functions.txt').read_text()
tail=base[base.index('nodes=ast.parse(SOURCE)'):].replace('native_x64_named_multi_export_elf_container','native_x64_local_relocation_elf_container').replace("'exports':['container_byte','offset_step','str_step','symbol_byte','name_emit','lex_next','lex_finish','rank_step','rank_mask']","'exports':['container_byte','offset_step','str_step','symbol_byte','name_emit','lex_next','lex_finish','rank_step','rank_mask','symbol_rank','call_check','patch_byte','rela_byte']")
(d/'author.py').write_text(prefix+"SOURCE='''\n"+raw+"\n'''\n"+tail)
