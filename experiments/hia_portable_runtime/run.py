"""Run only the reviewed static Android image under Linux qemu-user."""
from collections import Counter
from pathlib import Path
import argparse
import json
import platform
import resource
import shutil
import signal
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import CAPACITY, inputs, verify, need, sha
from elf import inspect

IMAGE = "6eb54d6c583353ad2ed9b75fc9116da5ea38e621cecdf71d3e68596c922d2516"


def snapshot(roots):
    buf = bytearray(b"\xa5"*CAPACITY*2)
    for i, root in enumerate(roots):
        off = 16+i*CAPACITY
        data = bytes.fromhex(root)
        need(len(data)<=65535, "excessive root size")
        buf[off:off+len(data)] = data
    return bytes(buf)


def invoke(qemu, work, switch=None, data=None):
    env = dict(HOME=str(work), TMPDIR=str(work), PATH="", LC_ALL="C")
    cmd = [qemu, "-L", work/"empty", work/"cases"]
    if switch is not None:
        cmd.append(switch)
    # Use a fresh fixture backing for each child. The only externally visible
    # test memory is the pair of shared buffers and their guard areas.
    with tempfile.TemporaryFile(dir=work) as fd:
        if data is not None:
            fd.write(data)
            fd.seek(0)
        run = subprocess.run(cmd, cwd=work, env=env, stdin=fd, timeout=25,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        fd.seek(0)
        return run.returncode, run.stdout, fd.read(), run.stderr.decode(errors="replace")[:250]


def guard(body, pc):
    """Identify the actual compare/arithmetic, branch over UDF, and UDF at the delivered offset."""
    need(pc%4==0 and 12<=pc<=len(body)-4, "invalid exception location")
    prior, op, skip, udf = struct.unpack_from("<4I",body,pc-12)
    need(udf==0, "not UDF #0")
    # Conditions for the valid path in B.cond +8. The invalid path falls
    # through to UDF. Match registers and immediate widths in this exact ABI.
    lo, hs, ls = 0x54000043, 0x54000042, 0x54000049
    arithmetic = {
        (0xf101015f,lo):"shift_ge_64",        # cmp x10,#64
        (0xab0a0129,lo):"addition_carry",     # adds x9,x9,x10
        (0xeb0a0129,hs):"subtraction_borrow", # subs x9,x9,x10
    }
    if (op,skip) in arithmetic:
        return "overflow", arithmetic[op,skip]
    lengths = {
        (0xeb01013f,lo):"byte_index_ge_input",   # cmp x9,x1
        (0xeb03013f,lo):"byte_index_ge_output",  # cmp x9,x3
        (0xf100203f,hs):"input_shorter_than_8",  # cmp x1,#8
        (0xf100207f,hs):"output_shorter_than_8", # cmp x3,#8
        (0xeb03013f,ls):"start_gt_output",       # cmp x9,x3
        (0xeb01015f,ls):"start_gt_input",        # cmp x10,x1
    }
    if (op,skip) in lengths:
        return "bounds", lengths[op,skip]
    remaining = {
        # sub x10,len,#8 followed by cmp x9,x10
        (0xd100202a,0xeb0a013f,ls):"word_past_input",
        (0xd100206a,0xeb0a013f,ls):"word_past_output",
        # sub x12,len,start followed by cmp x11,x12
        (0xcb09006c,0xeb0c017f,ls):"count_gt_output_remainder",
        (0xcb0a002c,0xeb0c017f,ls):"count_gt_input_remainder",
    }
    need((prior,op,skip) in remaining, ("unknown HIA check",pc,hex(prior),hex(op),hex(skip)))
    return "bounds", remaining[prior,op,skip]


def negative_guard_checks(bodies, sites):
    count = 0
    for name, pc in sites:
        for offset in (pc-8,pc-4,pc):
            damaged = bytearray(bodies[name])
            damaged[offset+3] ^= 128
            try:
                guard(damaged,pc)
            except ValueError:
                count += 1
    need(count==3*len(sites), "unrejected instruction change")
    return count


def exercise(qemu, work, bodies, tests):
    code, stdout, _, diagnostic = invoke(qemu, work)
    need((code,stdout)==(0,b"passed 3177 calls\n"), ("normal",code,stdout,diagnostic))
    observations, site_counts = [], Counter()
    for i, row in enumerate(tests):
        name = row["name"]
        initial = row["roots"]
        final = list(initial)
        if row["post"] is not None:
            final[1] = row["post"]
        before, after = snapshot(initial), snapshot(final)
        for mode in ("u","c"):
            rc, report, observed, diagnostic = invoke(qemu, work, f"{mode}{i:02}", before)
            need(observed==after, (name,i,mode,"unexpected committed bytes"))
            if mode == "u":
                need(rc==-signal.SIGILL and report==b"enter\n", (i,name,rc,report,diagnostic))
            else:
                need(rc==86 and len(report)==14 and report[:6]==b"enter\n",
                     (i,name,"SIGILL notification",rc,report,diagnostic))
                pc, = struct.unpack_from("<Q",report,6)
                body = bodies[name]
                category, check = guard(body, pc)
                need(category == row["trap"], ("check disagrees with VM",i,name,category))
                site_counts[(name,pc)] += 1
                observations.append(dict(index=i, name=name, expected=row["trap"],
                                         udf_offset=pc, check=check, changed=before!=after))
    return dict(stdout=stdout.decode().strip(), vm_returns=3098, abi_status_tests=79,
                unhandled_sigill=len(tests), located_sigill=len(observations),
                unique_sites=len(site_counts), guard_controls=negative_guard_checks(bodies,site_counts),
                changed_before_trap=sum(x["changed"] for x in observations),
                expected_categories=dict(Counter(x["expected"] for x in observations)),
                observations=observations)


def controls(image, positions, bodies):
    refused = 0
    for k, at in positions.items():
        copy = bytearray(image)
        copy[at] ^= 1
        try:
            inspect(bytes(copy),bodies)
        except ValueError:
            refused += 1
    need(refused==len(positions), "unrejected image mutation")
    return refused


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--image", type=Path, required=True)
    p.add_argument("--packet", type=Path, required=True)
    p.add_argument("--traps", type=Path, required=True)
    p.add_argument("--qemu", default="qemu-aarch64")
    opts = p.parse_args()
    need(sys.platform=="linux","Linux qemu-user host required")
    evidence = json.loads((HERE/"build.json").read_bytes())
    image = opts.image.read_bytes()
    need(sha(image)==IMAGE==evidence["image_sha256"], "unrecognized static binary")
    names, files, caller, cases = inputs(opts.packet.read_bytes(), opts.traps.read_bytes())
    need(sha(caller)==evidence["caller_sha256"],"caller identity")
    bodies = {k:verify.android_elf.parse(files["android-"+k+".o"],[k])[0][k] for k in names}
    positions, details = inspect(image, bodies)
    rejected = controls(image, positions, bodies)
    qemu = Path(shutil.which(opts.qemu)).resolve()
    version = subprocess.check_output([qemu,"--version"]).decode().splitlines()[0]
    resource.setrlimit(resource.RLIMIT_CORE, (0,0))
    with tempfile.TemporaryDirectory(prefix="hia-ndk-linux-") as tmp:
        work = Path(tmp).resolve()
        print("private build directory",work,file=sys.stderr,flush=True)
        (work/"empty").mkdir()
        (work/"cases").write_bytes(image)
        (work/"cases").chmod(0o700)
        outcome = exercise(qemu, work, bodies, cases)
    print(json.dumps(dict(host=platform.system()+"-"+platform.machine(), qemu=version, image=IMAGE,
                          static_elf=details, negative_controls=rejected, result=outcome,
                          guest_android_os=False, mobile_device=False, deployed=False),
                     sort_keys=True,indent=2))


if __name__=="__main__":
    main()
