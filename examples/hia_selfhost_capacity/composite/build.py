"""Build native composite owners under the existing complete cold-qualification gate."""
from pathlib import Path
from hashlib import sha256
import json
import sys

ROOT = Path.cwd()
sys.path.insert(0,str(ROOT))
from tools import build_hia_json_preflight as base
from tools import build_hia_composite_functions as functions
from tools import build_hia_composite_constructor as constructor
from tools import build_hia_composite_outer as outer
from tools import build_hia_nominal_json as nominal


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok,label):
    if not ok:
        raise ValueError(label)


def admit(cold,pin):
    raw = cold.read_bytes()
    need(digest(raw)==pin,'cold report')
    report = json.loads(raw)
    nested = Path(report['nested_report']).read_bytes()
    need(digest(nested)==report['nested_report_sha256'],'nested report')
    compiler = Path(json.loads(nested)['generations'][-1]['produced_image'])
    inputs = base.admit_cold_build(compiler.read_bytes(),raw)
    return compiler,inputs


def build(cold,pin,output):
    compiler,inputs = admit(cold,pin)
    output.mkdir(mode=0o700)
    for name in ('composite-types','task-helpers'):
        print(name,file=sys.stderr,flush=True)
        base.build(output/name,compiler,cold,candidate=name)
    for name,module in [('nominal-json',nominal),('functions',functions),('constructor',constructor),('outer',outer)]:
        print(name,file=sys.stderr,flush=True)
        module.build(output/name,compiler,cold)
    need(admit(cold,pin)==(compiler,inputs),'build inputs')
    print('Complete source files',len(inputs))


if __name__=='__main__':
    build(Path(sys.argv[1]).resolve(strict=True),sys.argv[2],Path(sys.argv[3]).resolve())
