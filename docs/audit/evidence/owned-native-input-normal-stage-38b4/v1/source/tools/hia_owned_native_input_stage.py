"""Optional normal owned-input stage after an unchanged completed native chain.

This is a normal source/export/install/rebuild consumer, not a diagnostic entry
fixture. It does not create a namespace or change system security policy.
Its receipt keeps origin-unavailability and isolated-independence unqualified.
"""
from pathlib import Path
from hashlib import sha256
import json
import os
import re
import stat
import sys
import traceback

from tools import hia_native_cold_chain as chain
from tools.hia_owned_native_input_inventory import (
    bind_inventory, CONTROL_PATHS, MAX_FILE, MAX_PACKAGE, pin, require,
)

PROFILE = 'owned-native-inputs-v1'
MANIFEST = 'installation.json'

def _json(raw):
    return chain.read_json(raw)

def _encode(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()

def _physical(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid,
            value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns)

def _capture(path, maximum=MAX_FILE, *, mode=None, single_link=True):
    path = Path(path)
    before = path.lstat()
    raw = chain.regular(path, maximum, single_link=single_link, mode=mode)
    after = path.lstat()
    require(_physical(before) == _physical(after), 'input identity changed: ' + str(path))
    return raw, dict(path=str(path), physical=list(_physical(after)), **pin(raw))

def _write(path, raw, mode=0o400):
    require(type(raw) is bytes, 'immutable transport bytes required')
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(not any(p.is_symlink() for p in (path, *path.parents)), 'transport path is a symlink')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fchmod(stream.fileno(), mode)
        os.fsync(stream.fileno())
    require(_capture(path, max(MAX_FILE, len(raw)), mode=mode)[0] == raw,
            'complete transport readback differs')

def _snapshot(root, expected, manifest_raw):
    files, directories, errors = {}, {}, {}
    def failed(error):
        errors[str(error.filename)] = repr(error)
    actual = []
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=failed):
        directory_path = Path(directory)
        try:
            value = directory_path.lstat()
            require(stat.S_ISDIR(value.st_mode) and value.st_uid == os.geteuid()
                    and not stat.S_IMODE(value.st_mode) & 0o022,
                    'owned directory identity or permissions differ')
            directories[directory_path.relative_to(root).as_posix()] = list(_physical(value))
        except BaseException:
            errors[str(directory_path)] = traceback.format_exc()
        for name in list(dirs):
            path = Path(directory) / name
            try:
                value = path.lstat()
                require(stat.S_ISDIR(value.st_mode) and value.st_uid == os.geteuid(),
                        'owned directory differs')
            except BaseException:
                errors[str(path)] = traceback.format_exc()
                dirs.remove(name)
        actual.extend((Path(directory) / name).relative_to(root).as_posix() for name in names)
    wanted = {**expected, MANIFEST: dict(mode=0o400, **pin(manifest_raw))}
    for name in sorted(set(actual) | set(wanted)):
        try:
            require(name in wanted, 'unexpected owned file: ' + name)
            row = wanted[name]
            raw, value = _capture(root / name, max(MAX_FILE, row['bytes']), mode=row['mode'])
            files[name] = value
            require(pin(raw) == {key: row[key] for key in ('bytes', 'sha256')},
                    'owned content differs: ' + name)
        except BaseException:
            errors[name] = traceback.format_exc()
    return dict(files=files, directories=directories, errors=errors)

def _command(label, argv, output, report, save, *, timeout, packet_path=None):
    """Use the retained normal chain owner without changing its implementation."""
    row = dict(label=label, argv=list(map(str, argv)), timeout_seconds=timeout)
    if packet_path is not None:
        row['stdin_file'] = dict(path=str(packet_path), **pin(
            chain.regular(packet_path, MAX_PACKAGE, single_link=False, mode=0o400)))
    report['commands'].append(row)
    save()
    process = chain.capture_chain_command(
        list(map(str, argv)), output, output, label, row, save,
        timeout=timeout, packet_path=packet_path)
    raw = (output / (label + '.stdout')).read_bytes()
    stderr = (output / (label + '.stderr')).read_bytes()
    require(process.returncode == 0 and row['terminal'] and not stderr,
            'normal owned-input command did not complete: ' + label)
    return raw

def _rebuild_argv(owned, result, inventory):
    require(inventory['source_root']=='project/source' and inventory['controls']==CONTROL_PATHS
            and re.fullmatch('depot/[0-9a-f]{64}', inventory['native_root']) is not None,
            'only the complete bound owned-input layout is accepted')
    require(owned.is_absolute() and result.is_absolute()
            and not result.is_relative_to(owned) and not owned.is_relative_to(result),
            'rebuild output must be separate from the immutable owned input tree')
    controls = inventory['controls']
    argv = [owned / inventory['native_root'] / 'hia-release-build', '--output', result,
            '--compiler', owned / controls['compiler'],
            '--cold-report', owned / controls['cold'],
            '--source', owned / inventory['source_root'], '--timeout-seconds', '1800']
    for position in (0, 4, 6, 8):
        require(argv[position].is_relative_to(owned), 'a rebuild input escaped the owned tree')
    return argv

def run_owned_stage(*, chain_path, chain_sha256, construction_path,
                    construction_sha256, preparation, output):
    """Append a distinct receipt; never rewrite the completed original chain."""
    require(__debug__, 'retained normal parser assertions must remain enabled')
    chain_path, construction_path = Path(chain_path).absolute(), Path(construction_path).absolute()
    preparation, output = Path(preparation).absolute(), Path(output).absolute()
    require(not output.exists() and not any(p.is_symlink() for p in (output, *output.parents)),
            'new owned-input stage output required')
    require(output.parent.stat().st_uid == os.geteuid()
            and not stat.S_IMODE(output.parent.stat().st_mode) & 0o022,
            'owned-input stage requires its existing private normal output parent')
    preview_raw = chain.regular(chain_path, 1048576)
    require(sha256(preview_raw).hexdigest() == chain_sha256,
            'original chain pin differs before output creation')
    preview = _json(preview_raw)
    for name in ('source', 'native_source'):
        origin_root = Path(preview[name]).absolute()
        require(not output.is_relative_to(origin_root) and not origin_root.is_relative_to(output),
                'normal owned output must not overlap an original source root')
    output.mkdir(mode=0o700)
    owned, rebuilt = output / 'owned', output / 'rebuilt'
    report = dict(schema='hepta.hia.normal-owned-native-inputs.v1', profile=PROFILE,
                  passed=False, original_chain_rewritten=False, commands=[],
                  native_input_rebuild_passed=False, physical_inventory_verified=False,
                  origin_unavailability_observed=False, isolated_independence_qualified=False,
                  whole_native_delivery_qualified=False, production_activated=False,
                  execution_code_attested=False,
                  limits=dict(export_inner_seconds=60, export_outer_seconds=180,
                              install_verify_seconds=360, rebuild_outer_seconds=1830,
                              native_rebuild_seconds=1800, cleanup_seconds=3))
    origins, expected, manifest_raw, owned_before = {}, {}, None, None
    def save():
        (output / 'qualification.json').write_bytes(_encode(report))
    def retain(path, maximum=MAX_FILE, *, mode=None, single_link=True):
        path = Path(path).absolute()
        raw, row = _capture(path, maximum, mode=mode, single_link=single_link)
        key = str(path)
        if key in origins:
            require(origins[key]['observed'] == row, 'original input changed during admission')
        origins[key] = dict(observed=row, maximum=maximum, mode=mode, single_link=single_link)
        return raw
    try:
        chain_raw = retain(chain_path)
        construction_raw = retain(construction_path)
        require(sha256(chain_raw).hexdigest() == chain_sha256
                and sha256(construction_raw).hexdigest() == construction_sha256,
                'normal caller original receipt pins differ')
        basis, construction = _json(chain_raw), _json(construction_raw)
        native_source = Path(basis['native_source']).absolute()
        source = Path(basis['source']).absolute()
        package = Path(basis['ordinary_release']['path']).absolute()
        installed = Path(basis['installation']['root']).absolute()
        cold_path = Path(basis['cold']['path']).absolute()
        compiler = cold_path.parent / 'qualification/base/B3.flat'
        exporter = construction_path.parent / 'toolchain/hia-cold-source-export'
        packet = retain(preparation / 'source-manifest.hiasxm', 1048576)
        source_rows = chain.manifest(packet)
        source_bytes = {name: retain(native_source / name, mode=0o400) for name in source_rows}
        cold_raw, compiler_raw = retain(cold_path), retain(compiler)
        exporter_raw = retain(exporter)
        package_raw = retain(package, MAX_PACKAGE, mode=0o400, single_link=False)
        manifest_raw = bind_inventory(
            chain_raw=chain_raw, chain_sha256=chain_sha256,
            construction_raw=construction_raw, construction_sha256=construction_sha256,
            source_manifest_raw=packet, source_bytes=source_bytes,
            cold_raw=cold_raw, compiler_raw=compiler_raw, exporter_raw=exporter_raw,
            package_raw=package_raw)
        inventory = _json(manifest_raw)
        expected = inventory['files']
        require(installed == chain_path.parent / inventory['native_root'],
                'original native installation path differs from the normal chain')
        preparation_raw = retain(preparation / 'report.json')
        require(pin(preparation_raw) == {key: construction['preparation'][key] for key in ('bytes','sha256')},
                'normal source-export preparation belongs to a different construction')
        require(retain(construction_path.parent / 'toolchain/source.manifest.hiasxm', 1048576) == packet,
                'constructed native exporter source map differs')
        baseline = retain(chain_path.parent / 'installed-source-rebuild.stdout', 1048576)
        require(pin(baseline) == basis['installed_rebuild']['receipt'],
                'original installed-rebuild receipt differs')
        members, collection = chain.collection_members(package_raw, inventory['package']['sha256'])
        installer_raw = retain(installed / 'hia-release-set', mode=0o500)
        require(pin(installer_raw) == {key: members['hia-release-set'][key] for key in ('bytes','sha256')},
                'original installed installer bytes differ from the original collection')
        available = os.statvfs(output)
        minimum = inventory['owned_bytes'] + len(package_raw) + 268435456
        require(available.f_bavail * available.f_frsize >= minimum,
                'owned tree and expected rebuild would consume the original 256 MiB reserve')
        report.update(source_head=inventory['source_head'],
                      basis=dict(chain=pin(chain_raw), construction=pin(construction_raw),
                                 external_input_rebuild_receipt=pin(baseline)),
                      inventory=pin(manifest_raw), expected_owned_files=len(expected),
                      required_transport_bytes=minimum,
                      available_bytes_before=available.f_bavail * available.f_frsize,
                      ordinary_collection_member_limit=384, package_byte_limit=MAX_PACKAGE)
        _write(output / 'ORIGINAL_CHAIN.json', chain_raw)
        _write(output / 'ORIGINAL_CONSTRUCTION.json', construction_raw)
        owned.mkdir(mode=0o700)
        (owned / 'depot').mkdir(mode=0o700)
        controls = dict(compiler=compiler_raw, cold=cold_raw, source_manifest=packet,
                        chain_receipt=chain_raw, construction_receipt=construction_raw,
                        exporter=exporter_raw)
        for name, raw in controls.items():
            _write(owned / CONTROL_PATHS[name], raw, 0o500 if name=='exporter' else 0o400)
        _write(owned / MANIFEST, manifest_raw)
        report['origins_before'] = {name: row['observed'] for name,row in origins.items()}
        save()
        export_output = output / 'source-export'
        export_args = ['tools.hia_native_cold_export', '--source', str(native_source),
                       '--build', str(construction_path.parent), '--preparation', str(preparation),
                       '--output', str(export_output), '--owned-exporter',
                       str(owned / CONTROL_PATHS['exporter'])]
        export_code = ('import runpy,sys;sys.path.insert(0,' + repr(str(source)) + ');'
                       'sys.argv=' + repr(export_args) + ';'
                       'runpy.run_module("tools.hia_native_cold_export",run_name="__main__")')
        _command('owned-source-export', [sys.executable, '-I', '-B', '-c', export_code],
                 output, report, save, timeout=180)
        export_raw, unused = _capture(export_output / 'qualification.json', 1048576)
        export_result = _json(export_raw)
        require(export_result.get('passed') is True
                and export_result.get('source_head') == inventory['source_head']
                and export_result.get('current_source_count') == len(source_rows)
                and export_result.get('manifest') == pin(packet)
                and export_result.get('exporter') == pin(exporter_raw)
                and export_result.get('owned_exporter_path') == str(owned / CONTROL_PATHS['exporter'])
                and all(export_result.get(key) is True for key in (
                    'all_exported_files_exact', 'no_legacy_language_files', 'no_compiled_images',
                    'construction_input_sources_unchanged')),
                'normal source export did not bind the owned exporter and complete native map')
        require([row.get('mode') for row in export_result['cases']] == [0,1]
                and all(row.get('passed') is True for row in export_result['cases']),
                'both original native exporter modes are required')
        require(export_result['native_only_copy'] == str(export_output / 'run/source'),
                'normal exported source location differs')
        (export_output / 'run').rename(owned / 'project')
        report['source_export'] = dict(receipt=pin(export_raw),
            original_source_location=str(export_output / 'run/source'),
            final_owned_source_location=str(owned / 'project/source'),
            original_export_receipt_rewritten=False, directory_relocation_only=True)
        install_receipts = {}
        for operation in ('install', 'verify'):
            entry = installed / 'hia-release-set' if operation == 'install' else owned / inventory['native_root'] / 'hia-release-set'
            raw = _command('owned-depot-' + operation,
                           [entry, operation, owned / 'depot', inventory['package']['sha256']],
                           output, report, save, timeout=360, packet_path=package)
            require(_json(raw) == dict(schema='hepta.hia.release-set-install.v1',
                    **pin(package_raw), files=len(members), volumes=collection['volumes'],
                    published=operation=='install'), 'owned installation receipt differs')
            install_receipts[operation] = pin(raw)
        report['installation'] = install_receipts
        owned_before = _snapshot(owned, expected, manifest_raw)
        (output / 'OWNED_BEFORE.json').write_bytes(_encode(owned_before))
        require(not owned_before['errors'], 'normal owned physical tree differs')
        report['physical_inventory_verified'] = True
        argv = _rebuild_argv(owned, rebuilt, inventory)
        report['rebuild_argv_bound_to_owned_inputs'] = list(map(str, argv))
        actual = _command('owned-input-rebuild', argv, output, report, save, timeout=1830)
        require(actual == baseline, 'complete owned-input rebuild receipt differs from the original native receipt')
        rebuilt_raw, rebuilt_record = _capture(rebuilt / 'store.hiapack', MAX_PACKAGE,
                                              mode=0o400, single_link=False)
        require(rebuilt_raw == package_raw, 'complete owned-input rebuild collection differs')
        report['rebuild'] = dict(receipt=pin(actual), collection=rebuilt_record,
                                complete_collection_equal=True)
        report['native_input_rebuild_passed'] = True
        report['passed'] = True
    except BaseException:
        report['error'] = traceback.format_exc()
    finally:
        after_errors = {}
        report['origins_before'] = {name: row['observed'] for name,row in origins.items()}
        if manifest_raw is not None:
            try:
                after = _snapshot(owned, expected, manifest_raw)
                (output / 'OWNED_AFTER.json').write_bytes(_encode(after))
                report['owned_tree_unchanged'] = owned_before is not None and after==owned_before and not after['errors']
                if not report['owned_tree_unchanged']:
                    after_errors['owned_tree'] = 'owned physical input tree missing, changed or incomplete'
            except BaseException:
                after_errors['owned_tree'] = traceback.format_exc()
        observed_after = {}
        for name, retained in origins.items():
            try:
                raw, row = _capture(Path(name), retained['maximum'], mode=retained['mode'],
                                    single_link=retained['single_link'])
                observed_after[name] = row
                require(row == retained['observed'], 'original input physical identity/content changed')
            except BaseException:
                after_errors[name] = traceback.format_exc()
        report['origins_after'] = observed_after
        report['all_original_input_observations_attempted'] = True
        report['all_original_inputs_reobserved'] = (
            set(observed_after) == set(origins)
            and all(observed_after[name] == row['observed'] for name,row in origins.items()))
        report['original_chain_unchanged'] = (
            str(chain_path) in observed_after and str(chain_path) in origins
            and observed_after[str(chain_path)] == origins[str(chain_path)]['observed'])
        if not report['original_chain_unchanged']:
            after_errors['original_chain'] = 'original completed chain receipt changed or missing'
        report['after_errors'] = after_errors
        if after_errors:
            report['passed'] = False
        save()
    if not report['passed']:
        raise ValueError('normal owned-input stage failed; original chain and all new evidence retained at ' + str(output))
    return report


