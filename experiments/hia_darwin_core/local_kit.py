# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reuse the local macOS kit writer, keeping the HIA controllers as source."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import identities as pins
from identities import need,read


def main(darwin,regions,seed,previous,linked,report,out):
    read(regions/"kit.py","de541723860aef8ca24a18e0ee169577a585129fc3107212834bb329967175b7")
    sys.path.insert(0,str(regions))
    from kit import pack,unpack,CROSS
    verified=json.loads(report.read_bytes())
    need(verified["arch"]=="arm64" and verified["same_executables"],"tested generation")
    need(verified["objects"]==pins.OBJECT and verified["products"]==pins.PRODUCTION,"object identities")
    files={name:read((seed if name.endswith(".self") else previous)/name,key)
           for name,key in pins.PACKETS.items()}
    files["frame.sh"]=read(darwin/"frame.sh","031702756d72f1c2455508da2f2621c579dbca6396cf122da7cb568f0c7abd48")
    files["stdio.c"]=read(HERE/"stdio.c",pins.ADAPTER)
    for name in ("rebuild.sh","USAGE.md"):
        files[name]=(HERE/name).read_bytes()
    for role in ("host","cross"):
        name=role+".hepta.inc"
        files[name]=read(HERE/name,pins.SOURCE[role])
    for exe in ("hia","hia-cross"):
        files[exe]=read(linked/"3"/exe,verified["linked"][-1][exe]["sha256"])
    unpack(files,"mac.self","src","compiler join darwin")
    unpack(files,"mac.cross","targets",CROSS)
    pack(out,"hia-core-macos-arm64",files)


if __name__=="__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
