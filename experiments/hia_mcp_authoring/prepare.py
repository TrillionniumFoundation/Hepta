"""Negotiate assembly text for a specific HIA manifest and client surface. No tool dispatch."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import canonicalize_assembly, MAX_SOURCE_BYTES

CATALOG = ROOT / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'
ASSEMBLY = ('hia-asm.v1', 'hia-asm.v2')


def require(ok, label):
    if not ok:
        raise ValueError(label)


def bounded(path, limit):
    with path.open('rb') as src:
        data = src.read(limit + 1)
    require(0 < len(data) <= limit, 'input size')
    return data


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), 'duplicate discovery field')
    return result


def strings(items):
    require(type(items) is list and items and all(type(x) is str and x for x in items),
            'expected advertised names')
    require(len(set(items)) == len(items), 'duplicate advertised name')
    return set(items)


def prepare(source, manifest, expected, client_formats, wire):
    require(type(manifest) is bytes and sha256(manifest).hexdigest() == expected, 'manifest identity')
    info = json.loads(manifest, object_pairs_hook=unique)
    catalog = CATALOG.read_bytes()
    pin = sha256(catalog).hexdigest()
    require(info['catalog_sha256'] == info['resources']['tool_catalog']['sha256']
            == info['installation']['catalog_sha256'] == pin, 'different tool catalog')
    candidate, = (t for t in json.loads(catalog)['tools'] if t['name'] == 'hia_candidate')
    choices = candidate['inputSchema']['properties']['change']['oneOf']
    imp, = (x['properties'] for x in choices if x['properties']['kind']['const'] == 'import')
    frontend = info['selected_capabilities']['frontend']
    allowed = (strings(imp['format']['enum']) & strings(client_formats) &
               strings(frontend['source_formats']) & set(ASSEMBLY))
    require(wire in allowed, 'wire format outside client, service and catalog intersection')
    change = canonicalize_assembly(source, include_provenance=True)
    require(change['core_schema'] in strings(frontend['assembly_core_schemas']), 'Core schema unavailable')
    require(change['canonical_core_bytes_equal'] is True and change['implicit_core_version_upgrade'] is False,
            'Core changed')
    if wire == change['source_header']:
        text = source.decode('utf-8')
    else:
        require(wire == frontend['canonical_assembly_format'] == change['canonical_header']
                and change['source_header'] == 'hia-asm.v2', 'only explicit v2 to canonical v1 supported')
        text = change['source']
    return dict(schema='hepta.experiment.hia-assembly-wire.v1', manifest_sha256=expected,
                catalog_sha256=pin, available_assembly=sorted(allowed), wire_format=wire,
                wire_source=text, wire_sha256=sha256(text.encode()).hexdigest(),
                source_sha256=change['source_sha256'], core_sha256=change['core_sha256'],
                core_schema=change['core_schema'], source_format=change['source_header'],
                normalization_provenance=change['normalization_provenance'],
                target_executed=False, submitted=False)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--client-format', action='append', required=True)
    parser.add_argument('--wire', choices=ASSEMBLY, required=True)
    args = parser.parse_args()
    try:
        result = prepare(bounded(args.source, MAX_SOURCE_BYTES), bounded(args.manifest, 1 << 20),
                         args.manifest_sha256, args.client_format, args.wire)
    except (KeyError, ValueError, TypeError, OSError, RecursionError) as exc:
        print(json.dumps({'status': 'refused', 'error': str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
