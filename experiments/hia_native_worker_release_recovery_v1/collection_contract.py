"""The unchanged HIASET01 component ABI and independent ELF comparison.

Extracted verbatim from the two pinned historical authors retained alongside.
"""
import ctypes as C
from hashlib import sha256
import mmap
from pathlib import Path
import struct
import subprocess
import tempfile

SPECS = (
    ("hia-release-set",
     "release_collection_install_packer.hepta", b"HIAINS01",
     ("release_collection_install_policy.hepta", "sha256_stream.hepta"),
     "tools/hia_release_collection_install_syscalls.S",
     (("policy_initial_hole", 0), ("policy_hole", 0), ("sha_hole", 1))),
    ("hia-directory-release-set",
     "release_collection_directory_packer.hepta", b"HIAINS01",
     ("release_collection_directory_policy.hepta", "sha256_stream.hepta"),
     "tools/hia_release_collection_directory_syscalls.S",
     (("policy_initial_hole", 0), ("policy_hole", 0), ("sha_hole", 1))),
    ("hia-release-set-finalize",
     "release_finalize_packer.hepta", b"HIAFINK1",
     ("release_collection_finalize.hepta", "sha256_stream.hepta"),
     "tools/hia_release_finalize_syscalls.S",
     (("policy_hole", 0), ("sha_hole", 1))),
    ("hia-subprocess-set",
     "subprocess_packer.hepta", b"HIASUPK1",
     ("subprocess_collection.hepta",),
     "tools/hia_subprocess_syscalls.S",
     (("subprocess_policy_call_hole", 0),)),
)

PARTS={
    "plan":("release_collection_plan.hepta","core"),
    "make":("release_collection_make.hepta","core"),
    "admit":("release_collection_admit.hepta","core"),
    "legacy-installer":("release_install_policy.hepta","core"),
    "install-policy":("release_collection_install_policy.hepta","transport"),
    "install-packer":("release_collection_install_packer.hepta","transport"),
    "directory-policy":("release_collection_directory_policy.hepta","transport"),
    "directory-packer":("release_collection_directory_packer.hepta","transport"),
    "sha":("sha256_stream.hepta","transport"),
    "finalizer-policy":("release_collection_finalize.hepta","transport"),
    "finalizer-packer":("release_finalize_packer.hepta","transport"),
    "subprocess-policy":("subprocess_collection.hepta","transport"),
    "subprocess-packer":("subprocess_packer.hepta","transport"),
}

def template(root, path, calls):
    """Capture a mechanical adapter while developing the HIA byte comparison."""
    source = root / path
    before = source.read_bytes()
    with tempfile.TemporaryDirectory(prefix="hia-collection-template-") as temporary:
        directory = Path(temporary)
        captured = directory / "captured.S"
        captured.write_bytes(before)
        obj, raw = directory / "adapter.o", directory / "adapter.bin"
        subprocess.run(["as", "--64", str(captured), "-o", str(obj)],
                       check=True, capture_output=True, timeout=30)
        subprocess.run(["objcopy", "-O", "binary", "-j", ".text", str(obj), str(raw)],
                       check=True, capture_output=True, timeout=30)
        symbols = {name: int(address, 16) for address, _, name in
                   (line.split() for line in subprocess.check_output(
                       ["nm", "-n", str(obj)], text=True, timeout=30).splitlines())}
        if symbols.get("_start") != 0 or "R_X86_64" in subprocess.check_output(
                ["objdump", "-r", str(obj)], text=True, timeout=30):
            raise ValueError("collection adapter has unresolved relocations")
        code = raw.read_bytes()
    if source.read_bytes() != before:
        raise ValueError("collection adapter changed during authoring")
    header = (b"\x7fELF\x02\x01\x01" + bytes(9)
              + struct.pack("<HHIQQQIHHHHHH", 2, 62, 1, 0x4000b0, 64, 0, 0,
                            64, 56, 2, 0, 0, 0)
              + struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
              + struct.pack("<IIQQQQQQ", 0x6474e551, 6, 0, 0, 0, 0, 0, 16))
    prefix = header + code
    offsets = {name: 176 + symbols[name] for name, _ in calls}
    if len(offsets) != len(calls) or len(set(offsets.values())) != len(offsets):
        raise ValueError("collection adapter call labels overlap")
    return prefix, offsets, sha256(before).digest()


class Native:
    def __init__(self,raw):
        self.memory=mmap.mmap(-1,len(raw),prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC)
        self.memory.write(raw)
        signature=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64)
        self.call=signature(C.addressof(C.c_char.from_buffer(self.memory)))

    def invoke(self,raw):
        source=C.create_string_buffer(raw,max(1,len(raw)))
        output=C.create_string_buffer(2<<20)
        workspace=C.create_string_buffer(1<<20)
        code=self.call(source,len(raw),output,len(output),workspace,len(workspace))
        if code>len(output):
            raise ValueError(("native packer refusal",code))
        return output.raw[:code]

