"""Disposable native typed-target witness; never a public executable loader."""
from hashlib import sha256
from pathlib import Path
import ctypes
import fcntl
import json
import os
import resource
import stat
import struct
import sys

PROBE = b"hia_word64_type_probe"
U64 = (1 << 64) - 1
STAT_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
               "st_size", "st_mtime_ns", "st_ctime_ns")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def physical(info):
    return tuple(getattr(info, key) for key in STAT_FIELDS)


def regular(path, maximum):
    require(path.is_absolute() and path == path.resolve(strict=True),
            "one original absolute ordinary path required")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and 0 < before.st_size <= maximum, "bounded single-link regular input required")
    raw = path.read_bytes()
    require(physical(path.lstat()) == physical(before) and len(raw) == before.st_size,
            "input changed during complete read")
    return raw, physical(before)


def image_layout(image, page):
    require(type(page) is int and 4096 <= page <= 65536 and page & (page - 1) == 0,
            "bounded actual kernel page size required")
    require(64 < len(image) < 1 << 20 and image[:7] == b"\x7fELF\x02\x01\x01"
            and struct.unpack_from("<HHI", image, 16) == (3, 62, 1),
            "exact native shared target required")
    phoff = struct.unpack_from("<Q", image, 32)[0]
    phsize, phnum = struct.unpack_from("<HH", image, 54)
    require(phsize == 56 and 0 < phnum <= 16 and phoff >= 64
            and phoff + phsize * phnum <= len(image), "bounded complete program headers")
    segments, executable = [], []
    for i in range(phnum):
        kind, flags, offset, virtual, _physical, size, memory, _align = struct.unpack_from(
            "<II6Q", image, phoff + i * phsize)
        require(offset + size <= len(image), "complete ELF segment required")
        if kind == 1:
            require(virtual <= U64 - memory and offset % page == virtual % page,
                    "bounded page-congruent load segment")
            segments.append((flags, offset, virtual, size, memory))
            if flags & 1:
                require(flags == 5 and size == memory and size > 0,
                        "read-execute private text required")
                start = virtual // page * page
                file_start = offset // page * page
                end = (virtual + memory + page - 1) // page * page
                require(end > start and end <= U64 and end - start <= (1 << 20) + page,
                        "bounded complete executable pages")
                file_end = file_start + end - start
                require(file_start < len(image) and file_end <= (len(image) + page - 1) // page * page,
                        "executable pages cannot extend beyond the final file page")
                # A file mapping exposes every page byte, including file bytes
                # beyond p_filesz and the zero-filled tail of its final page.
                complete = image[file_start:min(file_end, len(image))]
                complete += b"\0" * max(0, file_end - len(image))
                require(len(complete) == end - start, "complete page source bytes required")
                executable.append((start, end, file_start, complete))
        if kind == 2:
            require(size % 16 == 0, "complete dynamic table")
            for pos in range(offset, offset + size, 16):
                tag, _value = struct.unpack_from("<2Q", image, pos)
                require(tag not in (1, 12, 13, 25, 26, 27, 28, 32, 33),
                        "no dependency or loader hooks")
    require(executable and len([s for s in segments if s[1] == 0 and s[2] == 0]) == 1,
            "one file-zero load origin and actual executable segment required")
    executable.sort()
    require(all(one[1] <= two[0] for one, two in zip(executable, executable[1:])),
            "overlapping executable page intervals refused")

    shoff = struct.unpack_from("<Q", image, 40)[0]
    shsize, shnum = struct.unpack_from("<HH", image, 58)
    require(shsize == 64 and 0 < shnum <= 256 and shoff >= 64
            and shoff + shsize * shnum <= len(image), "bounded complete section table")
    sections = [struct.unpack_from("<II4QII2Q", image, shoff + i * shsize) for i in range(shnum)]
    dynamic = [s for s in sections if s[1] == 11]
    require(len(dynamic) == 1, "one original dynamic symbol table required")
    table = dynamic[0]
    require(table[9] == 24 and 0 < table[5] <= 4096 * 24 and table[5] % 24 == 0
            and table[4] + table[5] <= len(image) and 0 < table[6] < shnum,
            "bounded complete dynamic symbols required")
    strings = sections[table[6]]
    require(strings[1] == 3 and strings[4] + strings[5] <= len(image)
            and 0 < strings[5] <= len(image), "complete linked symbol names required")
    names = image[strings[4]:strings[4] + strings[5]]
    found = []
    for pos in range(table[4], table[4] + table[5], 24):
        name, info, other, section, value, size = struct.unpack_from("<IBBHQQ", image, pos)
        require(name < len(names), "bounded symbol name required")
        end = names.find(b"\0", name)
        require(end >= name and info & 15 != 10, "terminated non-IFUNC dynamic symbol required")
        if names[name:end] == PROBE:
            require(info == 0x12 and other == 0 and 0 < section < shnum and size > 0,
                    "one defined ordinary global function probe required")
            defining = sections[section]
            require(defining[1] == 1 and defining[2] & 6 == 6
                    and defining[3] <= value and value + size <= defining[3] + defining[5]
                    and defining[4] + defining[5] <= len(image),
                    "probe must lie wholly in its executable defining section")
            matches = [s for s in segments if s[0] == 5 and
                       s[2] <= value and value + size <= s[2] + s[3]]
            require(len(matches) == 1, "probe must lie wholly in one admitted executable segment")
            selected = matches[0]
            file_offset = selected[1] + value - selected[2]
            require(file_offset == defining[4] + value - defining[3],
                    "probe section and executable segment disagree")
            found.append((value, size, file_offset))
    require(len(found) == 1, "one exact reviewed probe symbol required")
    return {"executable": executable, "entry": found[0]}


def kernel_maps():
    raw = Path("/proc/self/maps").read_bytes()
    require(0 < len(raw) <= 128 * 1024 and raw.endswith(b"\n") and b"\0" not in raw,
            "complete bounded kernel mapping inventory required")
    result, previous = [], 0
    for line in raw.decode("ascii").splitlines():
        row = line.split(maxsplit=5)
        require(len(row) >= 5, "complete kernel mapping record required")
        left, right = row[0].split("-")
        start, end, offset = int(left, 16), int(right, 16), int(row[2], 16)
        major, minor = (int(x, 16) for x in row[3].split(":"))
        inode, permissions = int(row[4]), row[1]
        require(previous <= start < end <= U64 and 0 <= offset <= U64
                and 0 <= major <= U64 and 0 <= minor <= U64 and 0 <= inode <= U64
                and len(permissions) == 4 and permissions[0] in "r-"
                and permissions[1] in "w-" and permissions[2] in "x-"
                and permissions[3] in "ps", "malformed, overlapping or reordered kernel maps")
        result.append({"start": start, "end": end, "offset": offset, "permissions": permissions,
                       "identity": (major, minor, inode)})
        previous = end
    return result


def mapped_ranges(rows, identity, layout, actual_entry):
    selected = [r for r in rows if r["identity"] == identity]
    zero = [r for r in selected if r["offset"] == 0]
    require(len(zero) == 1, "one loaded header mapping with the actual device/inode required")
    base = zero[0]["start"]
    value, size, _file = layout["entry"]
    require(type(actual_entry) is int and actual_entry == base + value,
            "actual dlsym address differs from the reviewed ELF function symbol")
    expected = [(base + start, base + end, offset, raw)
                for start, end, offset, raw in layout["executable"]]
    require(all(0 <= start < end <= U64 for start, end, _, _ in expected),
            "loaded executable interval overflow")
    require(any(start <= actual_entry and actual_entry + size <= end
                for start, end, _, _ in expected), "actual entry is outside the loaded executable pages")
    for row in selected:
        if "x" in row["permissions"]:
            require(any(start <= row["start"] < row["end"] <= end
                        for start, end, _, _ in expected), "extra executable alias of sealed image")
    ranges = []
    for start, end, file_offset, raw in expected:
        cursor = start
        for row in rows:
            if row["end"] <= start or row["start"] >= end:
                continue
            require(row["start"] == cursor and row["end"] <= end
                    and row["permissions"] == "r-xp" and row["identity"] == identity
                    and row["offset"] == file_offset + row["start"] - start,
                    "complete RX mapping device/inode, offset, extent or permissions differ")
            beginning, length = row["start"] - start, row["end"] - row["start"]
            expected_bytes = raw[beginning:beginning + length]
            require(len(expected_bytes) == length, "every actual executable page byte is required")
            ranges.append((row["start"], expected_bytes))
            cursor = row["end"]
        require(cursor == end, "complete executable interval has a mapping gap")
    return tuple(ranges)


def loaded_image(entry, identity, layout):
    before = kernel_maps()
    address = ctypes.cast(entry, ctypes.c_void_p).value
    spans = mapped_ranges(before, identity, layout, address)
    for start, expected_bytes in spans:
        require(ctypes.string_at(start, len(expected_bytes)) == expected_bytes,
                "complete actual RX page bytes differ")
    require(kernel_maps() == before, "mapping changed during full live read")


def main():
    request_path = Path(sys.argv[1])
    request_raw, request_identity = regular(request_path, 65536)
    require(sha256(request_raw).hexdigest() == sys.argv[2], "exact target request required")
    request = json.loads(request_raw)
    require(set(request) == {"image", "image_sha256", "samples"}
            and type(request["samples"]) is list and 0 < len(request["samples"]) <= 128,
            "closed original bounded target group required")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 << 20, 16 << 20))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    libc = ctypes.CDLL(None, use_errno=True)
    require(libc.prctl(4, 0, 0, 0, 0) == 0 and libc.prctl(3, 0, 0, 0, 0) == 0,
            "disable native witness core dumps")
    image_path = Path(request["image"])
    image, image_identity = regular(image_path, (1 << 20) - 1)
    require(sha256(image).hexdigest() == request["image_sha256"], "exact native target required")
    layout = image_layout(image, os.sysconf("SC_PAGE_SIZE"))
    fd = os.memfd_create("hia-word64-effect-target", os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
    try:
        at = 0
        while at < len(image):
            count = os.write(fd, image[at:])
            require(count > 0, "complete image write required")
            at += count
        fcntl.fcntl(fd, getattr(fcntl, "F_ADD_SEALS", 1033), 15)
        require(fcntl.fcntl(fd, getattr(fcntl, "F_GET_SEALS", 1034)) == 15, "all image seals required")
        initial = os.fstat(fd)
        require(stat.S_ISREG(initial.st_mode) and initial.st_nlink == 0
                and initial.st_size == len(image), "actual complete anonymous sealed file required")
        device = (os.major(initial.st_dev), os.minor(initial.st_dev), initial.st_ino)
        library = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
        entry = library.hia_word64_type_probe
        entry.argtypes, entry.restype = (ctypes.c_void_p, ctypes.c_void_p), ctypes.c_uint64
        def custody():
            require(physical(os.fstat(fd)) == physical(initial)
                    and fcntl.fcntl(fd, getattr(fcntl, "F_GET_SEALS", 1034)) == 15
                    and os.pread(fd, len(image), 0) == image
                    and regular(image_path, (1 << 20) - 1) == (image, image_identity)
                    and regular(request_path, 65536) == (request_raw, request_identity),
                    "complete target file, request or physical identity changed")
            loaded_image(entry, device, layout)
            require(physical(os.fstat(fd)) == physical(initial),
                    "sealed identity changed during full live read")
        observations = []
        for sample in request["samples"]:
            require(set(sample) == {"left", "right", "expected"}
                    and all(type(sample[k]) is int for k in sample)
                    and all(0 <= sample[k] < 1 << 64 for k in ("left", "right"))
                    and 0 <= sample["expected"] < 64, "exact unsigned witness required")
            source = ctypes.create_string_buffer(b"\x73" * 16 + struct.pack("<QQ", sample["left"], sample["right"]) + b"\x37" * 16, 48)
            output = ctypes.create_string_buffer(b"\xa7" * 16 + b"\xa5" * 8 + b"\x7a" * 16, 40)
            work = ctypes.create_string_buffer(b"\xa7" * 16 + b"\xd7" * 8 + b"\x7a" * 16, 40)
            slots = (ctypes.c_uint64 * 6)(ctypes.addressof(source) + 16, 16,
                ctypes.addressof(output) + 16, 8, ctypes.addressof(work) + 16, 8)
            returned = ctypes.c_uint64(0xdddddddddddddddd)
            original = (source.raw, output.raw, work.raw, bytes(slots))
            custody()
            status = entry(ctypes.addressof(slots), ctypes.addressof(returned))
            custody()
            require(status == 0 and returned.value == sample["expected"]
                    and (source.raw, output.raw, work.raw, bytes(slots)) == original,
                    "native typed result, complete backing or slot custody differs")
            observations.append({**sample, "C_status": status, "actual": returned.value,
                                 "backings_unchanged": True, "complete_RX_bytes_unchanged": True})
        require(not any(name.startswith("hepta.") for name in sys.modules), "no target interpreter")
        print(json.dumps({"status": "TYPED_TARGET_NATIVE_RETURNED", "image_sha256": sha256(image).hexdigest(),
                          "request_sha256": sha256(request_raw).hexdigest(), "observations": observations,
                          "all_seals": True, "target_entries": len(observations)}, sort_keys=True))
    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
