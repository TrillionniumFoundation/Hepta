# Linux AArch64 HIA framing replay

This check replaces the C runtime and caller used in
[EMULATE_TOOLS.md](EMULATE_TOOLS.md). It leaves the original experiment,
its measurements and the two HIA tool objects unchanged.

From this directory in the isolated Linux test checkout, run

```sh
python3 -IB emulate_frames.py --hepta "$ROOT"
```

The test uses the existing QEMU AArch64 10.2.1 user-mode emulator and LLD
ELF linker. Neither Clang nor a C library participates. The Python driver
reuses the pinned input inventory, verified Core frontend, borrowed-byte
object producer and ABI readers. It uses the repository's A64Code encoder
to supply the freestanding Linux entry, stdin buffering, standard output,
exit, abort, memset and the borrowed-buffer calls. That small startup object
still has a hosted producer. LLD links it with the HIA framing object and
one of the two HIA tool objects. The test reconstructs all three sets of
CALL26 displacements and checks the complete linked text before execution.

## Framing

The HIA program `word_frames.hepta` decodes each lowercase hexadecimal
request and encodes the response, including a 16-digit status or byte
count. LF ends a request. An empty line represents an empty byte string.
Successful results carry their full bytes. A recognized refusal carries
only the status. The caller continues reading requests after either result.
Each tool accepts borrowed inputs of at most 32,768 bytes. The transport
can represent up to 65,536 bytes, so a larger framed request can reach
and test the ABI extent check.

Noncanonical digits, odd-length hexadecimal data, an unfinished line or
a line exceeding the transport limit terminate the test process with a
distinct framing error. A rejected HIA program is a normal protocol result.
Each tool is exercised with valid, rejected and valid requests in sequence.

## Evidence boundaries

The six original batches must match the independently calculated reply
digests for all protocol rows. The C caller's allocator counter line has
no counterpart here because the new guest does not link an allocator.
The script additionally checks five malformed transports and one exact
maximum-size request on each guest.

The two static Linux applications run in user-mode emulation. The experiment
does not use a phone, invoke an Android loader, start an installed service or
execute a newly supplied application. The hosted object producer, startup
encoder, linker and emulator remain outside the HIA implementation.

[Linux AArch64 QEMU results](emulated-frames.json) include six batches,
ten framing refusals, two maximum-frame checks, two recovery sequences,
294 original results and 28 renamed results. The hosted encoder contributed
1,040 bytes of startup and support instructions. No C compiler or C
runtime was used in this replay.
