"""Translate a single HIA type-recognizing reader definition to three native inputs."""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys


HERE=Path(__file__).resolve().parent
LISTS=HERE.parent/"hia_records_lists"
AUTHOR="39c66e35baaa87926e5fa7fa19a478b9dbf8c529b4afd2677835632a44a2293f"
TYPES="76011b1b5fab7a014737f68f567c5d137f40f056af154b78e5308cb6d205561d"
BACKENDS="f563866cc3bd163e37947f21c7b5d6cee0243100df451f6ec4f31cfe9964a97e"
SUPPORT={"rs":"f2b9462dfa588e7ab7de372b95bbaa157c1e4fbc4efa46bec5cffa01f4f56cf1",
         "cpp":"98491fd367ca9fafba93b3a5094961869ac93ff9e34430d6f3ad02653a95c93f"}


def digest(raw):
    return sha256(raw).hexdigest()


def build(root,previous,scan,native,output):
    if digest((LISTS/"generate.py").read_bytes())!=AUTHOR or digest((native/"readers.py").read_bytes())!=BACKENDS:
        raise ValueError("generator")
    gen=runpy.run_path(str(LISTS/"generate.py"))
    engine=runpy.run_path(str(native/"readers.py"))
    sys.path.insert(0,str(root))
    from tools import generate_hia_assembly_core_frontend as author
    document=author.document
    capture=[]
    def observe():
        result=document()
        capture.append(author.source_program())
        return result
    try:
        author.document=observe
        hia=gen["generate"](root,previous,scan,"types")
    finally:
        author.document=document
    if digest(hia)!=TYPES:
        raise ValueError("HIA identity")
    source=capture[-1]
    funcs=ast.parse(source).body
    generated={"types.hepta":hia}
    for suffix in ("cpp","rs"):
        raw=(native/("support."+suffix)).read_bytes()
        if digest(raw)!=SUPPORT[suffix] or raw.count(b"// PARSER")!=1:
            raise ValueError("command host")
        code=engine["Renderer"](funcs,suffix=="rs").render()
        # The type-only profile retains two encoder temporaries. They
        # are never read. Keep the same assignments with unused names.
        if suffix=="rs":
            code=re.sub(r"\bv_(mid|tail)\b",r"_v_\1",code)
        else:
            code=re.sub(r"(?m)^(    )U (v_(?:mid|tail));$",r"\1[[maybe_unused]] U \2;",code)
        generated["matched."+suffix]=raw.replace(b"// PARSER",code.encode())
    result=dict(scalar_source=digest(source.encode()),functions=len(funcs),
                generated={k:digest(v) for k,v in generated.items()})
    for name,content in generated.items():
        with (output/name).open("xb") as target:
            target.write(content)
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","previous","scan","native","output"):
        p.add_argument("--"+key,type=Path,required=True)
    build(**vars(p.parse_args()))
