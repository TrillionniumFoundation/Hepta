"""Prepare pinned source and target inputs for the SDK inspection."""
import sys
import base64
import json
import zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from apple import PINS,check,digest,platform

with zipfile.ZipFile(sys.argv[1]) as z:
    names=z.namelist()
    check(len(names)==len(set(names))==9,'unexpected bundle')
    data={}
    for tag,name,ident in [('device.o','arm64-apple-ios16.o',2),('sim.o','arm64-apple-ios16-simulator.o',7)]:
        check(z.getinfo(name).file_size==515,'object length')
        data[tag]=z.read(name)
        platform(data[tag],ident,1)
for name in ('Probe.c','Probe.swift','HIAWeighted.h','module.modulemap'):
    data[name]=(HERE.parent/'ios-weighted'/name).read_bytes()
data['Paired.h']=(HERE/'Paired.h').read_bytes()
data['libHIAWeighted.a']=(HERE.parent/'ios-weighted/archives/ios/libHIAWeighted.a').read_bytes()
check(set(PINS)==set(data) and all(digest(data[k])==v for k,v in PINS.items()),'changed inputs')
print(json.dumps({k:base64.b64encode(data[k]).decode('ascii') for k in PINS}))
