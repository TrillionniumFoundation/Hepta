"""Exercise one private, relocatable HIASET01 Python Worker with the pinned native v2 helpers."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import stat
import struct
import subprocess
import sys
import zipfile

# Exact independently compared x86-64 binaries from the 33c3a026 release-collection sources.
PACK = '7f8435e4aba77cdb2b97c9a871e43ab9e964f6eb6a304caaf2b9b5f6da0eeded'
INSTALL = 'ec0ed37bda9d27dfdd483a5a0cb36e70559c2e3bc907e9edc166e48f9c89f295'
CATALOG = 'e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def put(path, data, mode=0o400):
    with path.open('xb') as stream:
        stream.write(data)
    path.chmod(mode)


def captured(path, pin, root):
    require(path.is_absolute() and path == path.resolve(strict=True) and root in path.parents
            and path.is_file() and path.stat().st_nlink == 1, 'input location')
    data = path.read_bytes()
    require(digest(data) == pin, 'input pin')
    return data


def leaf(name):
    require(isinstance(name, str) and name not in ('', '.', '..') and name == Path(name).name
            and name.isascii() and len(name) < 128
            and all(c.isalnum() or c in '_.-' for c in name), 'member name')
    return name


def collect(root, work, bundle_hash, wheel_hash):
    """Keep all image and individual manifest bytes. Rebind only the three aggregate indexes."""
    from tools.hia_worker_native_build import IMAGES
    wheel, = (work / 'operator/wheel-case/wheels').glob('*.whl')
    files = {leaf(wheel.name): captured(wheel, wheel_hash, work),
             'HIA_AGENT_NATIVE_TOOL_CATALOG.json': captured(
                 root / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json', CATALOG, root)}
    bundle = json.loads(captured(work / 'operator/report/worker-bundle.json', bundle_hash, work))
    require(bundle['schema'] == 'hepta.hia.native-helpers.v2', 'operator schema')
    report_path = Path(bundle['report_bundle'])
    report = json.loads(captured(report_path, bundle['report_bundle_sha256'], work))
    helpers = json.loads(captured(Path(bundle['helpers_bundle']), bundle['helpers_bundle_sha256'], work))

    def add(kind, path, pin):
        raw = captured(path, pin, work)
        record = json.loads(raw)
        image = leaf(record['image_path'])
        manifest = leaf(kind + '.json')
        require(manifest not in files and image not in files and image != manifest, 'duplicate member')
        if kind != 'worker_request':
            require(record['image_sha256'] == IMAGES[kind], 'producer digest')
        files[manifest] = raw
        files[image] = captured(path.parent / image, record['image_sha256'], work)
        return manifest

    entries = helpers['helpers']
    expected = (set(IMAGES) - {'worker_report', 'json_wire'}) | {'worker_request'}
    require(len(entries) == len(expected) == 10
            and {item['selector'] for item in entries} == {
                'HEPTA_HIA_' + kind.upper() + '_MANIFEST' for kind in expected}, 'helper selectors')
    for item in entries:
        kind = item['selector'].removeprefix('HEPTA_HIA_').removesuffix('_MANIFEST').lower()
        item['manifest_path'] = add(kind, Path(item['manifest_path']), item['manifest_sha256'])
    for label, kind in [('policy', 'worker_report'), ('wire', 'json_wire')]:
        key = label + '_manifest'
        report[key] = add(kind, report_path.parent / report[key], report[key + '_sha256'])
    for key, value in [('helpers_bundle', helpers), ('report_bundle', report)]:
        name = key + '.json'
        files[name] = encode(value)
        bundle[key] = name
        bundle[key + '_sha256'] = digest(files[name])
    files['worker-bundle.json'] = encode(bundle)
    require(len(files) == 29, 'complete collection')
    return files, wheel.name


def transport(area, files, tools):
    """Use only the two admitted programs to create, install, attest and repack."""
    stage, depot = area / 'stage', area / 'depot'
    for folder in (stage, depot):
        folder.mkdir(mode=0o700)
    for k, v in files.items():
        put(stage / leaf(k), v)
    builder, installer = area / 'pack', area / 'install'
    for binary, name, pin in [(builder, 'hia-directory-release-set', PACK),
                               (installer, 'hia-release-set', INSTALL)]:
        put(binary, captured(tools / name, pin, tools), 0o500)

    def execute(executable, args, data=b'', wanted=0):
        p = subprocess.run([executable, *args], cwd=area, env={'PATH': ''}, input=data,
                           capture_output=True, timeout=30)
        require(p.returncode == wanted, 'transport exit ' + str(p.returncode))
        return p.stdout, p.stderr

    raw, error = execute(builder, [stage])
    pin = digest(raw)
    require(raw[:8] == b'HIASET01' and error == (pin + '\n').encode()
            and struct.unpack_from('<Q', raw, 24)[0] == len(files), 'collection identity')
    put(area / 'worker.hiapack', raw)
    target = depot / pin
    inventory = b''.join(bytes([len(k)]) + k.encode() + sha256(v).digest() for k, v in sorted(files.items()))
    trailer = struct.pack('<Q', len(raw)) + b'HIAATT01'
    receipts = {}
    for op in ('install', 'verify', 'attest'):
        data = raw + inventory + trailer if op == 'attest' else raw
        answer, err = execute(installer, [op, depot, pin], data)
        row = json.loads(answer)
        require(not err and row['files'] == len(files) and row['sha256'] == pin and row['volumes'] == 1
                and row['published'] == (op == 'install'), 'transport response')
        receipts[op] = row
    require(receipts['attest']['source_attested'], 'missing source attest')
    changed = inventory[:-1] + bytes([inventory[-1] ^ 1])
    refusal, _ = execute(installer, ['attest', depot, pin], raw + changed + trailer, 11)
    require(not refusal and execute(builder, [target]) == (raw, error), 'changed inventory or repack')
    return target, receipts


def replay(area, depot, wheel_name, files):
    from hepta.hia_agent_contract import installation_manifest
    from hepta.hia_agent_store import wire
    from tools.hia_agent_native_qualification import Session, ToolClient, scripted_loop
    installed = area / 'installed'
    installed.mkdir(mode=0o700)
    archive = (depot / wheel_name).read_bytes()
    require(archive == files[wheel_name], 'wheel drift')
    with zipfile.ZipFile(BytesIO(archive)) as wheel:
        for name in wheel.namelist():
            path = PurePosixPath(name)
            require(not path.is_absolute() and '..' not in path.parts and str(path) == name, 'wheel member')
            dst = installed / path
            dst.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            put(dst, wheel.read(name))
    bundle = depot / 'worker-bundle.json'
    bundle_hash = digest(files[bundle.name])
    cmd = [sys.executable, '-B', '-E', '-s', '-m', 'hepta.hia_agent_worker', '--native-helpers-manifest',
           str(bundle), '--expected-native-helpers-sha256', bundle_hash]
    state = area / 'state'
    env = {'PATH': '/usr/bin:/bin', 'HOME': str(area), 'TMPDIR': str(area), 'LANG': 'C.UTF-8', 'TZ': 'UTC'}
    reports = []

    def run(args, data=b''):
        p = subprocess.run([*cmd, *args], cwd=installed, env=env, input=data, capture_output=True, timeout=120)
        require(not p.returncode and not p.stderr, 'Worker transport')
        return json.loads(p.stdout)

    identity = run(['--installation-manifest'])
    require(identity == {**installation_manifest(), 'native_helpers_sha256': bundle_hash}
            and identity['catalog_sha256'] == CATALOG,
            'installed identities')
    common = ['--request-json-stdin', '--state-root', str(state)]
    for key in ('catalog', 'worker', 'backend'):
        common += ['--expected-' + key + '-sha256', identity[key + '_sha256']]
    profile = digest(wire({'schema': 'private-worker-collection.v1', 'identities': identity,
                           'state_root': str(state)}))

    def call(tool, arguments):
        request = dict(schema='hia-agent-worker-request-v1', tool=tool, arguments=arguments,
                       profile_sha256=profile, catalog_sha256=CATALOG)
        request['request_sha256'] = digest(wire(request))
        reply = run(common, wire(request))
        require(reply['complete'] is True and reply['schema'] == 'hia-agent-worker-report-v1'
                and all(reply[k] == identity[k] for k in identity)
                and all(reply[k] == request[k] for k in ('request_sha256', 'profile_sha256', 'tool')),
                'report binding')
        reports.append((tool, reply['response']['status'], digest(wire(reply))))
        return reply['response']

    client = ToolClient(call, catalog_path=depot / 'HIA_AGENT_NATIVE_TOOL_CATALOG.json')
    result = scripted_loop(Session(client), source_format='hia-asm.v2')
    counts = Counter(row[0] for row in reports)
    require(set(counts) == set(client.tools) and len(counts) == 12 and len(reports) == 42
            and sum(row[1] == 'rejected' for row in reports) == 1
            and result['stale_adoption']['error']['code'] == 'E_HIA_GENERATION_STALE'
            and result['slot_status']['current'] == {'generation': '0', 'epoch': '2'}
            and result['slot_status']['active_artifact'] == result['baseline_build']['native_artifact']
            and result['evaluation']['outcome'] == 'improved', 'scripted coverage')
    require(run(['--installation-manifest']) == identity
            and identity == {**installation_manifest(), 'native_helpers_sha256': bundle_hash},
            'changed installation')
    with zipfile.ZipFile(BytesIO(archive)) as wheel:
        require(all((installed / name).read_bytes() == wheel.read(name) for name in wheel.namelist()),
                'changed wheel')
    return dict(identity=identity, requests=len(reports), counts=counts, report_sha256=digest(wire(reports)),
                outcome='improved', stale_adoption='E_HIA_GENERATION_STALE', baseline_restored=True,
                artifacts={key: result[key + '_build']['native_artifact']['sha256']
                           for key in ('baseline', 'candidate')})


def check(depot, files):
    require({p.name for p in depot.iterdir()} == set(files), 'installed inventory')
    for name, data in files.items():
        path = depot / name
        require(captured(path, digest(data), depot) == data
                and stat.S_IMODE(path.stat().st_mode) == 0o400, 'installed file')


def main(args):
    os.umask(0o077)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, 'use -I -B')
    root, area = args.root, args.output
    for p in (root, args.work, args.tools, area):
        require(p.is_absolute() and p == p.resolve(), 'canonical paths')
    require(all(p not in area.parents and p != area for p in (root, args.work, args.tools)), 'private output')
    sys.path.insert(0, str(root))
    files, name = collect(root, args.work, args.bundle_sha256, args.wheel_sha256)
    area.mkdir(mode=0o700)
    depot, receipts = transport(area, files, args.tools)
    check(depot, files)
    result = replay(area, depot, name, files)
    check(depot, files)
    require((files, name) == collect(root, args.work, args.bundle_sha256, args.wheel_sha256),
            'changed source inventory')
    result.update(schema='hepta.audit.private-worker-collection.v1', driver=digest(Path(__file__).read_bytes()),
                  receipts=receipts, inputs={k: digest(v) for k, v in files.items()}, repacked_equal=True,
                  altered_inventory_refused=True, original_bundle=args.bundle_sha256,
                  wheel=args.wheel_sha256, production_activated=False, selected_release_subject=False,
                  runtime_transport_exercised=False, native_only=False)
    put(area / 'summary.json', encode(result))
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for field in ('root', 'work', 'tools', 'output'):
        parser.add_argument('--' + field, type=Path, required=True)
    for field in ('bundle-sha256', 'wheel-sha256'):
        parser.add_argument('--' + field, required=True)
    main(parser.parse_args())
