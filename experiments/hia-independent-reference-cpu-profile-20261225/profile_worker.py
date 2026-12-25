"""Diagnostic only: profile original fresh host reference producer, unchanged outputs."""
import cProfile,runpy,sys,time
from pathlib import Path
root=Path(sys.argv[1]).resolve();family=sys.argv[2];output=Path(sys.argv[3]).resolve();stats=Path(sys.argv[4]).resolve();assert family in ('scalar-casts','signed') and not output.exists() and not stats.exists();script=root/'tools/hia_selfhost_references.py';sys.argv=[str(script),'--family',family,'--output',str(output)];profile=cProfile.Profile(timer=time.process_time);profile.enable()
try:runpy.run_path(str(script),run_name='__main__')
finally:profile.disable();profile.dump_stats(str(stats))
