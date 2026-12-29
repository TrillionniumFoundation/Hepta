"""Explicitly recheck a historical Core or extract its already verified primitive program."""
from pathlib import Path
import sys

ROOT = Path.cwd()
sys.path.insert(0,str(ROOT))
from hepta import hia_agent_assembly as asm
from hepta.hia_core_upgrade import upgrade_core_to_v6
from hepta.hia_program import verify_program
from hepta.hia_schema import (COMPOSITE_SCHEMAS, SCHEMA, SCHEMA_V3, SCHEMA_V4, SCHEMA_V5,
                              SCHEMA_V6, SCHEMA_V7)


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def prepare(raw,mode,entries):
    if type(raw) is not bytes:
        raise ValueError('require the original input bytes')
    source = verify_program(raw)
    report = source.normalization_report
    old = source.as_dict()
    if mode=='upgrade-v6':
        need(source.structured_bytes is None and old['schema'] in (SCHEMA,SCHEMA_V3,SCHEMA_V4,SCHEMA_V5),
             'expected primitive v1, v3, v4 or v5')
        core,receipt = upgrade_core_to_v6(source)
        need(core.as_dict()=={**old,'schema':SCHEMA_V6} and receipt['source_input_sha256']==source.input_sha256
             and receipt['target_program_sha256']==core.sha256,'upgrade changed the program')
    elif mode=='elaborated-core':
        need(source.structured_bytes is not None and report['input_schema'] in COMPOSITE_SCHEMAS
             and report['structured_elaboration_rechecked'] and old['schema'] in (SCHEMA_V6,SCHEMA_V7),
             'expected composite with verified v6 or v7 primitive Core')
        core = verify_program(source.canonical_bytes)
        need(core.canonical_bytes==source.canonical_bytes and 'exports' in old,'missing primitive export contract')
    else:
        raise ValueError('select upgrade-v6 or elaborated-core')
    doc = core.as_dict()
    need(core.scalar_entrypoints==source.scalar_entrypoints,'public entry set changed')
    wire = asm.render_assembly(core).encode()
    need(asm.assemble_program(wire).canonical_bytes==core.canonical_bytes,'assembly changed primitive Core')
    if 'exports' in doc:
        need(not entries,'cannot replace the declared exports')
        selected = core
        names = doc['exports']
        header = b''
    else:
        names = list(entries)
        need(set(names)<=source.scalar_entrypoints,'unknown or private entry')
        selected = verify_program({**doc,'exports':names})
        need(selected.as_dict()=={**doc,'exports':names},'selection changed the program')
        header = ('exports('+','.join(names)+')\n').encode()
    need(1<=len(names)<=128 and len(set(names))==len(names),'require a nonempty explicit entry list')
    return source,core,selected,header,wire


if __name__=='__main__':
    if len(sys.argv)<3:
        raise SystemExit('Usage: normalize.py MODE INPUT [ENTRY ...]')
    try:
        _,_,_,header,text = prepare(Path(sys.argv[2]).read_bytes(),sys.argv[1],sys.argv[3:])
    except ValueError as exc:
        raise SystemExit(str(exc))
    sys.stdout.buffer.write(header+text)
