"""Run the complete original A64 corpus plus independent Core v9 word probes.

The unchanged base gate retains its instruction, ABI and resource cases. The
additional callers check both byte orders, all byte alignments, full-width
offset rejection, whole caller buffers and no writes before a bounds trap.
Clang builds only the independent C callers and assembly references.
"""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.qualify_hia_aarch64_main import Gate, elf_text_relocations
from tools.hia_aarch64_word_memory_fixtures import (
    borrowed_case, borrowed_rows, bounds_case, bounds_rows, owned_case)


def word_encodings(gate):
    from hepta.hia_machine_aarch64_direct import A64Code
    cases = [
        ('load-le', [('load', 'x9', 'x9')], 'ldr x9, [x9]'),
        ('load-be', [('load', 'x9', 'x9'), ('reverse64', 'x9')], 'ldr x9, [x9]\nrev x9, x9'),
        ('store-le', [('store', 'x9', 0, 'x10')], 'str x10, [x9]'),
        ('store-be', [('reverse64', 'x10'), ('store', 'x9', 0, 'x10')], 'rev x10, x10\nstr x10, [x9]')]
    folder = gate.output / 'word-encodings'
    folder.mkdir()
    gate.report['word_memory_encodings'] = []
    for name, operations, assembly in cases:
        src, obj = folder / (name + '.s'), folder / (name + '.o')
        src.write_text('.text\n.globl sample\n.type sample,%function\nsample:\n' + assembly + '\nret\n.size sample,.-sample\n')
        gate.run('word-encoding-' + name, [gate.clang, '--target=aarch64-unknown-linux-gnu',
            '-c', '-x', 'assembler', str(src), '-o', str(obj)])
        expected, relocations = elf_text_relocations(obj.read_bytes())
        code = A64Code()
        for operation in operations:
            getattr(code, operation[0])(*operation[1:])
        code.ret()
        actual, actual_relocations = code.finalize()
        if actual != expected or actual_relocations != relocations or relocations:
            raise ValueError('independent v9 instruction bytes differ: ' + name)
        gate.report['word_memory_encodings'].append({'name': name, 'equal': True,
            'text_hex': expected.hex(), 'reference_object_sha256': sha256(obj.read_bytes()).hexdigest()})
    gate.save()


def execute(gate):
    normal, traps, owned = borrowed_rows(), bounds_rows(), owned_case()
    matrix = {'schema': 'hepta.aarch64-v9.independent-inputs.v1', 'borrowed_cases': normal,
              'bounds_cases': traps, 'owned_cases': owned['rows']}
    raw = (json.dumps(matrix, indent=2, sort_keys=True) + '\n').encode()
    (gate.output / 'WORD_INPUTS.json').write_bytes(raw)
    gate.report['word_input_sha256'] = sha256(raw).hexdigest()
    gate.report['word_memory_passed'] = False
    gate.save()
    base = gate.execute()
    (gate.output / 'BASE_ORIGINAL_REPORT.json').write_text(json.dumps(base, indent=2, sort_keys=True) + '\n')
    gate.report.update(passed=False, base_original_corpus_passed=True)
    gate.save()
    word_encodings(gate)
    specs = [owned, borrowed_case(normal)] + [bounds_case(i, row) for i, row in enumerate(traps)]
    for spec in specs:
        gate.compile_execute(spec['name'], spec['document'], spec['caller'],
                             spec['expected_lines'], spec['foreign'])
    gate.report.update(passed=True, word_memory_passed=True,
        word_owned_calls=len(owned['rows']), word_borrowed_calls=len(normal),
        word_expected_bounds_traps=len(traps),
        word_caller_memory_checks='all source, target, result and surrounding guard bytes',
        word_alignment_offsets=list(range(8)),
        word_full_width_invalid_offsets=[1 << 32, 1 << 63, (1 << 64) - 1],
        case_count=sum(row['case_count'] for row in gate.report['scenarios']))
    gate.save()
    return gate.report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--clang', default='clang-20')
    parser.add_argument('--linker', default='ld.lld')
    parser.add_argument('--qemu', default='qemu-aarch64')
    parser.add_argument('--execution', choices=('qemu', 'native'), default='qemu')
    parser.add_argument('--machine-plan-layout', choices=('reverse-64',))
    args = parser.parse_args()
    gate = Gate(args.output, args.clang, args.linker, args.qemu,
                execution=args.execution, machine_plan_layout=args.machine_plan_layout)
    try:
        report = execute(gate)
    except BaseException:
        gate.report.update(passed=False, word_memory_passed=False, error=traceback.format_exc())
        gate.save()
        raise
    print(json.dumps({'passed': report['passed'], 'word_memory_passed': report['word_memory_passed'],
        'original_encodings': len(report['encoding_cases']),
        'word_encodings': len(report['word_memory_encodings']),
        'scenarios': len(report['scenarios']), 'cases': report['case_count'],
        'word_owned_calls': report['word_owned_calls'], 'word_borrowed_calls': report['word_borrowed_calls'],
        'word_expected_bounds_traps': report['word_expected_bounds_traps'],
        'execution_mode': report['execution_mode'], 'output': str(gate.output)}, sort_keys=True))


if __name__ == '__main__':
    main()
