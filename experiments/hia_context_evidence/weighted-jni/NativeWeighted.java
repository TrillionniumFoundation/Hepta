package org.hepta.weighted;

/** All four arguments and the return value carry an exact HIA u64 bit pattern. */
public final class NativeWeighted {
    private NativeWeighted() {}

    static {
        System.loadLibrary("hia_weighted_jni");
    }

    public static native long weighted(long x, long gain, long bias, long charge);

    public static long smokeTest() {
        long result = weighted(7, 6, 9, 2);
        if (result != 49 || weighted(0, 0, 0, 1) != -1L ||
                weighted(1L << 40, 3, 9, 2) != (3L << 40) + 7 ||
                weighted(Long.MIN_VALUE, 2, 1, 1) != 0) {
            throw new AssertionError("HIA weighted result differs");
        }
        return result;
    }
}
