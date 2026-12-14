"""Retain the complete LLVM component assembler across two leaf-size changes.

Only source offsets, destination offsets and exact length constants change.
Every instruction, branch, copy, literal bridge and original bound is retained.
This source relation grants no native execution or whole-release qualification.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
from tools import hia_current_compiler_source_successor as compiler

SELF = 'tools/hia_current_llvm_public_component_layout.py'
SOURCE = 'examples/hia_bootstrap/program_llvm_public_depot_components.hepta'
PROFILE = 'docs/HIA_CURRENT_LLVM_PUBLIC_COMPONENT_LAYOUT_V1.json'
RECEIPT = 'docs/HIA_NATIVE_PROGRAM_LLVM_PUBLIC_DEPOT_RELEASE_BUILD.json'
OBSERVATION = 'docs/HIA_CURRENT_PUBLIC_PROOF_CONSTRUCTION_V1.json'
PREVIOUS_SOURCE = {'bytes': 331757, 'sha256': '599f97e577d0029950485e1e3f969ff486ecdc0a2bf20442cbe5e84f41ce0ee6'}
RECEIPT_PIN = {'bytes': 172217, 'sha256': '06e1a32d354b9763dc38b15738e6d1e57d160e8ce2297b9f3c3f212ee98462b4'}
OBSERVATION_PIN = {'bytes': 32701, 'sha256': 'f0e14d2dd431f83187d394e1ff6492a1a2bed35fe7bd76059221aa1bb6ef59bf'}
CURRENT_SOURCE = {'bytes': 331757, 'sha256': 'f2895b033c2464861caaac13a3102e0c95a6d1a1cb595d2e2a228eefb17c347a'}
PROFILE_PIN = {'bytes': 17867, 'sha256': '17c28f9709711309d63bf708d55faf5703b694012f3353b0c93b3bc92a4f0f7a'}
FUNCTION = re.compile(rb'(?ms)^fn (f[0-9]+)\([^\n]*\n.*?^end\n')
CONSTANT = re.compile(rb'(?m)^  (v[0-9]+):u64 = const\(\) \{"value":([0-9]+)\}$')
CALL = re.compile(rb'(?m)^  (v[0-9]+):u(?:32|64) = call\(([^)]*)\) \{"function":"(f[0-9]+)"\}$')
COMPARE = re.compile(rb'(?m)^  v[0-9]+:bool = compare.ne\((v[0-9]+),(v[0-9]+)\)$')


def require(value, message):
    if not value:
        raise ValueError('current LLVM component layout: ' + message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


def functions(raw):
    matches = list(FUNCTION.finditer(raw))
    require([m[1].decode() for m in matches] == ['f' + str(i) for i in range(59)]
            and raw[:matches[0].start()] == b'hia-asm.v1 hepta.hia.program.v9 program_llvm_public_depot_components\n'
            and b''.join(m[0] for m in matches) == raw[matches[0].start():],
            'complete original 59-function source layout differs')
    return {m[1].decode(): m[0] for m in matches}


def starts(sizes, base):
    result = []
    for size in sizes:
        require(type(size) is int and 0 < size <= 4194304, 'original bounded leaf extent differs')
        result.append(base)
        base += size
    return result, base


def replace(raw, rows, *, reverse=False):
    blocks = functions(raw)
    keys = set()
    for row in rows:
        name, variable = row['function'], row['variable']
        require((name, variable) not in keys, 'repeated complete constant identity')
        keys.add((name, variable))
        before, after = row['before'], row['after']
        if reverse:
            before, after = after, before
        pattern = ('  ' + variable + ':u64 = const() {"value":' + str(before) + '}\n').encode()
        selected = ('  ' + variable + ':u64 = const() {"value":' + str(after) + '}\n').encode()
        require(blocks[name].count(pattern) == 1, 'complete typed layout constant differs')
        blocks[name] = blocks[name].replace(pattern, selected, 1)
    return raw[:raw.index(b'fn f0(')] + b''.join(blocks.values())


def derive(raw):
    require(pin(raw) == PREVIOUS_SOURCE, 'complete predecessor assembler differs')
    receipt_raw, observation_raw = (compiler._read(ROOT / name)[0] for name in (RECEIPT, OBSERVATION))
    require(pin(receipt_raw) == RECEIPT_PIN and pin(observation_raw) == OBSERVATION_PIN,
            'complete original layout or current flat observation differs')
    receipt, observed = (json.loads(value, object_pairs_hook=compiler._unique)
                         for value in (receipt_raw, observation_raw))
    paths = receipt['algorithm_leaf_paths']
    modules = {row['path']: row for row in receipt['modules']}
    require(len(paths) == len(set(paths)) == 61 and len(modules) == 69,
            'original complete source inventory differs')
    sizes = [modules[path]['flat']['bytes'] for path in paths]
    sizes.append(receipt['source_files'][receipt['catalog_resource']]['bytes'])
    selected_sizes = list(sizes)
    changed = {}
    for index, basename in ((5, 'core_admission'), (6, 'json_canonical')):
        path = 'examples/hia_bootstrap/' + basename + '.hepta'
        require(paths[index] == path, 'two explicit leaf roles differ')
        old, new = modules[path]['flat'], observed['current_source_images'][path]
        require(old['bytes'] < new['bytes'], 'reviewed leaf size did not grow')
        selected_sizes[index] = new['bytes']
        changed[index] = {'path': path, 'previous': old, 'current': new}
    require(sizes[5:7] == [561405, 162062] and selected_sizes[5:7] == [561951, 162894],
            'two observed complete leaf extents differ')
    input_starts, input_extent = starts(sizes, 512)
    next_input_starts, next_input_extent = starts(selected_sizes, 512)
    blocks = functions(raw)
    constants = {name: {m[1].decode(): int(m[2]) for m in CONSTANT.finditer(body)}
                 for name, body in blocks.items()}
    assignments = {}

    def select(name, variable, value):
        require(variable in constants[name] and type(value) is int and value >= 0,
                'a layout argument is not its original unsigned constant')
        key = (name, variable)
        require(key not in assignments or assignments[key] == value,
                'one constant is used by incompatible layout roles')
        assignments[key] = value

    guards = []
    for name in ('f1', 'f2', 'f3', 'f4'):
        loads = {m[1].decode(): [x.decode() for x in m[2].split(b',')]
                 for m in CALL.finditer(blocks[name]) if m[3] == b'f57'}
        for match in COMPARE.finditer(blocks[name]):
            left, right = (value.decode() for value in match.groups())
            require(left in loads and right in constants[name], 'original exact-size guard differs')
            arguments = loads[left]
            require(len(arguments) == 3 and constants[name][arguments[2]] == 8,
                    'original complete input length word differs')
            offset = constants[name][arguments[1]]
            index = len(guards)
            require(offset == 16 + index * 8 and constants[name][right] == sizes[index],
                    'original exact leaf-size sequence differs')
            guards.append(index)
            select(name, right, selected_sizes[index])
    require(len(guards) == 62, 'the original 62 complete size guards were not retained')
    commands = []
    for name in ('f50', 'f51', 'f52', 'f53', 'f54', 'f55'):
        for match in CALL.finditer(blocks[name]):
            result, args, target = match.groups()
            arguments = [value.decode() for value in args.split(b',')]
            commands.append((name, target.decode(), arguments))
    headers = [(name, args) for name, target, args in commands if target == 'f58']
    require(len(headers) == 56, 'original 56 complete output roles differ')
    output_sizes = []
    for index, (name, args) in enumerate(headers):
        require(len(args) == 4 and args[0] == 'v1'
                and constants[name][args[1]] == 16 + index * 8
                and constants[name][args[3]] == 8, 'complete output header word differs')
        output_sizes.append(constants[name][args[2]])
    require(output_sizes[5:7] == sizes[5:7], 'original two unwrapped algorithm roles differ')
    selected_outputs = list(output_sizes)
    selected_outputs[5:7] = selected_sizes[5:7]
    output_starts, output_extent = starts(output_sizes, 472)
    next_output_starts, next_output_extent = starts(selected_outputs, 472)
    require(input_extent == 7618587 and output_extent == 7794750
            and next_input_extent == 7619965 and next_output_extent == 7796128,
            'complete source-derived layout extents differ')
    for variable, before, after in (
        ('v5', input_extent, next_input_extent), ('v86', output_extent, next_output_extent),
        ('v101', output_extent, next_output_extent), ('v128', output_extent, next_output_extent)):
        require(constants['f0'][variable] == before, 'original complete extent guard differs')
        select('f0', variable, after)
    for index, (name, args) in enumerate(headers):
        select(name, args[2], selected_outputs[index])
    copied, emitters = [], []
    for name, target, args in commands:
        if target == 'f58':
            continue
        if target == 'f56':
            require(len(args) == 5 and args[:2] == ['v0', 'v1'], 'original complete leaf copy differs')
            source, destination, extent = (constants[name][arg] for arg in args[2:])
            require(source in input_starts, 'copy begins outside a complete original leaf')
            index = input_starts.index(source)
            require(extent == sizes[index], 'copy no longer covers its complete original leaf')
            roles = [i for i, begin in enumerate(output_starts)
                     if begin <= destination and destination + extent <= begin + output_sizes[i]]
            require(len(roles) == 1, 'complete leaf copy crosses original output roles')
            role = roles[0]
            if index in changed:
                require(role == index and destination == output_starts[role],
                        'changed algorithm no longer occupies its complete plain role')
            select(name, args[2], next_input_starts[index])
            select(name, args[3], next_output_starts[role] + destination - output_starts[role])
            select(name, args[4], selected_sizes[index])
            copied.append({'leaf': index, 'output_role': role})
        else:
            require(target in {'f' + str(i) for i in range(5, 50)}
                    and len(args) == 2 and args[0] == 'v1', 'unregistered literal bridge call')
            destination = constants[name][args[1]]
            roles = [i for i, begin in enumerate(output_starts)
                     if begin <= destination < begin + output_sizes[i]]
            require(len(roles) == 1 and roles[0] not in changed,
                    'literal bridge overlaps a changed plain algorithm role')
            role = roles[0]
            select(name, args[1], next_output_starts[role] + destination - output_starts[role])
            emitters.append(target)
    require(len(copied) == 65 and {row['leaf'] for row in copied} == set(range(62))
            and len(emitters) == 25
            and all(sum(row['leaf'] == index for row in copied) == 1 for index in changed),
            'complete original algorithm-copy or literal-bridge inventory differs')
    rows = [{'function': name, 'variable': variable, 'before': constants[name][variable], 'after': value}
            for (name, variable), value in sorted(assignments.items()) if constants[name][variable] != value]
    selected = replace(raw, rows)
    require(replace(selected, rows, reverse=True) == raw, 'complete assembler inverse differs')
    require(all(functions(selected)[name] == blocks[name] for name in blocks
                if name not in {row['function'] for row in rows}), 'unrelated complete function changed')
    return selected, {
        'schema': 'hepta.hia.current-llvm-public-component-layout.v1',
        'source_binding_only': True, 'whole_cold_qualified': False, 'whole_program_retirement': False,
        'previous': pin(raw), 'current': pin(selected), 'original_receipt': RECEIPT_PIN,
        'actual_flat_observation': OBSERVATION_PIN, 'changed_leaves': changed,
        'original_input_extent': input_extent, 'current_input_extent': next_input_extent,
        'original_output_extent': output_extent, 'current_output_extent': next_output_extent,
        'original_functions': 59, 'exact_leaf_guards': 62, 'whole_leaf_copies': 65,
        'literal_bridge_calls': 25, 'output_roles': 56, 'constant_edits': rows,
        'all_operations_branches_and_literal_bridge_functions_unchanged': True,
    }


def load_profile():
    compiler._verify_module(sys.modules[__name__], compiler._read(ROOT / SELF)[0])
    raw = compiler._read(ROOT / PROFILE)[0]
    require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN, 'complete fixed source relation differs')
    value = json.loads(raw, object_pairs_hook=compiler._unique)
    require(canonical(value) == raw and value['previous'] == PREVIOUS_SOURCE
            and value['current'] == CURRENT_SOURCE and value['source_binding_only'] is True
            and value['whole_cold_qualified'] is False and value['whole_program_retirement'] is False,
            'source relation identity or scope differs')
    return value


def predecessor(raw):
    profile = load_profile()
    require(pin(raw) == CURRENT_SOURCE, 'complete current assembler differs')
    original = replace(raw, profile['constant_edits'], reverse=True)
    selected, expected = derive(original)
    require(selected == raw and canonical(expected) == canonical(profile),
            'complete predecessor, layout derivation or forward replay differs')
    return original
