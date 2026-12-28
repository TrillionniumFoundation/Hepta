/* Appended to the same observer prelude. Its entry is bound by the
   private linker to one verified, retained scalar fixture per executable. */
int observer_main(void) {
    limits();
    u32 count = 0;
    io(0, &count, sizeof(count));
    CHECK(count > 0 && count <= 128, 69);
    readback();
    for (u32 i = 0; i < count; ++i) {
        u32 frame[5] = {0};
        io(0, frame, sizeof(frame));
        CHECK(frame[0] == 48 && frame[1] == 8 && frame[2] == 8 && !frame[3] && !frame[4], 70);
        u64 args[6];
        io(0, args, sizeof(args));
        u64 start = now();
        u64 value = invoke(f0, (const byte *)args[0], args[1], (byte *)args[2], args[3],
                           (byte *)args[4], args[5]);
        u64 end = now();
        CHECK(end > start, 71);
        u64 row[4] = {8, end-start, value == 0xa5a5a5a5a5a5a5a5ull, value};
        io(1, row, sizeof(row));
    }
    readback();
    byte extra;
    CHECK(sys(63, 0, (long)&extra, 1) == 0, 74);
    return 0;
}
