"""Bind static and linked Core policies to their explicit current source headers."""
from __future__ import annotations
import argparse
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = 'examples/hia_bootstrap/source_core_application.hepta'
LINK_POLICY = 'examples/hia_bootstrap/source_core_edit_link.hepta'
CORE = 'examples/hia_bootstrap/core_admission.hepta'
STREAM = 'examples/hia_bootstrap/sha256_stream.hepta'
ORIGINAL_BYTES = 287043
ORIGINAL_SHA256 = 'e8532b7bc28524c179e317a63900fb9a19fa28f6874dbc0f48f4467b485ebaa2'
CURRENT_SHA256 = '75e7baafed090e463ce3e512160b1354ab90c9293fde314bd1efd6303364166e'
LINK_ORIGINAL_BYTES = 375715
LINK_ORIGINAL_SHA256 = '713a53302794f7be63d2a141061d3542d2b6b2f95ac80b06073ad9726946a949'
LINK_CURRENT_SHA256 = '191b0cc31bd4920f3079828b9541d1ffe2a8203357d5fe2f3fc087c157145963'
HEADER = b'hia-asm.v1 hepta.hia.program.v8 core_admission\n'
STREAM_HEADER = b'hia-asm.v1 hepta.hia.program.v8 sha256_stream\n'
PREVIOUS_WORD = 2322017024661877351
CURRENT_WORD = 2321735549685166695
STATIC_SITES = (('f32', 'v33'),)
LINK_SITES = (('source_header_2', 'v225'), ('source_header_6', 'v126'),
              ('source_header_8', 'v105'))

def details(linked):
    if type(linked) is not bool:
        raise ValueError('explicit static or linked Core policy selection required')
    if linked:
        return LINK_SITES, LINK_ORIGINAL_BYTES, LINK_ORIGINAL_SHA256, LINK_CURRENT_SHA256
    return STATIC_SITES, ORIGINAL_BYTES, ORIGINAL_SHA256, CURRENT_SHA256

def replace_words(source, before, after, *, linked=False):
    sites, *_ = details(linked)
    for function, value in sites:
        begin = source.index(b'\nfn ' + function.encode('ascii') + b'(')
        end = source.index(b'\nfn ', begin + 1)
        body = source[begin:end]
        def literal(word):
            return b'  ' + value.encode('ascii') + b':u64 = const() {"value":' + str(word).encode('ascii') + b'}'
        old, new = literal(before), literal(after)
        if body.count(old) != 1:
            raise ValueError('the explicit ' + function + '/' + value + ' header predicate changed')
        source = source[:begin] + body.replace(old, new) + source[end:]
    return source

def original_source(source, *, linked=False):
    _, size, previous, current = details(linked)
    if type(source) is not bytes or len(source) != size:
        raise ValueError('complete original selected Core policy required')
    digest = sha256(source).hexdigest()
    if digest == current:
        source = replace_words(source, CURRENT_WORD, PREVIOUS_WORD, linked=linked)
    elif digest != previous:
        raise ValueError('Core policy changed outside its declared header bindings')
    if sha256(source).hexdigest() != previous:
        raise ValueError('inverse Core policy bindings differ')
    return source

def bind(source, core, *, linked=False, stream=None):
    from hepta.hia_agent_assembly import assemble_program
    _, _, _, current = details(linked)
    selected = [(core, HEADER, 'core_admission')]
    if linked:
        selected.append((stream, STREAM_HEADER, 'sha256_stream'))
    elif stream is not None:
        raise ValueError('static policy has no stream input')
    for raw, header, module in selected:
        if type(raw) is not bytes or not raw.startswith(header):
            raise ValueError('the actual explicit v8 ' + module + ' input is required')
        checked = assemble_program(raw).as_dict()
        if checked['schema'] != 'hepta.hia.program.v8' or checked['module'] != module:
            raise ValueError('source schema or module differs from its explicit header')
        if int.from_bytes(header[24:32], 'little') != CURRENT_WORD:
            raise ValueError('explicit current source header word differs')
    result = replace_words(original_source(source, linked=linked),
                           PREVIOUS_WORD, CURRENT_WORD, linked=linked)
    if sha256(result).hexdigest() != current:
        raise ValueError('complete bound Core policy differs')
    return result

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    core, stream = (ROOT / CORE).read_bytes(), (ROOT / STREAM).read_bytes()
    selected = []
    for name, linked in ((POLICY, False), (LINK_POLICY, True)):
        path = ROOT / name
        original = path.read_bytes()
        result = bind(original, core, linked=linked, stream=stream if linked else None)
        if args.check and original != result:
            raise ValueError('Core policy header bindings are stale: ' + name)
        selected.append((path, result))
    if not args.check:
        for path, result in selected:
            path.write_bytes(result)
    for path, result in selected:
        print('current Core header bindings', path.relative_to(ROOT).as_posix(), sha256(result).hexdigest())

if __name__ == '__main__':
    main()
