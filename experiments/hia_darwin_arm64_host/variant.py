# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Non-executing source edits. Compare macOS outputs to the checked Core model."""
from pathlib import Path
import json
from struct import pack,unpack_from
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from mac_replay import OUTPUT,PINS,pinned,digest,invoke,check


def mutate(raw):
    n=unpack_from("<Q",raw,8)[0]
    first=raw[16:16+n]
    marker=b"  v3:usize ="
    changed=first.replace(marker,b'  v3519:u64 = const() {"value":123}\n'+marker,1)
    check(first!=changed,"first module")
    return raw[:8]+pack("<Q",len(changed))+changed+raw[16+n:],changed


def baseline(root,host,seed):
    from author_darwin import HOST,CROSS
    from prepare import reference
    sys.path.insert(0,str(host))
    from host_model import model
    product=model(root)
    results={}
    for tag,names in (("self",HOST),("cross",CROSS)):
        key="mac."+tag
        before=pinned(seed/(tag+".o"),OUTPUT[key])
        raw=pinned(seed/key,PINS[key])
        bundle,changed=mutate(raw)
        sym,nsym=unpack_from("<II",before,216)
        check(nsym==len(names),"symbol count")
        offsets=[unpack_from("<Q",before,sym+i*16+8)[0] for i in range(nsym)]
        offsets.append(unpack_from("<Q",before,144)[0])
        bodies=[before[320+a:320+b] for a,b in zip(offsets,offsets[1:])]
        check(reference(names,bodies)==before,"input reference")
        _,replacement=product(changed)
        delta=len(replacement)-len(bodies[0])
        check(delta>0,"body length")
        bodies[0]=replacement
        results[key]=dict(request=digest(bundle),body_delta=delta,
                          variant=digest(reference(names,bodies)))
    return results


def replay(seed,tool):
    expected=json.loads((HERE/"variants.json").read_bytes())
    for key in ("mac.self","mac.cross"):
        raw=pinned(seed/key,PINS[key])
        bundle,_=mutate(raw)
        check(digest(bundle)==expected[key]["request"],key)
        check(digest(invoke(tool,bundle))==expected[key]["variant"],key)
    return expected


if __name__=="__main__":
    commands={"reference":baseline,"mac":replay}
    data=commands[sys.argv[1]](*(Path(s).resolve() for s in sys.argv[2:]))
    print(json.dumps(data,indent=2,sort_keys=True))
