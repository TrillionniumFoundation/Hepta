"""Exercise the public provider argv and the immutable native launch handoff."""
from hashlib import sha256
from pathlib import Path
import struct
import os
import fcntl
import json
import subprocess
import tempfile
import unittest

from hepta.hia_agent_store import wire
from tools.build_hia_installed_worker_entry import PREFIX, configuration
from tools.generate_hia_installed_worker_entry import SOURCE, PACKER, MAGIC
from tools.qualify_hia_selfhost import compile_stage

ROOT = Path(__file__).resolve().parents[1]

class InstalledWorkerEntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_hia_execution_budget_session import BudgetSessionTests
        BudgetSessionTests.setUpClass()
        cls.addClassCleanup(BudgetSessionTests.doClassCleanups)
        folder = BudgetSessionTests.session.parent
        compiler = folder/'B2.image.bin'
        cls.policy = compile_stage(folder,'installed-entry',compiler,(ROOT/SOURCE).read_bytes())[0].read_bytes()
        cls.packer = compile_stage(folder,'installed-packer',compiler,(ROOT/PACKER).read_bytes())[0]
        # A bounded sample peer makes each argument, the preserved public input
        # and the transport identity observable without invoking a shell.
        peer = folder/'inspect-worker-argv'
        program = b'''#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
    if (argc != 5 || !getenv("HIA_TRANSPORT_ARGUMENTS_SHA256") ||
        getenv("HEPTA_RUNTIME_WORKER_ENTRY_FD")) return 1;
    for (int i=1; i<argc; i++) puts(argv[i]);
    puts(getenv("HIA_TRANSPORT_ARGUMENTS_SHA256"));
    int c;
    while ((c=getchar()) != EOF) putchar(c);
    return 0;
}
'''
        subprocess.run(['cc','-Os','-s','-x','c','-o',peer,'-'],input=program,check=True)
        cls.sample_peer = peer.read_bytes()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.state = root/'state with spaces'
        self.release = root/'release'
        self.release.mkdir()
        self.profile = root/'worker.json'
        self.profile.write_bytes(b'{"test":"profile"}')
        self.profile.chmod(0o400)
        self.capsule = root/'evaluate-full-worker-capsule.bin'
        from tools.generate_hia_readonly_worker_capsule import ARTIFACT_CONFIG
        path=bytes(root)
        config=struct.pack('<8s64s2Q',ARTIFACT_CONFIG,b'a'*64,0,1)+struct.pack('<Q',len(path))+path
        self.capsule.write_bytes(struct.pack('<8s6Q',b'HIANCP01',1,0,0,0,0,len(config))+config)
        self.capsule.chmod(0o400)
        self.pin = sha256(self.capsule.read_bytes()).hexdigest()
        self.identities = {key+'_sha256':sha256(key.encode()).hexdigest() for key in ('worker','backend','catalog')}
        helper = sha256(self.profile.read_bytes()).hexdigest()
        self.identities['native_helpers_sha256'] = helper
        self.options = ['--native-helpers-manifest', str(self.profile), '--expected-native-helpers-sha256', helper]
        self.argv = [*PREFIX, '--state-root', str(self.state)]
        for key in ('worker','backend','catalog'):
            self.argv.extend(('--expected-'+key+'-sha256', self.identities[key+'_sha256']))
        self.argv.extend(('--artifact-root', str(root), *self.options, '--request-json-stdin'))
        # A synthetic echo peer exposes every forwarded argument. The installed
        # qualification separately exercises the 166-role sealed HIA launcher.
        config = configuration(self.profile, self.release, self.capsule, self.pin,
                               self.sample_peer, self.identities, [root], root)
        image = self.policy+config+struct.pack('<Q',len(config))
        frame = struct.pack('<2Q', MAGIC, len(image))+image
        self.exe = compile_stage(root,'installed-worker',self.packer,frame,output_extension='.elf')[0]
        self.exe.chmod(0o500)

    def run_worker(self, args):
        child = subprocess.run([self.exe,*args],input=b'original public stdin',
                               env={'PATH':'','HIA_TRANSPORT_ARGUMENTS_SHA256':'preserved'},
                               capture_output=True,timeout=5)
        return child.returncode, child.stdout, child.stderr

    def test_original_provider_argv_and_identity_query(self):
        expected = '\n'.join(map(str,(self.state,self.release,self.capsule,self.pin,'preserved'))).encode() + b'\noriginal public stdin'
        self.assertEqual(self.run_worker(self.argv),(0,expected,b''))
        for prefix in ((),PREFIX):
            for options in ((),self.options):
                self.assertEqual(self.run_worker([*prefix,'--installation-manifest',*options]),
                                 (0,wire(self.identities)+b'\n',b''))
        self.assertFalse(self.state.exists())


    def test_controller_identity_argv_preserves_exact_profile_and_pin(self):
        expected = (0, wire(self.identities)+b'\n', b'')
        for prefix in ((), PREFIX):
            args = [*prefix, *self.options, '--installation-manifest']
            with self.subTest(prefix=prefix):
                self.assertEqual(self.run_worker(args), expected)
            for flag in ('--native-helpers-manifest', '--expected-native-helpers-sha256'):
                altered = args.copy()
                altered[altered.index(flag)+1] += 'X'
                with self.subTest(prefix=prefix, altered=flag):
                    self.assertEqual(self.run_worker(altered), (2, b'', b''))
            for altered in (args[:-1],
                            [*args, '--installation-manifest'],
                            [*prefix, '--installation-manifest', *self.options, '--installation-manifest'],
                            [*args, '--request-json-stdin'],
                            [*prefix, self.options[0], self.options[1], '--installation-manifest', *self.options[2:]]):
                with self.subTest(args=altered):
                    self.assertEqual(self.run_worker(altered), (2, b'', b''))
        self.assertFalse(self.state.exists())


    def test_controller_request_argv_preserves_exact_handoff_and_scopes(self):
        bound = self.argv[len(PREFIX)+2:-len(self.options)-1]
        expected = '\n'.join(map(str, (self.state, self.release, self.capsule,
                                       self.pin, 'preserved'))).encode()+b'\noriginal public stdin'
        for prefix in ((), PREFIX):
            args = [*prefix, *self.options, '--state-root', str(self.state),
                    '--request-json-stdin', *bound]
            with self.subTest(prefix=prefix):
                self.assertEqual(self.run_worker(args), (0, expected, b''))
            for flag in ('--state-root', '--native-helpers-manifest',
                         '--expected-native-helpers-sha256', '--expected-worker-sha256',
                         '--expected-backend-sha256', '--expected-catalog-sha256', '--artifact-root'):
                altered = args.copy()
                altered[altered.index(flag)+1] += '/..' if flag == '--state-root' else 'X'
                with self.subTest(prefix=prefix, altered=flag):
                    self.assertEqual(self.run_worker(altered), (2, b'', b''))
                index = args.index(flag)
                omitted = args[:index]+args[index+2:]
                duplicated = [*args, flag, args[index+1]]
                with self.subTest(prefix=prefix, omitted=flag):
                    self.assertEqual(self.run_worker(omitted), (2, b'', b''))
                with self.subTest(prefix=prefix, duplicated=flag):
                    self.assertEqual(self.run_worker(duplicated), (2, b'', b''))
            for altered in ([*args, '--request-json-stdin'],
                            [*args, '--installation-manifest'],
                            [*args, *self.options],
                            args[:-2]):
                with self.subTest(args=altered):
                    self.assertEqual(self.run_worker(altered), (2, b'', b''))
        self.assertFalse(self.state.exists())


    def test_controller_request_with_no_artifact_roots(self):
        root = self.exe.parent
        config = configuration(self.profile, self.release, self.capsule, self.pin,
                               self.sample_peer, self.identities, [], root)
        image = self.policy+config+struct.pack('<Q', len(config))
        frame = struct.pack('<2Q', MAGIC, len(image))+image
        self.exe = compile_stage(root, 'installed-worker-no-roots', self.packer, frame,
                                 output_extension='.elf')[0]
        self.exe.chmod(0o500)
        bound = self.argv[len(PREFIX)+2:-len(self.options)-3]
        args = [*PREFIX, *self.options, '--state-root', str(self.state), '--request-json-stdin', *bound]
        expected = '\n'.join(map(str, (self.state, self.release, self.capsule,
                                       self.pin, 'preserved'))).encode()+b'\noriginal public stdin'
        self.assertEqual(self.run_worker(args), (0, expected, b''))
        self.assertEqual(self.run_worker([*args, '--artifact-root', str(root)]), (2, b'', b''))
        args[args.index('--state-root')+1] = '/'+('x'*4096)
        self.assertEqual(self.run_worker(args), (2, b'', b''))
        self.assertFalse(self.state.exists())

    def test_copy_then_move_original_installation(self):
        from shutil import copytree
        with tempfile.TemporaryDirectory() as destination:
            new_root=Path(destination)/'new installation'
            copytree(self.exe.parent,new_root)
            old=self.exe.parent
            self.exe=new_root/self.exe.name
            self.profile.rename(self.profile.with_suffix('.offline'))
            args=self.argv.copy()
            args[args.index('--native-helpers-manifest')+1]=str(new_root/'worker.json')
            expected='\n'.join(map(str,(self.state,new_root/'release',new_root/'evaluate-full-worker-capsule.bin',self.pin,'preserved'))).encode()+b'\noriginal public stdin'
            self.assertEqual(self.run_worker(args),(0,expected,b''))
            bound = args[len(PREFIX)+2:-len(self.options)-1]
            options = args[-len(self.options)-1:-1]
            controller = [*PREFIX, *options, '--state-root', str(self.state), '--request-json-stdin', *bound]
            self.assertEqual(self.run_worker(controller), (0, expected, b''))
            self.assertEqual(self.run_worker(self.argv),(2,b'',b''))
            self.assertEqual(self.run_worker(['--installation-manifest']),(0,wire(self.identities)+b'\n',b''))
            relocated = [*PREFIX, '--native-helpers-manifest', str(new_root/'worker.json'),
                         '--expected-native-helpers-sha256', self.identities['native_helpers_sha256'],
                         '--installation-manifest']
            self.assertEqual(self.run_worker(relocated), (0, wire(self.identities)+b'\n', b''))
            self.assertEqual(self.run_worker([*PREFIX, *self.options, '--installation-manifest']),
                             (2, b'', b''))
            self.assertTrue(old.is_dir())

    def test_bind_existing_runtime_without_editing_host_policy_or_input(self):
        from tools.bind_hia_installed_worker_provider import bind
        root=self.exe.parent
        (root/'evaluate-full-worker.json').write_text(json.dumps({'capsule':self.capsule.name,'capsule_sha256':self.pin}))
        self.exe.rename(root/'hia-agent-worker')
        existing={'worker_sha256':'a'*64,'backend_sha256':'b'*64,'catalog_sha256':'c'*64,
                  'host':'operator','python_executable':'/usr/bin/python3','state_root':str(self.state),
                  'working_directory':'/srv/hia','artifact_roots':[str(root)]}
        old={'hosts':{'operator':{'remote_state_dir':'/private/operator','allowed_read_path_prefixes':['/srv']}},
             'hia_worker':existing,'state_dir':'/private/controller'}
        template=root/'original-config.json'
        template.write_text(json.dumps(old))
        dest=root/'new-config.json'
        bind(root,template,dest)
        new=json.loads(dest.read_bytes())
        self.assertEqual(json.loads(template.read_bytes()),old)
        self.assertEqual(new['hosts'],old['hosts'])
        self.assertEqual(new['state_dir'],old['state_dir'])
        self.assertEqual(new['hia_worker'],{**existing,**self.identities,'python_executable':str(root/'hia-agent-worker'),
                         'native_helpers_manifest':str(self.profile)})
        self.assertEqual(dest.stat().st_mode & 0o777,0o600)
        with self.assertRaises(FileExistsError):
            bind(root,template,dest)

    def test_each_identity_scope_and_profile_is_checked_before_input(self):
        for flag in ('--expected-worker-sha256','--expected-catalog-sha256','--expected-backend-sha256',
                     '--native-helpers-manifest','--expected-native-helpers-sha256','--artifact-root','--state-root'):
            with self.subTest(flag=flag):
                altered = self.argv.copy()
                idx = altered.index(flag)+1
                altered[idx] = '/unsafe/../alias' if flag=='--state-root' else altered[idx]+'X'
                self.assertEqual(self.run_worker(altered),(2,b'',b''))
        self.profile.chmod(0o600)
        self.profile.write_bytes(b'{"test":"profila"}')
        self.profile.chmod(0o400)
        self.assertEqual(self.run_worker(self.argv),(2,b'',b''))
        self.assertFalse(self.state.exists())

    def run_sealed_worker(self, args, anchor=None, selector=None):
        """Execute immutable bytes while retaining only explicit location authority."""
        image = os.memfd_create('installed-entry-test', os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
        try:
            payload = self.exe.read_bytes()
            self.assertEqual(os.write(image, payload), len(payload))
            fcntl.fcntl(image, fcntl.F_ADD_SEALS, 15)
            environment = {'PATH':'', 'HIA_TRANSPORT_ARGUMENTS_SHA256':'preserved'}
            descriptors = [image]
            if anchor is not None:
                descriptors.append(anchor)
                environment['HEPTA_RUNTIME_WORKER_ENTRY_FD'] = str(anchor)
            if selector is not None:
                environment['HEPTA_RUNTIME_WORKER_ENTRY_FD'] = selector
            child = subprocess.run([f'/proc/self/fd/{image}', *args],
                                   input=b'original public stdin', env=environment,
                                   pass_fds=descriptors, capture_output=True, timeout=5)
            return child.returncode, child.stdout, child.stderr
        finally:
            os.close(image)

    def test_sealed_execution_preserves_installed_identity_and_public_input(self):
        descriptor = os.open(self.exe, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            expected = '\n'.join(map(str, (self.state, self.release, self.capsule,
                                          self.pin, 'preserved'))).encode() + b'\noriginal public stdin'
            self.assertEqual(self.run_sealed_worker(self.argv, descriptor), (0, expected, b''))
            bound = self.argv[len(PREFIX)+2:-len(self.options)-1]
            controller = [*PREFIX, *self.options, '--state-root', str(self.state), '--request-json-stdin', *bound]
            self.assertEqual(self.run_sealed_worker(controller, descriptor), (0, expected, b''))
            self.assertEqual(self.run_sealed_worker(['--installation-manifest'], descriptor),
                             (0, wire(self.identities) + b'\n', b''))
            self.assertEqual(self.run_sealed_worker([*PREFIX, *self.options, '--installation-manifest'], descriptor),
                             (0, wire(self.identities) + b'\n', b''))
        finally:
            os.close(descriptor)
        self.assertFalse(self.state.exists())

    def test_sealed_entry_rejects_missing_and_invalid_location_authority(self):
        self.assertEqual(self.run_sealed_worker(self.argv), (2, b'', b''))
        for value in ('0', '-1', '3x', '2147483648', '999999'):
            with self.subTest(selector=value):
                self.assertEqual(self.run_sealed_worker(self.argv, selector=value), (2, b'', b''))
        self.assertFalse(self.state.exists())

    def test_sealed_entry_rejects_changed_bytes_writable_fd_and_hardlink(self):
        other = self.exe.parent / 'different-entry.elf'
        changed = bytearray(self.exe.read_bytes())
        changed[len(changed)//2] ^= 1
        other.write_bytes(changed)
        other.chmod(0o500)
        descriptor = os.open(other, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            self.assertEqual(self.run_sealed_worker(self.argv, descriptor), (2, b'', b''))
        finally:
            os.close(descriptor)
        self.exe.chmod(0o700)
        descriptor = os.open(self.exe, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            self.assertEqual(self.run_sealed_worker(self.argv, descriptor), (2, b'', b''))
        finally:
            os.close(descriptor)
        os.link(self.exe, self.exe.parent / 'entry-hardlink')
        descriptor = os.open(self.exe, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            self.assertEqual(self.run_sealed_worker(self.argv, descriptor), (2, b'', b''))
        finally:
            os.close(descriptor)
        self.assertFalse(self.state.exists())
