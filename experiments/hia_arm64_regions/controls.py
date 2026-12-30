# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check observable source changes and explicit refusals."""
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from oracle import check,model
from exercises import BASE,lit,finish


def main(root,tool):
    product=model(root)
    from census import digest,run
    check(digest(tool.read_bytes())=="faf0dfc09d695c875735c3205fb4ac0043b318c3680c5451b19c640d8e2149aa","tool")
    data={}
    def compile_pair(label,original,changed):
        first=run(tool,original)
        second=run(tool,changed)
        check(first==product(original)[0] and second==product(changed)[0] and first!=second,label)
        check(len(first)==len(second),label)
        data[label]=dict(before=digest(first),after=digest(second),
                         offsets=[i for i,(a,b) in enumerate(zip(first,second)) if a!=b])
    base=finish(BASE,1)
    area=base.replace(b"v30",b"return_value")
    unit=b"""fn record() -> () effects() entry(begin)
block begin()
  word:u64 = const() {"value":124}
  ret()
end
"""
    compile_pair("mixed",area,area.replace(b'"value":1}',b'"value":2}'))
    compile_pair("void",base+unit,base+unit.replace(b'124',b'125'))
    rows=list(map(json.loads,(HERE/"result.jsonl").read_text().splitlines()))
    helpers=0
    for r in rows:
        if not r["old"] or r["new"]:
            continue
        raw=(root/r["path"]).read_bytes()
        check(digest(raw)==r["source"],"pinned input")
        if b"fn adapter_binding()" in raw:
            m=re.search(rb'  word0:u64 = const\(\) {"value":(\d+)}',raw)
            check(m is not None,"binding word")
            a,b=m.span(1)
            changed=raw[:a]+str(int(raw[a:b])^1).encode()+raw[b:]
            compile_pair(r["path"],raw,changed)
            helpers+=1
    check(helpers==6,"unit count")
    alias=b'  alpha:usize = const() {"value":0}\n'
    top=lit(3519,0).encode()
    cases={
        "missing_result":base.replace(b"ret(v30)",b"ret()"),
        "unit_result":base+unit.replace(b"ret()",b"ret(word)"),
        "unit_decl":base+unit.replace(b"-> ()",b"-> (u32)"),
        "void_entry":base.split(b"fn f0")[0]+unit,
        "arity":base+unit.replace(b"record()",b"record(x:u64)"),
        "overlap_first":base.replace(b"  v30:",top+alias+b"  v30:"),
        "overlap_last":base.replace(b"  v30:",alias+top+b"  v30:"),
        "duplicate":base.replace(b"  v30:",alias+alias+b"  v30:"),
        "absent":base.replace(b"ret(v30)",b"ret(missing)"),
    }
    for name,raw in cases.items():
        check(not run(tool,raw),name)
    print(json.dumps(dict(changes=data,refused=sorted(cases)),sort_keys=True,indent=2))


if __name__=="__main__":
    main(*(Path(v).resolve(strict=True) for v in sys.argv[1:]))
