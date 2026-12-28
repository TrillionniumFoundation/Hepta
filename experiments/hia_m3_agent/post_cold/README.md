# Worker continuation after an existing cold run

The [13-step continuation](m3-continuation-c87f718.json) used the
same clean local checkout as its original 11-check cold replay. The
local Git commit is `c87f718fffc33818563d73082de05927e81a8c89`. The
[public source commit](https://github.com/TrillionniumFoundation/Hepta/commit/6a6ae73fe3006331c875860de484f3cb9e016594)
shares its tree `59245e20b4b0c0a709bd9719355ca316bfa743ea`.
The private receipts retain the original local head. Do not substitute
a different head or use this result for a later integration.

The existing M0 builder reconciled 38 calls. Three generation transitions
completed 175 calls. Each of the three interrupted installations withheld
its manifest. The successful M3, Core and JSON installations reconciled
16, one and two new calls. The controls accepted four packages and refused
24 invalid ones. Three Worker runs launched 49, 51 and 73 processes and
produced the same 629,272-byte compiler object. No generated compiler
object ran. The continuation did not test SSH or Rust MCP.

The [driver](continue_m3.py) and [private replay check](verify_post_cold_full.py)
are preserved at the hashes in the projection. They require the original
cold record, nested records and unchanged source. The verifier expects
the private work directory to contain `bswap`, `original-cold-records`,
`continuation` and the driver file. Only the projection is public.
For a new acceptance run use the full 14-step driver
`tools/qualify_hia_m3_chain.py` on a clean checkout.
