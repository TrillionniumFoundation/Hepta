"""Pack stdin as a private JSON value or parameter frame. Does not execute HIA."""
from argparse import ArgumentParser
import json
from struct import pack
import sys


def frame(data, target):
    """Preserve the exact bytes. For 'params', pass the useful HIA output only."""
    if target not in ('serde', 'params'):
        raise ValueError('target')
    if len(data) > 8388608:
        raise ValueError('input exceeds the 8 MiB example limit')

    def unique(pairs):
        fields = [name for name, _ in pairs]
        if len(set(fields)) != len(fields):
            raise ValueError('duplicate key')
        if target == 'params' and fields != sorted(fields):
            raise ValueError('sort all object keys through HSJVAL01 first')
        return dict(pairs)

    def constant(token):
        raise ValueError('non-JSON constant')

    obj = json.loads(data.decode('utf-8'), object_pairs_hook=unique, parse_constant=constant)
    if not isinstance(obj, dict):
        raise ValueError('expected a Bellman request object')
    if target == 'serde':
        return b'HSJVAL01'+pack('<QQ', 1, len(data))+data
    return b'HBLPAR01'+pack('<7Q', 1, len(data), 0, 0, 0, 0, 0)+data


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('target', choices=('serde', 'params'))
    target = cli.parse_args().target
    try:
        raw = frame(sys.stdin.buffer.read(8388609), target)
    except (ValueError, RecursionError) as exc:
        cli.error(str(exc))
    sys.stdout.buffer.write(raw)
