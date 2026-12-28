"""Recreate the command inputs and both complete ARM64 streams from the frozen sources."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import worker_linux as host
from worker_plan import make,pin,canonical,need,flow


def replay(root,folder):
    sys.path.insert(0,str(root))
    from plan import r
    inputs=r.inputs(root)
    s,meta=make(root)
    doc=json.loads((folder/"results.json").read_bytes())
    need(canonical(meta)==(folder/"schedule.json").read_bytes() and
         pin(canonical(meta))==host.trial.SCHEDULE==doc["schedule"] and doc["sources"]==host.trial.sources(),
         "unchanged sources and inputs")
    need(pin(flow.recipe(s)[0]["driver"])==host.trial.DRIVER and doc["device"]["pin_rechecked"] and
         doc["device"]["cleanup_confirmed"],"driver and device")
    lengths=host.reconstruct(s,doc)
    need(r.inputs(root)==inputs,"frozen inputs")
    print("verified both complete Android streams",*lengths)


if __name__=="__main__":
    replay(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
