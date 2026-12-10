"""Regenerate the exact prepare admission release binding from actual records."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from tools import hia_prepare_admission_release_successor as successor

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=successor.ROOT)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    for name,raw in successor.generated(args.root).items():
        path=args.root/name
        if args.write and path.read_bytes()!=raw:path.write_bytes(raw)
        successor.need(path.read_bytes()==raw,'complete prepare endpoint is stale: '+name)
    print(json.dumps(successor.checked_relations(args.root),sort_keys=True),flush=True)

if __name__=='__main__':main()
