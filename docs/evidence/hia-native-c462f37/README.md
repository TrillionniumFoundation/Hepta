# Native M3, Core and JSON installation on c462f37

The [published commit](https://github.com/TrillionniumFoundation/Hepta/commit/c462f377d6c8da77b61e2f1ede73a70ddd1b59a4)
has tree `ac3e528a5cfebde9734bcad321f4b5207418461d`. A fresh checkout passed the
[14 original steps](m3.json). All three interruption controls withheld
publication. The installed M3, Core and JSON Workers ran 49, 51 and 73
calls. All three emitted the same 629,272-byte compiler object as
[0833b58](../hia-native-0833b58/README.md). The object exposes eight
scalar functions. The compiler entry requires borrowed buffers and
remains outside this scalar Worker profile.

Run `python3 -IB docs/evidence/hia-native-c462f37/check.py` to check the
recorded pins and coverage. To reproduce, use a fresh checkout of the
linked commit, a fresh external output directory and the original
[driver](../../../tools/qualify_hia_m3_chain.py). Keep the full local
evidence. These local observations leave remote service qualification
to the transport tests.
