"""Rebuild the current command dispatcher with its existing HIA wheel policy.

This is a source/custody controller, not a replacement implementation of the
dispatch policy. Every pin substitution, layout transformation, source
compilation, compression and ELF emission runs in the original HIA owners.
The ordinary dispatcher must first be reproduced byte for byte. The separate
Python public import/object API is outside this component's qualification.
"""
from pathlib import Path
import argparse, hashlib, json, os, struct, sys, time, traceback


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(path):
    h = hashlib.sha256()
    size = 0
    with path.open('rb') as stream:
        while body := stream.read(1 << 20):
            h.update(body)
            size += len(body)
    return {'bytes': size, 'sha256': h.hexdigest()}


def build(source, package, package_sha, compiler, compiler_sha, cold, cold_sha, output, *, release_format="package"):
    from tools import build_hia_core_static as core_static
    from tools.build_hia_core_edit import DISPATCH, SELFHOST_ENTRY, DISPATCH_ROLES
    from tools.build_hia_source_build import _run_captured, _named_source_request, _compiled_sources
    from tools.build_hia_native_store_release import NativeReleaseSources
    from tools.generate_hia_source_release_cold_admit import native_authority_contract, CONTRACT_PATH, _object

    if release_format not in ("package", "collection"):
        raise ValueError("unsupported native wheel release format")
    if release_format == "collection" and not __debug__:
        raise ValueError("collection dispatch qualification requires enabled original custody assertions")
    assert core_static.ROOT == source
    assert pin(package)['sha256'] == package_sha
    assert pin(compiler)['sha256'] == compiler_sha
    assert pin(cold)['sha256'] == cold_sha
    original_pins = {str(path): pin(path) for path in (package, compiler, cold)}
    def read_native_sources():
        contract = native_authority_contract(source, source/'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')
        raw = (source/CONTRACT_PATH).read_bytes()
        assert json.loads(raw, object_pairs_hook=_object) == contract
        sources = {**contract['source_identity']['files'], CONTRACT_PATH: digest(raw)}
        if release_format == "package":
            assert len(sources) == 1617 and not any(name.endswith('.py') for name in sources)
        else:
            # The complete current authority, not a historical fixed count.
            # native_authority_contract above recomputes every admitted pin.
            required_collection = {
                "examples/hia_bootstrap/release_stage_collection.hiastd",
                "examples/hia_bootstrap/native_wheel_collection.hepta",
                "examples/hia_bootstrap/native_wheel_collection_packer.hepta",
                "tools/hia_native_wheel_collection_syscalls.S",
            }
            if not required_collection <= sources.keys() or any(
                    name.endswith((".py", ".pyc", ".pyo", ".pth")) for name in sources):
                raise ValueError("collection wheel native source closure differs")
        return sources, raw
    admitted, contract_raw = read_native_sources()
    cold_raw = cold.read_bytes()
    assert json.loads(cold_raw, object_pairs_hook=_object)['source_manifest'] == admitted
    required = {*DISPATCH_ROLES, 'hia-selfhost-component', 'hia-source-build', 'hia', 'hia-release-cold-admit'}
    members = {}
    inventory = []
    if release_format == "package":
        with package.open('rb') as stream:
            magic, count, flags = struct.unpack('<8sQQ', stream.read(24))
            assert magic in (b'HIAREL01', b'HIAREL02') and 0 < count <= 384 and flags == 0
            extended = count > 256 or original_pins[str(package)]['bytes'] > 128 << 20
            assert (magic == b'HIAREL02') == extended
            for _ in range(count):
                name_size, mode, size = struct.unpack('<QQQ', stream.read(24))
                assert 0 < name_size <= 127 and mode in (0o400, 0o500)
                name = stream.read(name_size).decode('ascii')
                raw = stream.read(size)
                assert len(raw) == size and name not in {r['name'] for r in inventory}
                inventory.append({'name': name, 'mode': mode, 'bytes': size, 'sha256': digest(raw)})
                if name in required:
                    assert mode == 0o500 and raw.startswith(b'\x7fELF\x02\x01\x01')
                    members[name] = raw
            assert stream.read() == b'' and set(members) == required
    else:
        from tools.hia_native_cold_chain import collection_members
        package_raw = package.read_bytes()
        descriptions, collection_details = collection_members(package_raw, package_sha)
        for name, entry in descriptions.items():
            inventory.append({"name":name, "mode":entry["mode"], "bytes":entry["bytes"],
                              "sha256":entry["sha256"]})
            if name in required:
                data = package_raw[entry["offset"]:entry["offset"]+entry["bytes"]]
                if entry["mode"] != 0o500 or not data.startswith(b"\x7fELF\x02\x01\x01"):
                    raise ValueError("collection dispatcher role is not a native executable: " + name)
                members[name] = data
        del package_raw
        if set(members) != required:
            raise ValueError("collection release omits required native dispatcher roles")
    assert [r['name'] for r in inventory] == sorted(r['name'] for r in inventory)

    output.mkdir(mode=0o700, exist_ok=False)
    calls = output / 'calls'
    calls.mkdir(mode=0o700)
    objects = output / 'programs'
    objects.mkdir(mode=0o700)
    sources_dir = output / 'sources'
    sources_dir.mkdir(mode=0o700)
    report = {'schema': 'hepta.native-wheel-dispatch-qualification.v1', 'passed': False,
              'scope': 'existing HIA wheel layout for source-bound native command dispatcher',
              'release_format': release_format,
              'phase': 'source-captured-awaiting-native-admission', 'input_pins': original_pins,
              'source_manifest': admitted, 'release_inventory': inventory,
              'calls': [], 'captured_sources': {},
              'whole_native_delivery_qualified': False, 'python_import_api_replaced': False}

    def save():
        pending = output / 'report.pending'
        with pending.open('w') as stream:
            json.dump(report, stream, indent=2, sort_keys=True)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(pending, output / 'report.json')

    def preserve(path, raw):
        if path.exists():
            assert path.read_bytes() == raw
        else:
            with path.open('xb') as stream:
                stream.write(raw)

    def call(program, operation, wire, *, expect_reject=False):
        number = len(report['calls'])
        label = f'{number:04d}'
        program_sha = digest(program)
        preserve(objects / program_sha, program)
        preserve(calls / (label + '.input'), wire)
        row = {'number': number, 'operation': operation, 'program_sha256': program_sha,
               'input': {'bytes': len(wire), 'sha256': digest(wire)}}
        report['calls'].append(row)
        save()
        start = time.monotonic_ns()
        result = _run_captured(program, operation, wire, output)
        preserve(calls / (label + '.stdout'), result.stdout)
        preserve(calls / (label + '.stderr'), result.stderr)
        row.update(returncode=result.returncode, wall_ns=time.monotonic_ns()-start,
                   stdout={'bytes': len(result.stdout), 'sha256': digest(result.stdout)},
                   stderr={'bytes': len(result.stderr), 'sha256': digest(result.stderr)})
        save()
        if expect_reject:
            assert result.returncode == 16 and result.stderr == b'' and result.stdout == b'', row
        else:
            assert result.returncode == 0 and result.stderr == b'' and result.stdout, row
        return result.stdout

    def capture(named):
        result = {}
        for name, relative in named.items():
            path = 'examples/hia_bootstrap/' + relative
            raw = (source / path).read_bytes()
            assert digest(raw) == admitted[path], path
            preserve(sources_dir / digest(raw), raw)
            report['captured_sources'][path] = {'bytes': len(raw), 'sha256': digest(raw)}
            result[name] = raw
        return result

    seed = members['hia-source-build']

    def compile_sources(named):
        captured = capture(named)
        wire = call(seed, 'sources', _named_source_request(captured))
        return wire, _compiled_sources(wire, captured), captured

    save()
    try:
        # Use the original native-v2 gate from the qualified release. The old
        # Python builder admits only hosted-v1 receipts and remains unchanged.
        inventory_wire = b'HIASPI01' + struct.pack('<Q', len(admitted)) + b''.join(
            struct.pack('<Q', len(name.encode('ascii'))) + bytes.fromhex(sha) + name.encode('ascii')
            for name, sha in sorted(admitted.items()))
        prefix = b'HIACLD01' + struct.pack('<3Q', len(cold_raw), len(inventory_wire), len(contract_raw))
        cold_wire = prefix + bytes.fromhex(compiler_sha) + cold_raw + inventory_wire + contract_raw
        admission = call(members['hia-release-cold-admit'], 'build', cold_wire)
        assert admission == b'HIAADC01' + bytes.fromhex(compiler_sha) + struct.pack('<Q', len(admitted))
        wrong_compiler = bytearray(cold_wire)
        wrong_compiler[32] ^= 1
        call(members['hia-release-cold-admit'], 'build', bytes(wrong_compiler), expect_reject=True)
        wrong_source = bytearray(cold_wire)
        wrong_source[64 + len(cold_raw) + 24] ^= 1
        call(members['hia-release-cold-admit'], 'build', bytes(wrong_source), expect_reject=True)
        report.update(phase='native-cold-admitted', exact_native_v2_cold_admitted=True,
                      original_180_plus_3_gate_unchanged=True, negative_admission_controls=2,
                      native_admission_program={'bytes': len(members['hia-release-cold-admit']),
                                                'sha256': digest(members['hia-release-cold-admit'])})
        save()
        native_sources = NativeReleaseSources(seed, compile_sources, capture, call)
        native_tools = seed, native_sources, call
        # Bind the supplied seed to this very compiler, not just its ELF header.
        rebuilt = call(seed, 'compile', capture({'selfhost': 'selfhost.hepta'})['selfhost'])
        assert rebuilt == compiler.read_bytes()
        report['source_seed_reproduces_current_B3'] = True
        roles = {name: members[name] for name in DISPATCH_ROLES}
        pin_owner = core_static.policy_builder(native_tools, 'source_core_pin.hepta', 'source_build_packer.hepta')
        dispatch_raw = capture({'dispatch': DISPATCH.removeprefix('examples/hia_bootstrap/')})['dispatch']
        selfhost_raw = capture({'selfhost': SELFHOST_ENTRY.removeprefix('examples/hia_bootstrap/')})['selfhost']
        overrides = {
            DISPATCH: core_static.bound_source(native_tools, pin_owner, 1, dispatch_raw, roles),
            SELFHOST_ENTRY: core_static.bound_source(native_tools, pin_owner, 2, selfhost_raw,
                                                    {'hia-selfhost-component': members['hia-selfhost-component']}),
        }
        for path, raw in overrides.items():
            preserve(output / ('ordinary-' + Path(path).name), raw)
        codec = core_static.ReleaseCodec(native_tools)
        ordinary = core_static.build_products(native_tools, admitted, overrides=overrides, compressor=codec)
        ordinary_binary, ordinary_details = ordinary['hia']
        preserve(output / 'hia-ordinary-rebuilt', ordinary_binary)
        assert ordinary_binary == members['hia'], 'native ordinary dispatch did not reproduce original release bytes'
        report.update(phase='ordinary-reproduced', ordinary_dispatch={'bytes': len(ordinary_binary), 'sha256': digest(ordinary_binary)},
                      ordinary_reproduced_equal=True, ordinary_details=ordinary_details)
        save()
        layout_owner = core_static.policy_builder(native_tools, 'source_wheel_layout.hepta', 'source_build_packer.hepta')
        transformed = {}
        for mode, path in enumerate((DISPATCH, SELFHOST_ENTRY), 1):
            wire = struct.pack('<8sQ', b'HIAWPER1', mode) + overrides[path]
            transformed[path] = call(layout_owner, 'build', wire)
            assert transformed[path] != overrides[path]
            preserve(output / ('wheel-' + Path(path).name), transformed[path])
        wheel = core_static.build_products(native_tools, admitted, overrides=transformed, compressor=codec)
        binary, details = wheel['hia']
        assert binary != ordinary_binary and binary.startswith(b'\x7fELF\x02\x01\x01')
        preserve(output / 'hia-wheel', binary)
        (output / 'hia-wheel').chmod(0o500)
        assert read_native_sources() == (admitted, contract_raw)
        assert {str(path): pin(path) for path in (package, compiler, cold)} == original_pins
        report.update(phase='completed', passed=True,
                      wheel_dispatch={'bytes': len(binary), 'sha256': digest(binary)},
                      wheel_details=details, role_sha256={name: digest(raw) for name, raw in sorted(roles.items())},
                      only_dispatcher_changed=True, original_source_and_release_unchanged=True,
                      selfhost_component_sha256=digest(members['hia-selfhost-component']))
        print(json.dumps({'passed': True, 'ordinary': report['ordinary_dispatch'],
                          'wheel': report['wheel_dispatch'], 'calls': len(report['calls'])}), flush=True)
    except BaseException:
        report.update(phase='failed', error=traceback.format_exc())
        raise
    finally:
        save()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'package', 'compiler', 'cold', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('package-sha', 'compiler-sha', 'cold-sha'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--release-format', choices=('package','collection'), default='package')
    args = parser.parse_args()
    build(args.source.resolve(), args.package, args.package_sha, args.compiler,
          args.compiler_sha, args.cold, args.cold_sha, args.output, release_format=args.release_format)
