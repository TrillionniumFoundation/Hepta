/* SPDX-License-Identifier: Apache-2.0 */
extern unsigned scan2(unsigned, unsigned, unsigned, unsigned, unsigned, unsigned);
extern int hia_count(const unsigned char *, unsigned, unsigned *);

static unsigned reference(const unsigned char *data, unsigned length) {
    unsigned lf = 0, starts = 0;
    for (unsigned i = 0; i < length; ++i) {
        lf += data[i] == 10;
        starts += (data[i] & 192u) != 128u;
    }
    return (starts << 16) | lf;
}

static int agree(const unsigned char *data, unsigned length) {
    unsigned actual;
    return hia_count(data, length, &actual) && actual == reference(data, length);
}

int check_all(void) {
    static unsigned char buf[65536];
    static const unsigned lengths[] = {0,1,2,3,7,8,13,31,32,63,64,65,4095,4096,65534,65535};
    const unsigned canary = 0x574aff09u;
    unsigned dst = canary;
    if (hia_count(buf, 65536, &dst) || hia_count(0, 1, &dst) || hia_count(buf, 1, 0)
        || dst != canary || !agree(0, 0)) return 1;
    for (unsigned i = 0; i < 65536; ++i) {
        unsigned x = buf[0] = i >> 8;
        unsigned y = buf[1] = (unsigned char)i;
        unsigned raw = scan2(x % 8, x / 8 % 8, x / 64, y % 8, y / 8 % 8, y / 64);
        if (raw != reference(buf, 2) * 512u || !agree(buf, 2)) return 2;
        if (!y && !agree(buf, 1)) return 3;
    }
    for (unsigned mode = 0; mode < 6; ++mode) {
        unsigned state = 0x8d5d40c3u;
        for (unsigned i = 0; i < sizeof(buf); ++i) {
            state = state * 1664525u + 1013904223u;
            buf[i] = mode == 0 ? 10 : mode == 1 ? 128 : mode == 2 ? 255 :
                     mode == 3 ? 0 : mode == 4 ? (unsigned char)i : state >> 24;
        }
        for (unsigned i = 0; i < sizeof(lengths) / sizeof(*lengths); ++i)
            if (!agree(buf, lengths[i])) return 4;
    }
    return 0;
}
