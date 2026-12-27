"""Independent byte checks for typed startup binding and aligned, relocated HIA modules."""
from struct import pack_into,unpack_from
from inputs import PAIR,PAIRS,decode,digest,read,require
from binding import FIXED,layout
from structure import split,parse,typed


def inspect(case,packet,image):
    name = case["module"]
    app,lib = split(packet)
    arity,symbol = PAIRS[name]
    params = 0
    caller = typed("app","entry",params)
    callee = typed("lib",symbol,arity)
    left,main,rela = parse(app,[(caller,2,1),("entry",0,1),(callee,2,0)])
    right,definitions,provider_rela = parse(lib,[(callee,2,1)])
    require(not provider_rela and len(rela)==(48 if name=="spread" else 24),"call count")
    original = decode(read(PAIR/"controlled.json",FIXED["controlled.json"]))
    source, = [r for r in original["records"] if r["name"]==name]
    prev_app,prev_lib = split(bytes.fromhex(source["packet_hex"]))
    require(prev_lib==lib and prev_app!=app,"unchanged provider and replaced caller")
    base = (len(left)+15)&-16
    expected = bytearray(left+bytes(base-len(left))+right)
    links = []
    for pos in range(0,len(rela),24):
        place,info,bias = unpack_from("<QQq",rela,pos)
        require(0<place<=main[0]["size"]-4 and place> (links[-1]["offset"]+3 if links else 0)
                and (info,bias)==((4<<32)|4,-4) and left[place-1:place+4]==bytes.fromhex("e800000000"),
                "cross-object relocation fields")
        target = base+definitions[0]["offset"]
        delta = target+bias-place
        require(0<delta<2**31 and place+4+delta==target,"rel32 distance")
        pack_into("<i",expected,place,delta)
        links.append(dict(offset=place,target=target,displacement=delta,symbol=callee))
    entry = main[1]["offset"]
    call = entry+main[1]["size"]-14
    require(left[call]==0xe8 and call+5+unpack_from("<i",left,call+1)[0]==0,"SysV wrapper call")
    meta = dict(name=case["name"],module=name,arity=params,gap_begin=len(left),gap_end=base,
                import_arity=arity,entry=entry,wrapper_call=call,
                objects=[dict(sha256=digest(raw),size=len(raw),symbols=records,text_bytes=len(text))
                         for raw,records,text in ((app,main,left),(lib,definitions,right))],
                image_sha256=digest(image),packet_sha256=digest(packet),text_sha256=digest(expected),
                text_bytes=len(expected),cross_calls=links)
    blob = bytes(expected)
    layout(meta,blob,image)
    return meta,blob
