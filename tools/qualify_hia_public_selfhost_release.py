"""Execute the public selfhost release member and retained member controls.

All source compilation, kit construction and member construction happen in
native executables. This independent fixture records component evidence; it
does not qualify a changed source inventory, a release or a default install.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import time
import traceback

def qualify(source, seed, output):
    source, seed = Path(source).resolve(strict=True), Path(seed).resolve(strict=True)
    output = Path(output).absolute()
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(source))
    from tools.build_hia_source_build import _named_source_request, _check_pack_output
    from tools.build_hia_native_store_release import _member_with_objects
    from tools.generate_hia_public_selfhost_release import SOURCE, RECIPE_ROW
    from tools.generate_hia_public_selfhost_cli import ROLES, MAGIC as COMPONENT_MAGIC
    from tools.qualify_hia_selfhost import invoke
    report = {'schema': 'hepta.hia.public-selfhost-native-release-member.v1',
        'scope': 'NATIVE_RELEASE_MEMBER_COMPONENT', 'passed': False,
        'calls': [], 'checks': {}, 'source_inputs': {},
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
        'default_public_owner_continuations_qualified': False}
    captured = {}
    def identity(s):
        return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink,
                s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    def read(path):
        path = Path(path)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
                raise ValueError('regular single-link component input required')
            parts = []
            while True:
                part = os.read(fd, 65536)
                if not part:
                    break
                parts.append(part)
            raw = b''.join(parts)
            after = os.fstat(fd)
        finally:
            os.close(fd)
        row = (identity(before), sha256(raw).hexdigest())
        if identity(after) != row[0] or identity(path.stat(follow_symlinks=False)) != row[0]:
            raise ValueError('component input changed during capture')
        if str(path) in captured and captured[str(path)] != row:
            raise ValueError('component input changed after capture')
        captured[str(path)] = row
        return raw
    def unchanged():
        for name in tuple(captured):
            read(name)
    def save():
        report['source_inputs'] = {name: {'physical_identity': list(row[0]), 'sha256': row[1]}
                                   for name, row in captured.items()}
        (output / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    def call(label, executable, argument, wire, *, success=True):
        unchanged()
        before = read(executable)
        start = time.monotonic_ns()
        result = subprocess.run([str(executable), argument], input=wire,
            capture_output=True, env={'PATH': ''}, timeout=180)
        row = {'label': label, 'executable_sha256': sha256(before).hexdigest(),
            'input_bytes': len(wire), 'input_sha256': sha256(wire).hexdigest(),
            'returncode': result.returncode, 'elapsed_ns': time.monotonic_ns() - start,
            'stdout_bytes': len(result.stdout), 'stdout_sha256': sha256(result.stdout).hexdigest(),
            'stderr_bytes': len(result.stderr), 'stderr_sha256': sha256(result.stderr).hexdigest()}
        report['calls'].append(row)
        (output / (label + '.stdout')).write_bytes(result.stdout)
        (output / (label + '.stderr')).write_bytes(result.stderr)
        unchanged()
        save()
        if success and (result.returncode or result.stderr or not result.stdout):
            raise ValueError('native component call failed: ' + label)
        if not success and (result.returncode != 16 or result.stdout):
            raise ValueError('invalid member did not refuse without publication: ' + label)
        return result.stdout
    def executable(label, raw):
        if not raw.startswith(b'\x7fELF'):
            raise ValueError('native construction did not produce ELF: ' + label)
        path = output / label
        path.write_bytes(raw)
        path.chmod(0o500)
        read(path)
        return path
    bootstrap = source / 'examples/hia_bootstrap'
    save()
    try:
        read(seed)
        own = source / 'tools/qualify_hia_public_selfhost_release.py'
        if own.read_bytes() != Path(__file__).read_bytes():
            raise ValueError('component fixture is not its selected source')
        read(own)
        read(source / 'tools/generate_hia_public_selfhost_release.py')
        declaration = json.loads(read(source / 'docs/HIA_PUBLIC_SELFHOST_CONTAINER.json'))
        component_source = read(bootstrap / 'core_public_json_cli_packer.hepta')
        if declaration['packer_source_sha256'] != sha256(component_source).hexdigest():
            raise ValueError('original component packer declaration differs')
        recipe = read(bootstrap / 'release_member_sources.tsv')
        recipe_lines = recipe.splitlines()
        if not recipe.endswith(b'\n') or not recipe_lines or recipe_lines[0] != (
                'members\t' + str(len(recipe_lines) - 1)).encode():
            raise ValueError('ordinary native member recipe count differs')
        recipe_names = [line.split(b'\t', 1)[0] for line in recipe_lines[1:]]
        if any(not name for name in recipe_names) or len(recipe_names) != len(set(recipe_names)):
            raise ValueError('ordinary native member recipe names are empty or duplicated')
        if recipe_lines.count(RECIPE_ROW.rstrip('\n').encode()) != 1:
            raise ValueError('ordinary native member recipe is absent or duplicated')
        report['checks']['complete_recipe_count_and_unique_names'] = True
        kit_sources = {'source_build_policy.hepta': read(bootstrap / 'source_release_kit.hepta'),
            'selfhost.hepta': read(bootstrap / 'selfhost.hepta'),
            'source_build_packer.hepta': read(bootstrap / 'source_build_packer.hepta')}
        pairs = call('kit-composer-sources', seed, 'sources', _named_source_request(kit_sources))
        kit = executable('kit-composer', call('kit-composer-pack', seed, 'pack', pairs))
        member_sources = {'source_build_policy.hepta': read(bootstrap / 'source_filter_member.hepta'),
            'selfhost.hepta': kit_sources['selfhost.hepta'],
            'source_build_packer.hepta': read(source / SOURCE)}
        builder = executable('public-member-builder', call('public-member-kit', kit, 'build',
            _named_source_request(member_sources, tag=b'HIAKIT01')))
        parts = {'hia-public-selfhost.hepta': read(bootstrap / 'core_admission.hepta'),
            'core_public_json_frontend.hepta': read(bootstrap / 'core_public_json_frontend.hepta'),
            'selfhost.hepta': kit_sources['selfhost.hepta']}
        independent = {name: call('compile-' + str(i), seed, 'compile', raw)
                       for i, (name, raw) in enumerate(parts.items())}
        packet = call('public-member-build', builder, 'build',
                      _named_source_request(parts, tag=b'HIAMUL01'))
        image, images = _member_with_objects(packet, parts)
        if images != independent:
            raise ValueError('member does not retain its independently compiled images')
        prefix = bytearray.fromhex(declaration['prefix_hex'])
        roles = dict(zip(ROLES, independent.values(), strict=True))
        expected = prefix + b''.join(roles.values())
        struct.pack_into('<2Q', expected, 96, len(expected), len(expected))
        offsets, at = {}, len(prefix)
        for role, raw in roles.items():
            offsets[role], at = at, at + len(raw)
        for row in declaration['calls']:
            hole = row['offset']
            if prefix[hole - 1:hole + 4] != b'\xe8' + bytes(4):
                raise ValueError('retained component call hole differs')
            struct.pack_into('<I', expected, hole, offsets[row['role']] - hole - 4)
        if image != bytes(expected):
            raise ValueError('native release member differs from the full component byte oracle')
        executable('hia-public-selfhost', image)
        report['checks']['complete_native_elf_matches_component_oracle'] = True
        report['executable'] = {'bytes': len(image), 'sha256': sha256(image).hexdigest()}
        old_image = call('compile-component-packer', seed, 'compile', component_source)
        old_path = output / 'component-packer.flat'
        old_path.write_bytes(old_image)
        read(old_path)
        windows = []
        for window, chosen in enumerate((ROLES[:2], ROLES[2:])):
            frame = struct.pack('<8Q', COMPONENT_MAGIC, 1, 3, window,
                                *(len(roles[role]) for role in ROLES), 0)
            frame += b''.join(roles[role] for role in chosen)
            receipt, raw = invoke(output, 'original-window-' + str(window), old_path, frame)
            windows.append(_check_pack_output(receipt, raw, artifact=old_image, source=frame))
            unchanged()
        if b''.join(windows) != image:
            raise ValueError('native ordinary member differs from both actual original native windows')
        report['checks']['actual_original_two_windows_equal_native_member'] = True
        reordered = dict(reversed(tuple(parts.items())))
        other, retained = _member_with_objects(call('public-member-reversed', builder, 'build',
            _named_source_request(reordered, tag=b'HIAMUL01')), reordered)
        if other != image or retained != independent:
            raise ValueError('named source ordering changed the complete native member')
        report['checks']['source_order_independent'] = True
        negatives = [('missing-' + str(i), {key: raw for key, raw in parts.items() if key != missing})
                     for i, missing in enumerate(parts)]
        negatives += [('wrong-module-' + str(i), {**parts, key: parts['selfhost.hepta']
            if key != 'selfhost.hepta' else parts['hia-public-selfhost.hepta']})
            for i, key in enumerate(parts)]
        negatives += [('extra-source', {**parts, 'unrelated.hepta': parts['selfhost.hepta']}),
            ('unknown-primary-alias', {'unknown.hepta': parts['hia-public-selfhost.hepta'],
                **{k: v for k, v in parts.items() if k != 'hia-public-selfhost.hepta'}}),
            ('wrong-original-frontend', {**parts, 'core_public_json_frontend.hepta':
                read(bootstrap / 'core_json_frontend.hepta')})]
        for label, values in negatives:
            call(label, builder, 'build', _named_source_request(values, tag=b'HIAMUL01'), success=False)
        report['checks']['missing_extra_alias_and_module_refusals'] = len(negatives)
        old_policy = subprocess.check_output(['git', '--no-replace-objects', '-C', str(source),
            'show', '4bc562c3cea636eb44160bc6ba2e401bd86b7954:examples/hia_bootstrap/source_filter_member.hepta'],
            timeout=30)
        core_sources = {'hia-core-json.hepta': read(bootstrap / 'core_json_frontend.hepta'),
                        'selfhost.hepta': kit_sources['selfhost.hepta']}
        original_results = []
        for label, policy in (('retained', old_policy), ('extended', member_sources['source_build_policy.hepta'])):
            selected = {**member_sources, 'source_build_policy.hepta': policy,
                'source_build_packer.hepta': read(bootstrap / 'core_json_cli_packer.hepta')}
            native = executable(label + '-core-member-builder', call(label + '-core-member-kit', kit,
                'build', _named_source_request(selected, tag=b'HIAKIT01')))
            original_results.append(call(label + '-core-member', native, 'build',
                _named_source_request(core_sources, tag=b'HIAMUL01')))
        if original_results[0] != original_results[1]:
            raise ValueError('public member addition changed the preceding native core-json member')
        report['checks']['retained_core_json_member_all_bytes_unchanged'] = True
        typed_policy = subprocess.check_output(['git', '--no-replace-objects', '-C', str(source),
            'show', '238e48102a7f3133d1f6f3568f2808bac09349d8:examples/hia_bootstrap/source_filter_member.hepta'],
            timeout=30)
        typed_sources = {'hia-agent-candidate-typed.hepta':
                         read(bootstrap / 'worker_candidate_typed.hepta')}
        typed_results = []
        for label, policy in (('retained-v6', typed_policy),
                              ('extended-v6', member_sources['source_build_policy.hepta'])):
            selected = {**member_sources, 'source_build_policy.hepta': policy,
                'source_build_packer.hepta': read(bootstrap / 'mcp_stdio_packer.hepta')}
            native = executable(label + '-member-builder', call(label + '-member-kit', kit,
                'build', _named_source_request(selected, tag=b'HIAKIT01')))
            typed_results.append(call(label + '-member', native, 'build',
                _named_source_request(typed_sources, tag=b'HIASRC01')))
        if typed_results[0] != typed_results[1]:
            raise ValueError('public member addition changed the preceding native v6 member')
        report['checks']['retained_v6_member_all_bytes_unchanged'] = True
        unchanged()
        report.update(passed=True, source_inputs_unchanged=True)
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        save()
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--seed', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = qualify(args.source, args.seed, args.output)
    print(json.dumps({'passed': result['passed'], 'checks': result['checks'],
        'executable': result.get('executable'), 'calls': len(result['calls'])}, sort_keys=True))
if __name__ == '__main__':
    main()
