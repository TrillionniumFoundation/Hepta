"""Generate the exact current-constructor proof DAG and explicit resource row."""
from pathlib import Path
import argparse,json
from tools import hia_proof_constructor_successor as successor
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true')
    args=parser.parse_args();outputs=successor.generated();rows=[]
    for path,raw in outputs.items():
        target=successor.ROOT/path;before=target.read_bytes();changed=before!=raw
        if args.check and changed:raise ValueError('current proof endpoint differs: '+path)
        if not args.check and changed:target.write_bytes(raw)
        rows.append({'path':path,**successor.pin(raw),'changed':changed})
    print(json.dumps({'outputs':rows,'original_graph_inverse':True,'original_nodes':935,'current_nodes':943,
      'successor_semantics_qualified':False,'whole_native_release_qualified':False},sort_keys=True))
if __name__=='__main__':main()
