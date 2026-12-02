"""Source and refusal controls for the native Store release builder."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
import stat
import struct
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import build_hia_native_store_release as release
from tools import build_hia_source_capture as capture_module
from tools import build_hia_source_build as source_build

CASE_RECORDS = []


def recorded_recipes():
    table = release.ROOT / 'examples/hia_bootstrap/release_member_sources.tsv'
    header, *rows = table.read_text(encoding='ascii').splitlines()
    if header != f'members\t{len(rows)}':
        raise ValueError('incorrect release member count')
    for row in rows:
        name, packer, *inputs = row.split('\t')
        yield name, packer, dict(inlet.split('=', 1) for inlet in inputs)


class StoreReleaseBuildTests(unittest.TestCase):
    def test_admission_precedes_any_output_or_component_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            image, report, output = root / 'image', root / 'report', root / 'release'
            image.write_bytes(b'different compiler')
            report.write_text('{}')
            for existing in (False, True):
                with self.subTest(existing=existing):
                    if existing:
                        output.mkdir()
                    with patch.object(release, '_stage_component_outputs', side_effect=AssertionError('early build')):
                        with self.assertRaises(ValueError):
                            release.build(output, image, report)
                    self.assertEqual(output.exists(), existing)
                    if existing:
                        self.assertEqual(list(output.iterdir()), [])

    def test_existing_contents_and_output_links_are_refused_without_reading_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / 'target'
            target.mkdir()
            sentinel = target / 'existing'
            sentinel.write_bytes(b'keep')
            link = root / 'link'
            link.symlink_to(target)
            for output in (target, link):
                with self.assertRaises(FileExistsError):
                    release.build(output, root / 'absent-compiler', root / 'absent-report')
            self.assertEqual(sentinel.read_bytes(), b'keep')

    def test_store_role_inventory_separates_standalone_programs_and_eval_carriers(self):
        self.assertEqual(set(release.AGENT_STDIO_ROLES) - set(release.STDIO_ROLES),
                         {'borrowed-wrapper', 'context-cost-diagnostic', 'worker-describe-reactor'})
        self.assertEqual(len(release.STDIO_ROLES), len(set(release.STDIO_ROLES)))
        self.assertIn('worker-evaluate-input-binding', release.STDIO_ROLES)
        for kind in ('evaluate-replay', 'evaluate-intake'):
            self.assertIn(kind, release.FLOW_ROLES)
            self.assertIn(kind, release.LAUNCHERS)
        for kind in ('evaluate-claim', 'evaluate-proof', 'evaluate-document'):
            self.assertIn(kind, release.FLOW_ROLES)

    def test_workspace_compiler_requires_all_four_source_images(self):
        recipes = {name: (packer, inputs) for name, packer, inputs in recorded_recipes()}
        packer, inputs = recipes['hia-workspace-compile']
        self.assertEqual(packer, 'core_workspace_pipeline_packer.hepta')
        self.assertEqual(list(inputs.values()),
                         ['core_workspace_json.hepta', 'core_admission.hepta',
                          'core_json_frontend.hepta', 'selfhost.hepta'])

    def test_native_directory_packer_is_the_first_source_member(self):
        first = next(recorded_recipes())
        self.assertEqual(first, release._source_directory_recipe())
        name, packer, sources = first
        self.assertEqual((name, packer), ('hia-directory-package-build', 'release_directory_packer.hepta'))
        self.assertEqual(list(sources.values()), ['release_directory_policy.hepta', 'sha256_stream.hepta'])

    def test_source_member_admission_checks_the_staged_elf_and_captured_hia_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            names = ('hia-source-build', 'hia-directory-package-build', 'hia-source-capture')
            tools = {}
            for name in names:
                data = name.encode()
                (work / name).write_bytes(data)
                tools[name] = sha256(data).hexdigest()
            published = []
            with patch.object(release, '_run_captured', side_effect=AssertionError('premature execution')):
                with self.assertRaisesRegex(ValueError, 'source differs from cold admission'):
                    release._stage_source_members(work, work, {}, tools, published.append,
                                                  compiler_bytes=b'', report_bytes=b'', core_inputs=(None, None))
                (work / 'hia-source-capture').write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'tool differs from its staged identity'):
                    release._stage_source_members(work, work, {}, tools, published.append,
                                                  compiler_bytes=b'', report_bytes=b'', core_inputs=(None, None))
                (work / 'hia-source-capture').write_bytes(b'hia-source-capture')
                (work / names[0]).write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'tool differs from its staged identity'):
                    release._stage_source_members(work, work, {}, tools, published.append,
                                                  compiler_bytes=b'', report_bytes=b'', core_inputs=(None, None))
            self.assertEqual(published, [])

    def test_package_publication_retains_the_verified_inode_across_receipts_and_withdrawal(self):
        import json
        import os
        import subprocess
        from hepta.artifact_publication import publish_verified, verify_published, withdraw_own_link

        with tempfile.TemporaryDirectory() as temporary, patch.dict(os.environ, {}, clear=True):
            root = Path(temporary)
            expected = b'ordinary release package'
            digest = sha256(expected).hexdigest()
            for timing in ('unchanged', 'publish', 'verify'):
                with self.subTest(timing=timing):
                    stage = root / ('package-' + timing)
                    stage.write_bytes(expected)
                    stage.chmod(0o400)
                    original = stage.stat()
                    output = root / ('output-' + timing)

                    def native(_image, args, wire, _work, **_options):
                        operation, source, destination = args
                        if operation == 'withdraw':
                            receipt = {'withdrawn': withdraw_own_link(source, destination)}
                        else:
                            action = publish_verified if operation == 'publish' else verify_published
                            receipt = action(source, destination, wire)
                        if str(destination).startswith('/proc/self/fd/') and operation == timing:
                            stage.unlink()
                            stage.write_bytes(expected)
                            stage.chmod(0o400)
                        return subprocess.CompletedProcess(args, 0, json.dumps(receipt).encode(), b'')

                    with patch.object(release, '_run_captured', side_effect=native):
                        if timing == 'unchanged':
                            published = release._publish_verified_package(stage, output, expected, digest,
                                                                          b'image', original)
                            self.assertTrue(published.samefile(stage))
                        else:
                            with self.assertRaisesRegex(ValueError, 'inode changed'):
                                release._publish_verified_package(stage, output, expected, digest,
                                                                  b'image', original)
                            self.assertFalse(output.exists())
                            self.assertEqual(stage.read_bytes(), expected)

    def test_source_inventory_packet_uses_canonical_names_and_complete_digests(self):
        import struct

        data = sha256(b'native member').digest()
        empty = sha256(b'').digest()
        members = {'zero': empty.hex(), 'data': data.hex()}
        package = b'captured package'
        self.assertEqual(release._source_inventory_packet(package, members),
                         package + b'\x04data' + data + b'\x04zero' + empty
                         + struct.pack('<Q8s', len(package), b'HIAATT01'))
        for name, digest in (('', data.hex()), ('x' * 128, empty.hex()),
                             ('a', empty.hex().upper()), ('a', '00' * 31)):
            with self.subTest(name=name, digest=digest), self.assertRaises(ValueError):
                release._source_inventory_packet(package, {name: digest})

    def test_source_archive_rejects_symlinks_and_nonregular_cold_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source'
            external = root / 'external'
            source.mkdir()
            external.mkdir()
            (external / 'data').write_bytes(b'outside cold source root')
            (source / 'direct').symlink_to(external / 'data')
            (source / 'parent').symlink_to(external, target_is_directory=True)
            fifo = source / 'fifo'
            import os
            os.mkfifo(fifo)
            for name in ('direct', 'parent/data', 'fifo'):
                with self.subTest(name=name):
                    digest = sha256(b'outside cold source root').hexdigest()
                    with patch.object(release, 'ROOT', source), patch.object(
                            release, 'current_sources', return_value={name: digest}):
                        destination = root / ('archive-' + name.replace('/', '-'))
                        with self.assertRaisesRegex(ValueError, 'cold source.*(regular|symlink)'):
                            release.write_source_archive(destination)
                        self.assertFalse(destination.exists())

    def test_source_archive_is_deterministic_and_includes_only_the_complete_cold_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            declarations = {}
            for name, raw in (('a', b'primary'), ('nested/b', b'secondary')):
                source = root / name
                source.parent.mkdir(exist_ok=True)
                source.write_bytes(raw)
                declarations[name] = sha256(raw).hexdigest()
            (root / 'stale-package').write_bytes(b'old')
            with patch.object(release, 'ROOT', root), patch.object(release, 'current_sources', return_value=declarations):
                first = release.write_source_archive(root / 'one.tar.gz')
                second = release.write_source_archive(root / 'two.tar.gz')
                self.assertEqual(first.read_bytes(), second.read_bytes())
                with tarfile.open(first) as archive:
                    self.assertEqual(archive.getnames(), ['hia-core-source/a', 'hia-core-source/nested/b'])
                    for name, digest in declarations.items():
                        self.assertEqual(sha256(archive.extractfile('hia-core-source/' + name).read()).hexdigest(), digest)
                with self.assertRaises(FileExistsError):
                    release.write_source_archive(first)
                (root / 'a').write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'changed during export'):
                    release.write_source_archive(root / 'incomplete')
                self.assertFalse((root / 'incomplete').exists())


def digest(raw):
    return sha256(raw).hexdigest()


def read_named(raw, tags=(b'HIANAM01', b'HIASRC01', b'HIAMUL01', b'HIAKIT01')):
    if len(raw) < 16 or raw[:8] not in tags:
        raise AssertionError('unexpected fixture named-source request')
    count, = struct.unpack_from('<Q', raw, 8)
    at, answer = 16, {}
    for _ in range(count):
        if len(raw) - at < 16:
            raise AssertionError('truncated fixture source request')
        name_size, size = struct.unpack_from('<2Q', raw, at)
        at += 16
        stop = at + name_size + size
        if not name_size or not size or stop > len(raw):
            raise AssertionError('invalid fixture source extent')
        name = raw[at:at + name_size].decode('ascii')
        if name in answer:
            raise AssertionError('duplicate fixture source alias')
        answer[name] = raw[at + name_size:stop]
        at = stop
    if at != len(raw):
        raise AssertionError('trailing fixture source bytes')
    return answer


def named_wire(named, tag=b'HIANAM01'):
    raw = bytearray(struct.pack('<8sQ', tag, len(named)))
    for name, data in named.items():
        encoded = name.encode('ascii')
        raw += struct.pack('<2Q', len(encoded), len(data)) + encoded + data
    return bytes(raw)


def compiled_wire(named):
    raw = bytearray(struct.pack('<3Q', source_build.BUNDLE_MAGIC, 2 * len(named), 0))
    for name, source in named.items():
        for member, data in ((name, source), (name + '.bin', b'flat:' + sha256(source).digest())):
            encoded = member.encode('ascii')
            raw += struct.pack('<3Q', len(encoded), 0o400, len(data)) + encoded + data
    return bytes(raw)


def plan_wire(recipes):
    raw = bytearray(struct.pack('<8sQ', b'HIARLST1', len(recipes)))
    for name, packer, sources in recipes:
        fields = [name, packer]
        for alias, relative in sources.items():
            fields.extend((alias, relative))
        raw.append(len(fields))
        for field in fields:
            data = field.encode('ascii')
            if not 0 < len(data) <= 255:
                raise AssertionError('fixture plan field extent')
            raw.append(len(data))
            raw += data
    return bytes(raw)


class PostPlanReached(Exception):
    """Raised only after production has finished and verified the whole plan."""


class NativeBoundaryFixture:
    def __init__(self, test, *, origin='captured', changed_product=False,
                 duplicate=None, existing_ordinary=False, staged_digest_wrong=False):
        self.test = test
        self.origin = origin
        self.temporary = tempfile.TemporaryDirectory(prefix='store-bootstrap-control-')
        self.root = Path(self.temporary.name)
        self.stage = self.root / 'stage'
        self.work = self.root / 'work'
        self.stage.mkdir()
        self.work.mkdir()
        self.native_calls = []
        self.member_builds = []
        self.packet_actions = []
        self.installed = {}
        self.builder_packers = {}
        self.publications = []
        self.members = {}
        self.seed = b'\x7fELFfixture:seed'
        self.capture = b'\x7fELFfixture:hia-source-capture'
        self.named_packer = b'\x7fELFfixture:named-packer'
        self.composer = b'\x7fELFfixture:kit-composer'
        self.planner = b'\x7fELFfixture:planner'
        self.directory = b'\x7fELFfixture:hia-directory-package-build'
        self.installer = b'\x7fELFfixture:hia-release'
        self.ordinary = b'\x7fELFfixture:hia-unit-control'
        self.products = {
            'hia-source-build': self.seed,
            'hia-elf-link': b'\x7fELFfixture:linker',
        }
        if origin == 'captured':
            self.products['hia-source-capture'] = self.capture
        elif origin == 'staged':
            self.add_staged('hia-source-capture', self.capture)
        else:
            raise AssertionError('unknown fixture origin')
        if staged_digest_wrong:
            if origin != 'staged':
                raise AssertionError('wrong staged digest needs staged fixture')
            self.members['hia-source-capture'] = digest(self.capture + b'changed')
        if existing_ordinary:
            if origin == 'captured':
                self.products['hia-unit-control'] = self.ordinary
            else:
                self.add_staged('hia-unit-control', self.ordinary)

        directory = release._source_directory_recipe()
        capture = ('hia-source-capture', 'fixture_capture_packer.hepta',
                   {'hia-source-capture.hepta': 'fixture_capture.hepta'})
        install = ('hia-release', 'fixture_install_packer.hepta',
                   {'hia-release.hepta': 'fixture_install.hepta'})
        ordinary = ('hia-unit-control', 'fixture_ordinary_packer.hepta',
                    {'hia-unit-control.hepta': 'fixture_ordinary.hepta'})
        self.recipes = [directory, capture, install, ordinary]
        if duplicate == 'capture':
            self.recipes.insert(2, capture)
        elif duplicate == 'ordinary':
            self.recipes.append(ordinary)
        elif duplicate is not None:
            raise AssertionError('unknown duplicate fixture')
        self.product_for_packer = {
            directory[1]: ('hia-directory-package-build', self.directory),
            capture[1]: ('hia-source-capture',
                         self.capture[:-1] + b'X' if changed_product else self.capture),
            install[1]: ('hia-release', self.installer),
            ordinary[1]: ('hia-unit-control', self.ordinary),
        }

        relatives = {
            'selfhost.hepta', 'source_build_packer.hepta', 'source_named_packet.hepta',
            'source_release_kit.hepta', 'source_release_member_plan.hepta',
            'source_filter_member.hepta',
        }
        for _, packer, sources in self.recipes:
            relatives.add(packer)
            relatives.update(sources.values())
        self.sources = {name: ('fixture source ' + name + '\n').encode('ascii')
                        for name in sorted(relatives)}
        self.admitted = {}
        for name, data in self.sources.items():
            relative = 'examples/hia_bootstrap/' + name
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            self.admitted[relative] = digest(data)
        self.table = ('members\t' + str(len(self.recipes)) + '\n' + ''.join(
            '\t'.join([name, packer] + [a + '=' + r for a, r in sources.items()]) + '\n'
            for name, packer, sources in self.recipes)).encode('ascii')
        table_path = self.root / 'examples/hia_bootstrap/release_member_sources.tsv'
        table_path.write_bytes(self.table)
        self.admitted['examples/hia_bootstrap/release_member_sources.tsv'] = digest(self.table)
        self.plan = plan_wire(self.recipes)
        first_use = {}
        owners = []
        for index, (_, packer, _) in enumerate(self.recipes):
            owners.append(first_use.setdefault(packer, index))
        self.schedule = struct.pack('<8sQ', b'HIARUSE1', len(owners))
        self.schedule += struct.pack('<' + 'Q' * len(owners), *owners)
        self.original_products = self.products.copy()
        self.original_members = self.members.copy()
        self.stage_before = {p.name: p.read_bytes() for p in self.stage.iterdir()}

    def add_staged(self, name, data):
        path = self.stage / name
        path.write_bytes(data)
        path.chmod(0o500)
        self.members[name] = digest(data)

    def __enter__(self):
        self.patches = ExitStack()
        self.patches.enter_context(patch.object(release, 'ROOT', self.root))
        self.patches.enter_context(patch.object(release, '_run_captured', side_effect=self.run_native))
        self.patches.enter_context(patch.object(capture_module, '_run_captured', side_effect=self.run_capture))
        self.stage_reader = self.patches.enter_context(
            patch.object(release, '_capture_release_tool', wraps=release._capture_release_tool))
        self.after_plan = self.patches.enter_context(
            patch.object(release, '_sqlite_build_tools', side_effect=PostPlanReached))
        return self

    def __exit__(self, kind, value, traceback):
        self.patches.close()
        unchanged = (
            self.members == self.original_members
            and {p.name: p.read_bytes() for p in self.stage.iterdir()} == self.stage_before
            and all(self.products[name] is raw for name, raw in self.original_products.items())
        )
        CASE_RECORDS.append({
            'test': self.test.id(), 'origin': self.origin,
            'plan_names': [row[0] for row in self.recipes],
            'member_builds': self.member_builds,
            'native_process_fixture_calls': self.native_calls,
            'bootstrap_packet_actions': self.packet_actions,
            'post_plan_calls': self.after_plan.call_count,
            'staged_reader_roles': [c.args[1] for c in self.stage_reader.call_args_list],
            'retained_inputs_unchanged': unchanged,
            'published_paths': [str(p) for p in self.publications],
            'fixture_native_execution': False,
            'exception': None if kind is None else kind.__name__,
        })
        self.temporary.cleanup()
        self.test.assertTrue(unchanged, 'bootstrap captures or original staged members changed')
        self.test.assertEqual(self.publications, [], 'component fixture published an unrelated product')
        return False

    def invoke(self):
        return release._stage_source_members(
            self.work, self.stage, self.admitted, self.members, self.publications.append,
            compiler_bytes=b'fixture-cold-compiler', report_bytes=b'{}',
            core_inputs=(None, None), captured_members=self.products)

    def run_capture(self, program, operation, wire, work, **options):
        self.test.assertEqual(program, self.capture)
        self.test.assertEqual(operation, ())
        self.test.assertEqual(Path(work), self.work)
        self.test.assertGreaterEqual(len(wire), 32)
        magic, directory, tag, count = struct.unpack_from('<8sQ8sQ', wire)
        self.test.assertEqual((magic, tag), (b'HIACAP02', b'HIANAM01'))
        self.test.assertEqual(options, {'pass_fds': (directory,)})
        self.test.assertTrue(stat.S_ISDIR(os.fstat(directory).st_mode))
        at, named = 32, {}
        for _ in range(count):
            self.test.assertLessEqual(at + 56, len(wire))
            path_size, name_size, reserved = struct.unpack_from('<3Q', wire, at)
            self.test.assertEqual(reserved, 0)
            pin = wire[at + 24:at + 56]
            at += 56
            relative = wire[at:at + path_size].decode('ascii')
            at += path_size
            alias = wire[at:at + name_size].decode('ascii')
            at += name_size
            self.test.assertNotIn(alias, named)
            self.test.assertEqual(pin.hex(), self.admitted[relative])
            fd = os.open(relative, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
            with os.fdopen(fd, 'rb') as stream:
                self.test.assertTrue(stat.S_ISREG(os.fstat(fd).st_mode))
                data = stream.read()
            self.test.assertEqual(sha256(data).digest(), pin)
            named[alias] = data
        self.test.assertEqual(at, len(wire))
        self.native_calls.append({'kind': 'capture', 'aliases': list(named), 'wire_sha256': digest(wire)})
        return subprocess.CompletedProcess(operation, 0, named_wire(named), b'')

    def run_native(self, program, operation, wire, work, **options):
        self.test.assertEqual(Path(work), self.work)
        self.test.assertEqual(options, {})
        self.native_calls.append({
            'kind': 'native-boundary', 'program_sha256': digest(program),
            'operation': str(operation), 'wire_sha256': digest(wire), 'wire_bytes': len(wire),
        })
        output, stderr = None, b''
        if program == self.seed:
            if operation in ('sources', 'build'):
                output = compiled_wire(read_named(wire))
            elif operation == 'pack':
                # The real compiled-group reader has already checked the source/image pairs.
                policy_bundle = compiled_wire({
                    'selfhost.hepta': self.sources['selfhost.hepta'],
                    'source_build_packer.hepta': self.sources['source_build_packer.hepta'],
                    'source_build_policy.hepta': self.sources['source_named_packet.hepta'],
                })
                kit_bundle = compiled_wire({
                    'source_build_policy.hepta': self.sources['source_release_kit.hepta'],
                    'selfhost.hepta': self.sources['selfhost.hepta'],
                    'source_build_packer.hepta': self.sources['source_build_packer.hepta'],
                })
                if wire == policy_bundle:
                    output = self.named_packer
                elif wire == kit_bundle:
                    output = self.composer
        elif program == self.named_packer:
            if operation == 'build':
                read_named(wire)
                output = wire
            elif operation == 'pack':
                output = sha256(wire).digest()
        elif program == self.composer and operation == 'build':
            parts = read_named(wire, (b'HIAKIT01',))
            self.test.assertEqual(set(parts), {
                'source_build_policy.hepta', 'selfhost.hepta', 'source_build_packer.hepta'})
            self.test.assertEqual(parts['selfhost.hepta'], self.sources['selfhost.hepta'])
            policy = parts['source_build_policy.hepta']
            if policy == self.sources['source_release_member_plan.hepta']:
                self.test.assertEqual(parts['source_build_packer.hepta'],
                                      self.sources['source_build_packer.hepta'])
                output = self.planner
            else:
                self.test.assertEqual(policy, self.sources['source_filter_member.hepta'])
                packer, = (name for name in self.product_for_packer
                           if self.sources[name] == parts['source_build_packer.hepta'])
                output = b'\x7fELFfixture:member-builder:' + packer.encode('ascii')
                self.builder_packers[output] = packer
        elif program == self.planner and operation == 'build':
            if wire == self.table:
                output = self.plan
            elif wire == self.plan:
                output = self.schedule
        elif program in self.builder_packers and operation == 'build':
            named = read_named(wire)
            packer = self.builder_packers[program]
            role, output = self.product_for_packer[packer]
            expected_sources, = {tuple(row[2].items()) for row in self.recipes if row[1] == packer}
            self.test.assertEqual(named, {alias: self.sources[path] for alias, path in expected_sources})
            self.member_builds.append(role)
            if len(named) > 1:
                images = [b'flat:' + sha256(raw).digest() for raw in named.values()]
                output += b''.join(images) + struct.pack(
                    '<Q' + 'Q' * len(images) + 'Q8s',
                    len(output), *map(len, images), len(images), b'HIAOBJS1')
        elif program == self.installer and isinstance(operation, tuple) and len(operation) == 3:
            action, depot, pin = operation
            self.test.assertIn(action, ('install', 'verify'))
            self.test.assertEqual(pin, digest(wire))
            named = read_named(wire)
            key = str(Path(depot) / pin)
            if action == 'install':
                self.test.assertNotIn(key, self.installed)
                self.installed[key] = wire
            else:
                self.test.assertEqual(self.installed[key], wire)
            self.packet_actions.append({'action': action, 'sha256': pin, 'files': len(named)})
            output = json.dumps({'sha256': pin, 'files': len(named), 'bytes': len(wire)}).encode('ascii')
        elif program == self.directory and isinstance(operation, Path):
            self.test.assertEqual(wire, b'')
            output = self.installed[str(operation)]
            stderr = (digest(output) + '\n').encode('ascii')
        if output is None:
            raise AssertionError('unexpected native fixture call: ' + repr((program, operation)))
        return subprocess.CompletedProcess(operation, 0, output, stderr)


class StoreBootstrapReuseControls(unittest.TestCase):
    def reached_plan_end(self, fixture):
        with self.assertRaises(PostPlanReached):
            fixture.invoke()
        fixture.after_plan.assert_called_once()
        self.assertEqual(fixture.member_builds, [row[0] for row in fixture.recipes])
        self.assertGreater(len(fixture.packet_actions), 0)
        self.assertEqual([row['action'] for row in fixture.packet_actions],
                         ['install', 'verify'] * (len(fixture.packet_actions) // 2))
        self.assertEqual(fixture.products['hia-unit-control'], fixture.ordinary)

    def test_first_equal_capture_is_reused_without_overwriting_the_captured_object(self):
        with NativeBoundaryFixture(self, origin='captured') as fixture:
            self.reached_plan_end(fixture)
            self.assertIs(fixture.products['hia-source-capture'], fixture.capture)
            self.assertEqual(fixture.stage_reader.call_count, 0)

    def test_first_equal_staged_capture_reuses_the_admitted_fd_bytes(self):
        with NativeBoundaryFixture(self, origin='staged') as fixture:
            self.reached_plan_end(fixture)
            self.assertNotIn('hia-source-capture', fixture.products)
            self.assertEqual([call.args[1] for call in fixture.stage_reader.call_args_list],
                             ['hia-source-capture', 'hia-source-capture'])

    def test_changed_capture_product_is_rejected_after_its_first_build(self):
        with NativeBoundaryFixture(self, origin='captured', changed_product=True) as fixture:
            with self.assertRaisesRegex(ValueError, 'duplicate compiled Store member: hia-source-capture'):
                fixture.invoke()
            self.assertEqual(fixture.member_builds, ['hia-directory-package-build', 'hia-source-capture'])
            fixture.after_plan.assert_not_called()
            self.assertIs(fixture.products['hia-source-capture'], fixture.capture)

    def test_staged_mismatch_and_false_staged_digest_are_both_rejected(self):
        for bad_digest in (False, True):
            with self.subTest(staged_digest_wrong=bad_digest):
                with NativeBoundaryFixture(self, origin='staged', changed_product=not bad_digest,
                                           staged_digest_wrong=bad_digest) as fixture:
                    error = ('tool differs from its staged identity' if bad_digest
                             else 'duplicate compiled Store member: hia-source-capture')
                    with self.assertRaisesRegex(ValueError, error):
                        fixture.invoke()
                    fixture.after_plan.assert_not_called()
                    if bad_digest:
                        self.assertEqual(fixture.native_calls, [])
                        self.assertEqual(fixture.member_builds, [])
                    else:
                        self.assertEqual(fixture.member_builds,
                                         ['hia-directory-package-build', 'hia-source-capture'])
                    self.assertNotIn('hia-source-capture', fixture.products)

    def test_other_equal_captured_and_staged_products_are_never_reused(self):
        for origin in ('captured', 'staged'):
            with self.subTest(origin=origin):
                with NativeBoundaryFixture(self, origin=origin, existing_ordinary=True) as fixture:
                    with self.assertRaisesRegex(ValueError, 'duplicate compiled Store member: hia-unit-control'):
                        fixture.invoke()
                    self.assertEqual(fixture.member_builds.count('hia-unit-control'), 1)
                    fixture.after_plan.assert_not_called()

    def test_second_planned_capture_is_rejected_before_a_second_native_build(self):
        # A staged first capture reaches the former permissive special case.
        with NativeBoundaryFixture(self, origin='staged', duplicate='capture') as fixture:
            with self.assertRaisesRegex(ValueError, 'duplicate compiled Store member: hia-source-capture'):
                fixture.invoke()
            self.assertEqual(fixture.member_builds, ['hia-directory-package-build', 'hia-source-capture'])
            fixture.after_plan.assert_not_called()
            self.assertEqual(len(fixture.builder_packers), 2)

    def test_second_planned_ordinary_member_is_rejected_before_a_second_native_build(self):
        with NativeBoundaryFixture(self, origin='staged', duplicate='ordinary') as fixture:
            with self.assertRaisesRegex(ValueError, 'duplicate compiled Store member: hia-unit-control'):
                fixture.invoke()
            self.assertEqual(fixture.member_builds,
                             ['hia-directory-package-build', 'hia-source-capture', 'hia-release',
                              'hia-unit-control'])
            self.assertEqual(fixture.member_builds.count('hia-unit-control'), 1)
            fixture.after_plan.assert_not_called()
