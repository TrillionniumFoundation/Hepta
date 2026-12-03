"""Bounded Slot author differential controls in the unchanged independent VM.

Real bytearray owners only. This VM has no offset/length subview descriptor;
partial physical aliasing belongs to the separate native ABI controls.
"""
from __future__ import annotations
import argparse
import ast
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import random
import signal
import struct
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
MASK = (1 << 64) - 1


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--root', type=Path, required=True)
    cli.add_argument('--candidate', type=Path, required=True)
    cli.add_argument('--author-report', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    args.output.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(args.root.resolve(strict=True)))
    started = time.monotonic()
    previous = signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('VM diagnostic 180 seconds')))
    signal.setitimer(signal.ITIMER_REAL, 180)
    observations = []
    summary = {'schema': 'hepta.slot-bounded-fields.vm-controls.v1',
               'original_gate_rerun': False, 'native_alias_qualification': False,
               'diagnostic_seconds_limit': 180, 'vm_limits': [4000000, 16777216, 128],
               'runtime': sys.version, 'partial_alias_vm_support': False,
               'partial_alias_reason': 'Original _View has no extent or offset; only ordinary bytearray owners are used.'}
    try:
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import _Owner, _View
        from tests.hia_independent_vm import IndependentMachine
        from tools import generate_hia_slot_operations as original
        from hepta.hia_slot_operations_protocol import REQUEST_MAGIC, STATE_MAGIC, PORTS
        old_raw = (args.root / 'examples/hia_bootstrap/slot_operations.hepta').read_bytes()
        new_raw = args.candidate.read_bytes()
        proof_raw = args.author_report.read_bytes()
        proof = json.loads(proof_raw)
        if pin(old_raw) != proof['old_hia'] or pin(new_raw) != proof['candidate_hia']:
            raise ValueError('whole original/candidate author binding differs')
        old = assemble_program(old_raw)
        new = assemble_program(new_raw)
        old_doc, new_doc = old.as_dict(), new.as_dict()
        if old_doc['functions'][1:] != new_doc['functions'][1:31]:
            raise ValueError('the thirty original entry functions differ')
        source_nodes = ast.parse(original.source_program(word_memory=True)).body
        names = {n.name: 'f' + str(i) for i, n in enumerate(source_nodes)}
        nodes = {n.name: n for n in source_nodes}
        inputs = {str(args.root / 'examples/hia_bootstrap/slot_operations.hepta'): old_raw,
                  str(args.candidate): new_raw, str(args.author_report): proof_raw,
                  str(Path(__file__).resolve()): Path(__file__).read_bytes()}
        summary['inputs'] = {p: pin(raw) for p, raw in inputs.items()}
        summary['clone_names'] = proof['clone_names']
        rng = random.Random(0x534c4f54)

        def execute(program, name, buffers, scalars, *, sizes=None, flags=None, aliases=None, nested=False):
            machine = IndependentMachine(program, 4_000_000, 16 << 20, None, 128)
            fn = machine.functions[name]
            owners, views, arguments = {}, {}, []
            resources = iter(buffers)
            scalar_values = iter(scalars)
            for index, p in enumerate(fn['params']):
                if p['type'] not in ('readbuf', 'mutbuf'):
                    arguments.append(next(scalar_values))
                    continue
                key = next(resources)
                linked = aliases.get(key, key) if aliases else key
                if linked not in owners:
                    raw = buffers[linked]
                    if sizes and linked in sizes:
                        size = sizes[linked]
                        raw = (raw + bytes(max(0, size - len(raw))))[:size]
                    owners[linked] = _Owner(index + 1, bytearray(raw))
                owner = owners[linked]
                state = (flags or {}).get(key, {})
                owner.active = state.get('owner_active', owner.active)
                mutable = state.get('mutable', p['type'] == 'mutbuf')
                parent = _View(owner, mutable) if nested else owner
                view = _View(parent, mutable, state.get('active', True))
                if state.get('cyclic'):
                    view.parent = view
                views[key] = view
                arguments.append(view)
            try:
                value = machine.invoke(fn, arguments)
                outcome = {'kind': 'return', 'value': value}
            except BaseException as error:
                if isinstance(error, (KeyboardInterrupt, SystemExit, TimeoutError)):
                    raise
                outcome = {'kind': 'exception', 'type': type(error).__module__ + '.' + type(error).__qualname__,
                           'args': list(error.args), 'code': getattr(error, 'code', None)}
            return {'outcome': outcome, 'buffers': {k: bytes(v.data).hex() for k, v in owners.items()},
                    'resources': machine.resources(), 'steps': machine.steps}

        def pair(label, old_name, new_name, buffers, scalars=(), *, same_steps=False, **kw):
            left = execute(old, old_name, buffers, scalars, **kw)
            right = execute(new, new_name, buffers, scalars, **kw)
            row = {'label': label, 'old_function': old_name, 'new_function': new_name,
                   'inputs': {'buffers': {k: v.hex() for k, v in buffers.items()},
                              'scalars': [str(v) for v in scalars], 'options': kw},
                   'old': left, 'new': right}
            equal = all(left[k] == right[k] for k in ('outcome', 'buffers', 'resources'))
            row['equal'] = equal
            observations.append(row)
            if not equal or same_steps and left['steps'] != right['steps']:
                raise ValueError('actual VM differential at ' + label)
            if max(left['steps'], right['steps']) > 4_000_000:
                raise ValueError('original VM step limit exceeded')
            return left, right

        def request(mode=1):
            words = [REQUEST_MAGIC, 0, 0, 0, 0, mode, 1, 2] + [0] * 8
            return {'s': struct.pack('<16Q', *words), 'o': bytes([0xa5]) * 96, 'w': bytes(192)}

        # f0 original length/refusal order, including two simultaneously invalid
        # views, ordinary parent chains and full-owner aliasing.
        for key, extent in (('s', 128), ('o', 96), ('w', 192)):
            for size in (0, 1, extent - 1, extent, extent + 1, 256):
                pair(f'f0-length-{key}-{size}', 'f0', 'f0', request(), sizes={key: size})
            for flag in ({'active': False}, {'owner_active': False}, {'cyclic': True}, {'mutable': False}):
                pair('f0-descriptor-' + key + repr(flag), 'f0', 'f0', request(), flags={key: flag})
        for earlier, later in (('s', 'o'), ('s', 'w'), ('o', 'w')):
            pair(f'f0-two-faults-{earlier}-{later}', 'f0', 'f0', request(),
                 flags={earlier: {'active': False}, later: {'owner_active': False}})
        for aliases in ({'o': 's'}, {'w': 's'}, {'w': 'o'}, {'o': 's', 'w': 's'}):
            pair('f0-whole-owner-alias-' + repr(aliases), 'f0', 'f0', request(), aliases=aliases)
        pair('f0-nested-live-views', 'f0', 'f0', request(), nested=True)

        # Every original reserved request byte and zero-state byte, including
        # every position inside a widened word, keeps the first refusal and
        # all caller buffers. Full valid initialization covers all 15 modes.
        for mode in range(16):
            pair(f'f0-initialize-mode-{mode}', 'f0', 'f0', request(mode))
        for offset in range(64, 128):
            data = request()
            raw = bytearray(data['s']); raw[offset] = 1; data['s'] = bytes(raw)
            pair(f'f0-request-reserved-byte-{offset}', 'f0', 'f0', data)
        for offset in range(192):
            data = request()
            raw = bytearray(data['w']); raw[offset] = 0x80; data['w'] = bytes(raw)
            pair(f'f0-state-nonzero-byte-{offset}', 'f0', 'f0', data)

        # Every reachable clone is checked against its complete original
        # function with exact inherited extents and all scalar widths valid.
        # Retained arbitrary-entry functions also run at their original names.
        for name, node in nodes.items():
            if name in ('slot_operations', 'read_word', 'get', 'set'):
                continue
            resource_args = [p.arg for p in node.args.args if p.annotation.id in ('readbuf', 'mutbuf')]
            scalar_args = [p for p in node.args.args if p.annotation.id not in ('readbuf', 'mutbuf')]
            for pattern in range(5):
                all_buffers = request()
                if pattern:
                    for k, value in all_buffers.items():
                        all_buffers[k] = (bytes(len(value)) if pattern == 1 else bytes([255]) * len(value)
                                          if pattern == 2 else bytes(i % 256 for i in range(len(value)))
                                          if pattern == 3 else rng.randbytes(len(value)))
                buffers = {key: all_buffers[key] for key in resource_args}
                for value in (0, 1, MASK):
                    scalars = [value & ((1 << (32 if p.annotation.id == 'u32' else 64)) - 1) for p in scalar_args]
                    pair(f'old-entry-{name}-{pattern}-{value}', names[name], names[name], buffers, scalars, same_steps=True)
                    if name in proof['clone_names']:
                        pair(f'bounded-clone-{name}-{pattern}-{value}', names[name],
                             proof['clone_names'][name]['hia_name'], buffers, scalars)
            if name in proof['clone_names']:
                buffers = {key: request()[key] for key in resource_args}
                for key in resource_args:
                    pair(f'bounded-clone-permission-{name}-{key}', names[name], proof['clone_names'][name]['hia_name'],
                         buffers, [0] * len(scalar_args), flags={key: {'mutable': False}})

        # Arbitrary old get/read_word/set entries retain their exact short-tail,
        # u64 wrap, nonaligned byte offset and partial-store first fault paths.
        for name in ('read_word', 'get', 'set'):
            fn = names[name]
            key = 's' if name == 'read_word' else 'w'
            for size in (0, 1, 7, 8, 9, 15, 16, 24, 192):
                for index in (0, 1, 3, 7, 8, 23, 24, (1 << 61) - 1, 1 << 61, MASK):
                    for flags in ({}, {key: {'mutable': False}}, {key: {'active': False}}):
                        scalars = [index] + ([0xfedcba9876543210] if name == 'set' else [])
                        pair(f'arbitrary-{name}-{size}-{index}-{flags}', fn, fn,
                             {key: bytes(i % 256 for i in range(size))}, scalars,
                             same_steps=True, flags=flags)

        for path, raw in inputs.items():
            if Path(path).read_bytes() != raw:
                raise ValueError('control source changed during execution')
        summary.update(status='BOUNDED_FIELDS_VM_CONTROLS_PASS', pairs=len(observations),
                       clone_count=len(proof['clone_names']),
                       maximum_old_steps=max(row['old']['steps'] for row in observations),
                       maximum_candidate_steps=max(row['new']['steps'] for row in observations),
                       all_outcomes_buffers_resources_equal=True,
                       old_arbitrary_entry_steps_equal=True, seconds=time.monotonic() - started)
        code = 0
    except BaseException as error:
        summary.update(status='HOLD', error=repr(error), traceback=traceback.format_exc(),
                       pairs_recorded=len(observations), seconds=time.monotonic() - started)
        code = 1
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
    # These bounded diagnostics retain actual failing rows before asserting.
    raw = b''.join(canonical(row) + b'\n' for row in observations)
    compressed = gzip.compress(raw, mtime=0)
    (args.output / 'observations.jsonl.gz').write_bytes(compressed)
    summary['observations'] = {'decoded': pin(raw), 'gzip': pin(compressed)}
    (args.output / 'report.json').write_bytes(canonical(summary) + b'\n')
    print(json.dumps({k: summary[k] for k in ('status', 'pairs', 'pairs_recorded', 'seconds', 'error') if k in summary}), flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
