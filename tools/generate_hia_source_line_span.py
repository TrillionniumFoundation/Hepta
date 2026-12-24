"""Author an explicit, bounded native display-only physical source-line span."""
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

SOURCE = r'''
def span(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<32 or length(s)>1048576:
        return 4294967295
    if load_word(s,0)!=MAGIC or load_word(s,24)!=0:
        return 4294967295
    line=load_word(s,8)
    n=load_word(s,16)
    if line==0 or n!=length(s)-32:
        return 4294967295
    if length(o)<40:
        return 4294967294
    row=1
    start=32
    at=32
    finish=length(s)
    while row<line and at<finish:
        if byte(s,at)==10:
            row=row+1
            start=at+1
        at=at+1
    if row!=line:
        return absent(o)
    end=start
    while end<finish and byte(s,end)!=10:
        end=end+1
    if end<finish and end>start:
        if byte(s,end-1)==13:
            end=end-1
    width=utf_width(s,start,end)
    if width==4294967295:
        return absent(o)
    store_word(o,0,1)
    store_word(o,8,line)
    store_word(o,16,start-32)
    store_word(o,24,end-32)
    store_word(o,32,width+1)
    return 40

def absent(o:mutbuf) -> u32:
    store_word(o,0,0)
    store_word(o,8,0)
    store_word(o,16,0)
    store_word(o,24,0)
    store_word(o,32,0)
    return 40

def cont(s:readbuf,at:u64) -> bool:
    c=byte(s,at)
    return c>=128 and c<=191

def utf_width(s:readbuf,start:u64,end:u64) -> u64:
    at=start
    count=0
    while at<end:
        c=byte(s,at)
        step=1
        if c<=127:
            step=1
        elif c>=194 and c<=223:
            if end-at<2:
                return 4294967295
            if cont(s,at+1)==False:
                return 4294967295
            step=2
        elif c>=224 and c<=239:
            if end-at<3:
                return 4294967295
            if cont(s,at+1)==False or cont(s,at+2)==False:
                return 4294967295
            b=byte(s,at+1)
            if c==224 and b<160:
                return 4294967295
            if c==237 and b>159:
                return 4294967295
            step=3
        elif c>=240 and c<=244:
            if end-at<4:
                return 4294967295
            if cont(s,at+1)==False or cont(s,at+2)==False or cont(s,at+3)==False:
                return 4294967295
            b=byte(s,at+1)
            if c==240 and b<144:
                return 4294967295
            if c==244 and b>143:
                return 4294967295
            step=4
        else:
            return 4294967295
        at=at+step
        count=count+1
    return count
'''

def document():
    nodes=ast.parse(SOURCE.replace('MAGIC',str(int.from_bytes(b'HIALIN01','little')))).body
    names={node.name:'f'+str(i) for i,node in enumerate(nodes)}
    signatures={node.name:([a.annotation.id for a in node.args.args],node.returns.id) for node in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        b=Builder(node,names,signatures,total);b.statements(node.body)
        functions.append({'name':names[node.name],'params':[b.param(v) for v in b.params],
          'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'source_line_span','functions':functions})

def main():
    import argparse
    root=Path(__file__).resolve().parents[1]
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,default=root/'hepta/_source_display_v1/source-line-span.hepta')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    raw=render_assembly(document()).encode()
    if a.check:
        if a.output.read_bytes()!=raw:
            raise ValueError("source display generation drift")
    else:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_bytes(raw)
    print(a.output,len(raw))

if __name__=='__main__':main()
