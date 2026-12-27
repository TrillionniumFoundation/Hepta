"""Read-only frozen differential inputs and symbol boundary cases."""
import base64
from hashlib import sha256
import json
from pathlib import Path
import zlib

HERE = Path(__file__).resolve().parent
PINS = {
    "scalar-general/campaign.json":"03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be",
    "scalar-fallback/fallback.json":"102ac8db48045565d0b8512f4b9600ae3a743f296c4cbe9c72762dfcd27b699f",
    "native-plan-loop/frames.json":"38b4ab4f7629915ef9b1491d5900ea5eac8d78cab0632f5d6daaf71b029d7361",
    "native-plan-loop/controlled.json":"c715c6e79f63fba2e95764579817d720b54da8cfb6a1996ea844b11e40a4b31f",
    "native-plan-loop/plan_loop.hepta":"5343536829d444a1f61fde7dbcf0aa7e3d44f4a342ad01eb3c384b555b43bcf6",
    "native-plan-loop/wire.py":"298b528ed2d028a8dde0df06a8010f16bc535938180473a887646bad45dd63af",
}
RESERVED = frozenset(("abort","calloc","malloc","free","memcpy","memset","memmove",
    "_init","_fini","__gmon_start__","__cxa_finalize","__dso_handle",
    "_ITM_registerTMCloneTable","_ITM_deregisterTMCloneTable"))
INPUT,WORK,OUT = 4296,4800,1432


def require(ok,why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def unique(pairs):
    value = dict(pairs)
    require(len(value)==len(pairs),"duplicate JSON key")
    return value


def bundle(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def read(path,pin=None):
    require(not path.is_symlink() and path.is_file() and path.stat().st_size<=2**21,"regular bounded file")
    raw = path.read_bytes()
    require(len(raw)<=2**21 and (pin is None or digest(raw)==pin),"file identity: "+path.name)
    return raw


def frozen():
    return {k:read(HERE.parent/k,v) for k,v in PINS.items()}


def unpack(data,limit):
    d = zlib.decompressobj()
    value = d.decompress(base64.b64decode(data,validate=True),limit+1)
    require(d.eof and not d.unused_data and len(value)<=limit,"compressed extent")
    return value


def arguments(plan_frame,symbol,*,length=None,trim=None):
    require(len(plan_frame)==4160 and len(symbol)<=128,"wire extent")
    if length is None:
        length = len(symbol)
    payload = plan_frame+length.to_bytes(8,"little")+symbol.ljust(128,b"\0")
    args = [payload, b"\xcc"*WORK,b"\xa5"*OUT]
    if trim is not None:
        args[trim] = args[trim][:-1]
    return args


def cases(data):
    def doc(path):
        return json.loads(data[path+".json"],object_pairs_hook=unique)
    frames = doc("native-plan-loop/frames")["frames"]
    prior = doc("native-plan-loop/controlled")["records"]
    fixed = {(group,row[key]):row for group,file,key in (
               ("original","scalar-general/campaign","case"),("selected","scalar-fallback/fallback","name"))
             for row in doc(file)["cases"]}
    require(len(fixed)==96 and len(frames)==143,"corpus extent")
    result,keys = [],{}
    for old,frame in zip(prior,frames,strict=True):
        group,name = key = old["category"],old["name"]
        packet = unpack(frame["frame_zlib_base64"],4160)
        require((frame["category"],frame["name"])==key and digest(packet)==old["frame_sha256"],"old input")
        trim = ("short_source","short_scratch","short_output").index(name) if group=="length" else None
        require(len(packet)==4160-int(trim==0),"prior frame extent")
        symbol = old.get("symbol","weighted").encode("ascii")
        inputs = arguments(packet.ljust(4160,b"\0"),symbol,trim=trim)
        row = dict(category=group,name=name,inputs=inputs,code=old["core_status"])
        if row["code"]==0:
            row.update(symbol=symbol,body=bytes.fromhex(old["text_hex"]),object_sha256=old["object_sha256"])
            if group in ("original","selected"):
                pair = fixed.pop(key)
                original = bytes.fromhex(pair["object_hex"])
                require(digest(original)==row["object_sha256"] and symbol==pair["plan"]["function"].encode()
                        and digest(pair["source"].encode())==old["target_source_sha256"]
                        and pair["plan"]["core_sha256"]==old["target_core_sha256"],"earlier object")
                row.update(reference=original,pair=pair)
        result.append(row)
        keys[key] = row
    require(not fixed and len(keys)==143,"missing frozen pairing")
    weighted = keys["original","weighted"]
    maximum = keys["boundary","maximum_644"]
    def trial(base,label,name,status,length=None):
        inputs = arguments(base["inputs"][0][:4160],name,length=length)
        row = dict(category={0:"symbol",13:"bad_symbol",14:"reserved"}[status],
                   name=label,inputs=inputs,code=status)
        if status==0:
            row.update(symbol=name,body=base["body"])
        result.append(row)
    good = (b"_",b"A0",b"a_9",b"xY09",b"__hia",b"_initX",b"memset_",b"Abc_1234",
            b"A"*31,b"b"*32,b"C"*33,b"Z"+b"0"*127)
    for name in good:
        trial(maximum if len(name)==128 else weighted,"length_"+str(len(name)),name,0)
    for name in sorted(RESERVED|{"__hia_","__hia_private"}):
        trial(weighted,"reserved_"+name,name.encode(),14)
    for label,name,length in (
            ("empty",b"",0),("oversize",b"A"*128,129),("u64max",b"A",(1<<64)-1),
            ("leading_digit",b"0abc",None),("interior_nul",b"W\0x",None),("dash",b"x-x",None),
            ("non_ascii",b"X\xff",None),("early_tail",b"Xy",1),("late_tail",b"X"+bytes(126)+b"y",1)):
        trial(maximum if label=="late_tail" else weighted,label,name,13,length)
    require(len(result)==180,"object test corpus")
    return result
