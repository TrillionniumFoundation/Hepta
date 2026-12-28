/* Appended to the pinned freestanding observer prelude. A zero return can
   mean success for scalar tools. Their callers request full-buffer readback. */
int observer_main(void) {
    limits();
    u32 count = 0;
    io(0, &count, sizeof(count));
    CHECK(count > 0 && count <= 128, 69);
    readback();
    for (u32 i = 0; i < count; ++i) {
        u32 frame[5] = {0};
        io(0, frame, sizeof(frame));
        u32 n = frame[0], cap = frame[1], size = frame[2], fill = frame[3], full = frame[4];
        CHECK(n <= MAX && cap <= MAX && size <= MAX && fill < 256 && full <= 1, 70);
        io(0, original, n);
        unsigned a = 1+(i&7), b = 1+((i+3)&7), c = 1+((i+5)&7);
        memset(input, 0xc5, sizeof(input));
        memset(output, 0xc5, sizeof(output));
        memset(workspace, 0xc5, sizeof(workspace));
        memset(output+b, 0xa5, cap);
        memset(workspace+c, fill, size);
        for (u32 j = 0; j < n; ++j) input[a+j] = original[j];
        u64 start = now();
        u64 result = invoke(f0, input+a, n, output+b, cap, workspace+c, size);
        u64 end = now();
        CHECK(end > start && result <= 0xffffffffu, 71);
        CHECK(intact(input, a, n) && intact(workspace, c, size) && intact(output, b, cap), 72);
        for (u32 j = 0; j < n; ++j) CHECK(input[a+j] == original[j], 73);
        u64 row[3] = {result, end-start, same(output+b, 0xa5, cap)};
        io(1, row, sizeof(row));
        if (full) {
            CHECK(size == 8, 75);
            io(1, output+b, cap);
            io(1, workspace+c, 8);
        }
        else if (result <= cap) io(1, output+b, result);
    }
    readback();
    byte extra;
    CHECK(sys(63, 0, (long)&extra, 1) == 0, 74);
    return 0;
}
