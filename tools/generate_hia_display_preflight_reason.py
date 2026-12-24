"""Pure display-only physical source preflight reason, no admission effects."""
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions

SOURCE=r'''
def classify(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)>1048576:
        return 4294967295
    if length(o)<40:
        return 4294967294
    # Strict whole-source decoding has global priority. Collect control and
    # row count without returning before the UTF-8 check has succeeded.
    reason=global_reason(s)
    if reason!=0:
        return emit(o,reason,0,0,0,0)
    n=length(s)
    start=0
    line=1
    active=True
    while active:
        end=start
        while end<n and byte(s,end)!=10:
            end=end+1
        # Original _source checks RAW UTF-8 row bytes before CRLF strip.
        if end-start>16384:
            return emit_span(s,o,4,line,start,end)
        at=start
        while at<end:
            if byte(s,at)==13:
                if at+1!=end or end==n:
                    return emit_span(s,o,5,line,start,end)
            at=at+1
        if end==n:
            active=False
        else:
            start=end+1
            line=line+1
    return emit(o,0,0,0,0,0)

def global_reason(s:readbuf) -> u64:
    n=length(s)
    at=0
    control=False
    rows=1
    while at<n:
        ch=byte(s,at)
        step=utf_step(s,at,n)
        if step==0:
            return 1
        if ch<=8 or ch==11 or ch==12 or (ch>=14 and ch<=31):
            control=True
        if ch==239 and step==3:
            if byte(s,at+1)==187 and byte(s,at+2)==191:
                control=True
        if ch==10:
            rows=rows+1
        at=at+step
    if control:
        return 2
    if rows>16384:
        return 3
    return 0

def cont(s:readbuf,at:u64) -> bool:
    b=byte(s,at)
    return b>=128 and b<=191

def utf_step(s:readbuf,at:u64,n:u64) -> u64:
    ch=byte(s,at)
    if ch<=127:
        return 1
    if ch>=194 and ch<=223:
        if n-at<2:
            return 0
        if cont(s,at+1)==False:
            return 0
        return 2
    if ch>=224 and ch<=239:
        if n-at<3:
            return 0
        if cont(s,at+1)==False or cont(s,at+2)==False:
            return 0
        b=byte(s,at+1)
        if ch==224 and b<160:
            return 0
        if ch==237 and b>159:
            return 0
        return 3
    if ch>=240 and ch<=244:
        if n-at<4:
            return 0
        if cont(s,at+1)==False or cont(s,at+2)==False or cont(s,at+3)==False:
            return 0
        b=byte(s,at+1)
        if ch==240 and b<144:
            return 0
        if ch==244 and b>143:
            return 0
        return 4
    return 0

def emit_span(s:readbuf,o:mutbuf,reason:u64,line:u64,start:u64,end:u64) -> u32:
    # Strict global UTF-8 already valid; codepoint count is noncontinuation
    # bytes in the body. Strip exactly one CR iff a real LF terminates row.
    if end<length(s) and end>start:
        if byte(s,end-1)==13:
            end=end-1
    at=start
    count=0
    while at<end:
        ch=byte(s,at)
        if ch<128 or ch>191:
            count=count+1
        at=at+1
    return emit(o,reason,line,start,end,count+1)

def emit(o:mutbuf,reason:u64,line:u64,start:u64,end:u64,column:u64) -> u32:
    store_word(o,0,reason)
    store_word(o,8,line)
    store_word(o,16,start)
    store_word(o,24,end)
    store_word(o,32,column)
    return 40
'''

def document():
    nodes=ast.parse(SOURCE).body
    names={node.name:'f'+str(i) for i,node in enumerate(nodes)}
    signatures={node.name:([a.annotation.id for a in node.args.args],node.returns.id) for node in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        b=Builder(node,names,signatures,total);b.statements(node.body)
        functions.append({'name':names[node.name],'params':[b.param(v) for v in b.params],
          'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'display_preflight_reason','functions':functions})

def main():
    import argparse
    root=Path(__file__).resolve().parents[1]
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,default=root/'hepta/_source_display_v1/display-preflight-reason.hepta')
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
