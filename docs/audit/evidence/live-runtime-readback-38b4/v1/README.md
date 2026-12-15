# Live HIA discovery and original-request recovery

This observation records the already-installed `h` connector, rather than promoting the current source candidate to a deployed release.

The configured host list returned seven enabled aliases. Each fixed, authenticated `host_health` challenge completed successfully. Its duration includes authentication and remote process startup; it is not ICMP latency, a count of distinct physical machines, or evidence that current HIA is installed on every alias. No Android alias appeared in this list.

The live discovery catalog remained `61325aadc2fa6740c84037227c9410f5e299267d908cfbbd0be6b05eedfbfbf8`. The complete manifest and backend artifacts were read and their raw SHA-256 values matched their server-issued references. The backend identifies `hepta.hia.program.direct-linux-x86_64.v1`, supports Core v1–v8, states `self_hosted: false`, directly emits objects, and uses GNU ld for shared linking. It must not be confused with the new same-source native preparation or the proposed twelfth tool.

Two retained `hia_read` requests first returned `HIA_OPERATION_UNKNOWN`; the examples discovery request returned `accepted`. Reading the same original process records showed exit 0, complete durable output, and confirmed terminal publication protocol 1. Root then observed each HIA request again with **identical parameters**, including byte limits and the absence of a cursor. All three returned `completed`. Each complete final response exactly equals the response in its original worker stdout, including request identity and artifact contents. No replacement request, timeout extension, alternate fixture, deployment, or restart was requested.

The first UNKNOWN responses are retained. This trace demonstrates successful same-owner observation recovery in these three reads; it does not establish a permanent provider defect or universal crash/restart correctness. The process timestamps are the original retained timestamps, not asserted new execution times. Public status projections omit the private launch nonce; stdout bytes and hex are retained exactly.

- `OBSERVATIONS.json`: original connector observations, public status projections, exact original stdout, identical request arguments, and final HIA responses.
- `job-*.stdout.json`: original complete worker stdout bytes.
- `manifest.json` and `backend.json`: complete UTF-8 artifact contents with no added newline.
- `check_readback.py`: checks exact bytes, request/job links, terminal facts, final response equality, and artifact hashes.
- `READBACK.json`: actual data-only readback result.

The collection began after the audit's host-health observation at 2026-12-15 22:35:35 UTC. This timestamp describes the execution record; it is not a replacement for the user's client-local date. This evidence does not qualify native installation, whole-Core selfhosting, Android app execution, or all-device support.

