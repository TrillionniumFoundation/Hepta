"""Regenerate the exact final source catalogs and ordered table composition."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if __package__ in (None,''):
    sys.path.insert(0,str(ROOT))
from tools import hia_native_final_source_profile as current

def generated():
    current.checked_document();outputs={}
    for name,inverse,compose in (
        (current.AUTHORITY,current.inverse_authority,current.compose_authority),
        (current.COLD_FILES,current.inverse_cold,current.compose_cold)):
        raw=(ROOT/name).read_bytes()
        outputs[name]=compose(inverse(raw))
        current.require(outputs[name]==raw,'complete catalog regeneration differs')
    raw=(ROOT/current.STAGE_TABLE).read_bytes()
    outputs[current.STAGE_TABLE]=current.compose_stage_table(current.inverse_stage_table(raw))
    current.require(outputs[current.STAGE_TABLE]==raw,'complete table regeneration differs')
    current.checked_release_sources(ROOT)
    return outputs

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true');args=parser.parse_args()
    rows=[]
    for name,raw in generated().items():
        path=ROOT/name;changed=path.read_bytes()!=raw
        if args.check and changed:raise ValueError('final composition endpoint differs: '+name)
        if changed:path.write_bytes(raw)
        rows.append({'path':name,'bytes':len(raw),'sha256':current.pin(raw)[1],'changed':changed})
    print(json.dumps({'outputs':rows,'source_count':current.SOURCE_COUNT,
        'complete_ordered_inverses':True,**current.QUALIFICATION},sort_keys=True))

if __name__=='__main__':
    main()
