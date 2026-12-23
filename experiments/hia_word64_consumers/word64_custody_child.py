"""Owned current-word64 RX custody controls; no target interpreter or target calls."""
from pathlib import Path
from hashlib import sha256
import ctypes
import fcntl
import importlib.util
import json
import os
import resource
import stat
import struct
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCHEMA = "hepta.audit.word64-custody-request.v1"


def require(value, message):
    if not value:
        raise ValueError(message)


def capture(path, maximum=16 << 20):
    require(path.is_absolute() and path == path.resolve(strict=True), "exact ordinary path required")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and 0 < before.st_size <= maximum, "bounded ordinary input required")
    raw = path.read_bytes()
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
              "st_size", "st_mtime_ns", "st_ctime_ns")
    identity = tuple(getattr(before, key) for key in fields)
    require(identity == tuple(getattr(path.lstat(), key) for key in fields)
            and len(raw) == before.st_size, "input changed during read")
    return raw, identity


def main():
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode, "isolated no-bytecode child required")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 << 20, 16 << 20))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    libc = ctypes.CDLL(None, use_errno=True)
    require(libc.prctl(4, 0, 0, 0, 0) == 0 and libc.prctl(3, 0, 0, 0, 0) == 0,
            "disable core dumps")
    request_path = Path(sys.argv[1])
    request_capture = capture(request_path, 65536)
    request = json.loads(request_capture[0])
    require(sha256(request_capture[0]).hexdigest() == sys.argv[2]
            and type(request) is dict
            and set(request) == {"schema", "source_root", "component_report", "files"}
            and request["schema"] == SCHEMA and request["source_root"] == str(ROOT),
            "closed current request required")
    report = Path(request["component_report"])
    require(report.name == "report.json" and not report.is_relative_to(ROOT),
            "external original component report required")
    target = report.parent / "target-u8-cast"
    compiler = report.parent / "target-compile-u8-cast"
    expected = {
        "custody_child": HERE / "word64_custody_child.py",
        "type_child": HERE / "word64_type_child.py",
        "qualifier": HERE / "qualify_word64_custody.py",
        "component_qualifier": HERE / "qualify_word64_effects.py",
        "component_report": report, "source_before": report.parent / "source-before.json",
        "target": target / "target.so", "target_source": target / "source.json",
        "target_object": target / "target.o", "execute_request": target / "execute/request.json",
        "execute_owner": target / "execute/owner.json", "execute_stdout": target / "execute/stdout.raw",
        "compiler_output": compiler / "output.bin", "compiler_owner": compiler / "owner.json",
        "compiler_stdout": compiler / "stdout.raw",
        "compiler_input": compiler / "input.bin", "compiler_request": compiler / "request.json",
        "execute_observed": target / "execute/owner-observed.json",
        "compiler_observed": compiler / "owner-observed.json",
    }
    require(type(request["files"]) is dict and set(request["files"]) == set(expected),
            "complete original input closure required")
    snapshots = {}
    for name, path in expected.items():
        pin = request["files"][name]
        require(type(pin) is dict and set(pin) == {"path", "bytes", "sha256"}
                and pin["path"] == str(path) and type(pin["bytes"]) is int,
                "exact input pin required")
        current = capture(path)
        require(len(current[0]) == pin["bytes"] and sha256(current[0]).hexdigest() == pin["sha256"],
                "original input bytes differ")
        snapshots[name] = current
    path = expected["type_child"]
    spec = importlib.util.spec_from_file_location("word64_custody_under_review", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    require(capture(path) == snapshots["type_child"], "loaded helper source changed")
    image_path = expected["target"]
    image = snapshots["target"][0]
    started = time.monotonic()
    results = []
    def pass_case(name, **detail):
        results.append({"name": name, "status": "PASS", **detail})
    def refuse(name, fn):
        try:
            fn()
        except ValueError as error:
            pass_case(name, rejected=str(error))
        else:
            raise AssertionError(name + " was accepted")
    page=os.sysconf("SC_PAGE_SIZE")
    layout=module.image_layout(image,page)
    assert len(layout["executable"]) > 0 and layout["entry"][1] > 0
    pass_case("actual_ELF_whole_page_and_symbol",file_bytes=len(image),
              executable_page_bytes=sum(len(row[3]) for row in layout["executable"]),
              symbol_bytes=layout["entry"][1])
    fd=os.memfd_create("hia-word64-custody-negative",os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC)
    assert os.write(fd,image)==len(image)
    fcntl.fcntl(fd,1033,15)
    info=os.fstat(fd); identity=(os.major(info.st_dev),os.minor(info.st_dev),info.st_ino)
    library=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
    entry=library.hia_word64_type_probe
    address=ctypes.cast(entry,ctypes.c_void_p).value
    module.loaded_image(entry,identity,layout)
    pass_case("actual_sealed_image_and_complete_RX_pages")
    rows=module.kernel_maps()
    rx=next(i for i,r in enumerate(rows) if r["identity"]==identity and r["permissions"]=="r-xp")
    def changed_rows(**changes):
        value=[dict(r) for r in rows]; value[rx].update(changes); return value
    for name,change in (
        ("same_inode_wrong_device",{"identity":(identity[0]+1,identity[1],identity[2])}),
        ("same_device_wrong_inode",{"identity":(identity[0],identity[1],identity[2]+1)}),
        ("RX_file_offset",{"offset":rows[rx]["offset"]+page}),
        ("writable_executable_map",{"permissions":"rwxp"}),
        ("shared_executable_map",{"permissions":"r-xs"}),
        ("missing_prefix_of_page",{"start":rows[rx]["start"]+1}),
        ("missing_suffix_of_page",{"end":rows[rx]["end"]-1}),
    ):
        refuse(name,lambda change=change:module.mapped_ranges(changed_rows(**change),identity,layout,address))
    extra=[dict(r) for r in rows]
    alias=dict(rows[rx]); alias["start"]=rows[-1]["end"]+page; alias["end"]=alias["start"]+page
    extra.append(alias)
    refuse("extra_executable_alias",lambda:module.mapped_ranges(extra,identity,layout,address))
    refuse("actual_dlsym_address_changed",lambda:module.mapped_ranges(rows,identity,layout,address+1))
    refuse("bool_entry_is_not_an_address",lambda:module.mapped_ranges(rows,identity,layout,True))
    # Actual kernel-backed private page mutation outside p_filesz. No target call
    # occurs while modified; the same reviewed live-read function must refuse it.
    libc=ctypes.CDLL(None,use_errno=True)
    libc.mprotect.argtypes=(ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int)
    libc.mprotect.restype=ctypes.c_int
    base_address=address-layout["entry"][0]
    phoff=struct.unpack_from("<Q",image,32)[0]
    phnum=struct.unpack_from("<H",image,56)[0]
    padding=None
    for i in range(phnum):
        kind,flags,offset,virtual,_physical,size,memory,_align=struct.unpack_from("<II6Q",image,phoff+i*56)
        if kind==1 and flags==5 and size==memory and (virtual+size)%page:
            padding=base_address+virtual+size
            break
    assert padding is not None, "actual current u8-cast target needs an executable final page tail"
    start=padding//page*page
    assert any(r["identity"]==identity and r["permissions"]=="r-xp"
               and r["start"]<=padding<r["end"] for r in rows)
    original=ctypes.string_at(padding,1)
    assert libc.mprotect(start,page,3)==0
    ctypes.memmove(padding,bytes([original[0]^0x80]),1)
    assert libc.mprotect(start,page,5)==0
    try:
        assert os.pread(fd,len(image),0)==image and fcntl.fcntl(fd,1034)==15
        refuse("actual_RX_padding_mutation_past_p_filesz",lambda:module.loaded_image(entry,identity,layout))
    finally:
        assert libc.mprotect(start,page,3)==0
        ctypes.memmove(padding,original,1)
        assert libc.mprotect(start,page,5)==0
    module.loaded_image(entry,identity,layout)
    pass_case("actual_original_full_page_restored")
    shoff=struct.unpack_from("<Q",image,40)[0]; shnum=struct.unpack_from("<H",image,60)[0]
    sections=[struct.unpack_from("<II4QII2Q",image,shoff+i*64) for i in range(shnum)]
    dyn=next(s for s in sections if s[1]==11); names=sections[dyn[6]]
    probe=None
    for offset in range(dyn[4],dyn[4]+dyn[5],24):
        name=struct.unpack_from("<I",image,offset)[0]
        end=image.find(b"\0",names[4]+name,names[4]+names[5])
        if image[names[4]+name:end]==module.PROBE: probe=offset
    assert probe is not None
    for name,field_offset,fmt,value in (
        ("IFUNC_probe_refused",4,"B",0x1a),
        ("undefined_probe_refused",6,"H",0),
        ("probe_outside_executable_section",8,"Q",0),
        ("probe_extent_exceeds_executable_segment",16,"Q",len(image)),
    ):
        changed=bytearray(image); struct.pack_into("<"+fmt,changed,probe+field_offset,value)
        refuse(name,lambda changed=changed:module.image_layout(bytes(changed),page))
    assert image_path.read_bytes()==image
    os.close(fd)

    require(len(results) == 18 and all(row["status"] == "PASS" for row in results),
            "all original custody controls required")
    require(all(capture(expected[name]) == old for name, old in snapshots.items())
            and capture(request_path, 65536) == request_capture,
            "input closure changed during controls")
    require(not any(name == "hepta" or name.startswith("hepta.") for name in sys.modules),
            "no target interpreter")
    print(json.dumps({
        "schema": "hepta.audit.word64-custody-child.v1", "status": "PASS",
        "request_sha256": sha256(request_capture[0]).hexdigest(),
        "component_report_sha256": request["files"]["component_report"]["sha256"],
        "image_sha256": sha256(image).hexdigest(), "checks": results, "count": len(results),
        "target_entries": 0, "input_closure_unchanged": True,
        "limits": {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3,
                   "address_bytes": 256 << 20, "stack_bytes": 8 << 20},
        "seconds": time.monotonic() - started,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
