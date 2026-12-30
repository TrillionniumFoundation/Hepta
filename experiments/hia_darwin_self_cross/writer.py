# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Specialize the existing HIA writer for the actual 19-module self-rebuilding six-target tool."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def change(part,old,new,count=1):
    if part.count(old) != count:
        raise ValueError(old)
    return part.replace(old,new)


def startup(entry):
    # f4 stores a u32, f5 computes a BL to a module start read from the offset table.
    body = ["f16(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)",
            "block b0(v0:mutbuf,v1:mutbuf)"]
    counter = 2
    for index,value in enumerate(entry):
        a,b,c = counter,counter+1,counter+2
        body.append('  v%d:u64 = const() {"value":%d}' % (a,16384+4*index))
        body.append('  v%d:u64 = const() {"value":%d}' % (b,int(value)))
        if isinstance(value,str):
            body.append('  v%d:u64 = call(v0,v1,v%d,v%d) {"function":"f5"}' % (c,a,b))
        else:
            body.append('  v%d:u64 = call(v0,v%d,v%d) {"function":"f4"}' % (c,a,b))
        counter += 3
    body.extend(['  v%d:u64 = const() {"value":1}' % counter,'  ret(v%d)' % counter,'end'])
    return "\n".join(body)


def program(raw,entry):
    if sha256(raw).hexdigest() != "17c953ad49b0c48f9f3b2de294912c84271f69b9d5f44a2aa41538df928b75e0":
        raise ValueError("previous HIA writer")
    first,*parts = raw.decode().rstrip("\n").split("\nfn ")
    tag = int.from_bytes(b"HIASIX06","little")
    parts[13] = change(parts[13],"3832654895673067848",str(tag))
    parts[13] = change(parts[13],'{"value":17}','{"value":19}',2)
    parts[14] = change(parts[14],'{"value":17}','{"value":19}')
    parts[14] = change(parts[14],"16596",str(16384+4*len(entry)))
    parts[14] = change(parts[14],"call(v368,v371)","call(v368,v369,v371)")
    # Resize both __DATA and the following __LINKEDIT address.
    header = change(parts[15],"23068672",str(30<<20))
    header = change(header,"4324868096",str(4324868096+(8<<20)))
    header = re.sub(r"\bv([1-9][0-9]*)\b",lambda m:"v"+str(int(m[1])+1),header)
    header = change(header,"v0:mutbuf,v2:u64","v0:mutbuf,v1:mutbuf,v2:u64",2)
    parts[15] = change(header,"call(v0)","call(v0,v1)")
    parts[16] = startup(entry)
    # Keep only the frame reader, linker, header, entry and call-table writers, and their helpers.
    picked = [13,14,15,16,17,18,19,3,4,5]
    code = "\nfn ".join([first]+[parts[i] for i in picked])+"\n"
    return re.sub(r"\bf(\d+)\b",lambda m:"f"+str(picked.index(int(m[1]))),code).encode()


if __name__ == "__main__":
    writer,words = map(Path,sys.argv[1:])
    sys.stdout.buffer.write(program(writer.read_bytes(),json.loads(words.read_bytes())))
