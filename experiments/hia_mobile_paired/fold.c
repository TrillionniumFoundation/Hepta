/* SPDX-License-Identifier: Apache-2.0 */
/* The shared C adapter only splits the bytes, pads a possible odd tail and
 * combines the two counters. All byte classification happens inside scan2. */
_Static_assert(__CHAR_BIT__ == 8 && sizeof(unsigned) == 4, "8-bit bytes and 32-bit unsigned");
extern unsigned scan2(unsigned, unsigned, unsigned, unsigned, unsigned, unsigned);

int hia_count(const unsigned char *data, unsigned length, unsigned *out) {
    if (!out || length > 65535u || (length && !data)) return 0;
    unsigned result = 0;
    for (unsigned i = 0; i < length; i += 2) {
        unsigned x = data[i];
        unsigned y = i + 1 < length ? data[i + 1] : 0x80u;
        unsigned raw = scan2(x & 7u, x >> 3 & 7u, x >> 6,
                             y & 7u, y >> 3 & 7u, y >> 6);
        result += raw >> 9;
    }
    *out = result;
    return 1;
}
