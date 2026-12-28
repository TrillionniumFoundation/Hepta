"""Faster version-one regular instruction paths with standard fallback."""
import ast


def packed(data):
    return int.from_bytes(data,"little")


def fast_id(node):
    # A result is consumed only when the following byte is an exact
    # delimiter. Any other suffix goes to the ordinary instruction path.
    for call in ast.walk(node):
        if isinstance(call,ast.Call) and call.func.id=="name_end" and ast.unparse(call.args[1])!="stop + 1":
            call.func.id="digits_end"
    return ast.parse("""
def digits_end(s:readbuf,start:u64,end:u64) -> u64:
    if start+8<=length(s):
        part = load_word(s,start)
        if part&255==118:
            rest = part>>8
            diff = ((rest | (rest+0x0606060606060606)) ^ 0x3030303030303030)
            mix = (diff | (rest^0x3030303030303030)) & 0xf0f0f0f0f0f0f0f0
            bad = (mix | (mix+0x7070707070707070)) & 0x8080808080808080
            bit = (bad & (0-bad))>>7
            n = (bit*0x0001020304050607)>>56
            bound = start+1+n
            if bound<=end:
                return bound
    return name_end(s,start,end)
""").body


def direct(node,literal):
    begin=next(i for i,s in enumerate(node.body)
               if isinstance(s,ast.Assign) and s.targets[0].id=="last")
    src=f"""
if stop+26<=end:
    if load_word(s,stop)=={packed(b':u64 = c')} and load_word(s,stop+7)=={packed(b'const() ')}:
        if attribute(s,w,stop+15,end)==1:
            if load_word(w,104)!=0:
                store(o,out,44)
                out = out+1
            FIRST = True
            transfer(o,s,out,start,stop-start)
            out = out+stop-start
            LAST = True
            transfer(o,s,out,stop+15,end-stop-15)
            out = out+end-stop-15
            store(o,out,125)
            store_word(w,0,out+1)
            store_word(w,232,0)
            store_word(w,216,end-start+3)
            store_word(w,40,load_word(w,40)+1)
            store_word(w,104,load_word(w,104)+1)
            return 1
"""
    first=literal('{"out":[{"name":"').replace("\n    ","\n            ")
    last=literal('","type":"u64"}],"op":"const","args":[],"attrs":').replace("\n    ","\n            ")
    node.body[begin:begin]=ast.parse(src.replace("FIRST = True",first).replace("LAST = True",last)).body


def precheck(nodes):
    parse=nodes["parse"]
    loop,=[n for n in parse.body if isinstance(n,ast.While)]
    i=next(k for k,n in enumerate(loop.body)
           if isinstance(n,ast.Assign) and n.targets[0].id=="result")
    old=loop.body[i]
    if old.value.func.id!="line":
        raise ValueError("entry")
    code=ast.parse("""
consumed = 0
if start+8<=end:
    first = load_word(s,start)
    if first & 16777215 == 7741472:
        version = load_word(w,16)
        phase = load_word(w,48)
        if version==1 and phase==3:
            consumed = regular(s,o,w,start+2,end)
result = 0
if consumed==0:
    result = line(s,o,w,start,end)
""").body
    loop.body[i:i+1]=code


def known_type(node):
    k=next(i for i,s in enumerate(node.body) if isinstance(s,ast.Assign) and s.targets[0].id=="last")
    code="""
last = stop+1
if stop+8<=end:
    text = load_word(s,stop)
"""
    for literal in (b":u64 ",b":bool ",b":usize ",b":u8 ",b":u32 "):
        code+=f"    if text & {(1<<(8*len(literal)))-1} == {packed(literal)}:\n"
        code+=f"        last = stop+{len(literal)-1}\n"
    code+="""
if last==stop+1:
    last = name_end(s,stop+1,end)
"""
    node.body[k:k+1]=ast.parse(code).body
