"""Freeze exact original inputs and native workspace-derived function ranges."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))
from tools.generate_hia_selfhost import function_names, FBASE, FSTRIDE
from tools.hia_selfhost_line_scan import parent_program
from tools.profile_hia_selfhost_flat import COMPILER_SHA, OBSERVER_SHA


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def prepare(native, compiler, observer, output):
    native, output = Path(native).resolve(), Path(output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    parent_program()
    compiler_bytes, observer_bytes = Path(compiler).read_bytes(), Path(observer).read_bytes()
    if sha256(compiler_bytes).hexdigest() != COMPILER_SHA or sha256(observer_bytes).hexdigest() != OBSERVER_SHA:
        raise ValueError('profile original compiler or observer differs')
    registration = json.loads((native / 'REGISTRATION.json').read_bytes())
    result = json.loads((native / 'RESULT.json').read_bytes())
    if not result['passed'] or result['case_count'] != registration['case_count']:
        raise ValueError('complete original differential qualification is absent')
    selected = {}
    for case, label in (('selfhost', 'original-selfhost'), ('renamed', 'original-full-renamed-selfhost')):
        indices = [i for i, row in enumerate(registration['cases']) if label in row['labels']]
        if len(indices) != 1:
            raise ValueError('profile original source label is missing or ambiguous')
        index = indices[0]
        source = (native / ('case-' + str(index) + '.source')).read_bytes()
        if pin(source) != registration['cases'][index]['source']:
            raise ValueError('complete original source differs')
        response = zlib.decompress((native / (str(index) + '-original-wrapper-original.stdout.zlib')).read_bytes())
        if (len(response) != 24 + len(source) + 2 * (1 << 20) or response[:8] != b'HIAOBR02'
                or struct.unpack_from('<Q', response, 8)[0] != len(compiler_bytes)
                or response[24:24+len(source)] != source
                or response[24+len(source):24+len(source)+len(compiler_bytes)] != compiler_bytes):
            raise ValueError('complete original native response differs')
        selected[case + '.source'] = source
        selected[case + '.expected'] = response
    response, source = selected['selfhost.expected'], selected['selfhost.source']
    workspace = response[24+len(source)+(1 << 20):]
    starts = [struct.unpack_from('<Q', workspace, FBASE + i * FSTRIDE)[0] for i in range(127)]
    spellings = list(function_names())
    if len(spellings) != 127 or not 0 < starts[0] or not all(a < b for a, b in zip(starts, starts[1:])) or starts[-1] >= len(compiler_bytes):
        raise ValueError('native function offsets are not a complete ordered compiler map')
    mapping = {'schema': 'hepta.hia.original-b3-function-map.v1', 'compiler_sha256': COMPILER_SHA,
        'compiler_bytes': len(compiler_bytes), 'source_sha256': sha256(source).hexdigest(),
        'complete_native_observation_sha256': sha256(response).hexdigest(), 'FBASE': FBASE, 'FSTRIDE': FSTRIDE,
        'functions': [{'index': i, 'name': spellings[i], 'start': at, 'end': starts[i+1] if i < 126 else len(compiler_bytes),
                       'prefix_hex': compiler_bytes[at:at+32].hex()} for i, at in enumerate(starts)]}
    selected['FUNCTION-MAP.json'] = (json.dumps(mapping, indent=2, sort_keys=True) + '\n').encode()
    selected['B3.flat'] = compiler_bytes
    selected['native-observer.elf'] = observer_bytes
    for name, raw in selected.items():
        path = output / name
        path.write_bytes(raw)
        path.chmod(0o500 if name == 'native-observer.elf' else 0o400)
        if path.read_bytes() != raw:
            raise ValueError('complete frozen profile input readback differs')
    manifest = {'schema': 'hepta.hia.original-b3-profile-inputs.v1',
                'files': {name: pin(raw) for name, raw in selected.items()}}
    raw = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
    (output / 'CAPTURE.json').write_bytes(raw)
    return pin(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--observer', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.native, args.compiler, args.observer, args.output), sort_keys=True))


if __name__ == '__main__':
    main()
