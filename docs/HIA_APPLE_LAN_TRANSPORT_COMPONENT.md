# Apple foreground LAN transport

This separate component profile builds on the durable iOS request journal.
It does not change the frozen Linux D5/R5 delivery, the directly emitted SHA
business objects, or the original resource budgets.

## Protocol and custody

The Foundation/BSD socket server binds one explicitly selected, active private
IPv4 address. It refuses loopback, wildcard, public and nonlocal addresses. A
new session has a random 256-bit HMAC key and 128-bit session identity, a fixed
boot identity, an original continuous-clock deadline of at most 600 seconds,
and at most 96 accepted TCP connections. An existing session can only be opened
with its original identity, deadline, sequence and connection allowance.
An exclusive process lock prevents two owners of the same session.

The private directory must be owned with mode 0700. Session and lock files must
be ordinary, owned, single-link files with mode 0600. State publication syncs
the new file and directory; sequence advancement is durable before an ACK.
Reads compare open and named file identities, metadata and byte boundaries.
Replacing the directory or state outside its owner fails closed. This is a
foreground service; it does not claim background iOS execution.

Requests contain an eight-byte HIAPLAN1 magic, a big-endian 32-bit length
between 1 and 1024, an ASCII payload, and a 32-byte HMAC-SHA-256. The MAC covers
the domain hepta.hia.apple-lan.request.v1 including its terminating NUL,
followed by the header and payload. The sender must finish its request stream;
extra bytes are refused. Responses use HIAPLAR1 and the corresponding
hepta.hia.apple-lan.response.v1 domain, with a bounded JSON body.

The payload is a single TAB-separated line ending in one newline:

| Operation | Ordered fields |
| --- | --- |
| status | session, sequence, status |
| run | session, sequence, run, request key, identity id, version, byte, size, core SHA-256, prepared-manifest SHA-256 |
| receipt | session, sequence, receipt, request key |

Keys and identity ids are separate. Existing bundled examples use a key such
as v8-sha-3 and identity id sha-3. Versions are the strings 8 and 9, bytes are
integers in 0..255, and sizes are integers in 0..1024. Neither client nor server
introduces an in-process version-switch operation.

A request receives a signed TRANSPORT_ACCEPTED acknowledgement only after
authentication, finite-domain checks and durable sequence advancement.
Completion requires a separate signed RESULT. The server calls the request
journal at most once per accepted connection; the journal decides whether to
execute, replay, recover or HOLD the original key. A lost connection after an
ACK leaves the client outcome UNKNOWN. The client never automatically retries.
A later receipt request uses a new transport sequence and reads the original
business receipt without executing it.

## Integration API

HIALanTransport takes three journal callbacks: run(key, identity),
receipt(key), and status(). The iOS journal exports HIARequestDispatch,
HIARequestReceiptForKey, and HIARequestStatus.

createSessionAtDirectory:bindIPv4:port:lifetimeSeconds:connectionLimit:
requires a fresh directory. Port zero requests an available port; the
initializer binds it and persists the actual port. Pairing information must
therefore combine the original private key with the initializer's
connectionInformation. That method omits the key. Reopening the same
directory resumes the original deadline and sequence. requestStop stops
admission without extending or replacing a session.

Only a local pairing flow should disclose the key to the intended client.
Never publish session.json or include it in uploaded artifacts.

## Client and independent reader

tools/hia_apple_lan_client.py requires an owned mode-0600 session file and an
explicit new sequence. For run/receipt it also requires the complete six-field
original request identity, the prepared bundle and expected manifest SHA-256,
an explicit arm64-apple-macos13.0 or arm64-apple-ios16.0 platform profile,
and the exported final Mach-O image with an independent expected SHA-256.

The client independently checks the response MAC, exact request/sequence
binding, original native receipt base64 and hash, full request identity, and
the prepared helper's bytes before loading it. The formal LAN profile requires the complete prepared v2 inventory; a v1
bundle remains unchanged and is refused for this profile. The bundle must
explicitly include apple_receipt.py and apple_lan_client.py, with complete
manifest byte/hash pins. The executing client must match those prepared bytes.
No mutable adjacent repository helper is implicitly imported.

The original Mach-O/object/loaded-payload validator is reused through the
explicit portable adapter, including all before/after payload bytes and the
complete SHA digest. The final image must be the actual signed export when
testing a signed device app; an unsigned container is not substituted for it.

The remote device/inode are typed caller observations. A local export's inode
is never substituted for them. Without separately acquiring the actual
device stat, remote_stat_independently_verified remains false. The journal
envelope hash is also an observed pin unless the original envelope bytes are
independently obtained. Neither limitation becomes a device qualification.

Example status call:

    python3 -I -B tools/hia_apple_lan_client.py \
      --session-file /absolute/private/pairing.json \
      --sequence 1 --operation status --output /absolute/new/status-evidence

A run or receipt additionally takes --request-key, --request-json,
--prepared-bundle, --manifest-sha256, --target, --final-image and
--final-image-sha256.
--discard-after-ack is an explicit connection-reset control and returns
UNKNOWN with no fabricated business result.

## Verification scope

The isolated Mac control program uses synthetic journal callbacks and actual
TCP sockets. It checks authentication refusals, exact frame boundaries,
unknown operations, stale sequence, key/id separation, an actual reset after
ACK, original receipt retrieval, process cold restart, unchanged deadlines and
connection allowance, deadline expiry, exhausted allowance, two simultaneous
owners, and file/type custody controls. It also compiles the production module
for the installed iPhoneOS arm64 SDK and invokes the formal client for a real
authenticated status exchange. Source head, tree and exact source bytes are
checked before and after the controls.

Mac controls and the device SDK compile are component evidence. They do not
qualify iOS device installation or LAN recovery, process CPU/wall/address-space
limits, phone reboot, app-version adoption/rollback, or the Linux common
installation. The hosted workflow publishes only an explicit safe file list;
the private session directories and HMAC keys are excluded.

The first local Mac attempts compiled successfully but actual inbound flows
were queued by the operating system for an application-firewall decision.
Those attempts and the read-only process/socket/firewall diagnostics are
retained. No firewall policy was changed or bypassed. An isolated hosted Mac
run has its own evidence and cannot be substituted for permission or
qualification on that named physical Mac or an iOS device.
