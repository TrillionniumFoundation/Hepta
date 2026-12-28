# Checked scalar releases and v9 word access

These two private Linux x86-64 runs used the e3566b1 sources with the
changes below. The exact Git trees are the identities of the tested code.
The parent checkout, combined branch and evidence-only commits have
different identities. Neither trial changed production selection.

| Test | [Scalar](summary.json) | [With byte swaps](bswap.json) |
| --- | ---: | ---: |
| Source-only cold checks, 180 s limit | 11/11 | 11/11 |
| Wall seconds | 168.705 | 124.478 |
| Native caller tests | 79 | 80 |
| Final image, pre-load and post-load proof obligations | 30 | 30 |
| Loaded calls across two cases | 263 | 263 |
| Separate local Worker processes | 46 | 46 |
| Isolated execution children | 6 | 6 |

Both cases replayed the original requests, reopened a lease and rejected
its use after release. The [first source tree](https://github.com/TrillionniumFoundation/Hepta/tree/67e97dec4c0e9956ca2a82894abee4c0033dfea4)
is `baeac36003e0082aaf4363ad29dc2c707a782d7a`.
Adding BSWAP produced tree `59245e20b4b0c0a709bd9719355ca316bfa743ea`.
Changing the encoder requires rebuilding the bundle and checking the new
manifest pin. Using a previous manifest would conflate these trials.

For each tree follow the [caller instructions](../../HIA_SCALAR_CALLS_LOADED_V1.md)
from a clean checkout. With the second build, compare both byte orders
and unaligned offsets against the original independent byte oracle.

```sh
python3 -IB docs/evidence/hia-encoder-e3566b1/v9_check.py \
  --source "$CHECKOUT" --output "$FRESH" --manifest "$MANIFEST" --pin "$PIN"
```

The word test observed 960 loads and 47,660 stores across the four exports,
with byte-identical object output and two byte swap requests per emission.
The independent HIA lowering remains separate. Word tests and checked scalar
release have distinct scopes. Neither qualifies cross-host MCP transport.
