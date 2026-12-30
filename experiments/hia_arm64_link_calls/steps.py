# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Graph and downstream data-only adapters for the paired module fixtures."""
import json
import runpy
from struct import pack_into

from native import M,need


def graph(t,v):
    # The two fixed module documents have exactly this one dependency.
    s = t.spec
    app,lib = (json.loads(s.fixtures(v,p)[0]) for p in (False,True))
    dep, = app["imports"]
    names = [app["core"]["module"],lib["core"]["module"],app["exports"][0]["symbol"],
             lib["exports"][0]["symbol"],dep["alias"]]
    need(names == ["app","lib","f0","f1","dep"] and dep["module"] == names[1]
         and dep["symbol"] == names[3],"graph edges")
    pool = "".join(names).encode()
    modules = s.q(0,3,0,1,3,3,1,1)
    funcs = s.q(0,6,2,0,1,8,2,0)
    edges = s.q(0,10,3,3,3,8,2)
    call = s.q(0,10,3)
    exports = s.q(0,6,2,1,8,2)
    table = b"HIAMOD01"+s.q(2,2,1,1,2,len(pool),0,3,0)+modules+funcs+edges+call+exports+pool
    expected = b"HIAMOR01"+s.q(2,2,1,1,2,0,0,1,0,1,1,0,-1)
    n,out,_ = t.call(299,"resolved",table,128,4096)
    need(n == len(expected) and out[:n] == expected,("graph order",n))
    unknown = table[:-3]+b"xyz"
    # Renaming the one alias also renames all its uses. It must not change the graph.
    n,out,_ = t.call(299,"renamed",unknown,128,4096)
    need(n == len(expected) and out[:n] == expected,"renamed graph")
    hidden = b"HIAMOD01"+s.q(2,2,1,1,1,len(pool),0,3,0)+modules+funcs+edges+call+exports[:24]+pool
    n,out,_ = t.call(299,"hidden",hidden,128,4096,fill=90,negative=True)
    need(n == 0xfffffff5 and out == b"Z"*128,"hidden function")
    return t.c.digest(expected)


BRIDGES = {
    502:("hia_compiler_modules_v5_install/generate_bridge.py",
         "83a364878d6da6818c7ef33b10f4b78205cb19b35292b764a638f1dd0c474a45"),
    508:("hia_compiler_owners_modular/generate_slot_bridge.py",
         "f7bb673b177f9905a18f016cc2b6291fe8aaeb297bc7fd6c4a7365a88b0ceb96"),
}


def bridge(t,i,images):
    s = t.spec
    path,key = BRIDGES[i]
    source = t.root/"experiments"/path
    t.c.pin(source,key)
    prefix,hole = runpy.run_path(str(source))["template"]()
    offset = hole if i == 508 else hole["call_displacement"]
    results = []
    for k,image in enumerate(images):
        body = image[:-256]
        entry = s.word(image,len(body)+32)
        packet = (b"HIASLC01"+s.q(1,len(body),entry) if i == 508 else b"HIAV5AB1"+s.q(len(body),entry,0))+body
        expected = bytearray(prefix)+body
        pack_into("<I",expected,offset,len(prefix)+entry-offset-4)
        n,out,_ = t.call(i,"bridge-"+str(k),packet,M,4096)
        need(n == len(expected) and out[:n] == expected,"ABI bridge")
        results.append(t.c.digest(out[:n]))
    cursor = 24 if i == 508 else 16
    n,_,_ = t.call(i,"entry-floor",packet[:cursor]+s.q(255)+packet[cursor+8:],M,4096,negative=True)
    need(n == 0xffffffff,"below text")
    return results


def embed(t,images):
    results = []
    for j,image in enumerate(images):
        label = b"component_image"
        packet = b"HIAEMB01"+t.spec.q(len(label),len(image),0)+label+image
        n,out,_ = t.call(312,"embedded-"+str(j),packet,M,0)
        need(64+len(image) < n <= M and out[64:64+len(image)] == image and out[:7] == b"\x7fELF\2\1\1"
             and out[16:20] == b"\1\0\x3e\0" and label in out[64+len(image):n] and not any(out[n:]),"ET_REL")
        results.append(t.c.digest(out[:n]))
    n,_,_ = t.call(312,"bad-label",packet[:32]+b"/"+packet[33:],M,0,negative=True)
    need(n == 0xffffffff,"label")
    return results
