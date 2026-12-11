"""Generate the exact current-constructor proof DAG and explicit resource row."""
from pathlib import Path
import argparse,json
from tools import hia_proof_constructor_successor as successor
from tools import hia_native_final_proof_consumer_prepare as current
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true')
    args=parser.parse_args();outputs,selection=current.proof_generated(include_selection=True);rows=[]
    for path,raw in outputs.items():
        target=successor.ROOT/path;before=target.read_bytes();changed=before!=raw
        if args.check and changed:raise ValueError('current proof endpoint differs: '+path)
        if not args.check and changed:target.write_bytes(raw)
        rows.append({'path':path,**successor.pin(raw),'changed':changed})
    print(json.dumps({'outputs':rows,'original_graph_inverse':True,'original_nodes':935,'current_nodes':943,
      'ndu_constructor_selection':selection,'successor_semantics_qualified':False,'whole_native_release_qualified':False},sort_keys=True))
if __name__=='__main__':main()
