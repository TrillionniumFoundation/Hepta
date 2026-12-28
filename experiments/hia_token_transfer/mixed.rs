        // Eight little-endian lanes. The last byte carries the open-name bit.
        const REP: u64 = 0x0101010101010101;
        const HIGH: u64 = 128*REP;
        let mut prior = 0;
        while let Some(head) = bytes.get(..8) {
            let x = u64::from_le_bytes(head.try_into().unwrap());
            let a = x & (127*REP);
            let f = x & (95*REP);
            let neq = |w: u64, ch: u64| (w ^ (ch*REP)).wrapping_add(127*REP);
            let heads = ((f+63*REP) ^ (f+37*REP)) | !neq(a, 95);
            let d = a ^ REP;
            let names = heads | ((d+81*REP) ^ (d+70*REP));
            let continuing = ((names << 8) | prior) & names;
            let counted = neq(a, 32) & neq(a, 10) & !continuing;
            let uncommon = neq(x & (58*REP), 40) & neq(a, 58) & neq(x & (63*REP), 61);
            let slow = (x | (uncommon & counted & !heads)) & HIGH;
            let first = slow & slow.wrapping_neg();
            count += (((counted & first.wrapping_sub(1) & HIGH) >> 7).wrapping_mul(REP) >> 56) as u32;
            if slow != 0 {
                bytes = &bytes[(slow.trailing_zeros() / 8) as usize..];
                prior = 0;
                if bytes.len() >= 25 && bytes[0] == b'{' {
                    bytes = &bytes[1..];
                    count += 1;
                    if bytes.starts_with(b"\"value\":") {
                        bytes = &bytes[8..];
                        count += 2;
                    } else if bytes.starts_with(b"\"function\":\"") {
                        bytes = &bytes[11..];
                        count += 2;
                    } else if bytes.starts_with(b"\"mode\":\"") {
                        bytes = &bytes[7..];
                        count += 2;
                    }
                    continue;
                }
                break;
            }
            prior = names >> 56;
            bytes = &bytes[8..];
        }
        if prior & 128 != 0 {
            while let Some((&b, rest)) = bytes.split_first() {
                if !(name_start(b) || b.is_ascii_digit() || b == b'.') { break; }
                bytes = rest;
            }
        }
        let Some((&c, rest)) = bytes.split_first() else { break; };
