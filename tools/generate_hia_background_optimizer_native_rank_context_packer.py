"""Native NI3 context capsule; fixed rank slot starts empty until native admission."""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_background_optimizer_native_reaper_context_packer as retained
from tools import generate_hia_background_optimizer_native_context_packers as original
ROOT=Path(__file__).resolve().parents[1]
CONFIG=dict(retained.CONFIG)
_bridge=bytearray.fromhex(CONFIG['bridge']);_at=retained.TABLE_HOLES['rank']-3
assert _bridge[_at:_at+7]==b'\x48\x8d\x05'+bytes(4)
_bridge[_at:_at+7]=b'\x31\xc0'+b'\x90'*5
CONFIG['bridge']=bytes(_bridge).hex()
TABLE_HOLES={name:off for name,off in retained.TABLE_HOLES.items()if name!='rank'}
REAPER_HOLE=retained.REAPER_HOLE
EMPTY_RANK_AT=_at
EMPTY_RANK_BYTES=bytes(_bridge[_at:_at+7])
def run(fn,*args):
    old=original.CONFIG['context']
    try:
        original.CONFIG['context']=CONFIG
        return fn('context',*args)
    finally:original.CONFIG['context']=old
def source_program():return run(original.source_program)
def reference_object(flats):return run(original.reference_object,flats)
def main():
    name='background_optimizer_native_rank_context_packer'
    d=document(source_program(),name);p=ROOT/'examples/hia_bootstrap'/(name+'.hepta')
    p.write_text(render_assembly(d));print(p.name,p.stat().st_size,len(d['functions']),
      sum(len(f['blocks'])for f in d['functions']),sum(len(b['ops'])for f in d['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()
