"""Exact source modules plus independent HIAMODC1 fixtures, including valid but unresolvable pairs."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack

HERE = Path(__file__).resolve().parent
CAP = 16384
PAIRS = {"launch":(1,"plus"),"one":(1,"square"),"spread":(2,"diff"),
         "weighted":(3,"weighted"),"pricing":(4,"price"),"six":(6,"mix")}
PINS = {
    "fixtures/launch.app.hepta":"74ee26e7522454b855e44f33a64c55664f2ece76ccadd644bc9a8b3ad9945b83",
    "fixtures/launch.lib.hepta":"fa3cfea6f9387b544408df18c35bf20cf75592e73cd10fc964535d679988ed45",
    "fixtures/one.app.hepta":"d4d09a48d4e7dcb4ae3b1cc5d27046e28c494399cb2ae4c46f6acd7e0bf006fe",
    "fixtures/one.lib.hepta":"a2a0568c902ac5f7858ffa0fe6d9e82c7c63c7c95e652ad7718e856c3c449db0",
    "fixtures/pricing.app.hepta":"602a2b409dca90108e2976ae0da44a9e6c07864c8e42cb5121316b654bdefc22",
    "fixtures/pricing.lib.hepta":"b945b82734c93fb3f952c73abe200ea2790ba2bc42dd2dc61792f662c96d224e",
    "fixtures/six.app.hepta":"7744ab9ded4903c4accd909a30d3a73e863eaa2e646c294125613d93094fffc5",
    "fixtures/six.lib.hepta":"8f6ce8077a9f20860760cc43e459dc0c38a14f2842a4c315ab2739041fadf97b",
    "fixtures/spread.app.hepta":"c3c07a3da1c688f6ed418eacfdb8803ef818f1445a8550703bc07dd7bdd425c9",
    "fixtures/spread.lib.hepta":"3f345b61999973788c8805de5dcd410126765d800ed8cc213e5cd8b6024a651b",
    "fixtures/weighted.app.hepta":"bd23b205d468fbba33e8e779f4b2410bbc68a7b8b9f4f6731e219c42b3a185c0",
    "fixtures/weighted.lib.hepta":"cf4aa5d63d158aaff471c33623e4e63e0b3c6016afa72f0715c53848146f6f85",
}


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin=None):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=2**20,"regular bounded file")
    data = path.read_bytes()
    require(len(data)<=2**20 and (not pin or digest(data)==pin),"source identity")
    return data


def unique(items):
    result = dict(items)
    require(len(result)==len(items),"duplicate key")
    return result


def bundle(value):
    return (json.dumps(value,sort_keys=True,allow_nan=False,indent=2)+"\n").encode()


def capture():
    return {name:read(HERE/name,pin) for name,pin in PINS.items()}


def wire(module,imports,exports,source):
    packet = bytearray(pack("<8s7Q",b"HIAMODC1",1,len(module),len(imports),len(exports),len(source),0,0))
    packet.extend(module.encode("ascii"))
    for import_ in imports:
        alias,mod,symbol = (import_[k].encode("ascii") for k in ("alias","module","symbol"))
        n = len(import_["params"])
        require(import_["returns"]==["u64"] and import_["params"]==["u64"]*n and 1<=n<=6,"fixture type")
        packet.extend(pack("<21Q",len(alias),len(mod),len(symbol),n,1,*([1]*n+[0]*(16-n))))
        packet.extend(alias+mod+symbol)
    for export in exports:
        local,symbol = export["local"].encode("ascii"),export["symbol"].encode("ascii")
        packet.extend(pack("<QQ",len(local),len(symbol))+local+symbol)
    packet.extend(source)
    return bytes(packet)


def tests(sources,official=None):
    def frame(*args):
        raw = wire(*args)
        if official:
            require(official(*args)==raw,"production module_packet and independent framing disagree")
        return raw
    rows = []
    def add(name,a,b,expected,capacity=CAP):
        rows.append(dict(name=name,arguments=[a,b,b"\xa5"*capacity],status=expected))
    def request(alias,mod,symbol,n):
        return [dict(alias=alias,module=mod,symbol=symbol,params=["u64"]*n,returns=["u64"])]
    def export(local,name=None):
        return [dict(local=local,symbol=name or local)]
    for name,(arity,fn) in PAIRS.items():
        app = sources["fixtures/"+name+".app.hepta"]
        lib = sources["fixtures/"+name+".lib.hepta"]
        a = frame("app",request("use","lib",fn,arity),export("entry"),app)
        b = frame("lib",[],export(fn),lib)
        add(name,a,b,0)
    app,lib = (sources[f"fixtures/weighted.{key}.hepta"] for key in ("app","lib"))
    def caller(src):
        return frame("app",request("use","lib","weighted",3),export("entry"),src)
    def provider(src,imports=None,name="weighted",mod="lib"):
        return frame(mod,imports or [],export("weighted",name),src)
    a,b = caller(app),provider(lib)
    add("short_packet",a[:63],b,1)
    add("oversize_packet",a,b.ljust(4097,b"\0"),1)
    add("short_output",a,b,1,CAP-1)
    add("too_many_declared_imports",a[:24]+pack("<Q",2)+a[32:],b,2)
    add("declaration_size_overflow",a[:40]+pack("<Q",(1<<64)-1)+a[48:],b,3)
    add("local_arity",caller(app.replace(b"call(x,g,b)",b"call(x,g)")),b,3)
    add("invalid_provider",a,provider(lib.replace(b"ret(r)",b"ret(unknown)")),4)
    add("duplicate_exact_definition",a,a,5)
    add("duplicate_module",a,provider(lib.replace(b"v8 lib",b"v8 app"),mod="app"),5)
    more = app.replace(b"  ret(v)",b'  u:u64 = call(g,b,x) {"function":"use"}\n'
                       b'  z:u64 = call(b,g,x) {"function":"use"}\n  ret(z)')
    add("third_call",caller(more),b,6)
    add("wrong_symbol",a,provider(lib,name="weightex"),7)
    add("wrong_provider_arity",a,provider(lib.replace(b"b:u64)",b"b:u64,extra:u64)")),7)
    other = lib.replace(b"b:u64)",b"b:u32)").replace(b"int.add.wrap(p,b)",b"int.add.wrap(p,x)")
    add("same_arity_wrong_type",a,provider(other),7)
    reverse = lib[:lib.index(b"  p:u64")] + b'  v:u64 = call(x,g,b) {"function":"back"}\n  ret(v)\nend\n'
    add("missing_reverse_import",a,provider(reverse,request("back","app","other",3)),7)
    add("cycle",a,provider(reverse,request("back","app","entry",3)),8)
    require(len({item["name"] for item in rows})==len(rows)==21,"fixed corpus")
    return rows
