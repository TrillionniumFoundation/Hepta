"""Kernel and native-machine-code gates for bounded HIASET01 deployment.

Python builds independent fixtures and observes syscalls/results. Product
packing, collection admission, hashing, installation and verification execute
the actual B3-compiled HIA code, with no Python/libc/child product dependency.
"""
from pathlib import Path
from hashlib import sha256
import ctypes as C
import importlib.util
import json
import mmap
import os
import re
import shutil
import struct
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = Path(os.environ["HIA_COLLECTION_ARTIFACTS"]) if "HIA_COLLECTION_ARTIFACTS" in os.environ else None
CORE_ARTIFACTS = Path(os.environ["HIA_COLLECTION_CORE_ARTIFACTS"]) if "HIA_COLLECTION_CORE_ARTIFACTS" in os.environ else None
ENV = {"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"}
ROWS = []

spec = importlib.util.spec_from_file_location("collection_core_gate", ROOT/"tests/test_hia_release_collection.py")
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)

def pin(path):
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}

def members():
    return [(b"a", 0o400, b"alpha"), (b"b", 0o400, b""),
            (b"native-run", 0o500, b"\x7fELF" + bytes(range(64))),
            (b"z-last", 0o400, b"omega\n")]

def snapshot(root):
    return {path.name: {"mode":path.stat().st_mode & 0o7777, **pin(path)}
            for path in sorted(root.iterdir()) if path.is_file()}

@unittest.skipUnless(ARTIFACTS is not None and CORE_ARTIFACTS is not None, "requires native B3 artifacts; run tools.qualify_hia_release_collection")
class CollectionTransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(prefix="kernel-gates-", dir=ARTIFACTS)
        cls.root = Path(cls.folder.name)
        cls.install = ARTIFACTS/"hia-release-set"
        cls.pack = ARTIFACTS/"hia-directory-release-set"
        cls.make = core.Native(CORE_ARTIFACTS/"make.flat")
        cls.admit = core.Native(CORE_ARTIFACTS/"admit.flat")
        cls.policy = core.Native(ARTIFACTS/"install-policy.flat")
        cls.counter = 0

    @classmethod
    def tearDownClass(cls):
        # Tests retain exact receipts, input/output pins, syscall traces and
        # failed private stages as evidence; fixture bytefiles are independent.
        cls.folder._finalizer.detach()

    def fresh(self,label):
        type(self).counter += 1
        path=self.root/(str(type(self).counter)+"-"+label)
        path.mkdir(mode=0o700)
        return path

    def directory(self,label,items=None):
        path=self.fresh(label)
        for name,mode,data in reversed(members() if items is None else items):
            file=path/name.decode("ascii");file.write_bytes(data);file.chmod(mode)
        return path

    def call(self,exe,args=(),data=b"",pass_fds=(),timeout=30,trace=None):
        cmd=[str(exe),*map(str,args)]
        if trace is not None:
            cmd=["/usr/bin/strace","-f","-qq","-e","trace=execve,mkdirat,renameat2","-o",str(trace),*cmd]
        p=subprocess.run(cmd,input=data,capture_output=True,timeout=timeout,env=ENV,pass_fds=pass_fds)
        return p

    def pack_directory(self,path,**options):
        p=self.call(self.pack,[path],**options)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stderr,(sha256(p.stdout).hexdigest()+"\n").encode())
        code,receipt,_=self.admit.invoke(p.stdout)
        self.assertEqual(code,96)
        self.assertEqual(receipt[64:],sha256(p.stdout).digest())
        return p.stdout

    def wire(self,volumes):
        code,data,_=self.make.invoke(core.request(volumes))
        self.assertEqual(code,len(data))
        return data

    def install_wire(self,wire,label="depot"):
        depot=self.fresh(label);digest=sha256(wire).hexdigest()
        p=self.call(self.install,["install",depot,digest],wire)
        self.assertEqual(p.returncode,0,p.stderr)
        receipt=json.loads(p.stdout)
        self.assertEqual(receipt["schema"],"hepta.hia.release-set-install.v1")
        self.assertEqual(receipt["sha256"],digest)
        self.assertTrue(receipt["published"])
        self.assertEqual(len([x for x in depot.iterdir() if x.name==digest]),1)
        return depot,depot/digest,receipt

    def test_01_native_pack_install_verify_and_rebuild_exact(self):
        source=self.directory("complete-native-input")
        wire=self.pack_directory(source)
        expected=self.wire([core.volume(members())])
        self.assertEqual(wire,expected)
        depot,installed,receipt=self.install_wire(wire)
        self.assertEqual(receipt["volumes"],1)
        self.assertEqual(receipt["files"],4)
        self.assertEqual(snapshot(installed),snapshot(source))
        self.assertEqual(installed.stat().st_mode & 0o7777,0o500)
        p=self.call(self.install,["verify",depot,sha256(wire).hexdigest()],wire)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertFalse(json.loads(p.stdout)["published"])
        rebuilt=self.pack_directory(installed)
        self.assertEqual(rebuilt,wire)
        ROWS.append({"case":"native-pack-install-verify-rebuild","passed":True,
                     "bytes":len(wire),"sha256":sha256(wire).hexdigest()})

    def test_02_multiple_volumes_publish_once_with_no_product_children(self):
        wire=self.wire([core.volume(members()[:2]),core.volume(members()[2:])])
        depot=self.fresh("two-volume-depot");digest=sha256(wire).hexdigest()
        trace=ARTIFACTS/"collection-install-native-syscalls.trace"
        p=self.call(self.install,["install",depot,digest],wire,trace=trace)
        self.assertEqual(p.returncode,0,p.stderr)
        receipt=json.loads(p.stdout)
        self.assertEqual(receipt["volumes"],2)
        self.assertEqual(sorted(x.name for x in depot.iterdir()),[digest])
        self.assertEqual(sorted(x.name.encode() for x in (depot/digest).iterdir()),
                         [x[0] for x in members()])
        text=trace.read_text()
        self.assertEqual(len(re.findall(r"execve\(",text)),1,text)
        self.assertEqual(len(re.findall(r"mkdirat\(",text)),1,text)
        self.assertEqual(len(re.findall(r"renameat2\(",text)),1,text)
        self.assertRegex(text,r"renameat2\([^\n]*RENAME_NOREPLACE\)\s+= 0")
        ROWS.append({"case":"all-volumes-one-atomic-publication","passed":True,
                     "collection_sha256":digest,"trace":str(trace),"trace_sha256":pin(trace)["sha256"]})

    def test_03_missing_corrupt_or_reordered_volume_is_never_published(self):
        volumes=[core.volume(members()[:2]),core.volume(members()[2:])]
        original=self.wire(volumes)
        manifest=struct.unpack_from("<Q",original,32)[0]
        cases={
          "missing-volume":original[:-len(volumes[-1])],
          "truncated":original[:-1],
          "extra":original+b"x",
          "swapped-volumes":original[:manifest]+volumes[1]+volumes[0],
          "member-content":original[:-1]+bytes([original[-1]^1]),
          "volume-sha":original[:96]+bytes([original[96]^1])+original[97:],
          "member-sha":original[:232]+bytes([original[232]^1])+original[233:],
          "manifest-offset":core.replace_word(original,64,manifest+1),
          "inconsistent-count":core.replace_word(original,24,385),
          "aggregate-401":core.replace_word(original,24,401),
          "reserved":core.replace_word(original,56,1),
        }
        for label,wire in cases.items():
            depot=self.fresh(label)
            p=self.call(self.install,["install",depot,sha256(wire).hexdigest()],wire)
            self.assertNotEqual(p.returncode,0,label)
            self.assertEqual(p.stdout,b"",label)
            self.assertEqual(list(depot.iterdir()),[],label)
            ROWS.append({"case":label,"refused":True,"code":p.returncode})

    def test_04_outer_digest_and_no_replace_remain_authoritative(self):
        wire=self.wire([core.volume(members())])
        depot=self.fresh("outer-sha")
        p=self.call(self.install,["install",depot,"0"*64],wire)
        self.assertEqual(p.returncode,11)
        self.assertEqual(list(depot.iterdir()),[])
        depot,installed,_=self.install_wire(wire,"no-replace")
        before=snapshot(installed)
        p=self.call(self.install,["install",depot,installed.name],wire)
        self.assertEqual(p.returncode,14)
        self.assertEqual(snapshot(installed),before)
        self.assertEqual(p.stdout,b"")
        ROWS.append({"case":"outer-sha-and-no-replace","passed":True})

    def test_05_installed_bytes_inventory_modes_and_links_are_checked(self):
        wire=self.wire([core.volume(members())])
        for label in ("bytes","missing","extra","mode","hardlink","symlink"):
            depot,installed,_=self.install_wire(wire,label)
            installed.chmod(0o700)
            path=installed/"a"
            if label=="bytes":
                path.chmod(0o600);path.write_bytes(b"ALPHA");path.chmod(0o400)
            elif label=="missing":path.unlink()
            elif label=="extra":
                extra=installed/"extra";extra.write_bytes(b"extra");extra.chmod(0o400)
            elif label=="mode":path.chmod(0o600)
            elif label=="hardlink":os.link(path,self.root/("hardlink-"+str(self.counter)))
            else:
                path.unlink();path.symlink_to(self.root/"missing-target")
            installed.chmod(0o500)
            p=self.call(self.install,["verify",depot,installed.name],wire)
            self.assertNotEqual(p.returncode,0,label)
            self.assertEqual(p.stdout,b"",label)
            ROWS.append({"case":"installed-"+label,"refused":True,"code":p.returncode})

    def test_06_directory_and_installer_borrowed_capabilities(self):
        source=self.directory("source-capability")
        fd=os.open(source,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            before=os.fstat(fd)
            wire=self.pack_directory("fd:"+str(fd),pass_fds=(fd,))
            after=os.fstat(fd)
            self.assertEqual((before.st_dev,before.st_ino),(after.st_dev,after.st_ino))
        finally:os.close(fd)
        depot=self.fresh("depot-capability");fd=os.open(depot,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            before=os.fstat(fd)
            p=self.call(self.install,["install","fd:"+str(fd),sha256(wire).hexdigest()],wire,pass_fds=(fd,))
            self.assertEqual(p.returncode,0,p.stderr)
            after=os.fstat(fd)
            self.assertEqual((before.st_dev,before.st_ino),(after.st_dev,after.st_ino))
        finally:os.close(fd)
        ROWS.append({"case":"borrowed-directory-fds-stable","passed":True})

    def test_07_source_attestation_binds_all_members_across_volumes(self):
        wire=self.wire([core.volume(members()[:2]),core.volume(members()[2:])])
        depot,installed,_=self.install_wire(wire,"attested-depot")
        inventory=b"".join(bytes([len(name)])+name+sha256(data).digest()
                           for name,mode,data in members())
        trailer=struct.pack("<Q",len(wire))+b"HIAATT01"
        p=self.call(self.install,["attest",depot,installed.name],wire+inventory+trailer)
        self.assertEqual(p.returncode,0,p.stderr)
        receipt=json.loads(p.stdout)
        self.assertTrue(receipt["source_attested"])
        self.assertEqual(receipt["volumes"],2)
        changed=bytearray(inventory);changed[-1]^=1
        p=self.call(self.install,["attest",depot,installed.name],wire+changed+trailer)
        self.assertEqual(p.returncode,11)
        self.assertEqual(p.stdout,b"")
        ROWS.append({"case":"source-attestation-all-volumes","passed":True})

    def test_08_directory_packer_refuses_invalid_members_and_original_bounds(self):
        for label in ("empty","mode","hardlink","symlink","subdir","invalid-name","oversized","401"):
            directory=self.fresh("directory-"+label)
            if label!="empty":
                path=directory/"a";path.write_bytes(b"item");path.chmod(0o400)
                if label=="mode":path.chmod(0o600)
                elif label=="hardlink":os.link(path,self.root/("pack-link-"+str(self.counter)))
                elif label=="symlink":path.unlink();path.symlink_to(self.root/"missing")
                elif label=="subdir":path.unlink();path.mkdir()
                elif label=="invalid-name":path.rename(directory/".hidden")
                elif label=="oversized":
                    path.chmod(0o600)
                    with path.open("wb") as stream:stream.truncate(268435456)
                    path.chmod(0o400)
                elif label=="401":
                    for index in range(400):
                        file=directory/("n"+str(index));file.write_bytes(b"");file.chmod(0o400)
            p=self.call(self.pack,[directory])
            self.assertNotEqual(p.returncode,0,label)
            self.assertEqual(p.stdout,b"",label)
            ROWS.append({"case":"directory-"+label,"refused":True,"code":p.returncode})

    def test_09_original_384_member_domain_is_complete(self):
        items=[(("m"+str(i).zfill(3)).encode(),0o400,bytes([i%256])) for i in range(384)]
        source=self.directory("384-members",items)
        wire=self.pack_directory(source)
        self.assertEqual(struct.unpack_from("<Q",wire,24)[0],384)
        depot,installed,receipt=self.install_wire(wire,"384-depot")
        self.assertEqual(receipt["files"],384)
        self.assertEqual(snapshot(installed),snapshot(source))
        self.assertEqual(self.pack_directory(installed),wire)
        ROWS.append({"case":"384-members-pack-install-rebuild","passed":True,"sha256":sha256(wire).hexdigest()})

        for count in (385, 389, 400):
            # Maximal names exercise the full attestation tail and both ends
            # of the adjacent file, digest and volume tables.
            items=[(("m%03d" % i + "x"*123).encode(),0o400,bytes([i%256])) for i in range(count)]
            source=self.directory(str(count)+"-members",items)
            wire=self.pack_directory(source)
            self.assertEqual(struct.unpack_from("<QQ",wire,16),(2,count))
            self.assertEqual(struct.unpack_from("<Q",wire,88)[0],384)
            depot,installed,receipt=self.install_wire(wire,str(count)+"-depot")
            self.assertEqual(receipt["files"],count)
            self.assertEqual(snapshot(installed),snapshot(source))
            self.assertEqual(self.pack_directory(installed),wire)
            inventory=b"".join(bytes([len(name)])+name+sha256(data).digest() for name,mode,data in items)
            trailer=struct.pack("<Q",len(wire))+b"HIAATT01"
            def attest(inv):
                return self.call(self.install,["attest",depot,installed.name],wire+inv+trailer)
            p=attest(inventory)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertTrue(json.loads(p.stdout)["source_attested"])
            for index in (0,383,384,count-1):
                changed=bytearray(inventory)
                changed[160*index+159]^=1
                self.assertEqual(attest(changed).returncode,11)
            ROWS.append({"case":str(count)+"-members-rebuild-attest","passed":True,"sha256":sha256(wire).hexdigest()})

    def test_10_native_file_identity_rechecks_are_not_relaxed(self):
        wire=self.wire([core.volume(members()[:1])])
        source=C.create_string_buffer(wire);out=C.create_string_buffer(8192)
        work=C.create_string_buffer(131072)
        def word(at,value):struct.pack_into("<Q",work,at,value)
        def call(phase):
            word(0,phase)
            return self.policy.function(source,len(wire),out,len(out),work,len(work))
        self.assertEqual(call(2),0)
        word(32,0);word(64,1000)
        expected={416:42,424:77,432:1,440:32768+0o400,444:1000,464:5,
                  504:100,512:20,520:101,528:30}
        for at,value in expected.items():word(at,value)
        self.assertEqual(call(8),0)
        self.assertEqual(call(9),0)
        for field,new in ((416,43),(424,78),(504,102),(512,21),(520,103),(528,31)):
            word(field,new)
            self.assertEqual(call(9),12,str(field))
            word(field,expected[field])
        word(432,2);self.assertEqual(call(9),10)
        ROWS.append({"case":"native-stable-dev-inode-size-mode-link-times","passed":True})

if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(CollectionTransportTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    report={"schema":"hepta.hia.release-collection-transport-component-qualification.v1",
            "passed":result.wasSuccessful(),"tests":result.testsRun,"cases":ROWS,
            "whole_release_qualified":False,
            "native_product_runtime_python_or_libc_or_children":False,
            "fixtures_retained":str(CollectionTransportTests.root),
            "inputs":{name:pin(ARTIFACTS/name) for name in
                      ("hia-release-set","hia-directory-release-set","install-policy.flat","directory-policy.flat")}}
    (ARTIFACTS/"qualification.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    raise SystemExit(0 if result.wasSuccessful() else 1)
