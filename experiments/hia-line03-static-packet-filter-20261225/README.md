# Explicit HIALIN03 native static source-position packet filter

Standalone display-only physical line span, not a language/Agent dispatcher.
The existing unchanged selfhost_exec stdin entry has a 1 MiB total input region.
It cannot carry an arbitrary new line selector/header and a full 1 MiB raw
source simultaneously. HIALIN03 is therefore a distinct packet, exactly 32 LE
bytes (magic HIALIN03, positive u64 line, raw byte length, reserved zero)
followed by raw source. Total <=1,048,576; raw <=1,048,544. Return is the same
five u64 line-span record as HIALIN02, with physical LF line semantics, selected
row strict UTF-8, only real CRLF CR removal, and offset relative to raw payload.
The old full-raw 1MiB HIALIN02 ABI remains untouched: its header is separate
workspace, not stdin. HIALIN03 does not reduce or relabel its original scope.

The HIA packet parser validates header/length/workspace/output extent before
copying the four validated words to the existing private workspace. It reuses
the exact qualified selected-row UTF-8 and line logic, with offset32 as in the
earlier packet ABI. No new syscalls/OS behavior or runtime path handling.

Two actual flat and two static builds under exact independently admitted
historical #2017 B3 and reproduced original observer give identical paired
images. Actual 228 shared-domain cases agree for prior HIALIN02 actual RX,
new flat actual RX, new static ELF and independent original host line-span
reference. 18 additional controls distinguish direct flat result/status and
unchanged static entry exit mapping; 239 static owned calls, 245 new flat and
230 prior HIALIN02 direct calls. The old full raw 1 MiB ABI actually accepts
the full raw cap; packets above the unchanged total cap exit3 before native
parsing. Strict malformed headers exit2, extra argument exits64, and direct
short output/workspace refusal leaves canaries unchanged. All static process
inputs and output bytes and original owner receipts are archived; direct
native preimages/results were independently compared and their actual digests
recorded. Every static call uses the exact purpose-built filter with empty
PATH, no arbitrary compiled user program execution.

Static ELF is canonical ET_EXEC x86-64, RX load, non-executable GNU_STACK, no
interpreter/dynamic loader/libc. No default, registry, admission or authorization
change; not current-source cold qualification, full raw HIALIN02 standalone
closure, full CLI or whole HIA rewrite. Output source and binary artifact
custody is explicit; reports normalize operator-local path prefixes only.
