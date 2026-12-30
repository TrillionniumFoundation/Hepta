"""Exercise explicit mode selection, version and capacity limits without running outputs."""
import json
from pathlib import Path
import runpy
import subprocess
import sys

if not __debug__:
    raise RuntimeError("assertions required")
ROOT, BUILD = (Path(s).resolve(strict=True) for s in sys.argv[1:])
HERE = Path(__file__).resolve().parent
BIN = BUILD/'bin'
sys.path[:0] = [str(ROOT),str(HERE.parent/'hia_a64_x86_replay')]
from hepta.hia_agent_assembly import assemble_program
from cases import controls as edges


def invoke(cmd, data, refuse=False):
    rc = subprocess.run(cmd,capture_output=True,input=data,timeout=75,
                        env={'PATH':'/usr/bin:/bin','LC_ALL':'C'})
    if refuse:
        assert rc.returncode in (2,3,64) and not rc.stdout,(cmd,rc.returncode,len(rc.stdout))
    else:
        assert rc.returncode==0 and rc.stdout and not rc.stderr,(cmd,rc.returncode,rc.stderr[:120])
    return rc.stdout


def run(name, data, refuse=False):
    return invoke([BIN/'hia-x64','flat'] if name=='edge18' else [BUILD/'wide'],data,refuse)


def run_v6():
    # Reuse all the original negative cases, with the public assembled
    # request routed to the combined entry and the same component checks.
    sys.argv[:] = [sys.argv[0],str(ROOT),str(BIN)]
    v6 = runpy.run_path(str(HERE.parent/'hia_v6_native_bridge/check.py'))
    original = v6['invoke']
    def route(name, data, *args, reject=False):
        if name=='assemble.sh':
            assert reject and not args
            r = subprocess.run([BIN/'hia-x64','v6-elf'],input=data,capture_output=True,timeout=75)
            assert r.returncode in (2,3) and not r.stdout
            return r.returncode
        return original(name,data,*args,reject=reject)
    v6['controls'].__globals__['invoke'] = route
    return v6['controls']((ROOT/'benchmarks/hia_upstream_factorial/floor_reference.hepta').read_bytes())


def mismatches():
    ordinary = (ROOT/'examples/hia_bootstrap/assembly_v2_frontend.hepta').read_bytes()
    exports = (ROOT/'experiments/hia_portable_assembly/example.hepta').read_bytes()
    legacy = (ROOT/'benchmarks/hia_upstream_factorial/floor_reference.hepta').read_bytes()
    wide = (BUILD/'unified.hepta').read_bytes()
    items = [
        ('elf-as-flat',['flat'],exports),('flat-as-elf',['elf'],ordinary),
        ('exec-as-flat',['flat'],wide),('exec-as-elf',['elf'],wide),
        ('flat-as-exec',['exec-wide'],ordinary),('elf-as-exec',['exec-wide'],exports),
        ('v6-as-elf',['elf'],legacy),('v8-as-v6',['v6-elf'],exports),
        ('v6-with-bytes',['exports','16','target'],legacy),
        ('duplicate-contract',['exports','16','shift'],exports),
        ('bounded-exec',['bounded-flat'],wide),('bounded-exports',['bounded-flat'],exports),
        ('bad-mode',['automatic'],ordinary),('wrong-arity',['flat','extra'],ordinary),
        ('raw-recursive-tag',['flat'],b'HBR1'+ordinary),
        ('framed-exports',['exports','16','shift'],b'HBE1'+exports),
        ('missing-source',['flat'],b''),('oversized',['flat'],b' '*1048577)]
    for name,command,source in items:
        invoke([BIN/'hia-x64',*command],source,True)
    return [i[0] for i in items]


if __name__ == '__main__':
    print(json.dumps(dict(edges=edges(run,assemble_program),v6=run_v6(),mismatches=mismatches()),
                     indent=2,sort_keys=True))
