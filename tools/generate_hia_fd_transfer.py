"""Generate the HIA-owned resumable inherited-descriptor transfer policy.

The platform adapter owns only native ABI marshalling and one read/write syscall
per ADVANCE/RESUME. This policy owns every state transition and byte count.
"""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

REQUEST_MAGIC = int.from_bytes(b'HIAFDI01', 'little')
STATE_MAGIC = int.from_bytes(b'HIAFDS01', 'little')
SOURCE = r'''
def transfer(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 80:
        return 4294967293
    if length(s) != 144:
        return 4294967295
    if get(s, 0) != REQUEST_MAGIC or get(s, 56) != 0:
        return 4294967295
    action = get(s, 8)
    mode = get(s, 16)
    fd = get(s, 24)
    base = get(s, 32)
    total = get(s, 40)
    observed = get(s, 48)
    if action > 4 or mode > 1 or fd > 4294967295:
        return 4294967295
    if total > 9223372036854775807 or base > 18446744073709551615 - total:
        return 4294967295
    if action != 4 and observed != 0:
        return 4294967295
    done = 0
    status = 1
    error = 0
    pending = 0
    if action == 0:
        at = 64
        while at < 144:
            if get(s, at) != 0:
                return 4294967295
            at = at + 8
        if total == 0:
            status = 2
    else:
        if state_valid(s, mode, fd, base, total) != 1:
            return 4294967295
        done = get(s, 112)
        status = get(s, 120)
        error = get(s, 128)
        pending = get(s, 136)
        if action == 4:
            if status != 7:
                return 4294967295
            if observed >= 18446744073709547521:
                error = 0 - observed
                if error == 4:
                    status = 1
                    error = 0
                else:
                    if error == 11:
                        status = 4
                    else:
                        status = 6
            else:
                if observed > pending:
                    return 4294967295
                error = 0
                if observed == 0:
                    if mode == 0:
                        status = 3
                    else:
                        status = 8
                else:
                    done = done + observed
                    status = 1
                    if done == total:
                        status = 2
            pending = 0
        else:
            if status == 7:
                return 4294967295
            if action == 3:
                if status == 1 or status == 4 or status == 5:
                    status = 5
                    error = 0
            else:
                if action == 2 and (status == 4 or status == 5):
                    status = 1
                    error = 0
                if status == 1:
                    pending = count(total - done)
                    status = 7
    put(o, 0, STATE_MAGIC)
    put(o, 8, 1)
    put(o, 16, mode)
    put(o, 24, fd)
    put(o, 32, base)
    put(o, 40, total)
    put(o, 48, done)
    put(o, 56, status)
    put(o, 64, error)
    put(o, 72, pending)
    return 80

def state_valid(s:readbuf, mode:u64, fd:u64, base:u64, total:u64) -> u64:
    if get(s, 64) != STATE_MAGIC or get(s, 72) != 1:
        return 0
    if get(s, 80) != mode or get(s, 88) != fd or get(s, 96) != base or get(s, 104) != total:
        return 0
    done = get(s, 112)
    status = get(s, 120)
    error = get(s, 128)
    pending = get(s, 136)
    if done > total or status < 1 or status > 8:
        return 0
    if status == 2:
        if done != total:
            return 0
    else:
        if done == total:
            return 0
    if status == 3 and mode != 0:
        return 0
    if status == 8 and mode != 1:
        return 0
    if status == 4:
        if error != 11:
            return 0
    else:
        if status == 6:
            if error == 0 or error > 4095 or error == 4 or error == 11:
                return 0
        else:
            if error != 0:
                return 0
    if status == 7:
        if pending != count(total - done):
            return 0
    else:
        if pending != 0:
            return 0
    return 1

def count(remaining:u64) -> u64:
    if remaining > 65536:
        return 65536
    return remaining

def get(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def put(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0
'''

def source_program():
    return SOURCE.replace('REQUEST_MAGIC', str(REQUEST_MAGIC)).replace('STATE_MAGIC', str(STATE_MAGIC))

def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([a.annotation.id for a in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'fd_transfer_policy', 'functions': functions})

if __name__ == '__main__':
    target = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/fd_transfer_policy.hepta'
    target.write_text(render_assembly(document()))
    print(target.name, target.stat().st_size)
