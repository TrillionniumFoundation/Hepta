#!/bin/sh
# Reuse the v1 pricing and framing. HIAPATH2 stores signed i32 rates with a +2^31 offset.
set -eu
D=$(dirname "$(realpath -e "$0")")
cd "$D"
actual=$(sha256sum < horizon.hepta)
test "${actual%% *}" = 56a2f13a81772112a195b612b9077c060f3a2bde7a470d75c921c5f9074652be
sed -e 's/const 9007199254740992$/const 1152921504606846976/' \
    -e 's/const 3551180945677699400$/const 3623238539715627336/' \
    -e 's/  score:u64 = call incoming/  shifted:u64 = call incoming/' \
    -e '/^  shifted:u64 = call incoming/a\
  bias:u64 = call offset(data,at,key)\
  inactive:u64 = const 0\
  live:bool = compare.ne(shifted,inactive)\
  charge:u64 = select(live,bias,inactive)\
  score:u64 = int.sub.wrap(shifted,charge)' horizon.hepta
cat offset.hia.inc
