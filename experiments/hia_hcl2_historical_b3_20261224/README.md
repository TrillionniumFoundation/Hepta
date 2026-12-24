# Historical B3 compatibility (development only)

The physical retained original local B3 image is 628108 bytes,
SHA-256 b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96.
Its actual original generation receipt succeeded; the local overall
cold qualification **failed** at the original deadline (return code -9).
This binary identity is independently the exact same B3 bytes recorded by
the completed historical ROG cold qualification at Hepta
804e19ddb20f96d9b4bcc5eac35ea0e561ba8701. The selected compiler source
SHA is 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35.
That does not authorize the later source inventory or current cold
selection, even if the compiler source happens to be identical.

Reproduce with exact immutable retained files (all literal receipt
hashes are checked):
```sh
PYTHONPATH=. python -B experiments/hia_hcl2_historical_b3_20261224/qualify_historical.py \
 --compiler HISTORICAL_B3_IMAGE \
 --failed-local-cold ORIGINAL_FAILED_LOCAL_REPORT \
 --historical-rog-report EXACT_HISTORICAL_ROG_SANITIZED_REPORT \
 --local-b3-receipt ORIGINAL_LOCAL_B3_GENERATION_RECEIPT \
 --output NEW_DISPOSABLE_DIRECTORY
```

Actual two original native compiler invocations emitted 618575/242175-byte
P0/L0 flat images with exact receipt source, compiler and produced hashes.
The actual byte ABI accepted the selected linker 16 MiB scratch/8 MiB
output contract. Both native P0/L0 objects/payloads match exact independently
observed predecessor/successor identities; 24 actual calls include 14
paired no-write refusals, exact full scratch on successful P1/L1 and actual
independently reloaded P2/L2. The portable replay report is retained.

No current matching source cold gate is bypassed, no historical artifact
is admitted by the new post-cold qualification, and no installation or
production activation occurs. This diagnostic is not part of the new
post-cold source gate and its output does not fulfill that gate.
