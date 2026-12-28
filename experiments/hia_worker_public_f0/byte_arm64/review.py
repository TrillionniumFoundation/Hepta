"""Additional checks on the fixed 28-program ARM and x86 streams. No device access."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from struct import unpack_from
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from link import digest, need, relocate, BASE, OFFSET, CODE
from emulate import observe


def compare_lld(exe, obj, image):
    with tempfile.TemporaryDirectory() as folder:
        data, linked = Path(folder)/"input.o", Path(folder)/"linked"
        data.write_bytes(obj)
        subprocess.run([str(exe), "-flavor", "gnu", "-m", "aarch64elf", "-Ttext="+hex(BASE+CODE),
                        "--defsym=abort="+hex(BASE+OFFSET+72), "--entry=transform",
                        "-o", str(linked), str(data)], check=True, timeout=10)
        raw = linked.read_bytes()
    table, = unpack_from("<Q", raw, 40)
    count, = unpack_from("<H", raw, 60)
    found = []
    for j in range(count):
        typ, flags, addr, off, length = unpack_from("<IQQQQ", raw, table+j*64+4)
        if typ == 1 and flags == 6 and addr == BASE+CODE:
            found.append(raw[off:off+length])
    need(found == [image[CODE:]], "external link differs")


def capture(rows, observed, streams, output):
    need(set(observed) == {"aarch64", "x86_64"} and len(rows) == 28, "program set")
    canonical = digest(b"".join(output[n] for n in sorted(rows)))
    for arch, api, usb in [("aarch64", 36, True), ("x86_64", 37, False)]:
        key = "elf" if usb else "elf_sha256"
        images = streams[arch]
        need(set(images) == set(rows), "wrong artifacts")
        for name, raw in images.items():
            need(rows[name][key] == digest(raw) and digest(output[name]) == rows[name]["outputs"],
                 "different program or observation")
        record = dict(arch=arch, api=api, usb=usb, all_shell_exit_zero=True, files_removed=True,
                      elf_stream=digest(b"".join(images[n] for n in sorted(rows))),
                      images_verified_twice=len(images), inputs_per_program=256, package_installed=False,
                      run_order=["sorted","reverse"], sole_ready=True, outputs_checked_per_file=True,
                      observed_output_streams_in_name_order=[canonical,canonical])
        need(json.dumps(observed[arch], sort_keys=True) == json.dumps(record, sort_keys=True),
             "inconsistent observation")


def rejected(f, *args):
    try:
        f(*args)
    except ValueError:
        return 1
    raise ValueError("negative control passed")


def review(root, seed_path, lld):
    base = root/"experiments/hia_worker_public_f0"
    sys.path.insert(0, str(base/"byte_graphs"))
    import graphs as g

    q, model, n, legacy = g.setup(root)
    old, _, _ = n.setup(root)
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_program import verify_program
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from hepta.hia_program_selfhost import _read
    need(seed_path.resolve(strict=True) == seed_path, "absolute seed path")
    seed = _read(seed_path, 1 << 20)
    old.validate_seed(seed.raw, root)
    x86 = json.loads((base/"byte_machine/proof.json").read_bytes())["cases"]
    arm = json.loads((HERE/"qualification.json").read_bytes())["cases"]
    maps = {**model.functions(), **q.independent_examples()}
    cases = {**g.examples(q), **q.corpus()}
    wrapper = q.inputs()["loop.hepta.inc"]
    need(cases.keys() == maps.keys() == x86.keys() == arm.keys(), "unexpected roster")
    rows, output = {}, {}
    streams = {"aarch64":{}, "x86_64":{}}
    refused = 0
    sites = 0
    with tempfile.TemporaryDirectory() as work:
        for name, source in sorted(cases.items()):
            user = assemble_program(source)
            wrapped = assemble_program(wrapper + source.split(b"\n", 1)[1])
            need(user.sha256 == arm[name]["v9"] == x86[name]["core"]
                 and digest(source) == arm[name]["source"], "different program")
            limits = model.bounds(user)
            program = verify_program(dict(user.as_dict(), schema="hepta.hia.program.v8", exports=["transform"]))
            need(program.sha256 == arm[name]["v8"], "different target Core")
            issued = emit_program_aarch64_direct(program)
            shape = issued.text_bytes, limits["functions"], limits["call_sites"]
            image, calls = relocate(issued.object_bytes, *shape)
            need(len(image) == arm[name]["size"] and len(calls) == arm[name]["calls"]
                 and digest(issued.object_bytes) == arm[name]["object"]
                 and digest(issued.text_bytes) == arm[name]["text"], "target identity")
            compare_lld(lld, issued.object_bytes, image)
            output[name] = bytes(map(maps[name], range(256)))
            need(digest(output[name]) == x86[name]["outputs"], "wrong domain")
            observed = n.call(work, seed.raw, old.SEED, render_assembly(wrapped.as_dict()).encode())
            rows[name] = dict(arm[name], elf_sha256=x86[name]["elf_sha256"])
            streams["x86_64"][name] = observed
            streams["aarch64"][name] = image
            sites += len(calls)
            for site in calls:
                changed = bytearray(image)
                changed[site] ^= 1
                refused += rejected(observe, bytes(changed), output[name], calls)
            for at in (18, 64, len(issued.object_bytes)-1):
                altered = bytearray(issued.object_bytes)
                altered[at] ^= 1
                refused += rejected(relocate, bytes(altered), *shape)
    device = json.loads((HERE/"android.json").read_bytes())
    capture(rows, device, streams, output)
    altered_records = 0
    for name in streams:
        for key in device[name]:
            bad = deepcopy(device)
            bad[name][key] = None
            altered_records += rejected(capture, rows, bad, streams, output)
    need(seed == _read(seed_path, 1 << 20), "changed seed")
    return dict(schema="hia.byte-map.cross-check.v1", body_comparisons=len(rows),
                lld_sha256=digest(lld.read_bytes()), call_sites=sites, refused_elf_controls=refused,
                refused_record_controls=altered_records, images_rebuilt=2*len(rows),
                recorded_output_bytes=2*2*256*len(rows), target_executed_by_check=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for option in ("root", "seed", "lld"):
        p.add_argument("--"+option, type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(review(args.root.resolve(strict=True), args.seed, args.lld.resolve(strict=True)),
                     sort_keys=True, indent=2))
