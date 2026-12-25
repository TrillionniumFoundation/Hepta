"""Generate pure HIA closed original author lexer; native spans, indentation and u64 values."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,hashlib,json,sys
from pathlib import Path
from lexer_schema import MAGIC,KEYWORD,UNSUPPORTED,MAX_RECORDS
FAIL=0xfffffffd
SOURCE='''
def lex(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)==0 or length(s)>1048576 or length(o)<64 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return FAIL
    if byte(s,length(s)-1)!=10 or ascii_source(s)==0:
        return FAIL
    count=scan(s,o,0)
    if count==0 or count>MAX_RECORDS or 64+32*count>length(o):
        return FAIL
    scan(s,o,1)
    store_word(o,0,MAGIC)
    store_word(o,8,count)
    store_word(o,16,length(s))
    store_word(o,24,32)
    store_word(o,32,0)
    store_word(o,40,0)
    store_word(o,48,0)
    store_word(o,56,0)
    return 64+32*count
def ascii_source(s:readbuf)->u64:
    i=0
    while i<length(s):
        c=byte(s,i)
        if c!=10 and (c<32 or c>126):
            return 0
        i=i+1
    return 1
def emit(o:mutbuf,mode:u64,n:u64,kind:u64,sub:u64,start:u64,end:u64,line:u64,col:u64,endcol:u64,v:u64)->u64:
    if mode!=0:
        p=64+32*n
        store_word(o,p,kind+256*sub)
        store_word(o,p+8,start+(end<<32))
        store_word(o,p+16,line+(col<<16)+(line<<32)+(endcol<<48))
        store_word(o,p+24,v)
    return n+1
def alpha(c:u64)->u64:
    if c>=65 and c<=90 or c>=97 and c<=122 or c==95:
        return 1
    return 0
def digit(c:u64)->u64:
    if c>=48 and c<=57:
        return 1
    return 0
def name_end(s:readbuf,p:u64)->u64:
    start=p
    while p<length(s) and (alpha(byte(s,p))!=0 or digit(byte(s,p))!=0):
        p=p+1
    if p-start>128:
        return 0
    return p
def name_word(s:readbuf,p:u64,end:u64)->u64:
    v=0
    i=0
    while p<end:
        v=v+(byte(s,p)<<(8*i))
        p=p+1
        i=i+1
    return v
def keyword(s:readbuf,p:u64,end:u64)->u64:
    n=end-p
    if n>8:
        return 0
    v=name_word(s,p,end)
KEYWORD_BODY
def hex_digit(c:u64)->u64:
    if c>=48 and c<=57:
        return c-48
    if c>=97 and c<=102:
        return c-87
    return 255
def base(s:readbuf,p:u64)->u64:
    if p+1<length(s) and byte(s,p)==48 and byte(s,p+1)==120:
        return 16
    return 10
def numeral_end(s:readbuf,p:u64)->u64:
    start=p
    b=base(s,p)
    if b==16:
        p=p+2
    v=0
    n=0
    while p<length(s):
        c=byte(s,p)
        d=hex_digit(c)
        if d>=b:
            if n==0 or alpha(c)!=0 or digit(c)!=0 or c==46:
                return 0
            if b==10 and n>1 and byte(s,start)==48:
                return 0
            return p
        if b==10 and (v>1844674407370955161 or v==1844674407370955161 and d>5):
            return 0
        if b==16 and v>1152921504606846975:
            return 0
        v=v*b+d
        p=p+1
        n=n+1
        if b==10 and n>20 or b==16 and n>16:
            return 0
    return 0
def numeral_value(s:readbuf,p:u64,end:u64)->u64:
    b=base(s,p)
    if b==16:
        p=p+2
    v=0
    while p<end:
        v=v*b+hex_digit(byte(s,p))
        p=p+1
    return v
def operator(s:readbuf,p:u64)->u64:
    a=byte(s,p)
    b=0
    if p+1<length(s):
        b=byte(s,p+1)
    if a==42 and b==42:
        return 0
    if (a==60 and b==60 or a==62 and b==62) and p+2<length(s) and byte(s,p+2)==61:
        return 0
    if a==45 and b==62:
        return 14
    if b==61:
        if a==61:
            return 15
        if a==33:
            return 16
        if a==60:
            return 17
        if a==62:
            return 18
        if a==43 or a==45 or a==42 or a==38 or a==124 or a==94 or a==58:
            return 0
    if a==60 and b==60:
        return 19
    if a==62 and b==62:
        return 20
    if a==40:
        return 1
    if a==41:
        return 2
    if a==58:
        return 3
    if a==44:
        return 4
    if a==61:
        return 5
    if a==43:
        return 6
    if a==45:
        return 7
    if a==42:
        return 8
    if a==38:
        return 9
    if a==124:
        return 10
    if a==94:
        return 11
    if a==60:
        return 12
    if a==62:
        return 13
    return 0
def comment_end(s:readbuf,p:u64)->u64:
    while p<length(s) and byte(s,p)!=10:
        p=p+1
    return p
def space_end(s:readbuf,p:u64)->u64:
    while p<length(s) and byte(s,p)==32:
        p=p+1
    return p
def scan(s:readbuf,o:mutbuf,mode:u64)->u64:
    p=0
    line=1
    col=0
    indent=0
    paren=0
    logical=0
    end=0
    sub=0
    count=emit(o,mode,0,10,0,0,0,0,0,0,0)
    while p<length(s):
        if count>MAX_RECORDS or line>65535 or col>65535:
            return 0
        if col==0:
            begin=p
            p=space_end(s,p)
            col=p-begin
            if p>=length(s) or col>65535:
                return 0
            c=byte(s,p)
            if paren==0 and c!=10 and c!=35:
                if col>indent:
                    if col!=indent+4 or col>512:
                        return 0
                    count=emit(o,mode,count,5,0,begin,p,line,0,col,0)
                    indent=col
                else:
                    if (indent-col)&3!=0:
                        return 0
                    while indent>col:
                        count=emit(o,mode,count,6,0,p,p,line,col,col,0)
                        indent=indent-4
        c=byte(s,p)
        if c==32:
            end=space_end(s,p)
            col=col+end-p
            p=end
        else:
            if c==10:
                if col==65535:
                    return 0
                kind=7
                if paren==0 and logical!=0:
                    kind=4
                    logical=0
                count=emit(o,mode,count,kind,0,p,p+1,line,col,col+1,0)
                p=p+1
                line=line+1
                col=0
            else:
                if c==35:
                    end=comment_end(s,p)
                    count=emit(o,mode,count,8,0,p,end,line,col,col+end-p,0)
                    col=col+end-p
                    p=end
                else:
                    if alpha(c)!=0:
                        end=name_end(s,p)
                        if end==0:
                            return 0
                        sub=keyword(s,p,end)
                        if sub==255:
                            return 0
                        count=emit(o,mode,count,1,sub,p,end,line,col,col+end-p,0)
                    else:
                        if digit(c)!=0:
                            end=numeral_end(s,p)
                            if end==0:
                                return 0
                            sub=1
                            if base(s,p)==16:
                                sub=2
                            count=emit(o,mode,count,2,sub,p,end,line,col,col+end-p,numeral_value(s,p,end))
                        else:
                            sub=operator(s,p)
                            if sub==0:
                                return 0
                            end=p+1
                            if sub>=14:
                                end=p+2
                            if sub==1:
                                if paren==128:
                                    return 0
                                paren=paren+1
                            if sub==2:
                                if paren==0:
                                    return 0
                                paren=paren-1
                            count=emit(o,mode,count,3,sub,p,end,line,col,col+end-p,0)
                    logical=1
                    col=col+end-p
                    p=end
    if paren!=0 or logical!=0 or line>65535 or col!=0:
        return 0
    while indent!=0:
        count=emit(o,mode,count,6,0,p,p,line,0,0,0)
        indent=indent-4
    return emit(o,mode,count,9,0,p,p,line,0,0,0)
'''
def generate(root,output):
 R,O=map(lambda p:Path(p).resolve(),(root,output));sys.path.insert(0,str(R));from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 constants={'MAGIC':MAGIC,'FAIL':FAIL,'MAX_RECORDS':MAX_RECORDS};lines=[]
 for i,(name,sub) in enumerate([(s,v) for s,v in KEYWORD.items()]+[(s,255) for s in UNSUPPORTED]):
  val=int.from_bytes(name.encode(),'little');lines.extend([f'    if n=={len(name)} and v=={val}:',f'        return {sub}'])
 lines.append('    return 0');src=SOURCE.replace('KEYWORD_BODY','\n'.join(lines))
 class Expand(ast.NodeTransformer):
  def visit_Name(self,n):return ast.copy_location(ast.Constant(constants[n.id]),n) if n.id in constants else n
 nodes=ast.fix_missing_locations(Expand().visit(ast.parse(src))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
 for n in nodes:
  b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 doc=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'native_original_author_lexer','functions':fs});mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions']);assert not O.exists();raw=render_assembly(doc).encode();core=assemble_program(raw);O.write_bytes(raw);return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'max_block_params':mx,'native_functions':len(fs)}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
