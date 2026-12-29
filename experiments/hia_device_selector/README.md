# Offline HIA target selection

An agent can match a supplied target description to a recorded build profile
before proposing an object build. The client never discovers devices, contacts
a host, publishes an object, starts a worker or grants execution permission.
The matching unit is the eleven shared primitive v8 scalar functions and their
868 cases. No other workload is accepted.

## Use

Run from the checkout with Python 3.12 or later. The first command prints an
offline manifest and sample queries for each profile. The second pipes one
example to the selector. The Android example requires a past native observation.

```sh
client=experiments/hia_device_selector/client.py
python -IB "$client" describe
python -IB "$client" describe |
  python -IB -c 'import json,sys; q=json.load(sys.stdin)["examples"]["android-arm64"]; q["require_native_observation"]=True; print(json.dumps(q))' |
  python -IB "$client" select
python -IB "$client" check
python -IB experiments/hia_device_selector/test_client.py -v
```

A query binds the schema, manifest hash, workload hash, device descriptor and
boolean `require_native_observation`. All five device fields must match exactly.
The version string records a deployment minimum, a tested Android API level or
an explicitly unversioned toolchain target. The latter does not certify an OS
version. Missing or unknown fields, different versions, stale hashes, duplicate
keys and unobserved native requests fail closed with exit code 2. No automatic
fallback is performed.

| Profile | Target version | Strongest observation |
| --- | --- | --- |
| Linux x86-64 GNU | unversioned | Native Linux calls |
| Linux AArch64 GNU | unversioned | QEMU user emulation |
| macOS arm64 | minimum-13.0 | Native Mac calls |
| Android arm64-v8a | api-36 | Physical device development shell |
| iOS arm64 device | minimum-16.0 | Unsigned iPhoneOS SDK link |
| iOS arm64 simulator | minimum-16.0 | Unsigned iPhoneSimulator SDK link |
| Windows x64 MSVC | unversioned | PE32+ link and Linux callers using the Microsoft ABI |

The response identifies the exact target, public object-only CLI arguments
when available, evidence file, profile digest and regenerated object and code
hashes. Windows remains a standalone experiment with no public CLI arguments.
An iOS device application requires signing. Android application packaging also
requires signing. Neither is delivered by this client. A reported observation
describes past testing and never authenticates a particular peer.

## Evidence and boundaries

The selector reuses the [managed client](../hia_managed_worker/client.py)
canonical JSON and digest functions, public `build_profiles()` and fixed
[scalar fixtures](../../tools/qualify_hia_macos_arm64_scalar.py). It pins five
[recorded observations](../hia_agent_audit) by SHA-256. The `check` command
rebuilds all 77 objects in memory and compares their hashes and individual
instruction bytes by digest. The `select` command repeats the comparison for the
chosen target. Both commands run the hosted emitters only. Neither command
executes the generated instructions or establishes that a new device will
run them. The source checkout and Python environment remain trusted inputs.
