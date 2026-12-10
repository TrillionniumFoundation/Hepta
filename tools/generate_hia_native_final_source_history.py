"""Record six complete current endpoints over their actual 1934-source Git blobs."""
from __future__ import annotations
import argparse,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if __package__ in (None,''):sys.path.insert(0,str(ROOT))
from tools import hia_native_final_source_profile as current
from tools import hia_native_final_source_history as history
from tools import generate_hia_public_typed_source_history as previous
PREVIOUS_PIN=(5575,'6091c747324607335808426920d549a3a321b12935f18fcd87908581e93813c9')

def relation(name,before,after):
    return current.SERVICE.retained_function(previous,'relation',PREVIOUS_PIN,
        {'current':current,'history':history})(name,before,after)

def generate(root=ROOT,*,write=False):
    root=Path(root).resolve(strict=True)
    current.require(root==ROOT,'final history author requires its executing checkout')
    current.inverse_authority((root/current.AUTHORITY).read_bytes())
    current.inverse_cold((root/current.COLD_FILES).read_bytes())
    old=history.previous.load_relation()
    before={}
    for name in history.RELATION_PATHS:
        raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','-C',str(root),
                                     'show',history.BASE_COMMIT+':'+name])
        role=next((role for role,path in history.WORKER_PATHS.items() if path==name),None)
        if role is None:
            current.require(history.mapping_pin(raw)==old['relations'][name]['after'],
                            'actual retained 1934-source Git blob differs: '+name)
        else:
            history.checked_worker_base(role,raw)
            row=subprocess.check_output(['/usr/bin/git','--no-replace-objects','-C',str(root),
                                         'ls-tree',history.BASE_COMMIT,'--',name]).decode().rstrip('\n')
            current.require(row=='100644 blob '+history.WORKER_BLOBS[role]+'\t'+name,
                            'actual default Worker complete Git entry differs: '+name)
        before[name]=raw
    names=(*history.RELATION_PATHS,current.AUTHORITY,current.COLD_FILES)
    with current.custody(root,sources=names) as captured:
        current.require(captured[history.GATE_ALIAS][0]==captured[history.GATE_PRODUCT][0],
                        'actual final gate alias differs from native product')
        relations={name:relation(name,before[name],captured[name][0]) for name in history.RELATION_PATHS}
        value={'schema':history.SCHEMA,'base_commit':history.BASE_COMMIT,
            'native_source_profile':current.PROFILE,'source_count':current.SOURCE_COUNT,
            'parent_source_count':1934,
            'source_authority':dict(zip(('bytes','sha256'),current.AUTHORITY_PIN)),
            'parent_authority':dict(zip(('bytes','sha256'),history.previous.current.AUTHORITY_PIN)),
            'cold_catalog':dict(zip(('bytes','sha256'),current.COLD_PIN)),
            'native_additions':list(current.ADDITIONS),'native_deletions':list(current.RETIRED),
            'relations':relations,'worker_protocol':history.WORKER_PROTOCOL,
            'worker_base':history.worker_base_identity(),'physical_capture_rewritten':False,'native_execution_claimed':False,
            'whole_cold_qualified':False,'whole_native_delivery_qualified':False}
        # Validate the actual new record's complete 1878 authority, table, policy,
        # owner helper identity and gate equality before writing a history pin.
        history.validate_current(lambda name:captured[name][0],relation=value)
        raw=history.canonical(value)
    path=root/history.PROFILE
    if write:
        if path.exists():current.require(path.read_bytes()==raw,'refuse replacing different history evidence')
        else:
            with path.open('xb') as stream:stream.write(raw)
        helper=root/history.SELF;source=helper.read_bytes()
        replacement=('PROFILE_PIN = '+repr(history.mapping_pin(raw))).encode()
        selected,count=re.subn(rb'(?m)^PROFILE_PIN = (?:None|\{[^\n]*\})$',replacement,source)
        current.require(count==1,'one exact final history pin required')
        helper.write_bytes(selected)
    else:
        current.require(path.read_bytes()==raw and history.PROFILE_PIN==history.mapping_pin(raw),
                        'complete final history or reader pin differs')
        history.validate_current()
    return {'profile':history.PROFILE,**history.mapping_pin(raw),'relations':len(relations),
            'native_execution_claimed':False,'whole_cold_qualified':False,
            'whole_native_delivery_qualified':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT);parser.add_argument('--write',action='store_true')
    args=parser.parse_args();print(json.dumps(generate(args.source,write=args.write),sort_keys=True))

if __name__=='__main__':main()
