package org.hepta.pair;

/** Identical non-overloaded static native declarations for ART and the host JNI check. */
public final class PairSmoke {
    private PairSmoke() {}
    private static native long p0000(long x, long y);
    private static native long p0001(long x, long y);
    private static native long p0100(long x, long y);
    private static native long p0101(long x, long y);
    private static native long p0200(long x, long y);
    private static native long p0201(long x, long y);
    private static native long p0300(long x, long y);
    private static native long p0301(long x, long y);
    private static native long p0400(long x, long y);
    private static native long p0401(long x, long y);
    private static native long p0500(long x, long y);
    private static native long p0501(long x, long y);

    private static long invoke(int slot, long x, long y) {
        switch (slot) {
            case 0: return p0000(x,y);
            case 1: return p0001(x,y);
            case 2: return p0100(x,y);
            case 3: return p0101(x,y);
            case 4: return p0200(x,y);
            case 5: return p0201(x,y);
            case 6: return p0300(x,y);
            case 7: return p0301(x,y);
            case 8: return p0400(x,y);
            case 9: return p0401(x,y);
            case 10: return p0500(x,y);
            case 11: return p0501(x,y);
            default: throw new IllegalArgumentException("unknown selector");
        }
    }

    private static long expected(int slot, long x, long y) {
        long a = x & 0xffffffffL, b = y & 0xffffffffL;
        boolean take;
        switch (slot / 2) {
            case 0: take = a == b; break;
            case 1: take = a != b; break;
            case 2: take = a < b; break;
            case 3: take = a <= b; break;
            case 4: take = a > b; break;
            case 5: take = a >= b; break;
            default: throw new AssertionError();
        }
        return (take ^ ((slot & 1) != 0)) ? a : b;
    }

    private static long next(long x) {
        x ^= x << 13;
        x ^= x >>> 7;
        return x ^ (x << 17);
    }

    public static String run() {
        System.loadLibrary("hiapair");
        for (int slot : new int[]{-1, 12}) {
            try {
                invoke(slot, 0, 0);
                throw new AssertionError("accepted an invalid selector");
            } catch (IllegalArgumentException expected) {
                // Only the two out-of-range selector cases should get here.
            }
        }
        long[] edges = {0L, 1L, 2L, 0x7fffffffL, 0x80000000L, 0x80000001L, 0xfffffffeL, 0xffffffffL};
        long[] highX = {0L, -1L, 0L, 0xa5a5a5a5L};
        long[] highY = {0L, 0L, -1L, 0x5a5a5a5aL};
        long hash = 0xcbf29ce484222325L;
        for (int slot = 0; slot < 12; slot++) {
            long state = 0x41eedd8811223344L;
            for (int i = 0; i < 256 + 65536; i++) {
                long x, y;
                if (i < 256) {
                    x = (highX[i >>> 6] << 32) | edges[(i >>> 3) & 7];
                    y = (highY[i >>> 6] << 32) | edges[i & 7];
                } else {
                    x = next(state);
                    state = next(x);
                    y = (i & 15) == 0 ? ((state & 0xffffffff00000000L) | (x & 0xffffffffL)) : state;
                }
                long actual = invoke(slot, x, y);
                if (actual != expected(slot, x, y)) {
                    throw new AssertionError("selector " + slot + " failed at " + i
                        + " for " + Long.toHexString(x) + " and " + Long.toHexString(y)
                        + " returning " + Long.toHexString(actual));
                }
                hash = (hash ^ actual) * 0x100000001b3L;
            }
        }
        return "selectors=12 calls=789504 refused=2 checksum=" + Long.toHexString(hash);
    }

    public static void main(String[] args) {
        System.out.println(run());
    }
}
