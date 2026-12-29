"""Materialize the 586d7e1 product matrix as a locked line protocol."""
import base64
import hashlib
import json
from pathlib import Path
import re
import sys

INDEX = "eafb7c04f588e06059d88e740a43e2d03cd78d3c54ea976b040fbd0dec62eb0b"


def field(s):
    return base64.b64encode(s.encode()).decode() or "-"


def main(here):
    rows = json.loads((here/"matrix-47b4604.json").read_bytes())["records"]
    for key in ("a3b05d1","7f2349d","e26c470","586d7e1"):
        rows.extend(json.loads((here/("additional-"+key+".json")).read_bytes()))
    rows.sort()
    if len(rows)!=611 or hashlib.sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest()!=INDEX:
        raise ValueError("reference identity")
    count = 0
    for name,source,format_,status,route,outputs in rows:
        if not re.fullmatch(r"[A-Za-z0-9_./+-]+",name) or not outputs or status not in (0,2):
            raise ValueError(name)
        for ordinal,product in enumerate(outputs):
            before,expected,*tail = product
            if route=="composite":
                before = "composite\n"+before
            print(name,source,format_,status,route,ordinal,field(before),field("".join(tail)),expected)
            count += 1
    if count!=620:
        raise ValueError("product count")


if __name__=="__main__":
    main(Path(sys.argv[1]) if sys.argv[1:] else Path(__file__).resolve().parent)
