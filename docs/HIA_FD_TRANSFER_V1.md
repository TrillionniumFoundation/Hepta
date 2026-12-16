# HIA inherited-descriptor exact transfer v1

This explicit Linux x86-64 source-tree component supplies a resumable
exact-read/write-all state machine and a static C ABI. HIA owns progress,
request lengths, short transfers, EOF, EINTR, EAGAIN, cancellation and resume.
A fixed assembly adapter marshals the HIA byte ABI and performs at most one
read or write syscall per public ADVANCE/RESUME call. No Rust, Python, libc,
dynamic loader, helper process or payload fallback is required at runtime.
The optional shared object is a test/host-link delivery; the static archive
can be linked into a native executable.

This component does not add file operations to primitive Core's instruction
catalog. Core read/write effects still describe byte-memory access. It does
not open, close, seek, fsync or recover files, provide polling or asynchronous
scheduling, or activate any Agent/default product route. General cross-module
HIA ABI, native floating arithmetic, and whole-runtime closure remain separate.

## Build and native interface

Run the source controls before obtaining a fresh cold qualification for the
complete current source tree:

~~~sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_fd_transfer.FdTransferSourceTests
python -B tools/replay_hia_selfhost_cold.py --output /absolute/new/cold.json
python -B tools/build_hia_fd_transfer.py \
  --compiler /absolute/new/cold.cold/qualification.evidence/B3.image.bin \
  --cold-report /absolute/new/cold.json --output /absolute/new/fd-transfer
HEPTA_HIA_FD_TRANSFER_COLD_REPORT=/absolute/new/cold.json \
HEPTA_HIA_FD_TRANSFER_EVIDENCE=/absolute/new/fd-native-evidence \
  python -B tools/run_hia_unittest_gate.py tests.test_hia_fd_transfer.FdTransferNativeTests
~~~

The builder preserves the original 180-second cold/3-second cleanup budgets
and all existing compiler capacities. It records exact source, compiler, cold
receipt, HIA object, platform adapter and final archive/image hashes.
The generated policy is HIA v8 and uses the unchanged three-buffer entry ABI.
Its first function is compiled by the admitted B3. Symbol renaming is checked
against the exact HIA text bytes. GNU as assembles the fixed platform adapter;
GNU ld/ar only link/archive these actual objects.

The output contains `libhia_fd_transfer_v1.a`, a shared observation image,
`hia_fd_transfer.h`, the input objects and `build.json`. Build success is an
emission receipt, not a target-execution qualification.

~~~c
uint32_t hia_fd_transfer_v1(hia_fd_state_v1 *state,
                          uint32_t action, uint32_t mode, int32_t fd,
                          void *buffer, uint64_t length);
~~~

The state is exactly 80 bytes, initially all zero. Actions are INIT=0,
ADVANCE=1, RESUME=2 and CANCEL=3; modes are READ_EXACT=0 and WRITE_ALL=1.
Every call repeats the original mode, descriptor, base buffer and total length.
HIA binds these to the initialized state and refuses a changed binding before
any syscall. Length is at most INT64_MAX and base+length must not wrap u64.
The adapter accepts the original signed 32-bit descriptor representation;
the kernel returns EBADF for an invalid descriptor when a nonempty request runs.

## Ownership and file offsets

The caller owns a valid, stable state region and a disjoint buffer for the
complete declared extent. The state has one active owner and cannot be accessed
concurrently with the call. WRITE input stays immutable until the transfer is
terminal; READ output is exclusive during each step. Independent states and
independent storage may run concurrently. The trusted ABI is not a raw-pointer
sandbox and a numeric descriptor or serialized state does not grant authority.

The caller keeps the same live open-file description throughout the transfer.
Closing/reusing the fd, replacing it with dup2, or allowing another owner to
change its shared offset invalidates this contract. Dup/dup2 descriptors can
share offsets. Regular-file calls use and advance the existing offset by actual
successful bytes; the component never seeks or reconstructs an offset from a
path. Pipes are supported without a file position. O_APPEND and shared-offset
writers need an external ownership/order contract; this component cannot make
their complete multi-step write atomic.

## State transitions and continuation

| Status | Value | Meaning |
| --- | ---: | --- |
| ACTIVE | 1 | More bytes remain; ADVANCE may request one syscall |
| COMPLETE | 2 | Exactly the requested total has completed |
| EOF | 3 | Read returned zero before the requested total |
| AGAIN | 4 | Linux EAGAIN; wait for readiness and explicitly RESUME |
| CANCELLED | 5 | Cooperative cancellation at a step boundary |
| ERROR | 6 | A hard Linux error; positive errno retained |
| PENDING | 7 | Internal request in flight; never a normal public return |
| ZERO_WRITE | 8 | A positive-length write returned zero; terminal no-progress |
| INVALID | 0xffffffff | Invalid action/binding/state or a policy protocol failure |

State words 6, 7 and 8 hold completed bytes, status and errno respectively.
The complete state is versioned and owned by HIA; consumers must not manufacture
or edit a progress counter to request recovery.

INIT performs no I/O and produces ACTIVE, or COMPLETE for an empty buffer.
A zero-length transfer is complete without examining the descriptor or touching
the data pointer. ADVANCE asks HIA for at most min(remaining,65536) bytes and
passes the raw syscall result back to HIA. A positive short result advances by
exactly that result. No host side rounds, resets or guesses progress.
EINTR advances no bytes and returns ACTIVE, allowing a caller to cancel before
trying again. EAGAIN advances no bytes and returns AGAIN.

ADVANCE while AGAIN or CANCELLED returns that unchanged state and issues no
syscall. RESUME preserves completed bytes, clears the waiting/cancellation
condition, and attempts the next suffix. CANCEL preserves completed bytes and
does no I/O. A completed/EOF/error/zero-write state is terminal; repeated
ADVANCE, RESUME or CANCEL returns it unchanged and never repeats a write.

Cancellation is cooperative between steps. A blocking descriptor can still
block inside its one syscall; the runtime must separately own deadlines,
signals or nonblocking readiness. This component does not install signal
handlers or change SIGPIPE disposition. With SIGPIPE ignored, a closed pipe
peer is reported as EPIPE; an inherited terminating disposition can terminate
the process before a state observation is returned.

A successful prefix stays visible after EOF, EAGAIN, cancellation or error.
The counter records only positively returned bytes. A hard device/I/O error
can leave additional file/device effects or its offset uncertain; ERROR is
therefore terminal and is never automatically resumed.
There is no rollback. Resume is a continuation of the same live transfer,
not a new INIT, and does not replay that prefix. This is not crash recovery:
after uncertain process termination, whether the last syscall completed cannot
be inferred from an older counter. An internal PENDING state is deliberately
not resumable through the public API. Durable exactly-once recovery needs a
separate protocol; it must not blindly retry this operation.

## Evidence and remaining acceptance

An optional `HEPTA_HIA_FD_TRANSFER_EVIDENCE` absolute path retains the exact
observed archive/images, build record, independent direct-policy image, static
EINTR fixtures and syscall traces in a fresh directory. CI uploads this directory
even when a later check fails. The final custody record confirms unchanged
source and artifact bytes; qualification still requires the complete unittest
result with no errors, failures or skips.

Source controls compare complete HIA Core VM output against independently
specified state observations, including u64 boundaries, overreported syscall
results and malformed-state/output canaries. Native controls repeat these
against the actual B3-produced HIA object.

The integration controls use real regular files and pipes, actual nonblocking
backpressure, short reads/writes, EOF and device/descriptor errors. They inspect
bytes and file offsets, cancel and resume successful prefixes, repeat completed
calls to detect duplicate output, and run independent concurrent states.
A separately linked static executable under strace injects kernel EINTR on the
actual first read/write and must complete with exact bytes and a final full-width
counter. Mocked Python I/O is not the execution oracle.

The declaration of these controls does not establish a pass. Their current
source identity, exact command, compiler image and completed result must be
retained independently. An old compiler/product acceptance does not qualify
this new component.

Relevant Linux interface definitions are the Linux man-pages project's
[read(2)](https://man7.org/linux/man-pages/man2/read.2.html),
[write(2)](https://man7.org/linux/man-pages/man2/write.2.html) and
[open(2)](https://man7.org/linux/man-pages/man2/open.2.html). This component's
explicit state and cancellation rules are its own versioned contract.
