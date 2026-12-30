"""Add a task-lowering kernel to the HBC0 and HBC1 native routes."""
from hashlib import sha256
from pathlib import Path
import argparse
import sys


def generate(root, base, records):
    path = records / 'pack_author.py'
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != '1fa73e55893cbee412e05c54885ae727d906cded27c9ffee6db0cb39de898083':
        raise ValueError('unexpected packer')
    source = raw.decode().replace("    namespace = {'__name__': 'record_package_author'}",
                                  "    return text")
    ns = dict(__name__='generate_packer')
    exec(compile(source, str(path), 'exec'), ns)
    text = ns['generate'](root, base)

    # Retry only on INVALID, with the same input, output and scratch region.
    # Each lowerer starts by reinitializing its decoder, cursor and own tables.
    for old, new in [
        ('mode > 10:', 'mode > 11:'),
        ('count = 12', 'count = 13'),
        ('sym(o, symbols, 11, RECORDS, 0, 0)',
         'sym(o, symbols, 11, RECORDS, 0, 0)\n        sym(o, symbols, 12, TASKS, 0, 0)'),
        ('sym(o, symbols, 1, RECORDS, 1, end - start)',
         'sym(o, symbols, 1, RECORDS, 1, end - start)\n        if mode == 11:\n'
         '            sym(o, symbols, 1, TASKS, 1, end - start)'),
        ('load_word(w, 0) != 13:', 'load_word(w, 0) != 14:'),
        ("RECORDS='hia_records',", "RECORDS='hia_records', TASKS='hia_tasks',"),
        ('HIAXKL03', 'HIAXKL04'),
        ('EXPORTED=16,', 'EXPORTED=16, LOWERED=23,'),
        ('    pc = transform(o, w, pc, 11, 35, 36, 3)', '''    pc = call_buffer(o, w, pc, 11, 35, 36, 1, 3)
    x86("83 f8 ff")
    pc = branch(o, w, pc, 5, LOWERED)
    pc = call_buffer(o, w, pc, 12, 35, 36, 1, 3)
    label(w, LOWERED, pc)
    pc = validate(o, w, pc)
    x86("41 89 c5")
    pc = address(o, pc, 15, 35)''')]:
        if text.count(old) != 1:
            raise ValueError(old)
        text = text.replace(old, new)
    package = dict(__name__='pack_complete_nominal')
    exec(compile(text, str(base / 'author.py'), 'exec'), package)
    return package['generate'](root)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'base', 'records'):
        cli.add_argument(name, type=Path)
    paths = [p.resolve(strict=True) for p in vars(cli.parse_args()).values()]
    sys.stdout.buffer.write(generate(*paths))
