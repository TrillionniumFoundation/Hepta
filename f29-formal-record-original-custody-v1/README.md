# F29 Formal and record original evidence

This is a data-only preservation of the five original successful jobs at F29 `ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9`. The complete identities and limited acceptance scopes are in `CUSTODY.json` and `semantic-review.json`. Same-head verified failure and all unqualified Runtime/installed domains remain separate.

## Complete raw data

All 8,819 decoded original members (2,036,457,946 bytes), their names/modes/CRC/SHA-256/Git identities, and the original logs, APIs and full inventories are retained. Identical whole objects are deduplicated. Original ZIP containers remain available at their pinned official artifact IDs; this pack does not claim byte-for-byte reconstruction of those ZIP containers. No downloaded program was executed.

Decode the single `index-0000.b64` using its complete encoded and decoded pins in `CUSTODY.json`, then decompress zstd to the exact `member-custody-index.json` identity. Decode `carrier/0000.b64` through `carrier/0163.b64` in the fixed order, verifying each encoded and decoded size/SHA/Git pin, concatenate the decoded fragments, and verify the 80,450,130-byte compressed stream. The stream uses zstd with a 128 MiB maximum window. Stream its decompression: the header is `HIAF29RAW1` plus a newline, followed by one little-endian 64-bit byte length and all raw bytes per indexed object. Validate every object against `objects`, require exact EOF, and resolve original paths through `aliases`. The author already completed this full reconstruction check. No full extraction is needed for targeted reads.

`build_complete_member_custody.py` is the actual data author. `read_semantic.py` performs only data/ELF/JSON/hash checks. Its semantic result independently binds 393 original source files and 722 selected original members. The original owner source is also retained exactly; the earlier local display copy has its additional trailing newline explicitly documented. Initial data-reader failures and their exact corrections remain available and are not classified as product failures.
