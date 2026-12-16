"""Prepare complete generic budgeted requests; never invoke a native component."""
from __future__ import annotations
import argparse
from pathlib import Path
import json
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from hepta.hia_generic_budgeted_core_contract import (
    MAX_BYTES, project_generic_budgeted_core, prepare_generic_budgeted_core_requests,
)
from hepta.hia_admitted_core_projection import _pin


def bounded_file(path):
    with Path(path).open('rb') as f:
        raw=f.read(MAX_BYTES+1)
    if not 0<len(raw)<=MAX_BYTES:
        raise ValueError('input is outside the retained 8 MiB transport bound')
    return raw


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--input-kind',choices=('hia-source','linked-core'),required=True)
    parser.add_argument('--partition',type=Path,required=True)
    parser.add_argument('--public-entry',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args(argv)
    raw=bounded_file(args.input);part=bounded_file(args.partition)
    projected=project_generic_budgeted_core(raw,part,args.public_entry,input_kind=args.input_kind)
    requests=prepare_generic_budgeted_core_requests(raw,part,args.public_entry,
                  projected.projection_bytes,input_kind=args.input_kind)
    products={'complete.core.json':projected.canonical_core,
              'projection.json':projected.projection_bytes,'requests.json':requests}
    if not args.check:
        args.output.mkdir(mode=0o700)
    for name,data in products.items():
        p=args.output/name
        if args.check:
            if bounded_file(p)!=data:
                raise ValueError('existing complete request data differs')
        else:
            with p.open('xb') as f:f.write(data)
    print(json.dumps({'status':'WHOLE_PROGRAM_CORE_REQUESTS_UNEXECUTED',
       'outputs':{name:_pin(data) for name,data in products.items()},
       'object_emitted':False,'linked':False,'target_executed':False,'native_abi_qualified':False},sort_keys=True))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
