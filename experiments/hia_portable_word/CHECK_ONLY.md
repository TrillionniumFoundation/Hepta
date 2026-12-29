# HIA source checks without writing an intermediate x86 image

The original [source gate](ADMIT_CLI.md) checked an HIA program and
returned the exact input bytes. It built an x86-64 image in the caller's
output buffer before the source echo. This second version eliminates
those machine-byte stores. It still calculates x86-64 instruction sizes,
checks capacity and visits fixups. Admission remains subject to the
original compiler profile.

## Changes to the pass

The [HIA diff](check_only.diff) is applied to the original gate.
The parser, signature checks, flow checks, original phase structure
and final copy loop stay in place.

- f25 and f26 check one- and four-byte spans at the old offsets.
- Five calls that used the eight-byte writer f36 on the destination
  now check the same spans. Calls to f36 on the workspace remain.
- f45 skips a byte-writing loop only on the existing prechecked path.
  The size update and short-capacity handling are retained.
- f126 uses unsigned comparisons before accepting a span. On a failed
  check it attempts a byte load at the exact end, preserving the bounds
  trap. No byte value from this path is available to the program.

An invalid span can leave different private scratch bytes from the old
pass. The comparison concerns the trap condition, successful output and
the ordinary CLI refusal contract. It assumes separate input, output
and workspace buffers, as provided by the checked caller.

## Reproduce

Use [the prior setup](ADMIT_CLI.md), including its retained GATED
directory. Set ONLY to a new private executable directory. The
[replay](check_only.sh) needs the shell tools and Linux-user QEMU
from that setup. The [independent comparison](prove_check_only.py)
uses the pinned Python helper and Z3 4.15.4.

~~~sh
bash "$WORD/check_only.sh" "$GATED" "$ONLY" >check_only.log
cmp check_only.log "$WORD/check_only.log"
for item in products.sha256 receipts.txt scratch.txt readbacks.txt; do
    cmp "$ONLY/$item" "$WORD/check_only.$item"
done
python3 -IB "$WORD/prove_check_only.py" --hepta "$ROOT" --checked "$ONLY" >prove_check_only.json
cmp prove_check_only.json "$WORD/prove_check_only.json"
~~~

## Observations

The [schedule](check_only.receipts.txt) repeats all 104 prior requests
and expected return codes. Seven outputs change because they contain
the new gate source or a rebuilt gate. The remaining 97 have to match
the prior files byte for byte, including the rejected inputs' empty
outputs. Both compilers reproduce both new gate images. Under QEMU
the AArch64 gate accepts its own source and the toolchain rebuilds
the same image from those accepted bytes.

The last 18 requests build two special observation passes on both
architectures for the AArch64 target and run seven pairs. Both versions
stop at the same point immediately before the final copy. The caller
initializes the entire 1 MiB output with the byte 0xa5 and checks all
bytes on return. The [paired measurements](check_only.scratch.txt)
observe changes for every old pass and an unchanged buffer for every
new pass. The ordinary new gate also preserves the entire buffer on all
14 AArch64 source rejections. A final-state check alone cannot exclude
a write followed by restoration.

For each of 89 guest calls the shell compares both complete text
readbacks directly to the generated executable. It retains the two
digests in [the record](check_only.readbacks.txt) and the original
24-byte status, time and scratch descriptor locally. Timings are
checked during replay and excluded from deterministic file identities.
The [manifest](check_only.products.sha256) binds 153 files. See
[the build log](check_only.log).

An earlier harness kept three copies of the text for each guest call.
That attempt reached the temporary storage quota on the first cross
build of the named packer. The guest reported I/O failure 61 with
491,520 of 1,164,728 audit bytes and no stdout. The final harness
compares each full readback in place, then releases its temporary
copy. The successful schedule ran from the start in a fresh directory.

## Independent scope

The [comparison](prove_check_only.json) has SHA-256
`b683244eb4f59264ac195caec7d1298ec660cd4e98fd5111de3f46bb1e7a724f`.
It propagates entry-buffer origins
through every call and block transfer in the two verified Core
documents. In the new document only f0's final echo writes output.
It checks that the seven changed spans use their original offsets and
that the existing size update survives the removed loop. Z3 compares
each width with the individual byte bounds, checks the skipped loop's
bounds and progress, and finds counterexamples to an altered width
and to removal of the first comparison. The earlier copy-loop proof
still applies to the identical f0.

The comparison re-encodes the new gate and the two observation variants
as complete AArch64 images and checks the stored audit results. It
starts no executable. The experiment addresses this specific change
and the fixed CLI. It gives no general correctness guarantee for the
compiler or for applications admitted by it. AArch64 execution was
under Linux user-mode emulation.
