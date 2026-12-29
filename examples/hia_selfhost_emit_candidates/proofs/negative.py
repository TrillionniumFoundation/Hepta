"""Three local source controls. Each is valid typed HIA and produces a wrong value or effect."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prove import PIN, assemble_program, check, require, sha256


def controls(native):
    raw = (native / 'output.sha256').read_bytes()
    require(sha256(raw).hexdigest() == PIN, 'unexpected pins')
    expected = {name: digest for digest, name in (line.split() for line in raw.decode().splitlines())}
    source = (native / 'state.hepta').read_bytes()
    require(sha256(source).hexdigest() == expected['state.hepta'], 'source differs')
    for name, ordinal, old, new in (
        ('fourth byte shift', 38, b'{"value":24}', b'{"value":16}'),
        ('read mask', 39, b'{"value":4294967295}', b'{"value":255}'),
        ('write width', 45, b'{"value":4}', b'{"value":8}'),
    ):
        start = source.index(b'\nfn f%d(' % ordinal)
        stop = source.index(b'\nend\n', start)
        body = source[start:stop]
        require(body.count(old) == 1, 'expected one change')
        changed = source[:start] + body.replace(old, new) + source[stop:]
        core = assemble_program(changed)
        fns = {fn['name']: fn for fn in core.as_dict()['functions']}
        try:
            check(fns)
        except ValueError as exc:
            require(str(exc) in ('return or complete arrays differ', 'trap status differs'),
                    'control did not produce the expected disagreement')
            print(name, str(exc))
        else:
            raise AssertionError('incorrect helper accepted')


if __name__ == '__main__':
    directory, = sys.argv[1:]
    controls(Path(directory))
