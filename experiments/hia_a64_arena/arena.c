/* The current input is a private observation descriptor followed by the
   exact original bytes. Never send an observer result to a service. */
enum { SECTOR = 65536, SLOTS = 4096, ROOM = SECTOR*SLOTS };
static byte *reserve(void) {
    register long x0 __asm__("x0") = 0;
    register long x1 __asm__("x1") = ROOM + 2*SECTOR;
    register long x2 __asm__("x2") = 0;
    register long x3 __asm__("x3") = 0x22; /* MAP_PRIVATE | MAP_ANONYMOUS */
    register long x4 __asm__("x4") = -1;
    register long x5 __asm__("x5") = 0;
    register long x8 __asm__("x8") = 222; /* mmap, initially PROT_NONE */
    __asm__ volatile("svc #0" : "+r"(x0)
                     : "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x5), "r"(x8) : "memory", "cc");
    CHECK(x0 > 0, 76);
    return (byte *)x0;
}
int observer_main(void) {
    limits();
    u32 count = 0;
    io(0, &count, sizeof(count));
    CHECK(count > 0 && count <= 8, 69);
    readback();
    for (u32 i = 0; i < count; ++i) {
        u32 frame[5] = {0};
        io(0, frame, sizeof(frame));
        CHECK(frame[0] <= MAX && frame[1] == MAX && frame[2] == MAX && !frame[3] && !frame[4], 70);
        u32 fields[2] = {0}, pages[14];
        io(0, fields, sizeof(fields));
        u32 n = fields[0], used = fields[1];
        CHECK(n <= MAX && used > 0 && used <= 14 && frame[0] == n+8+4*used, 71);
        io(0, pages, 4*used);
        byte *allocation = reserve();
        byte *workspace = allocation+SECTOR;
        for (u32 j = 0; j < used; ++j) {
            CHECK(pages[j] < SLOTS && (j == 0 || pages[j-1] < pages[j]), 72);
            byte *where = workspace+pages[j]*SECTOR;
            CHECK(sys(226, (long)where, SECTOR, 3) == 0, 77); /* RW, never executable */
            CHECK(same(where, 0, SECTOR), 78);
        }
        io(0, original, n);
        unsigned a = 1+(i&7), b = 1+((i+3)&7);
        memset(input, 0xc5, sizeof(input));
        memset(output, 0xc5, sizeof(output));
        memset(output+b, 0xa5, MAX);
        for (u32 j = 0; j < n; ++j) input[a+j] = original[j];
        u64 start = now();
        u64 result = invoke(f0, input+a, n, output+b, MAX, workspace, ROOM);
        u64 end = now();
        CHECK(end > start && result <= 64, 73);
        CHECK(intact(input, a, n) && intact(output, b, MAX), 74);
        for (u32 j = 0; j < n; ++j) CHECK(input[a+j] == original[j], 75);
        u64 row[4] = {8+result+SECTOR*used, end-start, same(output+b, 0xa5, MAX), result};
        io(1, row, sizeof(row));
        io(1, output+b, result);
        for (u32 j = 0; j < used; ++j)
            io(1, workspace+pages[j]*SECTOR, SECTOR);
        CHECK(!sys(215, (long)allocation, ROOM + 2*SECTOR, 0), 79);
    }
    readback();
    byte extra;
    CHECK(sys(63, 0, (long)&extra, 1) == 0, 80);
    return 0;
}
