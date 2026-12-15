"""Actual native collection wheel admission and streaming ZIP controls.

The fixtures are independent bytes, not product packers. The ELF under test is
emitted by its compiled HIA packer and is executed with no PATH or host runtime.
"""
from pathlib import Path
from hashlib import sha256
import base64
import csv
import ctypes
import io
import json
import os
import struct
import subprocess
import unittest
import zipfile

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_native_wheel_collection as author
from tools import generate_hia_native_wheel_collection_packer as packer
from tools import generate_hia_native_wheel_archive as legacy

ARTIFACTS = Path(os.environ["HIA_NATIVE_WHEEL_SET_ARTIFACTS"]) if "HIA_NATIVE_WHEEL_SET_ARTIFACTS" in os.environ else None
ROWS = []


def words(*values):
    return struct.pack("<" + "Q"*len(values), *values)


def elf(tag=b"ordinary"):
    return b"\x7fELF\x02\x01\x01" + tag + bytes(192)


def collection(groups):
    volumes, entries = [], []
    for number, members in enumerate(groups):
        raw = bytearray(b"HIAREL01" + words(len(members), 0))
        for name, mode, data in members:
            raw.extend(words(len(name), mode, len(data)) + name)
            entries.append((name, mode, len(data), number, len(raw), sha256(data).digest()))
            raw.extend(data)
        if len(members) > 256 or len(raw) > (128 << 20):
            raw[:8] = b"HIAREL02"
        volumes.append(bytes(raw))
    manifest = 64 + len(volumes)*64 + sum(72+len(entry[0]) for entry in entries)
    total = manifest + sum(map(len, volumes))
    result = bytearray(b"HIASET01" + words(1, len(volumes), len(entries), manifest, total, sum(e[2] for e in entries), 0))
    at, first = manifest, 0
    for raw, members in zip(volumes, groups):
        result.extend(words(at, len(raw), first, len(members)) + sha256(raw).digest())
        at += len(raw)
        first += len(members)
    for name, mode, size, number, offset, digest in entries:
        result.extend(words(len(name), mode, size, number, offset) + digest + name)
    assert len(result) == manifest
    result.extend(b"".join(volumes))
    assert len(result) == total
    return bytes(result)


def request(package, original, replacement):
    return (b"HIAWSC01" + words(1, len(package), len(replacement))
            + sha256(package).digest() + sha256(original).digest()
            + sha256(replacement).digest() + package + replacement)


def replace_word(raw, at, value):
    result = bytearray(raw)
    struct.pack_into("<Q", result, at, value)
    return bytes(result)


def image_path(artifacts, name):
    canonical = artifacts / (name+".image.bin")
    return canonical if canonical.exists() else artifacts / (name+".flat")


def native_image(path):
    if not path.exists() and path.suffix == ".flat":
        path = path.with_suffix(".image.bin")
    raw = path.read_bytes()
    return NativeHiaJsonImage(raw, sha256(raw).hexdigest())


def construct_packer_binary(artifacts):
    policy = image_path(artifacts, "native_wheel_collection").read_bytes()
    image = native_image(artifacts / "native_wheel_collection_packer.flat")
    wire = b"HIAWSP01" + words(len(policy), 0, 0) + policy
    expected = packer.reference(policy)
    source = ctypes.create_string_buffer(b"S"*16 + wire + b"S"*16, len(wire)+32)
    target = ctypes.create_string_buffer(b"O"*16 + b"\xa7"*(len(expected)+32) + b"O"*16, len(expected)+64)
    work = ctypes.create_string_buffer(8)
    result = image._entry(ctypes.addressof(source)+16, len(wire),
                          ctypes.addressof(target)+16, len(expected)+32,
                          ctypes.addressof(work), 8)
    assert result == len(expected)
    actual = target.raw[16:16+result]
    assert actual == expected
    assert source.raw == b"S"*16 + wire + b"S"*16
    assert target.raw[:16] == b"O"*16 and target.raw[-16:] == b"O"*16
    assert target.raw[16+result:-16] == b"\xa7"*32
    binary = artifacts / "hia-wheel-pack-set"
    if binary.exists():
        assert binary.read_bytes() == actual
    else:
        binary.write_bytes(actual)
        binary.chmod(0o500)
    return binary


@unittest.skipUnless(ARTIFACTS, "set HIA_NATIVE_WHEEL_SET_ARTIFACTS to explicitly compiled native images")
class NativeWheelCollectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary = construct_packer_binary(ARTIFACTS)
        cls.original, cls.replacement = elf(b"ordinary"), elf(b"wheel-qualified")
        cls.groups = [[(b"assets.dat", 0o400, b"payload"),
                       (b"hia", 0o500, cls.original)],
                      [(b"hia-extra", 0o500, elf(b"extra")),
                       (b"z", 0o400, b"")]]
        cls.package = collection(cls.groups)
        cls.wire = request(cls.package, cls.original, cls.replacement)

    def run_native(self, wire, args=()):
        result = subprocess.run([str(self.binary), *args], input=wire,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=30, env={"PATH":"", "LANG":"C", "LC_ALL":"C"})
        ROWS.append({"test":self.id(), "request_bytes":len(wire),
                     "request_sha256":sha256(wire).hexdigest(),
                     "returncode":result.returncode,
                     "stdout_bytes":len(result.stdout),
                     "stdout_sha256":sha256(result.stdout).hexdigest(),
                     "stderr_bytes":len(result.stderr)})
        return result

    def reject(self, wire, code=65):
        result = self.run_native(wire)
        self.assertEqual(result.returncode, code)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(result.stderr, b"")

    def verify_zip(self, result, groups, package):
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, b"")
        members = [entry for group in groups for entry in group]
        with zipfile.ZipFile(io.BytesIO(result.stdout)) as archive:
            names = [legacy.PREFIX.decode() + name.decode() for name,_,_ in members]
            names += [legacy.LITERALS[i].decode() for i in range(1,5)]
            self.assertEqual(archive.namelist(), names)
            self.assertIsNone(archive.testzip())
            for name, mode, data in members:
                expected = self.replacement if name == b"hia" else data
                path = legacy.PREFIX.decode() + name.decode()
                self.assertEqual(archive.read(path), expected)
                self.assertEqual((archive.getinfo(path).external_attr >> 16) & 0o777, mode)
            self.assertEqual(archive.read(names[-4]), legacy.LITERALS[5])
            self.assertEqual(archive.read(names[-3]),
                             legacy.LITERALS[6].replace(b"hepta.hia.native-wheel.v1",b"hepta.hia.native-wheel-set.v1"))
            self.assertEqual(json.loads(archive.read(names[-2])), {
                "schema":"hepta.hia.native-wheel-set-package.v1",
                "package_sha256":sha256(package).hexdigest(),
                "package_bytes":len(package), "member_count":len(members),
                "volumes":len(groups),
                "original_dispatcher_sha256":sha256(self.original).hexdigest(),
                "wheel_dispatcher_sha256":sha256(self.replacement).hexdigest()})
            record = list(csv.reader(io.StringIO(archive.read(names[-1]).decode())))
            self.assertEqual([r[0] for r in record], names)
            for path, digest, count in record[:-1]:
                data = archive.read(path)
                self.assertEqual(digest, "sha256=" + base64.urlsafe_b64encode(sha256(data).digest()).rstrip(b"=").decode())
                self.assertEqual(count, str(len(data)))
            self.assertEqual(record[-1], [names[-1], "", ""])

    def test_two_volumes_complete_zip(self):
        self.verify_zip(self.run_native(self.wire), self.groups, self.package)

    def test_repeat_is_byte_exact(self):
        a, b = self.run_native(self.wire), self.run_native(self.wire)
        self.assertEqual((a.returncode,a.stdout,a.stderr),(0,b.stdout,b""))
        self.assertEqual(b.returncode,0)
        self.assertEqual(b.stderr,b"")

    def test_four_volumes(self):
        groups = [[row] for group in self.groups for row in group]
        package = collection(groups)
        self.verify_zip(self.run_native(request(package,self.original,self.replacement)),groups,package)

    def test_original_384_members(self):
        rows = [(f"a{i:03d}".encode(),0o400,b"") for i in range(383)] + [(b"hia",0o500,self.original)]
        groups = [rows[i:i+96] for i in range(0,384,96)]
        package = collection(groups)
        self.verify_zip(self.run_native(request(package,self.original,self.replacement)),groups,package)

    def test_collection_total_and_volume_limits(self):
        for count in (385, 389, 400, 401):
            rows = [(("a%03d" % i + "x"*123).encode(),0o400,bytes([i%256])) for i in range(count-1)]
            rows.append((b"hia",0o500,self.original))
            groups = [rows[:384], rows[384:]]
            package = collection(groups)
            raw = request(package,self.original,self.replacement)
            if count > 400:
                self.reject(raw)
            else:
                self.verify_zip(self.run_native(raw),groups,package)
            self.reject(request(collection([rows]),self.original,self.replacement))

    def test_canonical_extended_volume_count(self):
        rows = [(f"a{i:03d}".encode(),0o400,b"") for i in range(256)] + [(b"hia",0o500,self.original)]
        groups = [rows]
        package = collection(groups)
        self.verify_zip(self.run_native(request(package,self.original,self.replacement)),groups,package)

    def test_three_independent_identities(self):
        for at in (32,64,96):
            wire = bytearray(self.wire); wire[at] ^= 1
            self.reject(bytes(wire))

    def test_request_magic_version_lengths(self):
        for at,value in ((0,0),(8,2),(16,len(self.package)-1),(24,len(self.replacement)-1)):
            self.reject(replace_word(self.wire,at,value))

    def test_truncated_and_appended_request(self):
        for wire in (b"",self.wire[:127],self.wire[:-1],self.wire+b"x"):
            self.reject(wire)

    def test_legacy_package_explicitly_rejected(self):
        self.reject(request(b"HIAREL01"+words(1,0),self.original,self.replacement))

    def test_set_header_and_extent_bounds(self):
        for at,value in ((8,2),(16,0),(16,5),(24,0),(24,385),(32,63),(40,len(self.package)+1),(48,0),(56,1)):
            package = replace_word(self.package,at,value)
            self.reject(request(package,self.original,self.replacement))

    def test_volume_digest_and_index_binding(self):
        for at,value in ((64,0),(72,25),(80,1),(88,3)):
            package = replace_word(self.package,at,value)
            self.reject(request(package,self.original,self.replacement))
        package = bytearray(self.package); package[96] ^= 1
        self.reject(request(bytes(package),self.original,self.replacement))

    def test_member_digest_and_offset_binding(self):
        entry = 64+2*64
        for at,value in ((entry,1),(entry+8,0o500),(entry+16,1),(entry+24,1),(entry+32,0)):
            package = replace_word(self.package,at,value)
            self.reject(request(package,self.original,self.replacement))
        package = bytearray(self.package);package[entry+40] ^= 1
        self.reject(request(bytes(package),self.original,self.replacement))

    def test_full_payload_hash_binding(self):
        package = bytearray(self.package);package[-1] ^= 1
        self.reject(request(bytes(package),self.original,self.replacement))

    def test_global_order_and_uniqueness(self):
        for groups in ([[self.groups[0][1],self.groups[0][0]]],
                       [[self.groups[0][1]],[self.groups[0][1]]]):
            package = collection(groups)
            self.reject(request(package,self.original,self.replacement))

    def test_missing_hia_and_executable_mode(self):
        for groups in ([self.groups[1]],
                       [[(b"hia",0o400,self.original)]],
                       [[(b"hia",0o500,b"not-an-elf")]]):
            package = collection(groups)
            self.reject(request(package,self.original,self.replacement))

    def test_python_members_and_invalid_names(self):
        for name in (b"a.py",b"a.pyc",b"a.pyo",b"a.pth",b"../a",b"a/b",b".a"):
            rows = sorted([(name,0o400,b"x"),(b"hia",0o500,self.original)])
            package = collection([rows])
            self.reject(request(package,self.original,self.replacement))

    def test_non_elf_executable_member(self):
        package = collection([[(b"bad",0o500,b"bad"),(b"hia",0o500,self.original)]])
        self.reject(request(package,self.original,self.replacement))

    def test_replacement_minimum_and_elf(self):
        for replacement in (b"",b"\x7fELF\x02\x01\x01"+bytes(168),bytes(176)):
            self.reject(request(self.package,self.original,replacement))

    def test_replacement_limit(self):
        replacement = b"\x7fELF\x02\x01\x01" + bytes(author.DISPATCH_LIMIT-6)
        self.reject(request(self.package,self.original,replacement))

    def test_carrier_usage(self):
        result = self.run_native(self.wire,("--unexpected",))
        self.assertEqual((result.returncode,result.stdout,result.stderr),(64,b"",b""))

    def test_private_workspace_and_output_bounds(self):
        image = native_image(ARTIFACTS/"native_wheel_collection.flat")
        source = ctypes.create_string_buffer(self.wire,len(self.wire))
        for capacity, workspace in ((4095,262144),(4096,262143),(4096,262145)):
            out = ctypes.create_string_buffer(b"\xa5"*4096,4096)
            work = ctypes.create_string_buffer(262145)
            result = image._entry(ctypes.addressof(source),len(self.wire),
                                  ctypes.addressof(out),capacity,
                                  ctypes.addressof(work),workspace)
            self.assertEqual(result,author.SPACE)
            self.assertEqual(out.raw,b"\xa5"*4096)
            self.assertEqual(source.raw,self.wire)


if __name__ == "__main__":
    result = unittest.main(exit=False)
    if ARTIFACTS:
        (ARTIFACTS/"controls.json").write_text(json.dumps({
            "schema":"hepta.hia.native-wheel-set-controls.v1",
            "passed":result.result.wasSuccessful(),
            "tests_run":result.result.testsRun, "rows":ROWS,
            "whole_native_delivery_qualified":False,
        },indent=2,sort_keys=True)+"\n")
    raise SystemExit(not result.result.wasSuccessful())
