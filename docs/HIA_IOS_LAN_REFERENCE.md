# Direct arm64 iOS LAN reference

This is an AOT UIKit application and a separately named Mac component fixture.
The business is the same three-module word SHA-256 workspace used by the direct
Android and Darwin development examples. Its input is the **actual stdout** of
the admitted native workspace linker/CLI. A fresh isolated direct emitter
produces independent native macOS and iOS Mach-O objects. Apple clang compiles
the finite host adapter and statically links those objects.

The build runs the Mac component and creates an **unsigned** iOS application.
Neither this document nor a successful component report establishes an iPhone
installation, iPhone execution, physical iPhone LAN recovery, a cold self-hosted
Apple compiler, or the common F/D installation. The current workspace input
explicitly remains DEVELOPMENT_NOT_COLD_QUALIFICATION. A future common installed
producer requires new exact input receipts, a new build and new observations.

## Exact source and machine bytes

tools/build_hia_ios_lan_reference.py admits a closed 51-file source inventory.
The existing 44-file Darwin emitter subset has the **same commit and tree**, and
every shared entry must have identical bytes, SHA-256, Git blob identity and
mode. The old emitter contract is unchanged. All source files, producer inputs
and compiler tools are read back at the end of the original 600-second work
budget, with the original three-second command cleanup reserve.

The build checks all 131 business branch relocations: 118 internal calls and 13
named runtime import calls. Every nonrelocation instruction byte must equal the
fresh direct emitter output. Host functions live in a separate Mach-O section.
The application manifest binds the complete business payload and the actual
digest entry offset. Immediately before and after native work the application
reads the whole loaded payload, observes its actual RX protection with the
public LP64 vm_region_64 interface, and checks that the function pointer used
for execution equals the admitted payload address plus that entry offset.
Four real native word calls form each SHA result; CommonCrypto independently
checks the returned digest and never supplies a business fallback.

The manifest binds the business payload rather than embedding the full final
binary hash, which would create a circular signing dependency. The build report
records the complete final unsigned binary separately. Any later signed artifact
must be independently inspected and executed; signing is not performed here.

## Session and transport

A private session is created once per fresh application store. It has one
600-second absolute deadline measured with mach_continuous_time, a retained
kernel boot identity, a maximum of 96 accepted TCP connections, and an
eight-second absolute deadline per accepted connection. Pause, scene restart,
process restart and failed requests cannot grant a new deadline or refund
counters. A stopped, exhausted, expired or other-boot session refuses resumption.
The state checkpoint also retains the complete session, so deleting or rolling
back its exported pairing file fails closed instead of starting a replacement.

The iOS adapter selects an active private IPv4 address on its Wi-Fi interface.
The explicit Mac fixture can select only its separately labelled loopback mode.
The frame protocol is distinct from Android: request magic HIAILAN1, response
magic HIAILAR1, a four-byte big-endian payload length, and a domain-separated
HMAC-SHA256 covering the header and payload. Requests are one bounded ASCII
record and must end with the peer's actual write EOF. Extra frames, trailing
bytes, malformed integers and invalid authentication are rejected before
business authority is granted. This is authentication, not traffic encryption.

Every accepted TCP connection is durably counted, including unauthenticated
connections. A valid increasing sequence number is durably consumed before the
authenticated acceptance response. No client connection or business operation
is automatically retried. A TCP reset after acceptance remains an **UNKNOWN**
client outcome until the original request receipt is read back.

The finite commands are status, run ID BYTE SIZE, receipt ID, and
select 1 EXPECTED_GENERATION. Selection advances a generation of the **same
packaged image**. It is not adoption or rollback of an alternative machine image.

## Original request persistence

The private application directory is opened by descriptor and retained under
an exclusive lock. Input files must be owned, regular, mode 0600, one-link files;
descriptor and path identities are compared around complete reads. Persisted
JSON has one canonical representation, rejecting duplicate keys, alternate
number encodings and boolean values in integer fields. Writes use a unique
private file, complete write, file fsync, descriptor-relative atomic rename,
directory fsync, and complete readback. Unpublished transaction files are
retained as failed evidence and never adopted as results.

Before sending authenticated acceptance, the application durably writes the
original request body, generation and nonce as pending. Only that connection
holds the fresh in-memory nonce that can authorize native entry; a resumed
pending record never recreates that authority. After native execution it first writes the
complete original receipt, then commits its exact byte length and SHA-256 in the
request index. A crash after the receipt but before the index can recover that
same fully checked receipt without native execution. A pending request without
a complete valid original receipt remains UNKNOWN and blocks both same-ID
execution and new business. A committed same-ID/same-body replay returns the
original result; a conflicting body is refused.

The receipt contains original loaded bytes before and after execution, actual
entry/mapping observations, native call count, process identity and elapsed
time. Reopening verifies its source, nonce, request, generation, digest, complete
machine bytes and timing consistency before granting replay authority. These
checks do not claim resistance to a privileged actor rolling back the entire
private store and application together, nor do they constitute an observed
power-loss or OS-reboot qualification.

## UIKit lifecycle

The application uses UIWindowScene and a single UIWindowSceneDelegate.
Apple documents that current SDK applications must adopt this lifecycle on
iOS 27; see [Transitioning to the UIKit scene-based life cycle](https://developer.apple.com/documentation/uikit/transitioning-to-the-uikit-scene-based-life-cycle).
The window is attached to its actual scene, with the configuration declared in
Info.plist and returned by the application delegate.

Only an active scene with a running unexpired listener disables the app's idle
timer. Resigning activity, backgrounding, disconnection, explicit stop and
expiry clear that setting. Resigning also clears visible private pairing data
and pauses the owned listener. Returning to the foreground resumes the original
session and its remaining deadline. It does not dismiss the lock screen, grant
background execution, change networking/security settings, install certificates,
or alter an older app. The ordinary local-network permission remains an actual
device prerequisite.

The listener thread alone closes its listening and accepted sockets. Lifecycle
code interrupts it through a dedicated pipe that stays owned until the thread
is joined. No cross-thread stale socket close or descriptor-number reuse is used.

## Actual component gate

The Mac executable has compile-time-only crash controls; the iOS binary must
contain neither their entry point nor their state. The fixture keeps every native
process as a held direct child in the original build owner's process group.
It checks real return codes, reap/ECHILD observations, immutable executable bytes
and the original deadline. Mac fixture children receive CPU 10 s, core 0 and
file-size 4 MiB limits. This does **not** assert Linux subreaper, parent-death
signal, address-space-limit or isolated-child guarantees inside an iOS app.

The fixed main sequence has 41 authenticated exchanges: nine native results and
original receipts, one same-image generation change and conflict, actual process
restart, nine same-ID replays and byte-identical original receipt reads, and final
state readback. The ninth original run's TCP connection is actually reset after
authenticated acceptance; its original exchange report stays UNKNOWN. The
original process makes 36 native word calls and the restarted process makes zero.

Separate controls cover malformed/authentication/sequence failures, the actual
eight-second no-EOF boundary, a conflicting request ID, the maximum 1024-byte
business input, exclusive ownership, altered receipts and assets, missing or
inconsistent private state, explicit expired/other-boot fixtures, real 96-connection
exhaustion, and three business process-crash windows, including loss before acceptance.
Separate actual crashes between the state and session-file fsync commits prove
initial and active publication interruptions refuse replacement authority;
a real occupied-endpoint failure likewise preserves the original session.
A real second-file I/O refusal also poisons the current open store: neither
in-process resume nor start can clear that failure or overwrite its checkpoint. The altered expiry fixture
is not an observation of ten minutes of natural expiry. All controls and any
failed attempts retain their own logs; they do not rewrite an earlier result.

A successful build produces HiaIosLanReference.app, MacAppInput.json,
fresh direct objects and emission receipts, full component observations and
per-command owner records. The component's private state and pairing files
contain credentials and must not be copied into public source/evidence. Public
evidence must be a whitelist projection of source/artifact pins, outcomes,
costs, counts and nonsecret machine identity.

## Remaining physical qualification

An unsigned artifact is not deployable evidence. Real iOS closure still needs
a valid signing identity and provisioning path, an actually reachable named
iPhone, ordinary installation and launch, user-granted local-network access,
complete actual result comparison, and observed disconnection/recovery on that
device. The current read-only prerequisite observations found zero valid
code-signing identities and paired-device metadata with disconnected or
unavailable tunnels; metadata retrieval alone is not a usable installation
connection. The old observations are preserved rather than relabelled.
