# Native maintenance intake: private successor checkpoint

This checkpoint records the actual native Store setup, actual Journal admission, and protected input capture for a private maintenance successor. The observed Journal request is running, not completed. Proof, paid budget, settlement, adoption, the default Worker, and installed MCP qualification remain open.

The 31-call Store setup and the subsequent actual intake used real protected Store records. The intake carrier ran for 8.000161052 seconds within its original 10-second limit. The original D2 Journal image rejected the published catalog; this checkpoint preserves that failure and the separate private-catalog successor controls. It does not modify D2 or claim that D2 was fixed.

All source snapshots, native images, original failures, traces and component reports are in the seven-part archive described by MANIFEST.json. The archive uses deduplicated content-addressed objects: reconstruct regular independent files by following CONTENTS.json, never hardlinks. Verify every raw part, the concatenated archive, and every restored member. Do not replay any recorded unknown request or treat a running Journal record as a completed result.
