"""Classify the remaining fixed source paths and verify their literal bounds."""
from pathlib import Path
from hashlib import sha256
import re

MIB=1<<20


def facts(path):
    key=Path(path).stem
    if key=='workspace_build':
        return 'vm-step-limit',{},'Compare the complete four-component HIAWCP02 loop under an independently budgeted VM run.'
    if key=='mcp_job_bridge_compat':
        return 'working-offset',dict(write_offset=32*MIB),'Provide writable child-frame storage beyond this offset and compare both in-memory job encodings.'
    if key=='agent_journal':
        shape=dict(out_min=16777728)
        action='Drive a fixed journal record and its reply through a full output observer.'
    elif key=='slot_status_result':
        shape=dict(out_min=16777728)
        action='Recheck the catalog-specific slot envelope with present and absent snapshots.'
    elif key.startswith('composite_'):
        if key=='composite_types':
            shape=dict(out_min=64*MIB,work_min=128*MIB)
            action='Run type discovery first and retain the complete type state for dependent stages.'
        else:
            outer=key.startswith('composite_outer')
            shape=dict(work_min=(80 if outer else 192)*MIB)
            if key.endswith('_render'):
                action='Feed the corresponding owner state into the renderer and compare canonical Core.'
            elif key.endswith('_owner'):
                action='Transfer the verified type state to the owner and inspect its layout and publication records.'
            else:
                action='Resume the matching verified function and type state. Compare the next lowering phase.'
    elif key=='core_workspace_facts':
        shape=dict(work_min=16785408)
        action='Capture HIAMOD01 graph facts for the two-module workspace.'
    elif key=='core_workspace_materialize':
        shape=dict(out_min=88*MIB,work_min=16785408)
        action='Supply HIAMOD01 facts and the matching resolution, then compare the materialized workspace.'
    elif key.startswith('job_'):
        shape=dict(out_exact=128,work_exact=224*MIB)
        action='Use the full job state and scripted descriptor replies for '+key+'. Do not dispatch job requests.'
    elif key=='mcp_canonical':
        shape=dict(work_exact=23085120,out_one_of=[8388608,8388609])
        action='Replay both the JSON and binary64 modes and compare with known canonical bytes.'
    elif key=='mcp_input_diagnostic':
        shape=dict(out_min=8389120,work_min=32*MIB)
        action='Seed the admitted role and catalog pin and compare valid and refused input diagnostics.'
    elif key=='mcp_service_admission':
        shape=dict(out_exact=524288,work_exact=27263040)
        action='Compare service admission of complete envelopes with missing or mismatched identities.'
    elif key=='mcp_service_reply':
        shape=dict(out_exact=8389120,work_exact=28311616)
        action='Render the verified reply and preserve source spans and error structure.'
    elif key=='mcp_service_config':
        shape=dict(out_exact=4*MIB,work_exact=28311616)
        action='Project a controlled configuration using fixed paths and roles in memory.'
    elif key in ('mcp_service_session','mcp_service_http_session'):
        shape=dict(out_exact=16777728,work_exact=27263296)
        action='Supply the complete session trailer and simulate a multi-step request over '+(
            'HTTP framing.' if 'http' in key else 'stdio framing.')
    else:
        raise ValueError('unclassified '+path)
    return 'buffer-contract',shape,action


def verify(root,row):
    path=row['path']
    raw=(root/path).read_bytes()
    if sha256(raw).hexdigest()!=row['source']:
        raise ValueError('changed source '+path)
    kind,shape,action=facts(path)
    # The path selects the reviewed source. Do not infer an ABI from an arbitrary literal.
    entry=raw.decode().split('\nfn f0(',1)[1].split('\nend',1)[0]
    values=set(map(int,re.findall(r'const\(\) \{"value":(\d+)\}',entry)))
    for name,expected in shape.items():
        if not set(expected if isinstance(expected,list) else [expected])<=values:
            raise ValueError('missing literal '+name)
    o=shape.get('out_exact',shape.get('out_min',min(shape.get('out_one_of',[0]))))
    w=shape.get('work_exact',shape.get('work_min',0))
    if kind=='buffer-contract' and o<=8*MIB and w<=16*MIB:
        raise ValueError('unexplained capacity')
    return dict(path=path,source=row['source'],reason=kind,requirements=shape,
                known_output_work_floor=o+w,exceeds_process_as_limit=o+w>48*MIB,
                supplementary_native=kind=='vm-step-limit',next_test=action)
