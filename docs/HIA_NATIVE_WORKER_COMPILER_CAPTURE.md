# Native selected-compiler file capture

`worker_compiler_capture.hepta` opens the actual operator-selected manifest,
its sibling compiler executable, and the four installed canonical compiler
sources. HIA owns the sequence, path rules, metadata admission, bounded reads,
sealing, content checks, fresh path readback and final bundle. The retained
`hia_worker_config_bind_syscalls.S` adapter only translates checked offsets,
performs requested Linux syscalls and invokes the embedded HIA images.

The capture owner uses the selection component's partial intake records to
learn each next path. A partial intake is never emitted as an admitted
producer. Only full mode-1 selection admission, followed by a second capture
of every filesystem path, can produce the terminal bundle.

## File observations

All file opens use `openat2` beneath a retained root-directory descriptor with
no symlinks or magic links. The admitted files must be ordinary, singly linked,
owned by the current effective user or root, and not writable by group or
others. Manifest bytes retain the 16 KiB bound; executable and individual
source bytes retain the 1 MiB bound. The source root is an absolute, normalized
UTF-8 path supplied by the installation owner. Its four fixed relative paths
come from the canonical compiler contract.

Each initial capture retains its descriptor, metadata, exact size, sealed
private bytes and HIA SHA256 digest. Metadata before and after copying must
match, apart from access time. The full selection owner checks the copied
manifest, ELF and source bytes. The capture owner then independently opens and
copies all six paths again and compares metadata and content against the
retained initial observations. Replacing the selected executable with an
identical-byte file therefore refuses: its content pins still match, but its
filesystem identity changed.

The owner retains one absolute monotonic deadline. It checks it before capture
and between captures and readbacks; it never substitutes a fresh stage budget.
It also verifies the expected parent, installs a parent-death signal, and
rechecks parent identity. Kernel process exit closes all descriptors and
mappings. It creates only anonymous sealed memfds; it does not modify source,
manifest, installation, or state paths.

## Private component transport

The syscall ELF takes no arguments. Standard input must be a sealed ordinary
memfd containing `HIAWCS01`, expected parent PID, absolute deadline in
nanoseconds, source-root and selection-JSON lengths, the raw 32-byte Worker
source digest, 56 zero reserved bytes, then source-root bytes and selection
JSON. It rejects unknown selection fields and malformed/profile-mismatched
selections through the same strict selection owner.

Successful standard output starts with `HIAWCSB1`, two little-endian 64-bit
lengths, the full `HIACPSR1` admission result, and the full `HIACPS01` mode-1
frame containing the captured inputs. Consumers must require both successful
process exit and complete framing before using this bundle. Refusals before
publication return 65 or 74 and no output. This private transport does not
change the installed `HIAWEC01` format or protocol-03 capsule.

## Executed evidence

Run the fresh component gate from the checkout:

```sh
python -B tools/qualify_hia_worker_compiler_capture.py --output /absolute/new/evidence
```

The gate bootstraps B0 through B3, qualifies the full selection and both intake
modes, builds a real Core-JSON compiler, and compiles and packs the capture
owner with its HIA selection and SHA images. Native process tests capture real
files and compare the resulting producer identity with the reference. Controls
exercise missing pairs, wrong hashes/profiles, unknown fields, changed
manifest/executable/source bytes, symlinks, extra hard links, unsafe modes,
empty/missing/oversize/nonregular files, unsealed requests, expired deadlines,
parent mismatch, malformed framing and invalid source paths. A filesystem
notification observes the actual last initial source open and replaces the
already captured compiler with identical bytes; the subsequent native
readback refuses it. No fake selected compiler or mocked native process is
used.

This closes the file-capture component only. The selected compiler has not
been executed by this owner. Installation must still bind the selection to
Worker discovery/configuration, execute the sealed producer with the original
deadline, recheck observations across that process lifetime, and bind its
object/shared/proof/execution receipts. The component report therefore keeps
selected-compiler execution, installed selection binding, whole native Worker
and whole native delivery flags false.
