"""Private fixed-input experiment transport; stdlib only, no producer authority."""
from __future__ import annotations
import ctypes, json, mmap, os, resource, stat, sys, time
from hashlib import sha256
from pathlib import Path

B3_SHA256 = "fef3bd6a2f5496375ef0db88975276d9a9b8ac384fe8959d69e6f8576190ee3c"
CANDIDATE_SOURCE_SHA256 = "6ca093dc26d296dbc602e11cb8923ae6e29fda92d5a5a9d1673947771addf4ec"
HEAD = "2f8e55e77fb12ba8011dd49affb3422886b31520"


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def identity(info, *, timestamps=False):
    value = [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid, info.st_nlink, info.st_size]
    return value + [info.st_mtime_ns, info.st_ctime_ns] if timestamps else value


def read(path, maximum, expected=None):
    require(path.is_absolute() and path.resolve(strict=True) == path, "absolute unaliased experiment input required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
                and before.st_nlink == 1 and 0 <= before.st_size <= maximum, "input custody differs")
        chunks = []
        count = 0
        while True:
            part = os.read(fd, 65536)
            if not part:
                break
            chunks.append(part)
            count += len(part)
            require(count <= maximum, "input grew")
        raw = b"".join(chunks)
        require(len(raw) == before.st_size and identity(before, timestamps=True)
                == identity(os.fstat(fd), timestamps=True) == identity(path.lstat(), timestamps=True),
                "input changed during read")
        require(expected is None or digest(raw) == expected, "input SHA differs")
        return raw
    finally:
        os.close(fd)


def save(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        offset = 0
        while offset < len(raw):
            count = os.write(fd, raw[offset:offset + 65536])
            require(count > 0, "incomplete native evidence write")
            offset += count
        os.fsync(fd)
    finally:
        os.close(fd)


def json_save(path, value):
    save(path, (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode())


class Region:
    def __init__(self, folder, name, initial):
        require(type(initial) is bytes and len(initial) <= 1 << 20, "fixed experiment buffer bound")
        self.path = folder / name
        self.fd = os.open(self.path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        self.mapping = self.view = None
        self.size = len(initial) + 32
        guarded = b"\xa7" * 16 + initial + b"\x7a" * 16
        offset = 0
        while offset < len(guarded):
            count = os.write(self.fd, guarded[offset:offset + 65536])
            require(count > 0, "buffer initialization incomplete")
            offset += count
        os.fsync(self.fd)
        before = os.fstat(self.fd)
        require(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
                and stat.S_IMODE(before.st_mode) == 0o600 and before.st_nlink == 1,
                "new buffer custody differs")
        self.initial_identity = identity(before)
        self.mapping = mmap.mmap(self.fd, self.size, flags=mmap.MAP_SHARED, prot=mmap.PROT_READ | mmap.PROT_WRITE)
        self.view = (ctypes.c_ubyte * self.size).from_buffer(self.mapping)
        self.address = ctypes.addressof(self.view)
        require(self.mapping[:] == guarded, "buffer initial bytes differ")

    def bytes(self):
        require(identity(os.fstat(self.fd)) == identity(self.path.lstat()) == self.initial_identity,
                "mutable backing identity changed")
        return self.mapping[:]

    def flush(self):
        self.mapping.flush()
        os.fsync(self.fd)
        self.bytes()

    def close(self):
        self.view = None
        if self.mapping is not None:
            self.mapping.close()
            self.mapping = None
        os.close(self.fd)


def disjoint(regions):
    for address, size in regions:
        require(type(address) is int and type(size) is int and 0 < address < 1 << 64
                and 0 < size <= (1 << 64) - address, "invalid actual live extent")
    for index, (address, size) in enumerate(regions):
        for other, length in regions[index + 1:]:
            require(address + size <= other or other + length <= address, "live backing overlap")


def main():
    require(len(sys.argv) == 3, "request path and exact hash required")
    request_path, expected = Path(sys.argv[1]), sys.argv[2]
    request_raw = read(request_path, 1 << 20, expected)
    request = json.loads(request_raw)
    require(request["schema"] == "hia.partition-owner.native-experiment-request.v1"
            and request["head"] == HEAD and request["role"] in ("compile", "partition"),
            "closed experimental role/head required")
    task, folder = Path(request["task"]), Path(request["output"])
    require(folder.resolve(strict=True) == folder and folder.is_relative_to(task), "private experiment root required")
    info = folder.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid() and not info.st_mode & 0o077,
            "private experiment output required")
    directory_identity = identity(info)[:5]
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 << 20, 16 << 20))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int
    require(libc.prctl(4, 0, 0, 0, 0) == 0 and libc.prctl(3, 0, 0, 0, 0) == 0, "disable native core dumps")
    image_path = Path(request["image"])
    require(image_path.is_relative_to(task), "image must belong to this experiment")
    image = read(image_path, 1 << 20, request["image_sha256"])
    require(0 < len(image) <= 1 << 20, "finite image required")
    cases = json.loads(read(Path(request["cases"]), 4 << 20, request["cases_sha256"]))
    require(type(cases) is list and 1 <= len(cases) <= 32
            and len({row["name"] for row in cases}) == len(cases), "bounded distinct invocation inventory")
    if request["role"] == "compile":
        require(len(image) == 628108 and digest(image) == B3_SHA256 and len(cases) == 1,
                "only actual same-head retained B3 may compile the fixed candidate")
        require(cases[0]["name"] == "compile-frozen-candidate"
                and digest(bytes.fromhex(cases[0]["input_hex"])) == CANDIDATE_SOURCE_SHA256
                and cases[0]["output_bytes"] == cases[0]["scratch_bytes"] == 1 << 20,
                "compile input/allocation identity differs")
    else:
        proof = json.loads(read(Path(request["image_proof"]), 4 << 20, request["image_proof_sha256"]))
        require(proof["status"] == "EXPERIMENT_IMAGE_FROM_FIXED_B3"
                and proof["native_image_authority"] == "EXPERIMENT_ONLY"
                and proof["head"] == HEAD and proof["b3_sha256"] == B3_SHA256
                and proof["candidate_source_sha256"] == CANDIDATE_SOURCE_SHA256
                and proof["image_sha256"] == digest(image) and proof["image_bytes"] == len(image),
                "new image lacks this completed fixed-B3 provenance")
        read(Path(proof["compiler_reconciled_path"]), 4 << 20, proof["compiler_reconciled_sha256"])
        for row in cases:
            require(0 <= row["output_bytes"] <= 2688 and 0 <= row["scratch_bytes"] <= 65600
                    and len(bytes.fromhex(row["input_hex"])) <= 166465, "partition buffer scope differs")
    forbidden = [name for name in sys.modules if name.startswith(("hepta", "tools", "experiments", "generate_hia_"))]
    require(not forbidden, "native child imported project implementation")
    mapping = mmap.mmap(-1, len(image), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    mapping.write(image)
    address = ctypes.addressof(ctypes.c_char.from_buffer(mapping))
    libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    libc.mprotect.restype = ctypes.c_int
    require(libc.mprotect(address, len(image), mmap.PROT_READ | mmap.PROT_EXEC) == 0, "RX mapping failed")
    entry = ctypes.CFUNCTYPE(ctypes.c_uint64, *([ctypes.c_void_p, ctypes.c_uint64] * 3))(address)
    observations = []
    for index, row in enumerate(cases):
        stem = "call-" + str(index).zfill(3)
        raw = bytes.fromhex(row["input_hex"])
        source = ctypes.create_string_buffer(b"\x73" * 16 + raw + b"\x37" * 16, len(raw) + 32)
        source_before = source.raw
        save(folder / (stem + ".input.bin"), raw)
        out_initial = b"\xa5" * row["output_bytes"]
        work_initial = (bytes(row["scratch_bytes"]) if request["role"] == "compile" else
                        bytes(min(65536, row["scratch_bytes"])) + b"\xa5" * max(0, row["scratch_bytes"] - 65536))
        output = workspace = None
        try:
            output = Region(folder, stem + ".output.guarded.bin", out_initial)
            workspace = Region(folder, stem + ".workspace.guarded.bin", work_initial)
            disjoint([(ctypes.addressof(source), len(source_before)), (output.address, output.size),
                      (workspace.address, workspace.size), (address, len(image))])
            before = {"name": row["name"], "sequence": index, "role": request["role"],
                "source_sha256": digest(raw), "source_bytes": len(raw), "input_storage": stem + ".input.bin",
                "image_sha256": digest(image), "output_bytes": len(out_initial), "workspace_bytes": len(work_initial),
                "output_storage": output.path.name, "workspace_storage": workspace.path.name,
                "output_identity": output.initial_identity, "workspace_identity": workspace.initial_identity,
                "backings_disjoint": True, "ABI": "classic-six-C-arguments"}
            json_save(folder / (stem + ".request.json"), before)
            started = time.monotonic_ns()
            returned = entry(ctypes.addressof(source) + 16, len(raw), output.address + 16,
                             len(out_initial), workspace.address + 16, len(work_initial))
            finished = time.monotonic_ns()
            require(type(returned) is int and 0 <= returned <= 0xffffffff, "full RAX is not zero-extended u32")
            out, work = output.bytes(), workspace.bytes()
            require(source.raw == source_before and ctypes.string_at(address, len(image)) == image,
                    "native image changed source or RX bytes")
            require(out[:16] == work[:16] == b"\xa7" * 16 and out[-16:] == work[-16:] == b"\x7a" * 16,
                    "native invocation crossed backing guards")
            output.flush()
            workspace.flush()
            observation = {**before, "result_u64": returned, "native_started_ns": started,
                "native_finished_ns": finished, "input_unchanged": True, "rx_unchanged": True,
                "guards_unchanged": True, "full_RAX_zero_extended_u32": True,
                "output_sha256": digest(out[16:-16]), "workspace_sha256": digest(work[16:-16])}
            json_save(folder / (stem + ".observation.json"), observation)
            observations.append(observation)
        finally:
            if workspace is not None:
                workspace.close()
            if output is not None:
                output.close()
        require(identity(folder.lstat())[:5] == directory_identity, "experiment directory changed")
    require(read(request_path, 1 << 20, expected) == request_raw
            and read(image_path, 1 << 20, digest(image)) == image, "request/image changed")
    result = {"status": "NATIVE_EXPERIMENT_CHILD_RETURNED", "head": HEAD,
        "role": request["role"], "image_sha256": digest(image), "observations": observations,
        "limits": {"cpu_seconds": 10, "address_bytes": 256 << 20, "stack_bytes": 8 << 20},
        "forbidden_project_modules": forbidden, "installed_authority": False,
        "whole_toolchain_self_hosted": False}
    json_save(folder / "RESULT.json", result)
    print(json.dumps({"status": result["status"], "calls": len(observations)}, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
